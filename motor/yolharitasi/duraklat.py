"""Kokpitte Duraklat / Devam et (MOT-HRT-37a): başlamış maddeyi hemen ara kayıtla bırak, sonra sür.

İşaret madde başına: `_durum/duraklat/<id>.json`. Canlı kayıtta (`kos_canli.json`) o madde yürüyorsa `duraklatildi`
işareti konur. Olaylar `duraklat` / `devam`. Kanca ve sürücü bu işarete bakar (37b, 37c).
"""

from __future__ import annotations

import contextlib
import json
import re
import time
from pathlib import Path

from . import ara, kos, olay
from .ayar import Ayar
from .harita import Harita


def isaret_dizini(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "duraklat"


def isaret_yolu(ayar: Ayar, kimlik: str) -> Path:
    return isaret_dizini(ayar) / (re.sub(r"[^A-Za-z0-9_.-]", "_", kimlik) + ".json")


def duraklatildi_mi(ayar: Ayar, kimlik: str = "") -> bool:
    """Madde duraklatıldı mı; `kimlik` boşsa herhangi biri."""
    if kimlik:
        return isaret_yolu(ayar, kimlik).is_file()
    d = isaret_dizini(ayar)
    return d.is_dir() and any(d.glob("*.json"))


def _isaretler(ayar: Ayar) -> list[dict[str, object]]:
    sonuc: list[dict[str, object]] = []
    d = isaret_dizini(ayar)
    if not d.is_dir():
        return sonuc
    for f in sorted(d.glob("*.json")):
        try:
            v = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(v, dict):
            sonuc.append(v)
    return sonuc


def _canli_madde(ayar: Ayar) -> dict[str, object]:
    m = kos.canli_oku(ayar).get("madde")
    return m if isinstance(m, dict) else {}


def _canli_isle(ayar: Ayar, kimlik: str, duraklatildi: bool) -> bool:
    """Canlı kayıttaki madde buysa `duraklatildi` işaretini koy / kaldır. Madde canlıysa True."""
    v = kos.canli_oku(ayar)
    m = v.get("madde")
    if not isinstance(m, dict) or m.get("id") != kimlik:
        return False
    if duraklatildi:
        m["duraklatildi"] = True
    else:
        m.pop("duraklatildi", None)
    kos._canli_kaydet(ayar, v, time.time())
    return True


def duraklat(ayar: Ayar, girdi: str = "") -> str:
    """`yh duraklat [KOD]`: işaret yaz; KOD yoksa canlı madde."""
    if girdi:
        m = Harita.yukle(ayar).madde(girdi)
        kimlik, kod = m.id, m.kod
    else:
        c = _canli_madde(ayar)
        if not c.get("id"):
            raise ValueError("canlı madde yok: KOD ver (yh duraklat KOD)")
        kimlik, kod = str(c["id"]), str(c.get("kod") or c["id"])
    yol = isaret_yolu(ayar, kimlik)
    yol.parent.mkdir(parents=True, exist_ok=True)
    zaten = yol.is_file()
    yol.write_text(
        json.dumps({"id": kimlik, "kod": kod, "zaman": olay.simdi(), "saniye": time.time()}, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    canli = _canli_isle(ayar, kimlik, True)
    if not zaten:
        olay.yaz(ayar.durum_dizini, "duraklat", madde=kod, canli=canli)
    return f"duraklatıldı: {kod}" + (" (canlı)" if canli else "") + " · önce `yh ara` ile ilerlemeyi yaz"


def devam(ayar: Ayar, girdi: str = "") -> str:
    """`yh devam [KOD]`: işareti kaldır; KOD yoksa tek duraklatılmış madde."""
    if girdi:
        m = Harita.yukle(ayar).madde(girdi)
        kimlik, kod = m.id, m.kod
    else:
        liste = _isaretler(ayar)
        if not liste:
            raise ValueError("duraklatılmış madde yok")
        if len(liste) > 1:
            raise ValueError("birden çok duraklatılmış madde: KOD ver — " + ", ".join(str(v.get("kod")) for v in liste))
        kimlik, kod = str(liste[0]["id"]), str(liste[0].get("kod") or liste[0]["id"])
    yol = isaret_yolu(ayar, kimlik)
    if not yol.is_file():
        raise ValueError(f"{kod} duraklatılmamış")
    with contextlib.suppress(OSError):
        yol.unlink()
    with contextlib.suppress(OSError):
        isaret_dizini(ayar).rmdir()
    canli = _canli_isle(ayar, kimlik, False)
    satir = len([s for s in ara.oku(ayar, kimlik) if not s.startswith("sırada:")])
    olay.yaz(ayar.durum_dizini, "devam", madde=kod, canli=canli, ara_satir=satir)
    yon = "sürücü yeniden başlar" if canli else f"sohbette sür: /yh {kod}"
    return f"devam: {kod} · ara kayıt {satir} satır · {yon}"


def mekanik_ara(ayar: Ayar, kimlik: str, kod: str, gorulen: float | None = None) -> bool:
    """MOT-HRT-37c: işçi duraklatma işaretinden sonra ara kayıt yazmadıysa (kancasız hesap) mekanik satır yazar. Yazdıysa True."""
    yol = ara.ara_yolu(ayar, kimlik)
    isaret = isaret_yolu(ayar, kimlik)
    esik = gorulen
    if esik is None and isaret.is_file():
        esik = isaret.stat().st_mtime
    with contextlib.suppress(OSError):
        if yol.is_file() and esik is not None and yol.stat().st_mtime >= esik:
            return False  # işçi kendisi yazdı
    ara.ekle(ayar, kimlik, kod, "duraklatıldı: işçi süre sonunda sonlandı, ilerleme yazılmadı (git diff bak)")
    olay.yaz(ayar.durum_dizini, "duraklat_mekanik", madde=kod)
    return True
