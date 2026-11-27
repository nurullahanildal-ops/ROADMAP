"""Biçim göçü (`yh goc`, TASARIM §14): eski biçimli `.yolharitasi.toml`u motorun biçimine adım adım taşır.

Her adım `ADIMLAR[n]`: n biçiminden n + 1'e. Adım ayar metnini alır, yeni metni verir; yalnız `bicim` satırını ve
o adımın gerektirdiği değişikliği yapar, başka satıra dokunmaz. Biçim yükselince (`BICIM` + 1) buraya bir adım eklenir
ve testine eski biçimli örnek konur. Not gövdeleri göçte değişmez.
"""

import re
from collections.abc import Callable
from pathlib import Path

from . import BICIM
from .ayar import AYAR_ADI
from .hata import YhHata

BICIM_RE = re.compile(r"(?m)^bicim\s*=\s*(\d+)\s*$")


def bicim_oku(metin: str) -> int:
    m = BICIM_RE.search(metin)
    return int(m.group(1)) if m else 0


def _bicim_yaz(metin: str, n: int) -> str:
    if BICIM_RE.search(metin):
        return BICIM_RE.sub(f"bicim = {n}", metin, count=1)
    return f"bicim = {n}\n\n" + metin


def _0_1(metin: str) -> str:
    """0 -> 1: `bicim` satırı yoktu (ilk sürümlerden önceki elle yazılmış ayar). Yalnız satır eklenir."""
    return metin


ADIMLAR: dict[int, Callable[[str], str]] = {0: _0_1}


def plan(metin: str, hedef: int = BICIM) -> list[int]:
    """Uygulanacak adımların başlangıç biçimleri (boşsa güncel). Motor eskiyse YhHata."""
    simdi = bicim_oku(metin)
    if simdi > hedef:
        raise YhHata(f"ayar biçimi {simdi}, motor {hedef}: motor eski, önce yh'yi güncelle (kur_kullanici.py)")
    eksik = [n for n in range(simdi, hedef) if n not in ADIMLAR]
    if eksik:
        raise YhHata(f"göç adımı yok: {', '.join(f'{n}->{n + 1}' for n in eksik)}")
    return list(range(simdi, hedef))


def tasi(metin: str, hedef: int = BICIM) -> str:
    for n in plan(metin, hedef):
        metin = _bicim_yaz(ADIMLAR[n](metin), n + 1)
    return metin


def goc(kok: Path, uygula: bool = False, hedef: int = BICIM) -> tuple[int, int, bool]:
    """(eski biçim, yeni biçim, yazıldı mı). `uygula` yoksa yalnız söyler, yazmaz."""
    yol = kok / AYAR_ADI
    if not yol.is_file():
        raise YhHata(f"{AYAR_ADI} yok: {kok}")
    metin = yol.read_text(encoding="utf-8")
    eski = bicim_oku(metin)
    adimlar = plan(metin, hedef)
    if not adimlar or not uygula:
        return eski, hedef, False
    yol.write_text(tasi(metin, hedef), encoding="utf-8", newline="\n")
    return eski, hedef, True
