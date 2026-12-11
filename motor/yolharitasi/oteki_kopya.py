"""EKO-KSF-62: aynı deponun bu makinedeki öteki kopyalarında commit'lenmemiş kod.

"Gereken kod öteki makinede" demeden önce bakılır: oturum başka bir klonda çalışmış olabilir (ders "Commit'siz kod
laptopta sanıldı, masaüstündeki ikinci klondaydı"). Kopyalar: git iş ağaçları ve son oturum kayıtlarının `cwd`
dizinlerindeki klonlar (aynı ilk commit). Salt okuma.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

from . import saglayici
from .ayar import Ayar
from .toplama_git import _cikti, _durum

_CWD = re.compile(r'"cwd":\s*("(?:[^"\\]|\\.)*")')
_GUN = 7
_KAYIT_SINIRI = 200  # en yeni oturum kaydı sayısı
_KUYRUK = 200_000  # her kayıttan okunan son bayt
_DOSYA_SINIRI = 8
_KOPYA_SINIRI = 5
_SINAMA_DIZINI = "yh-yineleme"  # yineleme sınamasının atılacak kopyaları: bilerek kirli


def _oturum_dizinleri() -> list[Path]:
    """Son günlerin oturum kayıtlarında geçen çalışma dizinleri."""
    esik = time.time() - _GUN * 86400
    kayitlar: list[tuple[float, Path]] = []
    for taban in saglayici.kayit_tabanlari():
        try:
            for y in taban.glob("*/*.jsonl"):
                if (z := y.stat().st_mtime) >= esik:
                    kayitlar.append((z, y))
        except OSError:
            continue
    dizinler: dict[str, None] = {}
    for _, y in sorted(kayitlar, reverse=True)[:_KAYIT_SINIRI]:
        try:
            with y.open("rb") as f:
                f.seek(max(0, y.stat().st_size - _KUYRUK))
                metin = f.read().decode("utf-8", errors="replace")
        except OSError:
            continue
        for ham in _CWD.findall(metin):
            try:
                dizinler[str(json.loads(ham))] = None
            except ValueError:
                continue
    return [Path(d) for d in dizinler]


def _ust(dizin: Path) -> Path | None:
    if not dizin.is_dir():
        return None
    c = _cikti(dizin, "rev-parse", "--show-toplevel").strip()
    return Path(c).resolve() if c else None


def _ilk_commitler(kok: Path) -> set[str]:
    return set(_cikti(kok, "rev-list", "--max-parents=0", "HEAD").split())


def _is_agaclari(kok: Path) -> list[Path]:
    c = _cikti(kok, "worktree", "list", "--porcelain")
    return [Path(s[9:]) for s in c.splitlines() if s.startswith("worktree ")]


def satirlar(ayar: Ayar) -> list[str]:
    """Teşhis paketine girecek satırlar; commit'siz kod taşıyan öteki kopya yoksa boş."""
    if shutil.which("git") is None:
        return []
    ana = _ust(Path(ayar.kod_kok))
    if ana is None or not (ilk := _ilk_commitler(ana)):
        return []
    try:
        harita = Path(ayar.harita).resolve().relative_to(ana).as_posix()
    except ValueError:
        harita = ""
    haric = tuple(h for h in (harita, ".yolharitasi", ".yh-is", ".yh-yuva") if h and h != ".")

    adaylar = _is_agaclari(ana)
    for d in _oturum_dizinleri():
        if (ust := _ust(d)) is not None:
            adaylar += [ust, *_is_agaclari(ust)]

    gorulen = {os.path.normcase(ana)}
    sinama = os.path.normcase(Path(tempfile.gettempdir()).resolve() / _SINAMA_DIZINI) + os.sep
    bulunan: list[str] = []
    for aday in adaylar:
        kok = aday.resolve()
        anahtar = os.path.normcase(kok)
        if anahtar in gorulen or anahtar.startswith(sinama):
            continue
        gorulen.add(anahtar)
        if not kok.is_dir() or not (_ilk_commitler(kok) & ilk):
            continue
        st = _durum(kok, haric)
        if dosyalar := sorted({*st["hazir"], *st["degisik"], *st["izsiz"]}):
            ek = " …" if len(dosyalar) > _DOSYA_SINIRI else ""
            liste = ", ".join(dosyalar[:_DOSYA_SINIRI])
            bulunan.append(f"öteki kopya (bu makine): {kok.as_posix()} · {len(dosyalar)} commit'siz dosya: {liste}{ek}")
    if bulunan:
        del bulunan[_KOPYA_SINIRI:]
        bulunan.append(
            "kayıp kod kuralı: 'kod öteki makinede' demeden önce bu kopyalarda maddenin dosyalarına bak (git status / diff)"
        )
    return bulunan
