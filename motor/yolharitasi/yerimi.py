"""Yer imi (EKL-KUR-3a): bütün projelerin kaldığımız yeri tek kullanıcı dizininde (`~/.yolharitasi/yerimleri.jsonl`).

`basla`, `bitti` ve `devir` sonrası proje başına bir satır eklenir: yarım (`[/]`) iş, yoksa sıradaki. Açılış ve `kaldigimiz_yer`
başka projedeki yarım işi buradan görür; satır okunurken o projenin haritası yeniden yüklenir (eski yer imi yanıltmaz).
Yer imi yazılamazsa asıl komut bozulmaz.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from . import git
from .ayar import Ayar, yukle
from .harita import Harita
from .hata import YhHata

EN_COK = 300


def dosya() -> Path:
    """`YH_EV` (testler) yoksa kullanıcı dizini."""
    ev = os.environ.get("YH_EV")
    return (Path(ev) if ev else Path.home() / ".yolharitasi") / "yerimleri.jsonl"


def _anahtar(kok: Path | str) -> str:
    return str(Path(kok).resolve()).lower()


def guncelle(ayar: Ayar) -> dict[str, Any] | None:
    try:
        from .sira import imlec

        h = Harita.yukle(ayar)
        yarim = next((m for m in h.maddeler.values() if m.kutu == "/" and m.yaprak), None)
        m = yarim or imlec(h)
        kayit = {
            "zaman": datetime.now().isoformat(timespec="seconds"),
            "proje": ayar.ad,
            "kok": str(ayar.kok.resolve()),
            "madde": m.kod if m else None,
            "baslik": m.baslik[:80] if m else "",
            "durum": "yarim" if yarim else "sirada",
            "commitlenmemis": len(git.commitlenmemis(ayar.kok)),
        }
        yol = dosya()
        yol.parent.mkdir(parents=True, exist_ok=True)
        satirlar = yol.read_text(encoding="utf-8").splitlines() if yol.is_file() else []
        satirlar = [*satirlar[-(EN_COK - 1) :], json.dumps(kayit, ensure_ascii=False)]
        yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")
        return kayit
    except (OSError, YhHata, ValueError):
        return None


def son_kayitlar() -> dict[str, dict[str, Any]]:
    yol = dosya()
    if not yol.is_file():
        return {}
    son: dict[str, dict[str, Any]] = {}
    for s in yol.read_text(encoding="utf-8").splitlines():
        try:
            k = json.loads(s)
        except ValueError:
            continue
        if isinstance(k, dict) and k.get("kok"):
            son[_anahtar(k["kok"])] = k
    return son


def digerleri(ayar: Ayar) -> list[dict[str, Any]]:
    """Bu proje dışındaki projelerde yarım iş ya da commit'lenmemiş değişiklik; en yeni önce. Harita yeniden doğrulanır."""
    bu = _anahtar(ayar.kok)
    sonuc = []
    for anahtar, k in son_kayitlar().items():
        if anahtar == bu or not Path(k["kok"]).is_dir():
            continue
        try:
            oa = yukle(Path(k["kok"]))
            h = Harita.yukle(oa)
        except (OSError, YhHata, ValueError):
            continue
        yarim = next((m for m in h.maddeler.values() if m.kutu == "/" and m.yaprak), None)
        degisen = len(git.commitlenmemis(oa.kok))
        if yarim is None and not degisen:
            continue
        sonuc.append(
            {
                **k,
                "madde": yarim.kod if yarim else k.get("madde"),
                "baslik": yarim.baslik[:80] if yarim else k.get("baslik", ""),
                "durum": "yarim" if yarim else "sirada",
                "commitlenmemis": degisen,
            }
        )
    return sorted(sonuc, key=lambda k: str(k.get("zaman", "")), reverse=True)


NEDEN = {
    1: "commit'lenmemiş yarım iş",
    2: "açılan projenin [/] işi",
    3: "son devir",
    4: "en çok iş açan",
}


def _acik_is(h: Harita) -> int:
    return sum(1 for m in h.maddeler.values() if m.yaprak and h.etkin(m) not in ("x", "-"))


def _aday(ayar: Ayar, kayit: dict[str, Any] | None) -> dict[str, Any] | None:
    try:
        h = Harita.yukle(ayar)
    except (OSError, YhHata, ValueError):
        return None
    from .sira import imlec

    yarim = next((m for m in h.maddeler.values() if m.kutu == "/" and m.yaprak), None)
    m = yarim or imlec(h)
    return {
        **(kayit or {}),
        "proje": ayar.ad,
        "kok": str(ayar.kok.resolve()),
        "madde": m.kod if m else None,
        "baslik": m.baslik[:80] if m else "",
        "durum": "yarim" if yarim else "sirada",
        "commitlenmemis": len(git.commitlenmemis(ayar.kok)),
        "acik": _acik_is(h),
    }


def sec(ayar: Ayar) -> tuple[dict[str, Any], int] | None:
    """Seçim kuralı (EKL-KUR-3b): commit'lenmemiş yarım iş > açılan projenin [/] işi > son devir > en çok iş açan.

    Tek öneri döner (kayıt, kural no 1-4); kalanlar `digerleri` ile 'Diğer:' satırına gider. Açılan proje her zaman aday.
    """
    adaylar = []
    bu = _anahtar(ayar.kok)
    kayitlar = son_kayitlar()
    for anahtar, k in kayitlar.items():
        if anahtar == bu or not Path(k["kok"]).is_dir():
            continue
        try:
            a = _aday(yukle(Path(k["kok"])), k)
        except (OSError, YhHata, ValueError):
            continue
        if a:
            adaylar.append(a)
    kendi = _aday(ayar, kayitlar.get(bu))
    if kendi:
        adaylar.append(kendi)
    adaylar = [a for a in adaylar if a["madde"]]
    if not adaylar:
        return None
    # 1. commit'lenmemiş değişikliği olan yarım iş (en çok dosya, sonra en yeni)
    if a1 := [a for a in adaylar if a["durum"] == "yarim" and a["commitlenmemis"]]:
        return max(a1, key=lambda a: (a["commitlenmemis"], str(a.get("zaman", "")))), 1
    # 2. açılan projenin [/] işi
    if kendi and kendi["durum"] == "yarim":
        return kendi, 2
    # 3. son devir: yer imi zamanı en yeni olan
    if a3 := [a for a in adaylar if a.get("zaman")]:
        return max(a3, key=lambda a: str(a["zaman"])), 3
    # 4. en çok açık iş
    return max(adaylar, key=lambda a: a["acik"]), 4


def satir(k: dict[str, Any]) -> str:
    ek = [("yarım" if k["durum"] == "yarim" else "sırada"), str(k.get("zaman", ""))[:16].replace("T", " ")]
    if k.get("commitlenmemis"):
        ek.insert(1, f"commit'lenmemiş {k['commitlenmemis']}")
    return f"{k['proje']} › {k.get('madde') or '-'} {str(k.get('baslik', ''))[:50]} ({', '.join(ek)})"
