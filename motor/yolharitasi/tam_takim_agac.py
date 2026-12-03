"""Tam takım kırığı commitsiz mi (MOT-BAS-122; ders "Tam takım kırığı commitsiz düzeltmeden").

Belirti: tam takım HEAD kopyasında test düşürür, çalışma ağacında aynı testler geçer. Sebep: commit testleri aldı, onları
geçiren kod başka oturumun commitsiz değişikliği olarak ağaçta kaldı. Bu durumda kod düzeltme işi açmak boşa iştir:
düzeltme zaten ağaçta, eksik olan commit. Bu modül düşen testleri ağaçta yeniden koşar; geçiyorsa "commitsiz" der.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .ayar import Ayar

AGAC_SURE = 600  # düşen testlerin ağaçta yeniden koşusu için üst sınır (sn)
_ID_RE = re.compile(r"^[A-Za-z_][\w.]*$")


def test_kimlikleri(dusen: list[str]) -> list[str] | None:
    """Düşen satırlardan unittest kimlikleri. Biri çözülemezse (ör. "parça 1 sonuçsuz") None: karar verilemez."""
    kimlik: list[str] = []
    for s in dusen:
        # "test_x (tests.test_a.A.test_x)" ya da "tests.test_a (sonuçsuz, çıkış 3)"
        m = re.match(r"^\S+ \(([^)\s]+)\)$", s) or re.match(r"^(\S+) \(sonuçsuz", s)
        if not m:
            return None
        k = m.group(1)
        if not _ID_RE.match(k):
            return None
        if k not in kimlik:
            kimlik.append(k)
    return kimlik or None


def _kos(kok: Path, kimlik: list[str], zaman: int) -> tuple[int, str]:
    ortam = dict(os.environ, YH_TARAYICI="0", YH_TAM_TAKIM="0", PYTHONIOENCODING="utf-8")
    ortam.pop("YH_KOS_SURUCU", None)
    if (kok / "motor").is_dir():
        ortam["PYTHONPATH"] = os.pathsep.join(p for p in (str(kok / "motor"), ortam.get("PYTHONPATH", "")) if p)
    try:
        r = subprocess.run(
            [sys.executable, "-m", "unittest", *kimlik], cwd=kok, capture_output=True, timeout=zaman, env=ortam,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", errors="replace")


def agacta_gecer(
    ayar: Ayar, dusen: list[str], kos: Callable[[Path, list[str], int], tuple[int, str]] | None = None
) -> bool | None:
    """Düşen testler çalışma ağacında geçiyor mu. True: kırık commitsiz (kod yazma); False: gerçek kırık;
    None: karar yok (kimlik çözülemedi)."""
    kimlik = test_kimlikleri(dusen)
    if not kimlik:
        return None
    rc, cikti = (kos or _kos)(ayar.kod_kok, kimlik, AGAC_SURE)
    return rc == 0 and bool(re.search(r"^Ran [1-9]\d* tests? in", cikti, re.M))


def commitsiz_bilgi(ayar: Ayar) -> dict[str, Any]:
    """Ağaçta commit dışı kalan dosyalar (harita kasası hariç, en çok 10): sürücünün commit'ine girmesi gerekenler."""
    from .koruma import _kasa, degisenler

    kasa = _kasa(ayar)
    yollar = [y for y in degisenler(ayar) if not (kasa and kasa != "./" and y.startswith(kasa))]
    return {"commitsiz": True, "commit_disi": yollar[:10]}
