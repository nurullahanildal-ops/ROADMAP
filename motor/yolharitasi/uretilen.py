"""MOT-EKP-2b: harita notları iki makinenin dalı birleşirken çakışmaz.

`.gitattributes` haritadaki bütün `.md` notlarını `merge=yh-not`, kodun tümüyle ürettiği notları (Roadmap.md, SIMDI.md,
Bitiş.md, 00 Proje Tanıtımı.md) `merge=yh-uretilen` ile işaretler (sonraki satır öncekini ezer). Deponun yerel git
ayarı iki sürücüyü `birlesim_surucu.py`'ye bağlar. Sürücü ayarı yoksa (ör. kurulmamış klon) git düz metin
birleştirmesine döner: davranış eskisi gibi. Birleşmeden sonra `yh uret` notları alan notlarından yeniden yazar.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from .ayar import Ayar
from .bicim import not_yaz

SURUCU = "yh-uretilen"
NOT_SURUCU = "yh-not"
NOTLAR = ("Roadmap.md", "SIMDI.md", "Bitiş.md", "00 Proje Tanıtımı.md")
BETIK = Path(__file__).resolve().with_name("birlesim_surucu.py")
_ADLAR = {SURUCU: ("uretilen", "yh üretilen not (MOT-EKP-2b)"), NOT_SURUCU: ("not", "yh harita notu (MOT-EKP-2b)")}


def _tirnak(yol: str) -> str:
    """gitattributes deseni: boşluk / ASCII dışı harf varsa C biçimi tırnak (git `unquote_c_style`)."""
    if yol.isascii() and " " not in yol and '"' not in yol and "\\" not in yol:
        return yol
    return '"' + yol.replace("\\", "\\\\").replace('"', '\\"') + '"'


def satirlar(ayar: Ayar) -> list[str]:
    """Kökteki `.gitattributes` için satırlar; harita kök dışındaysa boş."""
    if not ayar.harita.resolve().is_relative_to(ayar.kok.resolve()):
        return []
    ust = ayar.harita.resolve().relative_to(ayar.kok.resolve()).as_posix()
    on = "/" if ust == "." else f"/{ust}/"
    return [f"{_tirnak(on + '**/*.md')} merge={NOT_SURUCU}", *(f"{_tirnak(on + ad)} merge={SURUCU}" for ad in NOTLAR)]


def surucu_komutu(kip: str, python: str = "") -> str:
    py = (python or sys.executable).replace("\\", "/")
    return f'"{py}" "{BETIK.as_posix()}" {kip} %O %A %B'


def _git(kok: Path, *argv: str) -> tuple[int, str]:
    r = subprocess.run(["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", check=False)
    return r.returncode, r.stdout.strip()


def kur(ayar: Ayar, python: str = "") -> list[str]:
    """`.gitattributes` satırları ve yerel git sürücü ayarı; eksik olanı yazar, var olana dokunmaz. Döner: yapılanlar."""
    yapilan: list[str] = []
    yeni = satirlar(ayar)
    if not yeni:
        return yapilan
    yol = ayar.kok / ".gitattributes"
    eski = yol.read_text(encoding="utf-8").splitlines() if yol.is_file() else []
    if any(s not in eski for s in yeni):  # sıra önemli (sonraki ezer): yh satırları sona, sırayla
        not_yaz(yol, [*(s for s in eski if s not in yeni), *yeni])
        yapilan.append(".gitattributes")
    if _git(ayar.kok, "rev-parse", "--git-dir")[0] != 0:
        return yapilan
    for ad, (kip, aciklama) in _ADLAR.items():
        komut = surucu_komutu(kip, python)
        if _git(ayar.kok, "config", "--local", "--get", f"merge.{ad}.driver")[1] != komut:
            _git(ayar.kok, "config", "--local", f"merge.{ad}.name", aciklama)
            _git(ayar.kok, "config", "--local", f"merge.{ad}.driver", komut)
            yapilan.append(f"git config merge.{ad}.driver")
    return yapilan
