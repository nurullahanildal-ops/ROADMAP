"""EKO-KTL-3a / 3b: laptop kabul kapısı (F-0074 kabul 3-8).

`iki_yonlu_git` iki makinede aynı denetimi yürütür. Makine, `git` argümanlarını alıp (kod, çıktı, hata) veren bir
çağrıdır: yerelde `yerel_git`, laptopta `ssh_git`.

- push / pull: bir makine ebeveynsiz bir sınama commit'ini `refs/yh/kapi/…` ref'ine iter, öteki çeker; SHA eşit olmalı.
  Dallara ve çalışma ağacına dokunulmaz; sınama ref'i iş bitince silinir.
- `origin/main`: iki makine de çeker, SHA eşit olmalı.
- görev ağacı: iki makinenin HEAD'indeki `yol-haritasi/alanlar` ağacı eşit olmalı.

`sahiplik_ve_merge` (3b):

- sahiplik yarışı: iki makine aynı anda aynı sınama ref'ini `ekip`in sahiplik itmesiyle (`--force-with-lease=ref:`)
  ister; tam biri alır, öteki reddedilir.
- paralel: iki makine aynı anda farklı ref'leri alır; ikisi de başarır.
- çakışmalı merge: iki makine aynı notu farklı yazar (dosyasız çakışma üretmenin yolu `git notes`); masaüstü geçici bir
  iş ağacında ekibin birleştirmesini (`ekip_kos._birlestir`) koşar. Birleştirme geri alınmalı, ana ağaç, HEAD ve
  `origin/main` değişmemeli.
"""

from __future__ import annotations

import re
import secrets
import subprocess
import tempfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

from ..ekip_kos import _birlestir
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


def _ayni_anda(a: Git, a_ref: str, b: Git, b_ref: str, iz: str) -> list[tuple[str, int, str]]:
    """İki makine kendi commit'ini aynı anda, "ref uzakta yoksa" koşuluyla iter. Döner: (sha, kod, hata) çifti."""
    isler = []
    for git, ref, ad in ((a, a_ref, "masaustu"), (b, b_ref, "laptop")):
        # İleti makineye göre ayrı: aynı sha çıksaydı ikinci itme "güncel" diye başarılı sayılırdı.
        sha = _iste(git, "commit-tree", _iste(git, "rev-parse", "HEAD:"), "-m", f"{ref}/{ad}")
        isler.append((git, ref, sha))
    with ThreadPoolExecutor(2) as havuz:
        sonuc = list(havuz.map(lambda i: i[0]("push", f"--force-with-lease={i[1]}:", "origin", f"{i[2]}:{i[1]}"), isler))
    return [(i[2], kod, hata) for i, (kod, _, hata) in zip(isler, sonuc, strict=True)]


def _uzaktaki(git: Git, ref: str) -> str:
    return _iste(git, "ls-remote", "origin", ref).partition("\t")[0]


def _yaris(masaustu: Git, laptop: Git, ref: str) -> Kontrol:
    ad = "aynı madde tek makineye"
    try:
        try:
            itmeler = _ayni_anda(masaustu, ref, laptop, ref, ref)
            alan = [sha for sha, kod, _ in itmeler if kod == 0]
            # Ulaşılamayan makine "kaybetti" sayılmaz: kaybeden açıkça reddedilmiş olmalı.
            redli = [h for _, kod, h in itmeler if kod != 0 and "rejected" in h]
            uzak = _uzaktaki(masaustu, ref)
        finally:
            masaustu("push", "origin", f":{ref}")
    except YhHata as e:
        return Kontrol(ad, False, str(e))
    gecti = len(alan) == 1 and len(redli) == 1 and uzak == alan[0]
    ayrinti = f"alan {len(alan)}, reddedilen {len(redli)}"
    if not gecti:
        ayrinti += "; " + " | ".join(h[:120] for _, _, h in itmeler if h)
    return Kontrol(ad, gecti, ayrinti)


def _paralel(masaustu: Git, laptop: Git, onek: str) -> Kontrol:
    ad = "farklı maddeler paralel"
    refler = (f"{onek}/madde-a", f"{onek}/madde-b")
    try:
        try:
            itmeler = _ayni_anda(masaustu, refler[0], laptop, refler[1], onek)
            uzak = [_uzaktaki(masaustu, r) for r in refler]
        finally:
            masaustu("push", "origin", *(f":{r}" for r in refler))
    except YhHata as e:
        return Kontrol(ad, False, str(e))
    gecti = all(kod == 0 for _, kod, _ in itmeler) and uzak == [sha for sha, _, _ in itmeler]
    hatalar = " | ".join(h[:120] for _, kod, h in itmeler if kod != 0)
    return Kontrol(ad, gecti, hatalar or f"{sum(kod == 0 for _, kod, _ in itmeler)}/2 alındı")


def _ana_hal(git: Git) -> tuple[str, str, str]:
    return (
        _iste(git, "rev-parse", "HEAD"),
        _iste(git, "status", "--porcelain", "--untracked-files=no"),
        _uzaktaki(git, "refs/heads/main"),
    )


def _cakisma(masaustu: Git, laptop: Git, kok: Path, iz: str) -> Kontrol:
    ad = "çakışmalı merge ana ağacı bozmaz"
    ref = f"refs/notes/yh-kapi/{iz}"
    karsi = f"{ref}-laptop"

    def yaz(git: Git, ileti: str) -> None:
        _iste(git, "notes", f"--ref={ref}", "add", "-f", "-m", ileti, hedef)

    try:
        once = _ana_hal(masaustu)
        hedef = once[0]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as gecici:
            agac = Path(gecici) / "agac"
            try:
                yaz(masaustu, "taban")
                _iste(masaustu, "push", "origin", f"{ref}:{ref}")
                _iste(laptop, "fetch", "origin", f"+{ref}:{ref}")
                yaz(laptop, "laptop")
                _iste(laptop, "push", "origin", f"{ref}:{karsi}")
                yaz(masaustu, "masaustu")
                _iste(masaustu, "fetch", "origin", f"+{karsi}:{karsi}")
                _iste(masaustu, "worktree", "add", "--detach", str(agac), ref)
                bizim = _iste(yerel_git(agac), "rev-parse", "HEAD")
                try:
                    _birlestir(agac, karsi, False, "sınama")
                    birlesme = ""
                except YhHata as e:
                    birlesme = str(e)
                temiz = _ana_hal(yerel_git(agac))[:2] == (bizim, "")
            finally:
                masaustu("worktree", "remove", "--force", str(agac))
                masaustu("push", "origin", f":{ref}")
                masaustu("push", "origin", f":{karsi}")
                for git, r in ((masaustu, ref), (masaustu, karsi), (laptop, ref)):
                    git("update-ref", "-d", r)
        sonra = _ana_hal(masaustu)
    except YhHata as e:
        return Kontrol(ad, False, str(e))
    if "(çakışma)" not in birlesme or hedef not in birlesme:
        return Kontrol(ad, False, f"beklenen çakışma çıkmadı: {birlesme or 'birleşti'}")
    if not temiz:
        return Kontrol(ad, False, "birleştirme geri alınmadı: iş ağacı kirli")
    if once != sonra:
        return Kontrol(ad, False, "ana ağaç, HEAD ya da origin/main değişti")
    return Kontrol(ad, True, f"çakışma geri alındı, HEAD {hedef[:8]} aynı")


def sahiplik_ve_merge(masaustu: Git, laptop: Git, kok: Path, iz: str = "") -> list[Kontrol]:
    """`kok`: masaüstü klonu (birleştirme sınaması ana makinede koşar)."""
    iz = iz or secrets.token_hex(4)
    return [
        _yaris(masaustu, laptop, f"{ONEK}{iz}/sahip"),
        _paralel(masaustu, laptop, f"{ONEK}{iz}"),
        _cakisma(masaustu, laptop, kok, iz),
    ]
