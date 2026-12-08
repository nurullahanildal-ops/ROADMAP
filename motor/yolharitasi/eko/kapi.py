"""EKO-KTL-3a: laptop kabul kapısı, iki yönlü Git (F-0074 kabul 3, 4, 5).

`iki_yonlu_git` iki makinede aynı denetimi yürütür. Makine, `git` argümanlarını alıp (kod, çıktı, hata) veren bir
çağrıdır: yerelde `yerel_git`, laptopta `ssh_git`.

- push / pull: bir makine ebeveynsiz bir sınama commit'ini `refs/yh/kapi/…` ref'ine iter, öteki çeker; SHA eşit olmalı.
  Dallara ve çalışma ağacına dokunulmaz; sınama ref'i iş bitince silinir.
- `origin/main`: iki makine de çeker, SHA eşit olmalı.
- görev ağacı: iki makinenin HEAD'indeki `yol-haritasi/alanlar` ağacı eşit olmalı.
"""

from __future__ import annotations

import re
import secrets
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from ..hata import YhHata
from ..saglayici import git_calistir
from ..uzak_ssh import hedef_dogrula, ssh_komutu

Git = Callable[..., tuple[int, str, str]]

ONEK = "refs/yh/kapi/"
GOREV_AGACI = "yol-haritasi/alanlar"
ZAMAN = 60
# Uzak kabuk cmd ya da PowerShell olabilir: kaçış isteyen karakter taşıyan argüman gönderilmez.
_GUVENLI = re.compile(r"[A-Za-z0-9._/:=-]+")


class Kontrol(NamedTuple):
    ad: str
    gecti: bool
    ayrinti: str


def yerel_git(kok: Path) -> Git:
    def calistir(*argv: str) -> tuple[int, str, str]:
        return git_calistir(kok, *argv, zaman=ZAMAN)

    return calistir


def ssh_git(hedef: str, klon: str) -> Git:
    """`hedef` makinesindeki `klon` deposunda git çalıştırır."""
    hedef_dogrula(hedef)
    if '"' in klon:
        raise YhHata(f"klon yolunda tırnak olamaz: {klon}")

    def calistir(*argv: str) -> tuple[int, str, str]:
        for a in argv:
            if not _GUVENLI.fullmatch(a):
                raise YhHata(f"uzak git argümanı güvenli değil: {a}")
        komut = f'git -C "{klon}" ' + " ".join(argv)
        try:
            c = subprocess.run(
                [ssh_komutu(), "-o", "BatchMode=yes", hedef, komut],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=ZAMAN,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            return 1, "", str(e)
        return c.returncode, c.stdout.strip(), c.stderr.strip()

    return calistir


def _iste(git: Git, *argv: str) -> str:
    kod, cikti, hata = git(*argv)
    if kod != 0:
        raise YhHata(f"git {argv[0]}: {(hata or cikti)[:200]}")
    return cikti.strip()


def _aktarim(ad: str, gonderen: Git, alan: Git, ref: str) -> Kontrol:
    try:
        agac = _iste(gonderen, "rev-parse", "HEAD:")
        sha = _iste(gonderen, "commit-tree", agac, "-m", ref)
        _iste(gonderen, "push", "origin", f"{sha}:{ref}")
        try:
            _iste(alan, "fetch", "origin", ref)
            gelen = _iste(alan, "rev-parse", "FETCH_HEAD")
        finally:
            gonderen("push", "origin", f":{ref}")
    except YhHata as e:
        return Kontrol(ad, False, str(e))
    return Kontrol(ad, gelen == sha, f"gönderilen {sha[:8]}, alınan {gelen[:8]}")


def _esit(ad: str, a: Git, b: Git, ref: str, adlar: tuple[str, str], cek: bool = False) -> Kontrol:
    try:
        degerler = []
        for git in (a, b):
            if cek:
                _iste(git, "fetch", "origin")
            degerler.append(_iste(git, "rev-parse", ref))
    except YhHata as e:
        return Kontrol(ad, False, str(e))
    ayrinti = ", ".join(f"{m} {d[:8]}" for m, d in zip(adlar, degerler, strict=True))
    return Kontrol(ad, degerler[0] == degerler[1], ayrinti)


def iki_yonlu_git(masaustu: Git, laptop: Git, iz: str = "") -> list[Kontrol]:
    iz = iz or secrets.token_hex(4)
    adlar = ("masaüstü", "laptop")
    return [
        _aktarim("masaüstü push, laptop pull", masaustu, laptop, f"{ONEK}{iz}/masaustu"),
        _aktarim("laptop push, masaüstü pull", laptop, masaustu, f"{ONEK}{iz}/laptop"),
        _esit("origin/main aynı", masaustu, laptop, "origin/main", adlar, cek=True),
        _esit("görev ağacı aynı", masaustu, laptop, f"HEAD:{GOREV_AGACI}", adlar),
    ]
