"""EKO-KTL-3a / 3b / 3c: laptop kabul kapısı (F-0074 kabul 1-9).

`iki_yonlu_git` iki makinede aynı denetimi yürütür. Makine, `git` argümanlarını alıp (kod, çıktı, hata) veren bir
çağrıdır: yerelde `yerel_git`, laptopta `ssh_git`.

- push / pull: bir makine ebeveynsiz bir sınama commit'ini `refs/yh/kapi/…` ref'ine iter, öteki çeker; SHA eşit olmalı.
  Dallara ve çalışma ağacına dokunulmaz; sınama ref'i iş bitince silinir.
- `origin/main`: iki makine de çeker, SHA eşit olmalı.
- görev ağacı: iki makinenin `origin/main`indeki `yol-haritasi/alanlar` ağacı eşit olmalı; 15 dakikadan eski ortak
  commit'in gerisindeki makine kalır (canlı koşunun taze commit'i henüz çekilmemiş olabilir).

`sahiplik_ve_merge` (3b):

- sahiplik yarışı: iki makine aynı anda aynı sınama ref'ini `ekip`in sahiplik itmesiyle (`--force-with-lease=ref:`)
  ister; tam biri alır, öteki reddedilir.
- paralel: iki makine aynı anda farklı ref'leri alır; ikisi de başarır.
- çakışmalı merge: iki makine aynı notu farklı yazar (dosyasız çakışma üretmenin yolu `git notes`); masaüstü geçici bir
  iş ağacında ekibin birleştirmesini (`ekip_kos._birlestir`) koşar. Birleştirme geri alınmalı; ana ağaçta birleşme izi
  kalmamalı, HEAD ve `origin/main` yalnız ileri gidebilir (canlı koşu araya commit atar) ve sınama notlarını içeremez.

`kapi_raporu` (3c, `yh eko kapi <makine>`): dokuz maddeyi sırayla yürütür; `rapor_metni` kanıt dosyasının gövdesi.
"""

from __future__ import annotations

import re
import secrets
import subprocess
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

from ..ekip_kos import _birlestir
from ..hata import YhHata
from ..ortam import GITEA_HOST
from ..saglayici import git_calistir
from ..uzak_ssh import hedef_dogrula, ssh_komutu

Git = Callable[..., tuple[int, str, str]]

ONEK = "refs/yh/kapi/"
GOREV_AGACI = "yol-haritasi/alanlar"
ZAMAN = 60
TAZE_SN = 900  # bundan genç ortak commit'in gerisinde olmak "geride" sayılmaz
# Uzak kabuk cmd ya da PowerShell olabilir: kaçış isteyen karakter taşıyan argüman gönderilmez. `@` sözcük içinde
# (git@gitea:… push adresi) iki kabukta da düz yazıdır; `+` refspec ve --force-with-lease için.
_GUVENLI = re.compile(r"[A-Za-z0-9._/:=+-][A-Za-z0-9._/:=+@-]*")


class Kontrol(NamedTuple):
    ad: str
    gecti: bool
    ayrinti: str


def yerel_git(kok: Path) -> Git:
    def calistir(*argv: str) -> tuple[int, str, str]:
        return git_calistir(kok, *argv, zaman=ZAMAN)

    return calistir


def uzak_arguman_dogrula(argv: tuple[str, ...]) -> None:
    """Uzak kabuğa gidecek git argümanlarının süzgeci; testteki sahte makine de bunu çağırır, kopyalamaz."""
    for a in argv:
        if not _GUVENLI.fullmatch(a):
            raise YhHata(f"uzak git argümanı güvenli değil: {a}")


def ssh_git(hedef: str, klon: str) -> Git:
    """`hedef` makinesindeki `klon` deposunda git çalıştırır."""
    hedef_dogrula(hedef)
    if '"' in klon:
        raise YhHata(f"klon yolunda tırnak olamaz: {klon}")

    def calistir(*argv: str) -> tuple[int, str, str]:
        uzak_arguman_dogrula(argv)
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
            # FETCH_HEAD değil adlı ref: makinenin kendi eşitleme görevi (`yh ekip dinle`, dakikada bir fetch) aynı anda
            # FETCH_HEAD'i yeniden yazabiliyor (gerçek deneme 2026-12-08: "ambiguous argument 'FETCH_HEAD'").
            _iste(alan, "fetch", "origin", f"+{ref}:{ref}")
            gelen = _iste(alan, "rev-parse", ref)
        finally:
            alan("update-ref", "-d", ref)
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
        _gorev_agaci(masaustu, laptop, adlar),
    ]


def _gorev_agaci(a: Git, b: Git, adlar: tuple[str, str]) -> Kontrol:
    """Ortak dalın görev ağacı iki makinede aynı ve iki makine de onun gerisinde değil. HEAD ağacı karşılaştırılmaz:
    laptop kendi iş dalında (yarım iş, önde commit) çalışırken de aynı ağaca bağlıdır; `TAZE_SN`den eski ortak
    commit'i almamış makine kalır."""
    ad = "görev ağacı aynı"
    try:
        agaclar, geride = [], []
        sinir = int(time.time()) - TAZE_SN
        for m, git in zip(adlar, (a, b), strict=True):
            agaclar.append(_iste(git, "rev-parse", f"origin/main:{GOREV_AGACI}"))
            if _iste(git, "rev-list", "--count", f"--min-age={sinir}", "HEAD..origin/main") != "0":
                geride.append(m)
    except YhHata as e:
        return Kontrol(ad, False, str(e))
    ayrinti = ", ".join(f"{m} {d[:8]}" for m, d in zip(adlar, agaclar, strict=True))
    if geride:
        ayrinti += "; ortak dalın gerisinde: " + ", ".join(geride)
    return Kontrol(ad, agaclar[0] == agaclar[1] and not geride, ayrinti)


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


_CAKISAN = {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}


def _ana_iz(git: Git) -> tuple[str, str, str]:
    """Ana ağacın birleştirmeye duyarlı hali: HEAD, birleşmemiş dosyalar + MERGE_HEAD, origin/main.

    Commit'siz düz değişiklik kıyaslanmaz: koşu sırasında öteki yh süreçleri (bekçi, dinle) harita dosyalarını yazar,
    bu birleştirmenin bozması değildir (EKO-KTL-8).
    """
    durum = _iste(git, "status", "--porcelain", "--untracked-files=no").splitlines()
    cakisan = [s for s in durum if s[:2] in _CAKISAN]
    kod, _, _ = git("rev-parse", "-q", "--verify", "MERGE_HEAD")
    if kod == 0:
        cakisan.append("MERGE_HEAD")
    return _iste(git, "rev-parse", "HEAD"), " | ".join(cakisan), _uzaktaki(git, "refs/heads/main")


def _atasi(git: Git, eski: str, yeni: str) -> bool:
    return git("merge-base", "--is-ancestor", eski, yeni)[0] == 0


def _gecis(eski: str, yeni: str) -> str:
    return f"{eski[:8] or 'yok'} → {yeni[:8] or 'yok'}"


def _bozulan(git: Git, once: tuple[str, str, str], sonra: tuple[str, str, str], taban: str) -> list[str]:
    """Sınamanın ana ağaçta bozduğu şeyler. HEAD ve origin/main'in ileri gitmesi bozulma değildir."""
    neler = []
    if sonra[1] and sonra[1] != once[1]:
        neler.append(f"ana ağaçta birleşme izi kaldı: {sonra[1]}")
    if sonra[2] != once[2]:
        _iste(git, "fetch", "origin", "refs/heads/main")  # yeni ucu başka makine itmiş olabilir
    for ad, eski, yeni in (("HEAD", once[0], sonra[0]), ("origin/main", once[2], sonra[2])):
        if not _atasi(git, eski, yeni):
            neler.append(f"{ad} geri sarıldı ya da ayrıştı ({_gecis(eski, yeni)})")
        elif _atasi(git, taban, yeni):
            neler.append(f"sınama notu {ad} içine girdi ({_gecis(eski, yeni)})")
    return neler


def _cakisma(masaustu: Git, laptop: Git, kok: Path, iz: str) -> Kontrol:
    ad = "çakışmalı merge ana ağacı bozmaz"
    ref = f"refs/notes/yh-kapi/{iz}"
    karsi = f"{ref}-laptop"

    def yaz(git: Git, ileti: str) -> None:
        _iste(git, "notes", f"--ref={ref}", "add", "-f", "-m", ileti, hedef)

    try:
        once = _ana_iz(masaustu)
        hedef = once[0]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as gecici:
            agac = Path(gecici) / "agac"
            try:
                yaz(masaustu, "taban")
                taban = _iste(masaustu, "rev-parse", ref)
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
                uc, kirli, _ = _ana_hal(yerel_git(agac))
            finally:
                masaustu("worktree", "remove", "--force", str(agac))
                masaustu("push", "origin", f":{ref}")
                masaustu("push", "origin", f":{karsi}")
                for git, r in ((masaustu, ref), (masaustu, karsi), (laptop, ref)):
                    git("update-ref", "-d", r)
        sonra = _ana_iz(masaustu)
        neler = _bozulan(masaustu, once, sonra, taban)
    except YhHata as e:
        return Kontrol(ad, False, str(e))
    if "(çakışma)" not in birlesme or hedef not in birlesme:
        return Kontrol(ad, False, f"beklenen çakışma çıkmadı: {birlesme or 'birleşti'}")
    kalan = [] if uc == bizim else [f"HEAD {_gecis(bizim, uc)}"]
    if kirli:
        kalan.append(f"çalışma ağacı: {' | '.join(kirli.splitlines())}")
    if kalan:
        return Kontrol(ad, False, f"birleştirme geri alınmadı: {', '.join(kalan)}")
    if neler:
        return Kontrol(ad, False, ", ".join(neler))
    hal = "aynı" if sonra[0] == hedef else f"ileri gitti ({sonra[0][:8]})"
    return Kontrol(ad, True, f"çakışma geri alındı, HEAD {hedef[:8]} {hal}")


def sahiplik_ve_merge(masaustu: Git, laptop: Git, kok: Path, iz: str = "") -> list[Kontrol]:
    """`kok`: masaüstü klonu (birleştirme sınaması ana makinede koşar)."""
    iz = iz or secrets.token_hex(4)
    return [
        _yaris(masaustu, laptop, f"{ONEK}{iz}/sahip"),
        _paralel(masaustu, laptop, f"{ONEK}{iz}"),
        _cakisma(masaustu, laptop, kok, iz),
    ]


def _tek_uzak(git: Git, url: str) -> Git:
    """Sınama ref'leri yalnız ortak depoya gider: `origin`in ek push adresi (yansı) varsa yarış iki depoda ayrışır."""

    def calistir(*argv: str) -> tuple[int, str, str]:
        if url and argv[0] == "push":
            argv = tuple(url if a == "origin" else a for a in argv)
        return git(*argv)

    return calistir


def _adres(git: Git) -> str:
    kod, cikti, _ = git("remote", "get-url", "origin")
    return cikti.strip() if kod == 0 else ""


def _erisim(laptop: Git, url: str) -> Kontrol:
    ad = "laptop Gitea'ya SSH ile erişir"
    if not url.startswith(f"git@{GITEA_HOST}:"):
        return Kontrol(ad, False, f"origin Gitea SSH adresi değil: {url or 'okunamadı'}")
    try:
        sha = _iste(laptop, "ls-remote", "origin", "refs/heads/main").partition("\t")[0]
    except YhHata as e:
        return Kontrol(ad, False, str(e))
    return Kontrol(ad, bool(sha), f"main {sha[:8]}" if sha else "main dalı yok")


def _ilk_gorev(masaustu: Git, makine: str) -> Kontrol:
    ad = "laptopun bağımsız görevi birleşti"
    kod, cikti, hata = masaustu("log", "--merges", "--format=%h %s", f"--grep=^yh ekip al: yh/{makine}/", "origin/main")
    satirlar = cikti.strip().splitlines()
    if kod != 0 or not satirlar:
        return Kontrol(ad, False, hata[:200] or f"origin/main'de yh/{makine}/ birleşmesi yok")
    return Kontrol(ad, True, f"{len(satirlar)} birleşme, son: {satirlar[0]}")


def _birlikte(ad: str, parcalar: list[Kontrol]) -> Kontrol:
    ayrinti = "; ".join(f"{p.ad}: {p.ayrinti}" for p in parcalar)
    return Kontrol(ad, all(p.gecti for p in parcalar), ayrinti)


def kapi_raporu(masaustu: Git, laptop: Git, kok: Path, makine: str, iz: str = "") -> list[Kontrol]:
    """F-0074'ün dokuz kabul maddesi, aynı sırayla."""
    iz = iz or secrets.token_hex(4)
    ortak, uzaktaki = _adres(masaustu), _adres(laptop)
    erisim = _erisim(laptop, uzaktaki)
    klon = Kontrol(
        "laptop klonunun uzağı ortak Gitea deposu",
        uzaktaki.startswith(f"git@{GITEA_HOST}:") and uzaktaki == ortak,
        f"masaüstü {ortak or 'okunamadı'}, laptop {uzaktaki or 'okunamadı'}",
    )
    a, b = _tek_uzak(masaustu, ortak), _tek_uzak(laptop, uzaktaki)
    it, cek, ana, agac = iki_yonlu_git(a, b, iz)
    return [
        erisim,
        klon,
        it,
        cek,
        _birlikte("görev ağacı iki makinede aynı", [ana, agac]),
        *sahiplik_ve_merge(a, b, kok, iz),
        _ilk_gorev(masaustu, makine),
    ]


def gecti(sonuc: list[Kontrol]) -> bool:
    return bool(sonuc) and all(k.gecti for k in sonuc)


def rapor_metni(sonuc: list[Kontrol], makine: str, tarih: str) -> str:
    toplam = sum(k.gecti for k in sonuc)
    satirlar = [f"{i}. {'geçti' if k.gecti else 'KALDI'} · {k.ad} · {k.ayrinti}" for i, k in enumerate(sonuc, 1)]
    durum = "GEÇTİ" if gecti(sonuc) else "KALDI"
    bas = [f"# Katılım kapısı: {makine} · {tarih}", "", f"Sonuç: {durum} ({toplam}/{len(sonuc)})", ""]
    return "\n".join(bas + satirlar) + "\n"
