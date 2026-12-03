"""Bağlamsız gözden geçirme paketi (MOT-SRG-10a, F-0038): `yh sorgula --taze <kart>`.

Paket yalnız kartı ve kartın atıf verdiği dosyaları taşır; sohbet ve önceki çıktı (`_durum/` altı) girmez. Sohbeti görmemiş
alt ajan üç rubrikle (anlaşılırlık, eksik varsayım, uygulamaya hazırlık) okur. Rubrikler `skills/yh/reference/rubrik/`
altında ayrı dosya. Çıktı biçimi `yh sorgula bulgu` ile aynı JSON listedir; birleştirme MOT-SRG-10b'nin işi.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from .ayar import Ayar
from .hata import YhHata

RUBRIK_DIZINI = Path(__file__).resolve().parents[2] / "skills" / "yh" / "reference" / "rubrik"
RUBRIKLER = ("anlasilirlik", "varsayim", "hazirlik")
ATIF_SAYISI = 10
DOSYA_SINIRI = 8192  # bayt (UTF-8), atıf dosyası başına

_KIMLIK = re.compile(r"^[A-Z]{1,4}-\d{3,}$")
_WIKI = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
_MD_BAG = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
_TIK = re.compile(r"`([^`\s]+)`")
_BAGLAR = re.compile(r"<!-- yh:baglar -->.*?<!-- /yh:baglar -->", re.S)
_DOSYA_UZANTI = re.compile(r"\.[A-Za-z0-9]{1,5}$")


def _durum_altinda(ayar: Ayar, yol: Path) -> bool:
    try:
        yol.resolve().relative_to(ayar.durum_dizini.resolve())
    except ValueError:
        return False
    return True


def _kok_icinde(ayar: Ayar, yol: Path) -> bool:
    for kok in {ayar.kok.resolve(), ayar.kod_kok.resolve()}:
        try:
            yol.resolve().relative_to(kok)
            return True
        except ValueError:
            continue
    return False


def _md_ara(ayar: Ayar, ad: str) -> Path | None:
    """Harita içinde `<ad>.md` ya da `<ad> *.md` (kimlikle başlayan not); `_durum/` dışı."""
    if not ayar.harita.is_dir():
        return None
    kalip = f"{ad} *.md" if _KIMLIK.match(ad) else f"{ad}.md"
    adaylar = sorted(y for y in ayar.harita.rglob(kalip) if not _durum_altinda(ayar, y))
    if not adaylar and _KIMLIK.match(ad):
        adaylar = sorted(y for y in ayar.harita.rglob(f"{ad}.md") if not _durum_altinda(ayar, y))
    return adaylar[0] if adaylar else None


def kart_bul(ayar: Ayar, ad: str) -> Path:
    """Kart: dosya yolu (mutlak ya da köke göreli) ya da kimlik (F-0038, K-0231 …). Yoksa YhHata."""
    ad = ad.strip()
    if not ad:
        raise YhHata("sorgula --taze: kart ver (dosya yolu ya da kimlik, ör. F-0038)")
    for aday in (Path(ad), ayar.kok / ad, ayar.kod_kok / ad, ayar.harita / ad):
        if aday.is_file():
            if _durum_altinda(ayar, aday):
                raise YhHata(f"sorgula --taze: {ad} önceki çıktı (_durum/), kart değil")
            return aday.resolve()
    bulunan = _md_ara(ayar, ad)
    if bulunan is None:
        raise YhHata(f"sorgula --taze: kart yok: {ad}")
    return bulunan.resolve()


def _coz(ayar: Ayar, kart: Path, ham: str) -> Path | None:
    if "://" in ham:
        return None
    ham = re.sub(r":\d+(?:-\d+)?$", "", ham.strip().split("#", 1)[0])  # `yol#bölüm`, `yol:12` → yol
    if not ham:
        return None
    for aday in (Path(ham), ayar.kod_kok / ham, ayar.kok / ham, kart.parent / ham, ayar.harita / ham):
        if aday.is_file() and _kok_icinde(ayar, aday):
            return aday.resolve()
    if "/" not in ham and "\\" not in ham:  # yolsuz ad (`sorgu.py`): depoda tek eşleşme varsa o
        bulunan = _adla_bul(ayar, ham)
        return bulunan[0] if len(bulunan) == 1 else None
    return None


_ATLA = {".git", "__pycache__", "node_modules", ".venv", "venv", ".yh-is", ".mypy_cache", ".ruff_cache"}


def _adla_bul(ayar: Ayar, ad: str) -> list[Path]:
    durum = ayar.durum_dizini.resolve()
    bulunan: list[Path] = []
    for kok, dizinler, dosyalar in os.walk(ayar.kod_kok):
        dizinler[:] = [d for d in dizinler if d not in _ATLA and Path(kok, d).resolve() != durum]
        if ad in dosyalar:
            bulunan.append(Path(kok, ad).resolve())
            if len(bulunan) > 1:
                break
    return bulunan


def atiflar(ayar: Ayar, kart: Path, metin: str | None = None) -> list[Path]:
    """Kartın atıf verdiği var olan dosyalar, sırayla, tekil: `[[not]]`, `[ad](yol)`, `` `yol` ``.

    yh'nin ürettiği bağ bloğu, kartın kendisi ve `_durum/` altı (önceki çıktı) sayılmaz; kök dışı dosya girmez."""
    metin = _BAGLAR.sub("", kart.read_text(encoding="utf-8") if metin is None else metin)
    sonuc: list[Path] = []
    gorulen = {kart.resolve()}

    def ekle(y: Path | None) -> None:
        if y is not None and y not in gorulen and not _durum_altinda(ayar, y):
            gorulen.add(y)
            sonuc.append(y)

    for e in _WIKI.finditer(metin):
        ad = e.group(1).strip()
        y = _md_ara(ayar, ad) if not ad.endswith(".md") else _coz(ayar, kart, ad)
        ekle(y.resolve() if y else None)
    for e in _MD_BAG.finditer(metin):
        ekle(_coz(ayar, kart, e.group(1)))
    for e in _TIK.finditer(metin):
        ham = e.group(1)
        if "/" in ham or "\\" in ham or _DOSYA_UZANTI.search(ham):
            ekle(_coz(ayar, kart, ham))
    return sonuc[:ATIF_SAYISI]


def rubrikler(dizin: Path | None = None) -> dict[str, str]:
    """Rubrik adı → metin. Eksik dosya YhHata (paket rubriksiz kurulmaz)."""
    dizin = dizin or RUBRIK_DIZINI
    cikti: dict[str, str] = {}
    for ad in RUBRIKLER:
        y = dizin / f"{ad}.md"
        try:
            cikti[ad] = y.read_text(encoding="utf-8").strip()
        except OSError as e:
            raise YhHata(f"rubrik dosyası okunamadı: {y}") from e
    return cikti


def _goreli(ayar: Ayar, yol: Path) -> str:
    for kok in (ayar.kok.resolve(), ayar.kod_kok.resolve()):
        try:
            return yol.relative_to(kok).as_posix()
        except ValueError:
            continue
    return yol.as_posix()


def _numarali(metin: str, sinir: int | None = None) -> str:
    kesildi = False
    if sinir is not None and len(metin.encode("utf-8")) > sinir:
        metin = metin.encode("utf-8")[:sinir].decode("utf-8", errors="ignore")
        metin = metin[: metin.rfind("\n") + 1] if "\n" in metin else metin
        kesildi = True
    satirlar = [f"{i}| {s}" for i, s in enumerate(metin.splitlines(), 1)]
    return "\n".join(satirlar) + ("\n… (kesildi: dosyanın kalanı pakette yok)" if kesildi else "")


def istem(ayar: Ayar, kart_adi: str, rubrik_dizini: Path | None = None) -> str:
    """Alt ajan istemi: talimat + üç rubrik + kart + atıf dosyaları (satır numaralı). Başka bilgi girmez."""
    kart = kart_bul(ayar, kart_adi)
    metin = kart.read_text(encoding="utf-8")
    dosyalar = atiflar(ayar, kart, metin)
    rub = rubrikler(rubrik_dizini)
    parcalar = [
        "Sen bu projeyi ve onu yazan sohbeti hiç görmedin. Yalnız aşağıdaki kartı ve kartın atıf verdiği dosyaları bil.\n"
        "Kartı üç rubrikle oku (anlasilirlik, varsayim, hazirlik). Salt oku: dosya yazma, soru sorma, başka dosya açma.\n"
        'Çıktı yalnız JSON liste: [{"mercek": "anlasilirlik|varsayim|hazirlik", "onem": "KRİTİK|YÜKSEK|ORTA|DÜŞÜK", '
        '"ozet": "...", "kanit": "dosya:satır", "oneri": "..."}]. Kanıt aşağıdaki yol ve satır numarasıyla verilir; '
        "kanıtsız bulgu atılır. Bulgu yoksa [].",
        "## Rubrikler\n\n" + "\n\n".join(rub[ad] for ad in RUBRIKLER),
        f"## Kart: {_goreli(ayar, kart)}\n\n{_numarali(metin)}",
    ]
    if dosyalar:
        for y in dosyalar:
            try:
                govde = y.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            parcalar.append(f"## Atıf: {_goreli(ayar, y)}\n\n{_numarali(govde, DOSYA_SINIRI)}")
    else:
        parcalar.append("## Atıf\n\n(kart dosya atfı vermiyor)")
    return "\n\n".join(parcalar) + "\n"
