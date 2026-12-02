"""MOT-KOS-78c: paralel kipte yazma sınırı = çakışma sınırı.

`kos.yazma_ihlali` ana kökün git durumuna (taban → şimdi) bakar. Paralel işin değişikliği iş ağacı dalında commit'li ve
açık dala birleşmiş olduğu için orada görünmez: paralel kipte sınır sessizce kapalıydı, işçi her dosyaya yazabiliyordu.
Bu modül birleştirmeden önce dalın gerçek farkını (merge-base..dal) denetler:

- serbest: maddenin listesi (kesin `dosyalar::`, yoksa tahmin), harita kasası, denetim dışı klasörler, `[paralel] ortak`,
  yeni test dosyası, maddenin modülünün test dosyası;
- ihlal: liste dışı dosya o an çalışan başka bir yuvanın listesindeyse (birleştirilmez; iş seri sıraya döner);
- genişleme: liste dışı ama sahipsiz dosya (birleşir; olay günlüğüne `yazma_genisledi`: plan isabeti verisi).

Plan anında yazılan liste ilk seferde eksik olabilir; katı sınır işi boğardı, sınırsızlık çakışmayı birleşime bırakırdı.
Çakışma sınırı yalnız gerçek tehlikeyi (başkasının dosyası) durdurur.
"""

from __future__ import annotations

import subprocess
from pathlib import Path, PurePosixPath

from . import is_agaci, sahiplik
from .ayar import Ayar
from .bicim import Madde
from .sira import dosyalar


def _g(kok: Path, *argv: str) -> tuple[int, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.returncode, r.stdout.strip()


def dal_farki(kok: Path, kod: str) -> list[tuple[str, str]] | None:
    """[(durum harfi, yol)]: açık dal ile iş dalının ortak atasından dala değişen dosyalar. Git / dal yoksa None."""
    d = is_agaci.dal(kod)
    rc, taban = _g(kok, "merge-base", "HEAD", d)
    if rc != 0 or not taban:
        return None
    rc, cikti = _g(kok, "diff", "--name-status", "--no-renames", f"{taban}..{d}")
    if rc != 0:
        return None
    fark = []
    for s in cikti.splitlines():
        durum, _, yol = s.partition("\t")
        if yol:
            fark.append((durum.strip()[:1], yol.strip().replace("\\", "/")))
    return fark


def _liste(m: Madde, tahmin: dict[str, list[str]]) -> list[str]:
    return [p.strip().strip("/").lstrip("./") for p in (dosyalar(m) or tahmin.get(m.kod, [])) if p.strip()]


def _icinde(yol: str, liste: list[str]) -> bool:
    return any(yol == d or yol.startswith(d + "/") for d in liste if d)


def denetle(
    ayar: Ayar, m: Madde, fark: list[tuple[str, str]], digerleri: list[Madde], tahmin: dict[str, list[str]] | None = None
) -> tuple[list[str], list[tuple[str, str]]]:
    """(genişleme, ihlal [(yol, sahibi kod)]). `digerleri`: o an çalışan öteki yuvaların maddeleri."""
    from .kos import DENETIM_DISI, _harita_goreli

    tahmin = tahmin or {}
    kendi = _liste(m, tahmin)
    ortak = [p.strip().strip("/").lstrip("./") for p in sahiplik.ortak_dosyalar(ayar)]
    harita = _harita_goreli(ayar)
    kendi_testi = {f"test_{PurePosixPath(d).stem}.py" for d in kendi if d.endswith(".py")}
    sahipler = [(x.kod, _liste(x, tahmin)) for x in digerleri if x.id != m.id]
    genisleme: list[str] = []
    ihlal: list[tuple[str, str]] = []
    for durum, yol in fark:
        if (harita and yol.startswith(harita)) or any(s in f"/{yol}" for s in DENETIM_DISI) or _icinde(yol, ortak):
            continue
        if _icinde(yol, kendi):
            continue
        ad = yol.rsplit("/", 1)[-1]
        if (durum == "A" and ad.startswith("test") and ad.endswith(".py")) or ad in kendi_testi:
            continue
        sahip = next((kod for kod, liste in sahipler if _icinde(yol, liste) or any(d.startswith(yol + "/") for d in liste)), "")
        if sahip:
            ihlal.append((yol, sahip))
        else:
            genisleme.append(yol)
    return genisleme, ihlal
