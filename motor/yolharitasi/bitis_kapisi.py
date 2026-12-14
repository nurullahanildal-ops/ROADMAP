"""Bitmiş iş kapısı (P20): `yh bitti` maddeyi kapatmadan önce işin bitmiş sayılma koşullarına bakar.

Denetimler (değişen dosyalar maddenin ağacından okunur: commit'lenmemiş + izlenmeyen + ana dala göre dalın commit'leri):

1. `motor/` değiştiyse `tests/` de değişmiş mi (yeni davranışın testi).
2. Kod (`motor/` ya da `tests/`) değiştiyse kanıtta test izi var mı: `tests.paralel` özeti ya da unittest `OK`.
3. `motor/` değiştiyse `CHANGELOG.md` içindeki `[Yayımlanmamış]` bölümü değişmiş mi.
4. Madde (ya da bir üstü) L / XL ise `arastirma::` alanı ya da hafıza dizininde maddenin kimliğini / kodunu anan not.

Git okunamazsa 1-3 yerine tek eksik yazılır: "denetlenemedi". Kip `[kos] bitis_kapisi`:
`kapali` (denetim yok), `uyari` (öntanım: eksikler olay günlüğüne `bitis_eksik`, madde kapanır), `sert` (eksik varsa
`yh bitti` YhHata verir, madde açık kalır).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .bicim import Madde
from .hata import YhHata

KIPLER = ("kapali", "uyari", "sert")
ONTANIM_KIP = "uyari"
KOD_DIZINI = "motor/"
TEST_DIZINI = "tests/"
DEGISIKLIK = "CHANGELOG.md"
YAYIMLANMAMIS = "## [Yayımlanmamış]"
BUYUK_BOYUTLAR = ("L", "XL")

# tests.paralel / unittest özeti: "Ran 12 tests in 3.1s" ... "OK" (FAILED varsa iz sayılmaz)
_KOSU = re.compile(r"\bRan\s+\d+\s+tests?\b|\btests\.paralel\b|\bunittest\b", re.I)
_OK = re.compile(r"\bOK\b")
_DUSTU = re.compile(r"\bFAILED\b")


class Okunamadi(Exception):
    """Git değişiklikleri okunamadı: denetim kör."""


def kip(ayar: Ayar) -> str:
    deger = str(ayar.ham.get("kos", {}).get("bitis_kapisi", ONTANIM_KIP)).strip().lower()
    if deger not in KIPLER:
        raise YhHata(f"[kos] bitis_kapisi geçersiz: {deger!r} (kapali | uyari | sert)")
    return deger


def _git(kok: Path, *argv: str) -> str:
    try:
        r = subprocess.run(  # noqa: S603
            ["git", "-C", str(kok), "-c", "core.quotepath=false", *argv],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise Okunamadi(f"git çalışmadı: {type(e).__name__}") from e
    if r.returncode != 0:
        raise Okunamadi(f"git {argv[0]}: {(r.stderr or r.stdout).strip()[:120]}")
    return r.stdout


def _git_ici(kok: Path) -> bool:
    """Alt süreç açmadan: kök ya da bir atası git deposu mu (çoğu geçici test kökü değil; hızlı yol)."""
    return any((p / ".git").exists() for p in (kok, *kok.parents))


def _ana(kok: Path, ayar: Ayar) -> str:
    """Ana dal: `[kos] ana_dal`, yoksa main, yoksa master; yoksa boş."""
    ad = str(ayar.ham.get("kos", {}).get("ana_dal") or "")
    for d in [ad] if ad else ["main", "master"]:
        try:
            _git(kok, "rev-parse", "--verify", "--quiet", f"refs/heads/{d}")
            return d
        except Okunamadi:
            continue
    return ""


def degisenler(kok: Path, ayar: Ayar) -> tuple[set[str], str]:
    """(kök'e göreli değişen yollar, CHANGELOG kıyas tabanı). Taban: dalda isek ana dalla ortak ata, değilsek HEAD."""
    if not kok.is_dir() or not _git_ici(kok):
        raise Okunamadi("git deposu değil")
    onek = _git(kok, "rev-parse", "--show-prefix").strip()
    yollar: set[str] = set()
    parca = _git(kok, "status", "--porcelain", "-z", "--untracked-files=all").split("\0")
    i = 0
    while i < len(parca):
        g = parca[i]
        if len(g) > 3:
            yollar.add(g[3:])
            if g[0] in "RC":  # yeniden adlandırma: sonraki parça eski ad
                i += 1
                if i < len(parca) and parca[i]:
                    yollar.add(parca[i])
        i += 1
    taban = "HEAD"
    ana = _ana(kok, ayar)
    dal = _git(kok, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if ana and dal not in (ana, "HEAD"):
        taban = _git(kok, "merge-base", ana, "HEAD").strip() or "HEAD"
        yollar.update(y for y in _git(kok, "diff", "--name-only", "-z", f"{taban}..HEAD").split("\0") if y)
    goreli = {y[len(onek):] if onek and y.startswith(onek) else y for y in yollar if not onek or y.startswith(onek)}
    return {y.replace("\\", "/") for y in goreli}, taban


def _bolum(metin: str) -> str:
    """CHANGELOG'daki `[Yayımlanmamış]` bölümü (bir sonraki `## ` başlığına dek); yoksa boş."""
    i = metin.find(YAYIMLANMAMIS)
    if i < 0:
        return ""
    j = metin.find("\n## ", i + len(YAYIMLANMAMIS))
    return metin[i : j if j >= 0 else len(metin)].strip()


def degisiklik_notu_degisti(kok: Path, taban: str) -> bool:
    yol = kok / DEGISIKLIK
    if not yol.is_file():
        return False
    yeni = _bolum(yol.read_text(encoding="utf-8", errors="replace"))
    try:
        eski = _bolum(_git(kok, "show", f"{taban}:./{DEGISIKLIK}"))
    except Okunamadi:
        eski = ""  # tabanda dosya yok: yeni eklenen bölüm değişiklik sayılır
    return bool(yeni) and yeni != eski


def test_izi(kanit: str) -> bool:
    return bool(_KOSU.search(kanit) and _OK.search(kanit) and not _DUSTU.search(kanit))


def buyuk(m: Madde | None) -> bool:
    while m is not None:
        if m.deger("boyut") in BUYUK_BOYUTLAR:
            return True
        m = m.ust
    return False


def hafiza_notu(ayar: Ayar, m: Madde) -> bool:
    """Hafıza dizininde (`[baglayicilar] hafiza`) maddenin kimliğini ya da kodunu anan not var mı."""
    kok = ayar.baglayici("hafiza")
    if kok is None or not kok.is_dir():
        return False
    desen = re.compile(rf"(?<![\w-])(?:{re.escape(m.id)}|{re.escape(m.kod)})(?![\w-])", re.I)
    for y in kok.rglob("*.md"):
        try:
            if desen.search(y.read_text(encoding="utf-8", errors="replace")):
                return True
        except OSError:
            continue
    return False


def denetle(ayar: Ayar, madde: Madde, kanit: str, kok: Path | None = None) -> list[str]:
    """Eksikler (Türkçe, kısa); boşsa iş bitmiş sayılır. `kok`: değişikliklerin okunacağı ağaç (öntanım: maddenin iş
    ağacı varsa o, yoksa kod kökü)."""
    if kok is None:
        from .kos import denetim_koku

        kok = denetim_koku(ayar, madde.kod)
    eksik: list[str] = []
    try:
        yollar, taban = degisenler(kok, ayar)
    except Okunamadi as e:
        eksik.append(f"denetlenemedi: değişen dosyalar okunamadı ({e})")
    else:
        motor = any(y.startswith(KOD_DIZINI) for y in yollar)
        testler = any(y.startswith(TEST_DIZINI) for y in yollar)
        if motor and not testler:
            eksik.append(f"{KOD_DIZINI} değişti ama {TEST_DIZINI} değişmedi: yeni davranışın testi yok")
        if (motor or testler) and not test_izi(kanit):
            eksik.append("kanıtta test izi yok: tests.paralel özeti ya da unittest OK (Ran N tests … OK) yazılmalı")
        if motor and not degisiklik_notu_degisti(kok, taban):
            eksik.append(f"kod değişti ama {DEGISIKLIK} {YAYIMLANMAMIS.removeprefix('## ')} bölümü değişmedi")
    if buyuk(madde) and not madde.deger("arastirma") and not hafiza_notu(ayar, madde):
        eksik.append(f"{'/'.join(BUYUK_BOYUTLAR)} iş: arastirma:: alanı ya da hafıza dizininde {madde.kod} anan not yok")
    return eksik


def uygula(ayar: Ayar, madde: Madde, kanit: str) -> list[str]:
    """`yh bitti` kapısı. `sert` kipte eksik varsa YhHata (madde açık kalır); `uyari` kipte eksikleri döner (çağıran
    olay günlüğüne `bitis_eksik` yazar); `kapali` kipte boş."""
    k = kip(ayar)
    if k == "kapali":
        return []
    eksik = denetle(ayar, madde, kanit)
    if eksik and k == "sert":
        satirlar = "\n".join(f"  {i}. {e}" for i, e in enumerate(eksik, 1))
        raise YhHata(
            f"{madde.kod} kapatılamaz: bitmiş iş kapısı {len(eksik)} eksik buldu ([kos] bitis_kapisi = sert)\n{satirlar}"
        )
    return eksik


def olay_verisi(eksik: list[str]) -> dict[str, Any]:
    return {"eksik": eksik, "sayi": len(eksik)}
