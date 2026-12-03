"""MOT-KOS-93: paralel denetleyici. Birden çok yuva aynı anda yürürken dosya karışmasını canlı izler.

93a, canlı dosya çakışması: bir yuva iş ağacını dala commit'lediğinde dalın gerçek farkı (ortak atadan dala) o an yürüyen
öteki yuvaların iş ağacında dokunduğu dosyalarla (commit'li + commit'siz + izlenmeyen) kıyaslanır. Plan listesi
(`dosyalar::` / tahmin) yanılabilir; bu denetim gerçek yazıya bakar. Kesişen öteki iş "sonraki iş"tir: sürücü onu
birleştirmez, madde seriye (ana kökte, tek başına) döner. Böylece çakışma birleşimde (iş bitip deneme yandıktan sonra)
değil, ilk commit anında yakalanır.

Yoksayılan yollar `paralel_sinir` ile aynı: harita kasası, denetim dışı klasörler, `[paralel] ortak` dosyaları, iş ağacı
işareti.
"""

from __future__ import annotations

import subprocess
from collections.abc import Iterable
from pathlib import Path

from . import is_agaci, paralel_sinir, sahiplik
from .ayar import Ayar


def _g(kok: Path, *argv: str) -> tuple[int, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.returncode, r.stdout


def _yollar(cikti: str) -> set[str]:
    return {y.replace("\\", "/") for y in cikti.split("\0") if y}


def canli_dosyalar(kok: Path, wt: Path) -> set[str] | None:
    """İş ağacının şu ana dek dokunduğu dosyalar: açık dalla ortak atadan bu yana commit'li ve commit'siz değişenler,
    izlenmeyen yeniler. Git okunamazsa None (iş ağacı kalkmış ya da bozuk)."""
    rc, ana = _g(kok, "rev-parse", "HEAD")
    if rc != 0 or not ana.strip():
        return None
    rc, taban = _g(wt, "merge-base", "HEAD", ana.strip())
    if rc != 0 or not taban.strip():
        return None
    rc, fark = _g(wt, "diff", "--name-only", "-z", "--no-renames", taban.strip())  # taban → çalışma ağacı
    if rc != 0:
        return None
    rc2, yeni = _g(wt, "ls-files", "--others", "--exclude-standard", "-z")
    if rc2 != 0:
        return None
    return (_yollar(fark) | _yollar(yeni)) - {is_agaci.ISARET}


def _yoksay(ayar: Ayar) -> tuple[str, tuple[str, ...], list[str]]:
    from .kos import DENETIM_DISI, _harita_goreli

    ortak = [p.strip().strip("/").lstrip("./") for p in sahiplik.ortak_dosyalar(ayar)]
    return _harita_goreli(ayar), DENETIM_DISI, ortak


def kesisim(ayar: Ayar, fark: Iterable[str], oteki: Iterable[str]) -> list[str]:
    """İki yol kümesinin denetlenen ortak yolları (sıralı)."""
    harita, disi, ortak = _yoksay(ayar)
    sonuc = []
    for yol in set(fark) & set(oteki):
        if (harita and yol.startswith(harita)) or any(s in f"/{yol}" for s in disi) or paralel_sinir._icinde(yol, ortak):
            continue
        if yol == is_agaci.ISARET:
            continue
        sonuc.append(yol)
    return sorted(sonuc)


def canli_cakisma(ayar: Ayar, kod: str, digerleri: Iterable[tuple[str, Path]]) -> dict[str, list[str]]:
    """{öteki kod: ortak dosyalar}. `kod`: commit'lenen yuvanın maddesi; `digerleri`: o an yürüyen öteki yuvaların
    (kod, iş ağacı). Dal farkı ya da öteki ağaç okunamazsa o kıyas atlanır (yazma sınırı denetimi birleşimde ayrıca
    körlüğü yakalar, MOT-BAS-116)."""
    fark = paralel_sinir.dal_farki(ayar.kok, kod)
    if not fark:
        return {}
    yollar = {y for _, y in fark}
    sonuc: dict[str, list[str]] = {}
    for oteki, wt in digerleri:
        if oteki == kod or not wt.exists():
            continue
        canli = canli_dosyalar(ayar.kok, wt)
        if canli and (ortak := kesisim(ayar, yollar, canli)):
            sonuc[oteki] = ortak
    return sonuc
