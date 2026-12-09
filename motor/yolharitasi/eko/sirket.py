"""EKO-CKR-11a: şirket haritası iskeleti (K-0657).

Şirket haritası ROADMAP deposunda `projeler/sirket/` altında sıradan bir yh haritasıdır; proje haritaları yanında
`projeler/<ad>/` altında durur (K-0362) ve asıl kaynaktır. Üst iş alt işlere `alt:: <proje>:<ID>` satırlarıyla
bağlanır: yalnız referans yazılır, alt işin başlığı ya da durumu kopyalanmaz. Proje haritaları yalnız okunur.
Depo kökü çağırandan gelir; kişisel yol sabiti yok.
"""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from pathlib import Path

from .. import kurulum, olay
from ..ayar import AYAR_ADI, Ayar, yukle
from ..bicim import Madde, alan_yaz, not_yaz
from ..harita import Harita
from ..hata import YhHata

PROJELER = "projeler"
AD = "sirket"
KOD = "SR"
ALAN = "alt"
_PROJE_RE = re.compile(r"[^\\/:,.\s](?:[^\\/:,]*[^\\/:,.\s])?")  # tek klasör adı: yol parçası ve `..` olamaz
_KIMLIK_RE = re.compile(r"\w+(?:-\w+)+")


@dataclass(frozen=True)
class Alt:
    proje: str
    kimlik: str  # küçük harf madde kimliği

    def metin(self) -> str:
        return f"{self.proje}:{self.kimlik.upper()}"


@dataclass(frozen=True)
class Baglar:
    baglar: tuple[tuple[str, Alt], ...] = ()  # (üst iş kimliği, alt iş)
    hatalar: tuple[str, ...] = ()

    def altlar(self, ust: str) -> tuple[Alt, ...]:
        return tuple(a for u, a in self.baglar if u == ust.lower())


def dizin(depo: Path) -> Path:
    return depo / PROJELER / AD


def ac(depo: Path) -> list[Path]:
    """`depo/projeler/sirket/` haritasını açar; var olana dokunmaz, yalnız eksikleri tamamlar. Oluşanları döner."""
    if not depo.is_dir():
        raise YhHata(f"klasör yok: {depo}")
    kok = dizin(depo)
    kok.mkdir(parents=True, exist_ok=True)
    return kurulum.init(kok, ad=AD, kod=KOD, sablon="yazilim")


def coz(metin: str) -> Alt:
    """`<proje>:<ID>` yazısını ayırır; biçim bozuksa YhHata."""
    proje, ayrac, kimlik = metin.strip().partition(":")
    proje, kimlik = proje.strip(), kimlik.strip()
    if not ayrac or not _PROJE_RE.fullmatch(proje) or not _KIMLIK_RE.fullmatch(kimlik):
        raise YhHata(f"alt bağı `<proje>:<ID>` biçiminde olmalı: {metin.strip()!r}")
    if proje.casefold() == AD:
        raise YhHata(f"şirket haritası kendine bağlanamaz: {metin.strip()}")
    return Alt(proje, kimlik.lower())


def hedef(ayar: Ayar, alt: Alt) -> Madde:
    """Alt işi kendi proje haritasından salt okuyarak bulur; proje ya da iş yoksa YhHata."""
    kok = ayar.kok.parent / alt.proje
    if not (kok / AYAR_ADI).is_file():
        raise YhHata(f"proje haritası yok: {PROJELER}/{alt.proje}")
    h = Harita.yukle(dataclasses.replace(yukle(kok), salt_okuma=True))
    m = h.maddeler.get(alt.kimlik)
    if m is None:
        raise YhHata(f"alt iş yok: {alt.metin()}")
    return m


def _satirdakiler(m: Madde) -> list[str]:
    return [p.strip() for v in m.alanlar.get(ALAN, []) for p in v.split(",") if p.strip()]


def baglar(h: Harita) -> Baglar:
    """Şirket haritasındaki bütün `alt::` bağları. Bozuk bağ yalnız kendini düşürür, `hatalar`a yazılır."""
    bulunan: list[tuple[str, Alt]] = []
    hatalar: list[str] = []
    for m in h.maddeler.values():
        for ham in _satirdakiler(m):
            try:
                alt = coz(ham)
                hedef(h.ayar, alt)
            except (OSError, ValueError, YhHata) as e:
                hatalar.append(f"{m.kod}: {e}")
                continue
            if (m.id, alt) not in bulunan:
                bulunan.append((m.id, alt))
    return Baglar(tuple(bulunan), tuple(hatalar))


def bagla(ayar: Ayar, ust: str, baglanti: str) -> bool:
    """Üst işe `alt:: <proje>:<ID>` satırı ekler; hedef doğrulanır. Bağ zaten varsa False (yazılmaz)."""
    if ayar.salt_okuma:
        raise YhHata("salt okunur ayar: bağ yazılmaz")
    alt = coz(baglanti)
    hedef(ayar, alt)
    with olay.Kilit(ayar.durum_dizini):
        m = Harita.yukle(ayar).madde(ust)
        for ham in _satirdakiler(m):
            try:
                if coz(ham) == alt:
                    return False
            except YhHata:
                continue
        alan_yaz(m.alan.satirlar, m, ALAN, alt.metin(), coklu=True)
        not_yaz(m.alan.yol, m.alan.satirlar)
    return True
