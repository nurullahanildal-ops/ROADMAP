"""EKO-CKR-11a: şirket haritası iskeleti (K-0657).

Şirket haritası ROADMAP deposunda `projeler/sirket/` altında sıradan bir yh haritasıdır; proje haritaları yanında
`projeler/<ad>/` altında durur (K-0362) ve asıl kaynaktır. Üst iş alt işlere `alt:: <proje>:<ID>` satırlarıyla
bağlanır: yalnız referans yazılır, alt işin başlığı ya da durumu kopyalanmaz. Proje haritaları yalnız okunur.
Depo kökü çağırandan gelir; kişisel yol sabiti yok.

EKO-CKR-11b: üst işin ilerlemesi her sorulduğunda alt haritalardan toplanır; sayı hiçbir yere kopyalanmaz.
"""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from pathlib import Path

from .. import kurulum, olay, sunum
from ..ayar import AYAR_ADI, Ayar, yukle
from ..bicim import Madde, alan_yaz, not_yaz
from ..harita import Harita
from ..hata import YhHata
from ..sira import havuzda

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


def _proje(ayar: Ayar, proje: str) -> Harita:
    kok = ayar.kok.parent / proje
    if not (kok / AYAR_ADI).is_file():
        raise YhHata(f"proje haritası yok: {PROJELER}/{proje}")
    return Harita.yukle(dataclasses.replace(yukle(kok), salt_okuma=True))


def _alt_is(h: Harita, alt: Alt) -> Madde:
    m = h.maddeler.get(alt.kimlik)
    if m is None:
        raise YhHata(f"alt iş yok: {alt.metin()}")
    return m


def hedef(ayar: Ayar, alt: Alt) -> Madde:
    """Alt işi kendi proje haritasından salt okuyarak bulur; proje ya da iş yoksa YhHata."""
    return _alt_is(_proje(ayar, alt.proje), alt)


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


@dataclass(frozen=True)
class Ilerleme:
    biten: int = 0
    toplam: int = 0
    hatalar: tuple[str, ...] = ()  # okunamayan bağ varsa oran eksiktir

    @property
    def yuzde(self) -> int:
        return sunum.yuzde(self.biten, self.toplam)


def ilerleme(h: Harita, ust: str) -> Ilerleme:
    """Üst işin (alt maddeleriyle) `alt::` bağlarından canlı ilerleme; hiçbir yere yazılmaz.

    Sayım devir kartıyla aynı: havuz ve `[-]` dışı yapraklar. Üst üste binen bağlar bir kez sayılır.
    """
    projeler: dict[str, Harita] = {}
    sayilan: dict[tuple[str, str], bool] = {}  # (proje, yaprak kimliği) -> bitti mi
    hatalar: list[str] = []
    ustler = [h.madde(ust)]
    while ustler:
        m = ustler.pop(0)
        ustler[:0] = m.cocuklar
        for ham in _satirdakiler(m):
            try:
                alt = coz(ham)
                if alt.proje not in projeler:
                    projeler[alt.proje] = _proje(h.ayar, alt.proje)
                p = projeler[alt.proje]
                altlar = [_alt_is(p, alt)]
            except (OSError, ValueError, YhHata) as e:
                hatalar.append(f"{m.kod}: {e}")
                continue
            while altlar:
                a = altlar.pop()
                altlar.extend(a.cocuklar)
                if a.yaprak and a.kutu != "-" and not havuzda(p, a):
                    sayilan[(alt.proje, a.id)] = a.kutu == "x"
    return Ilerleme(sum(sayilan.values()), len(sayilan), tuple(hatalar))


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


def kayitli_projeler(ayar: Ayar) -> list[tuple[str, Path]]:
    """P08: görünen bütün projeler (ad, kök), tekrarsız: bulunulan proje; şirket deposundaysa `projeler/` altındaki kardeş
    haritalar (şirket haritası dahil); ayardaki `[[motor]]` kayıtlarından haritası olanlar. Kök sırası bu sıradır."""
    from ..ayar import motorlar

    sirkette = ayar.kok.parent.name == PROJELER  # şirket deposunda proje adı klasör adıdır (`<proje>:<ID>` bağıyla aynı)
    adaylar: list[tuple[str, Path]] = [(ayar.kok.name if sirkette else ayar.ad or ayar.kok.name, ayar.kok)]
    if sirkette:
        adaylar += [(p.name, p) for p in sorted(ayar.kok.parent.iterdir()) if (p / AYAR_ADI).is_file()]
    adaylar += [(m.ad, m.kok) for m in motorlar(ayar) if (m.kok / AYAR_ADI).is_file()]
    sonuc: list[tuple[str, Path]] = []
    gorulen: set[str] = set()
    for ad, kok in adaylar:
        anahtar = str(kok.resolve()).casefold()
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            sonuc.append((ad, kok))
    return sonuc
