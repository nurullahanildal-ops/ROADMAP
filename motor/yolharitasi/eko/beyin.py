"""EKO-BYN-1b: proje beyni şablonu ve denetimi.

Proje beyni, proje kökündeki tek CLAUDE.md'dir; ortak kurallar genel beyinde (`eko/beyin/GENEL.md`) durur.
`denetle` kayıtlı projeleri (`<harita>/eko/*.toml` `[[proje]]` ve ayardaki `[[motor]]` listesi) şablonun bölümlerine
göre raporlar; hiçbir proje dosyasına yazmaz. Proje klasörü ayardan bulunur: `[[motor]]` kaydı, yoksa
`[eko] projeler_koku` altında projenin adı (K-0403: yol sabiti yok). Rapor klasör yolu taşımaz.

EKO-BYN-13: genel beyin üst klasördeki CLAUDE.md'ye gömülü de olabilir (K-0935). `denetle`, depo kökünün üst
klasörlerindeki CLAUDE.md'lerde «Genel beyin» bölümünü bulur, başlık düzeyini geri alıp `GENEL.md` ile karşılaştırır;
ayrışma raporu kirletir. `@…GENEL.md` içe aktarma satırı kopya sayılmaz.
"""

from __future__ import annotations

import contextlib
import difflib
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .. import proje
from ..ayar import AYAR_ADI, Ayar, Motor, motorlar, yukle
from ..hata import YhHata
from ..metin import sade
from . import katalog

DOSYALAR = ("CLAUDE.md", ".claude/CLAUDE.md")
GENEL = Path("eko/beyin/GENEL.md")  # kod köküne göre
SATIR_SINIR = 150  # genel beyinle aynı sınır: proje beyni her oturumda okunur
BOLUMLER: tuple[tuple[str, str], ...] = (
    ("Amaç", "Proje ne işe yarar, kimin için."),
    ("Mimari", "Ana parçalar ve veri akışı."),
    ("Yığın", "Dil, sürüm, çerçeve, bağımlılık."),
    ("Giriş noktaları", "Çalışmanın başladığı dosya ve komutlar."),
    ("Modüller", "Modül başına tek satır görev."),
    ("Kritik dosyalar", "Dikkatle değiştirilecek dosyalar ve nedeni."),
    ("Bağlı projeler", "Bu projeyi kullanan ya da bu projenin kullandığı projeler; yoksa «yok»."),
    ("Komutlar", "Çalıştırma, test, denetim."),
    ("Kurallar", "Yalnız bu projeye özel kurallar; ortak olanlar genel beyinde."),
    ("Durum", "Nerede kalındığı; sıradaki iş yol haritasından."),
)


@dataclass(frozen=True)
class BeyinDenetimi:
    ad: str
    dosya: str = ""  # proje köküne göre; boşsa beyin dosyası yok
    satir: int = 0
    eksik: tuple[str, ...] = ()
    hata: str = ""

    @property
    def tamam(self) -> bool:
        return bool(self.dosya) and not self.hata and not self.eksik and self.satir <= SATIR_SINIR


@dataclass(frozen=True)
class GenelKopya:
    """Üst klasördeki bir CLAUDE.md'nin genel beyinle ilişkisi. `dosya` kod köküne göre göreli (`../CLAUDE.md`)."""

    dosya: str
    durum: str  # "eş" | "ayrışmış" | "içe aktarma"
    fark: int = 0  # ayrışan satır sayısı (eklenen + silinen)
    ilk: int = 0  # GENEL.md'de ilk farklı satır (1'den)

    @property
    def tamam(self) -> bool:
        return self.durum != "ayrışmış"


@dataclass(frozen=True)
class BeyinRaporu:
    projeler: tuple[BeyinDenetimi, ...] = ()
    hatalar: tuple[str, ...] = ()
    genel: tuple[GenelKopya, ...] = ()

    @property
    def temiz(self) -> bool:
        return not self.hatalar and all(p.tamam for p in self.projeler) and all(g.tamam for g in self.genel)

    def sozluk(self) -> dict[str, Any]:
        return {
            "projeler": [{**asdict(p), "tamam": p.tamam} for p in self.projeler],
            "hatalar": list(self.hatalar),
            "genel": [{**asdict(g), "tamam": g.tamam} for g in self.genel],
        }

    def metin(self) -> str:
        s = [_satir(p) for p in self.projeler]
        if not s:
            s = ["kayıtlı proje yok (yh eko proje <ad> ya da ayara [[motor]])"]
        else:
            tam = sum(p.tamam for p in self.projeler)
            s.append(f"{tam}/{len(self.projeler)} proje beyni tam · şablon: yh eko beyin sablon · hiçbir şey yazılmadı")
        s += [_genel_satir(g) for g in self.genel]
        return "\n".join(s + [f"HATA: {h}" for h in self.hatalar])


def _genel_satir(g: GenelKopya) -> str:
    if g.durum == "ayrışmış":
        return (
            f"genel beyin kopyası {g.dosya} · AYRIŞMIŞ: {g.fark} satır farklı, ilk fark GENEL.md satır {g.ilk}"
            f" · kaynak {GENEL.as_posix()}, kopyayı ondan yenile"
        )
    return f"genel beyin kopyası {g.dosya} · {g.durum}"


def _satir(p: BeyinDenetimi) -> str:
    if p.hata:
        return f"{p.ad} · {p.hata}"
    if not p.dosya:
        return f"{p.ad} · CLAUDE.md yok"
    parca = [f"{p.dosya} {p.satir} satır"]
    if p.satir > SATIR_SINIR:
        parca.append(f"uzun (sınır {SATIR_SINIR})")
    parca.append(f"eksik bölüm: {', '.join(p.eksik)}" if p.eksik else "bölümler tam")
    return f"{p.ad} · {' · '.join(parca)}"


def sablon(ad: str = "Proje adı") -> str:
    govde = "".join(f"\n## {b}\n\n<!-- {aciklama} -->\n" for b, aciklama in BOLUMLER)
    return f"# {ad}\n{govde}"


def _basliklar(metin: str) -> list[str]:
    """Kod bloğu dışındaki markdown başlıkları, sade biçimde (baştaki numara atılır)."""
    basliklar: list[str] = []
    kod = False
    for satir in metin.splitlines():
        if satir.lstrip().startswith(("```", "~~~")):
            kod = not kod
        elif not kod:
            m = re.match(r"#{1,6}\s+(?:\d+[.)]\s*)?(.+)", satir)
            if m:
                basliklar.append(sade(m.group(1)))
    return basliklar


def eksik_bolumler(metin: str) -> tuple[str, ...]:
    """Şablonda olup metinde başlığı olmayan bölümler. Başlık bölüm adıyla başlamalı («Komutlar ve test» sayılır)."""
    basliklar = _basliklar(metin)
    return tuple(
        b for b, _ in BOLUMLER if not any(re.match(rf"{re.escape(sade(b))}(?!\w)", x) for x in basliklar)
    )


def _beyin_dosyasi(kok: Path) -> tuple[Path, str] | None:
    """Beyin dosyası proje kökünde aranır; yoksa ayarın gösterdiği kod kökünde."""
    kokler = [kok]
    if (kok / AYAR_ADI).is_file():
        with contextlib.suppress(OSError, YhHata, ValueError):  # bozuk proje ayarında kök yine bakılır
            kokler.append(yukle(kok).kod_kok)
    return next(((k / d, d) for k in kokler for d in DOSYALAR if (k / d).is_file()), None)


def _denetle_bir(ad: str, kok: Path | None) -> BeyinDenetimi:
    if kok is None or not kok.is_dir():
        return BeyinDenetimi(ad, hata="klasör bulunamadı (ayara [[motor]] ya da [eko] projeler_koku)")
    try:
        bulunan = _beyin_dosyasi(kok)
        if bulunan is None:
            return BeyinDenetimi(ad, eksik=tuple(b for b, _ in BOLUMLER))
        yol, goreli = bulunan
        metin = yol.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as e:  # ileti tam yolu taşır; rapora yalnız neden girer
        return BeyinDenetimi(ad, hata=f"okunamadı: {e.strerror or type(e).__name__}")
    return BeyinDenetimi(ad, goreli, len(metin.splitlines()), eksik_bolumler(metin))


def _hedefler(ayar: Ayar, adlar: list[str], motor: list[Motor]) -> list[tuple[str, Path | None]]:
    """Kayıt adlarını klasöre çevirir; kayıtta olmayan motorlar sona eklenir. Aynı klasör iki kez raporlanmaz."""
    koku = proje.projeler_koku(ayar)[0]
    kendi = {x.casefold() for x in (ayar.ad, ayar.kod, ayar.kok.name) if x}
    kalan = list(motor)
    sonuc: list[tuple[str, Path | None]] = []
    for ad in adlar:
        a = ad.casefold()
        m = next((m for m in kalan if a in {x.casefold() for x in (m.ad, *m.takma, m.kok.name)}), None)
        if m is not None:
            kalan.remove(m)
            sonuc.append((ad, m.kok))
        elif a in kendi:
            sonuc.append((ad, ayar.kod_kok))
        else:
            duz = not re.search(r'[\\/:]', ad) and ad not in (".", "..")
            sonuc.append((ad, koku / ad if duz else None))
    gorulen = {k.resolve() for _, k in sonuc if k is not None}
    sonuc += [(m.ad, m.kok) for m in kalan if m.kok.resolve() not in gorulen]
    return sonuc


_BASLIK = re.compile(r"(#{1,6})(\s+.*)")


def _bolum(metin: str, baslik: str) -> tuple[int, list[str]] | None:
    """`baslik` adlı ilk başlığın düzeyi ve bölüm satırları (başlık dahil, eş ya da üst düzey başlığa kadar)."""
    satirlar = metin.splitlines()
    kod, bas, duzey = False, -1, 0
    for i, satir in enumerate(satirlar):
        if satir.lstrip().startswith(("```", "~~~")):
            kod = not kod
            continue
        m = None if kod else _BASLIK.fullmatch(satir)
        if m is None:
            continue
        if bas < 0:
            if sade(m.group(2).strip()) == sade(baslik):
                bas, duzey = i, len(m.group(1))
        elif len(m.group(1)) <= duzey:
            return duzey, satirlar[bas:i]
    return (duzey, satirlar[bas:]) if bas >= 0 else None


def _kaydir(satirlar: list[str], fark: int) -> list[str]:
    """Kod bloğu dışındaki başlıkların düzeyini `fark` kadar azaltır (en az 1)."""
    cikti, kod = [], False
    for satir in satirlar:
        if satir.lstrip().startswith(("```", "~~~")):
            kod = not kod
        m = None if kod else _BASLIK.fullmatch(satir)
        cikti.append("#" * max(1, len(m.group(1)) - fark) + m.group(2) if m else satir)
    return cikti


def _kirp(satirlar: list[str]) -> list[str]:
    s = [x.rstrip() for x in satirlar]
    while s and not s[-1]:
        s.pop()
    return s


def kopya_karsilastir(genel: str, ust: str) -> tuple[str, int, int] | None:
    """Üst CLAUDE.md metnini genel beyinle karşılaştırır: (durum, fark, ilk) ya da ilişki yoksa None."""
    if any(re.fullmatch(r"\s*@\S*GENEL\.md\s*", x) for x in ust.splitlines()):
        return "içe aktarma", 0, 0
    g = _kirp(genel.splitlines())
    while g and not _BASLIK.fullmatch(g[0]):
        g.pop(0)  # başlıktan önceki boş satır
    if not g:
        return None
    gm = _BASLIK.fullmatch(g[0])
    bolum = None if gm is None else _bolum(ust, gm.group(2).strip())
    if gm is None or bolum is None:
        return None
    duzey, satirlar = bolum
    k = _kirp(_kaydir(satirlar, duzey - len(gm.group(1))))
    if k == g:
        return "eş", 0, 0
    fark, ilk = 0, 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=g, b=k, autojunk=False).get_opcodes():
        if op != "equal":
            fark += (i2 - i1) + (j2 - j1)
            ilk = ilk or i1 + 1
    return "ayrışmış", fark, ilk


def genel_kopyalar(ayar: Ayar) -> tuple[GenelKopya, ...]:
    """Depo kökünün üst klasörlerindeki CLAUDE.md'leri genel beyinle karşılaştırır. GENEL.md yoksa boş. Salt okur."""
    kod = ayar.kod_kok.resolve()
    try:
        genel = (kod / GENEL).read_text(encoding="utf-8-sig")
    except OSError:
        return ()
    sonuc: list[GenelKopya] = []
    for ust in ayar.kok.resolve().parents:
        yol = ust / "CLAUDE.md"
        try:
            metin = yol.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        k = kopya_karsilastir(genel, metin)
        if k is not None:
            try:
                goreli = Path(os.path.relpath(yol, kod)).as_posix()
            except ValueError:  # başka sürücü: yol yerine yalnız ad
                goreli = yol.name
            sonuc.append(GenelKopya(goreli, *k))
    return tuple(sonuc)


def denetle(ayar: Ayar) -> BeyinRaporu:
    """Kayıtlı her projenin beynini ve gömülü genel beyin kopyalarını raporlar. Salt okur."""
    kat = katalog.projeler(ayar.harita / "eko")
    hatalar = list(kat.hatalar)
    try:
        motor = motorlar(ayar)
    except YhHata as e:
        motor = []
        hatalar.append(str(e))
    hedefler = _hedefler(ayar, [p.ad for p in kat.projeler], motor)
    return BeyinRaporu(
        tuple(_denetle_bir(ad, kok) for ad, kok in hedefler), tuple(hatalar), genel_kopyalar(ayar)
    )
