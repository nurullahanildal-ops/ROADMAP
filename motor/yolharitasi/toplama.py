"""Kokpit toplama paneli (MOT-BAS-35a, F-0027): envanter sayıları, kalem başına öneri, kişi onayı.

Veri sözleşmesi: envanter (MOT-BAS-31) ve öneri (MOT-BAS-33a) adımları `_durum/toplama.json`'u yazar:

    {"uretildi": "...", "envanter": {"dal": 3, "stash": 1, ...},
     "kalemler": [{"id": "T-1", "tur": "dal", "ad": "eski-ozellik", "ozet": "3 önde, birleşmemiş",
                   "oneri": "birlestir", "neden": "..."}]}

Kişinin kararı ayrı dosyada durur (`_durum/toplama_onay.json`): envanter yeniden üretilince onay kaybolmaz.
Onay yalnız kayıttır; uygulamayı (MOT-BAS-34) yapan adım onaylı kalemleri buradan okur. Kod hiçbir şeyi silmez.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar
from .hata import YhHata

# Envanter türleri: (anahtar, kokpitte görünen ad). Sıra panel sırasıdır.
TURLER: tuple[tuple[str, str], ...] = (
    ("dal", "Dal"),
    ("stash", "Stash"),
    ("worktree", "Worktree"),
    ("commitsiz", "Commit'siz iş"),
    ("kopya_klasor", "Kopya / yedek klasör"),
    ("olu_kod", "Ölü kod"),
    ("kopya_kod", "Kopya kod"),
)
# Öneriler (MOT-BAS-33a): anahtar → düz ad.
ONERILER: dict[str, str] = {
    "birlestir": "birleştir",
    "tasi": "taşı",
    "arsivle_sil": "arşivle ve sil",
    "dondur": "dondur",
    "kisiye": "kişiye sor",
}
_KALEM = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def veri_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "toplama.json"


def onay_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "toplama_onay.json"


def _json(yol: Path) -> Any:
    try:
        return json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def onaylar(ayar: Ayar) -> dict[str, dict[str, str]]:
    d = _json(onay_yolu(ayar))
    if not isinstance(d, dict):
        return {}
    return {str(k): v for k, v in d.items() if isinstance(v, dict)}


def _sayi(x: Any) -> int:
    try:
        return max(0, int(x))
    except (TypeError, ValueError):
        return 0


def panel(ayar: Ayar) -> dict[str, Any] | None:
    """Kokpit için toplama verisi; envanter dosyası yoksa None (panel görünmez)."""
    d = _json(veri_yolu(ayar))
    if not isinstance(d, dict):
        return None
    e = d.get("envanter")
    env: dict[str, Any] = e if isinstance(e, dict) else {}
    ham = [k for k in d.get("kalemler") or [] if isinstance(k, dict) and _KALEM.match(str(k.get("id", "")))]
    on = onaylar(ayar)
    sayilar = [{"tur": t, "ad": ad, "sayi": _sayi(env.get(t))} for t, ad in TURLER]
    for t in sorted(set(env) - {t for t, _ in TURLER}):  # bilinmeyen tür kaybolmaz, sona eklenir
        sayilar.append({"tur": str(t), "ad": str(t), "sayi": _sayi(env.get(t))})
    kalemler: list[dict[str, Any]] = []
    for k in ham:
        kid = str(k["id"])
        oneri = str(k.get("oneri") or "kisiye")
        karar = on.get(kid) or {}
        kalemler.append({
            "id": kid,
            "tur": str(k.get("tur") or ""),
            "ad": str(k.get("ad") or kid),
            "ozet": str(k.get("ozet") or ""),
            "oneri": oneri,
            "oneri_ad": ONERILER.get(oneri, oneri),
            "neden": str(k.get("neden") or ""),
            "karar": str(karar.get("karar") or ""),
            "soz": str(karar.get("soz") or ""),
            "zaman": str(karar.get("zaman") or ""),
        })
    bekleyen = sum(1 for k in kalemler if not k["karar"])
    return {
        "uretildi": str(d.get("uretildi") or ""),
        "sayilar": sayilar,
        "toplam": sum(s["sayi"] for s in sayilar),
        "kalemler": kalemler,
        "bekleyen": bekleyen,
        "onayli": sum(1 for k in kalemler if k["karar"] == "onay"),
        "reddedilen": sum(1 for k in kalemler if k["karar"] == "ret"),
    }


def karar_yaz(ayar: Ayar, kalem: str, karar: str, soz: str = "") -> str:
    """Kişinin kalem kararını yazar (onay | ret). Kalem envanterde yoksa hata; kod uygulamaz, yalnız kaydeder."""
    if ayar.salt_okuma:
        raise YhHata("okuma kipinde toplama kararı yazılmaz")
    if karar not in ("onay", "ret"):
        raise YhHata(f"karar onay ya da ret olmalı: {karar}")
    p = panel(ayar)
    if p is None:
        raise YhHata("toplama envanteri yok: önce envanter çıkarılmalı (_durum/toplama.json)")
    hedef = next((k for k in p["kalemler"] if k["id"].lower() == kalem.lower()), None)
    if hedef is None:
        raise YhHata(f"toplama kalemi yok: {kalem}")
    on = onaylar(ayar)
    zaman = olay.simdi()
    on[hedef["id"]] = {"karar": karar, "oneri": hedef["oneri"], "soz": soz.strip(), "zaman": zaman, "kim": "kişi"}
    yol = onay_yolu(ayar)
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(on, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(gecici, yol)
    olay.yaz(ayar.durum_dizini, "toplama_karar", kalem=hedef["id"], karar=karar, oneri=hedef["oneri"], soz=soz.strip() or None)
    ne = "onaylandı" if karar == "onay" else "reddedildi"
    return f"toplama {hedef['id']} {ne}: {hedef['oneri_ad']} · {hedef['ad']}"
