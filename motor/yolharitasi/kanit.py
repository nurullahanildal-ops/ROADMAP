"""Kanıt denetimi: kanıtsız "bitti" yok (TASARIM §2.4, §14)."""

from __future__ import annotations

import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from . import is_agaci
from .hata import YhHata

SHA_RE = re.compile(r"\b[0-9a-f]{7,40}\b")
DIS_SHA_RE = re.compile(r"(?<![\w.-])([A-Za-z0-9][\w.-]*)@([0-9a-f]{7,40})\b")
TEST_ORAN_RE = re.compile(r"(?i)\btest\w*\b\D{0,15}?(\d+)\s*/\s*(\d+)|(\d+)\s*/\s*(\d+)\s*test")
TEST_SAYI_RE = re.compile(r"(?i)\b(\d+)\s+test\w*\b.{0,20}?\b(geçti|gecti|ok|passed|temiz)\b|ran (\d+) tests?.{0,40}?\bok\b")
OLCUM_RE = re.compile(r"(?i)(ölçüm|olcum|ölçüldü)\D{0,30}\d")
KISI_RE = re.compile(r"(?i)^\s*(kişi|kisi)\s*[:(]")
DOSYA_RE = re.compile(r"(?i)\bdosya:\s*(?:`([^`]+)`|\"([^\"]+)\"|(\S+))")
DOSYA_SON_RE = re.compile(r"[;·\n]")
FIKIR_RE = re.compile(r"(?i)\bfikir:\s*(F-\d+)")
FIKIR_KANITLI = ("kanitli", "yerlesti")


def commit_var(kok: Path, sha: str) -> bool:
    if shutil.which("git") is None:
        return False
    r = subprocess.run(
        ["git", "-C", str(kok), "cat-file", "-e", f"{sha}^{{commit}}"],
        capture_output=True,
        check=False,
    )
    return r.returncode == 0


def _sha_gecerli(s: str) -> bool:
    return any(c.isalpha() for c in s) and any(c.isdigit() for c in s)


def dis_depo(kok: Path, ad: str) -> Path | None:
    """`repo@sha` içindeki depo: bu deponun kardeş dizini (yalnız okunur). Yoksa ya da git deposu değilse None."""
    yol = kok.parent / ad
    return yol if (yol / ".git").exists() else None


def _ek_at(yol: str) -> str:
    """Yolun sonundaki `#çapa` ya da `:satır` ekini atar (boşluklu yol kesilmez, ek dosya adı sayılmaz)."""
    return re.sub(r"(?:#\S*|:\d+(?:-\d+)?)$", "", yol)


def dosya_kokleri(kok: Path) -> list[Path]:
    """`dosya:` yolunun arandığı kökler: önce `kok`, sonra işaretli iş ağaçları (MOT-DVR-22: yuvada yeni yazılan dosya ana
    kökte henüz yoktur). Çalışma dizini bir iş ağacındaysa yalnız o ağaç; ana kökten çağrıda açık ağaçların hepsi."""
    agaclar = [a for a in is_agaci.listele(kok) if is_agaci.isaret_oku(a) is not None]
    cwd = Path.cwd().resolve()
    icinde = [a for a in agaclar if cwd.is_relative_to(a.resolve())]
    return [kok, *(icinde or agaclar)]


def _var_olan(kokler: list[Path], yol: str) -> Path | None:
    return next((k / yol for k in kokler if (k / yol).exists()), None)


def dosya_bul(kok: Path, ilk: str, devam: str) -> Path | None:
    """Tırnaksız `dosya:` yolu. Adda boşluk olabilir (karar notları): ilk sözcük yoksa sonraki sözcükler eklenerek en uzun
    var olan yol aranır (`;` / `·` / satır sonuna dek). O da yoksa kimlik öneki kabul edilir: `kararlar/K-0071` klasörde
    `K-0071 …` ya da `K-0071.…` diye başlayan tek dosyaya çözülür."""
    sozcukler = [ilk, *DOSYA_SON_RE.split(devam, maxsplit=1)[0].split()]
    kokler = dosya_kokleri(kok)
    for n in range(len(sozcukler), 0, -1):
        aday = " ".join(sozcukler[:n])
        sade = aday.rstrip(";,.)")
        for yol in (aday, sade, _ek_at(sade)):
            if yol and (bulunan := _var_olan(kokler, yol)):
                return bulunan
    yol = ilk.rstrip(";,.)")
    ad = Path(yol).name
    for k in kokler:
        ust = (k / yol).parent
        if ad and ust.is_dir():
            uyan = [c for c in ust.iterdir() if c.name.startswith((f"{ad} ", f"{ad}."))]
            if len(uyan) == 1:
                return uyan[0]
    return None


def denetle(kanit: str, kok: Path, fikir_durumu: Callable[[str], str] | None = None) -> list[str]:
    """Kanıtın türlerini döndürür; geçersizse YhHata. `fikir: F-NNNN` kartın durumuyla doğrulanır (kanıtlı ya da
    yerleşmiş olmalı); doğrulayıcı verilmezse tanınmaz."""
    k = kanit.strip()
    if not k:
        raise YhHata('kanıtsız bitti yok: --kanit "commit / test N/N / ölçüm / dosya: yol / kişi: ..."')
    turler: list[str] = []
    for m in DIS_SHA_RE.finditer(k):
        ad, sha = m.group(1), m.group(2)
        if not _sha_gecerli(sha):
            continue
        depo = dis_depo(kok, ad)
        if depo is None:
            raise YhHata(f"başka depo bulunamadı ({kok.parent / ad}): {ad}@{sha}")
        if not commit_var(depo, sha):
            raise YhHata(f"commit bulunamadı ({depo}): {ad}@{sha}")
        turler.append("commit")
    adaylar = [s for s in SHA_RE.findall(DIS_SHA_RE.sub(" ", k)) if _sha_gecerli(s)]
    if adaylar:
        bulunmayan = [s for s in adaylar if not commit_var(kok, s)]
        if bulunmayan:
            raise YhHata(f"commit bulunamadı ({kok}): {', '.join(bulunmayan)}")
        turler.append("commit")
    for m in TEST_ORAN_RE.finditer(k):
        gecen, toplam = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        if int(gecen) != int(toplam) or int(toplam) == 0:
            raise YhHata(
                f"testler geçmemiş: {gecen}/{toplam}; hata önceden varsa `yh kos onceki-test` ile doğrula, "
                "kanıta yalnız maddenin kendi geçen testini yaz (örn. test 9/9)"
            )
        turler.append("test")
    if "test" not in turler and TEST_SAYI_RE.search(k):
        turler.append("test")
    if OLCUM_RE.search(k):
        turler.append("ölçüm")
    for m in DOSYA_RE.finditer(k):
        if m.group(1) or m.group(2):
            yol = (m.group(1) or m.group(2)).strip()
            if _var_olan(dosya_kokleri(kok), yol) is None:
                raise YhHata(f"kanıt dosyası yok: {yol}")
        elif dosya_bul(kok, m.group(3), k[m.end(3) :]) is None:
            raise YhHata(f"kanıt dosyası yok: {m.group(3).rstrip(';,.)')}")
        turler.append("dosya")
    if fikir_durumu is not None:
        for m in FIKIR_RE.finditer(k):
            durum = fikir_durumu(m.group(1).upper())
            if durum not in FIKIR_KANITLI:
                raise YhHata(f"fikir kartı kanıtlı değil: {m.group(1).upper()} ({durum}); önce yh fikir dogrula")
            turler.append("fikir")
    if KISI_RE.search(k):
        turler.append("kişi")
    if not turler:
        raise YhHata(
            "kanıt tanınmadı: commit SHA, `test N/N`, `ölçüm ... sayı`, `dosya: yol`, `fikir: F-NNNN` ya da `kişi: ...` gerekir"
        )
    return sorted(set(turler))


def dosya_yollari(kanit: str, kok: Path) -> list[Path]:
    """Kanıttaki `dosya:` yolları (var olanlar, `denetle` ile aynı çözüm); bulunamayan atlanır."""
    sonuc: list[Path] = []
    for m in DOSYA_RE.finditer(kanit):
        if m.group(1) or m.group(2):
            yol: Path | None = _var_olan(dosya_kokleri(kok), (m.group(1) or m.group(2)).strip())
        else:
            yol = dosya_bul(kok, m.group(3), kanit[m.end(3) :])
        if yol is not None and yol.exists() and yol not in sonuc:
            sonuc.append(yol)
    return sonuc


TEST_ISTER_RE = re.compile(r"(?i)\btest\w*\b")


def yalniz_dosya_engeli(baslik: str, turler: list[str], dogrulama_var: bool) -> str:
    """MOT-SRG-10d (F-0038): çıktı dosyasının varlığı tek başına "bitti" sayılmaz (dosya = başladı). Başlığı test
    isteyen madde yalnız `dosya:` kanıtıyla, doğrulama komutu da yoksa kapanmaz; engel metni döner, yoksa boş."""
    if turler != ["dosya"] or dogrulama_var or not TEST_ISTER_RE.search(baslik):
        return ""
    return (
        "çıktı dosyasının varlığı bitti sayılmaz (dosya = başladı); madde test istiyor: "
        "kanıta geçen testi (test N/N), ölçüm ya da commit ekle"
    )


def komut_calistir(komut: str, kok: Path, zaman_asimi: int) -> tuple[bool, str]:
    try:
        r = subprocess.run(
            komut,
            shell=True,
            cwd=kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=zaman_asimi,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"zaman aşımı ({zaman_asimi} sn)"
    cikti = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode == 0, "\n".join(cikti[-8:])


SAYI_DESENLERI = (
    re.compile(r"(?i)\bRan (\d+) tests?\b"),
    re.compile(r"(?i)\b(\d+) passed\b"),
    re.compile(r"(?i)no issues found in (\d+) source files?"),
)


def cikti_sayisi(cikti: str) -> int | None:
    """Doğrulama çıktısından test / dosya sayısı (unittest, pytest, mypy); bulunmazsa None."""
    for d in SAYI_DESENLERI:
        if m := d.search(cikti):
            return int(m.group(1))
    return None
