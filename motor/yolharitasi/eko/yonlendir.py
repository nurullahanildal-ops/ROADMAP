"""EKO-VRZ-7c: proje yönlendirici (F-0090).

Cümlenin sözcük kökleri proje kayıtlarıyla (`<harita>/eko/*.toml` `[[proje]]`) ve hazır yeteneklerle eşleştirilir.
Tek aday öndeyse proje seçilir; eşitlikte ya da hiç eşleşme yoksa tek soru döner. Adı cümlede geçen proje öne
geçer. Salt okur; kararı ve dağıtımı çağıran (Varez, koordinatör) yapar.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from ..hata import YhHata
from ..metin import kokler, sade
from . import katalog, yetenek

# sadeleşmiş Türkçe ekler (çoğul, yapım, iyelik, hâl), sırayla; `kokler` 5 harften kısa kökü ekinden ayıramaz
_EK = re.compile(
    r"(?:lar|ler)?(?:li|lu|lik|luk|siz|suz|ci|cu)?(?:lar|ler)?(?:miz|muz|m|si|su)?"
    r"(?:nin|nun|in|un|yi|yu|ya|ye|de|da|te|ta|den|dan|ten|tan|yle|yla|le|la|i|u|e|a)?"
)


@dataclass(frozen=True)
class Aday:
    proje: str
    puan: int  # cümleden eşleşen kök sayısı
    yetenekler: tuple[str, ...] = ()  # cümleye uyan hazır yetenekler


@dataclass(frozen=True)
class Yonlendirme:
    proje: str = ""  # boşsa belirsiz: `soru` sorulur
    adaylar: tuple[Aday, ...] = ()  # eşleşen bütün projeler, puan sırasıyla
    soru: str = ""
    secenekler: tuple[str, ...] = ()
    hatalar: tuple[str, ...] = ()  # okunamayan proje kayıtları


def _kisa_kokler(cumle: str) -> set[str]:
    """Ekli sözcüğün 3-4 harfli olası kökleri (kutulu → kutu); 3 harfli kökte tek harfli ek sayılmaz."""
    adaylar = (
        s[:n]
        for s in re.findall(r"[a-z0-9]+", sade(cumle))
        for n in (3, 4)
        if len(s) - n >= 5 - n and _EK.fullmatch(s, n)
    )
    return kokler(" ".join(adaylar))


def yonlendir(dizin: Path, cumle: str) -> Yonlendirme:
    """`cumle` için aday projeler ve yetenekleri; `dizin` proje kaydı ve yetenek yayınının bulunduğu `eko` klasörü."""
    aranan = kokler(cumle)
    if not aranan:
        raise YhHata("cümlede aranacak sözcük yok")
    aranan |= _kisa_kokler(cumle)
    kat = katalog.projeler(dizin, gunluk=False)

    # harf duyarsız proje adı -> (görünen ad, eşleşen kökler, yetenekler)
    adlar: dict[str, str] = {}
    eslesen: dict[str, set[str]] = {}
    yetenekler: dict[str, list[str]] = {}
    anilan: set[str] = set()
    for p in kat.projeler:
        a = p.ad.casefold()
        adlar[a] = p.ad
        eslesen[a] = aranan & kokler(" ".join((p.ad, p.gorunen, p.tur, p.aciklama, *p.etiketler)))
        if any(k and k <= aranan for k in (kokler(p.ad), kokler(p.gorunen))):
            anilan.add(a)

    for kimlik in sorted({k["id"] for k in yetenek._hazirlar(dizin, "*@*.toml")}):
        kayit = yetenek.sec(dizin, kimlik)
        if kayit is None:  # yalnız ön sürümü var
            continue
        metin = [kayit.get(x, "") for x in ("id", "modul", "ozet")]
        ortak = aranan & kokler(" ".join([*metin, *kayit.get("girdi", []), *kayit.get("cikti", [])]))
        if not ortak:
            continue
        a = kayit["proje"].casefold()
        adlar.setdefault(a, kayit["proje"])
        eslesen.setdefault(a, set()).update(ortak)
        yetenekler.setdefault(a, []).append(kimlik)

    # her projede geçen kök (ortak şirket adı gibi) ayırt etmez
    if len(adlar) > 1:
        ortak_kok = set.intersection(*(eslesen[a] for a in adlar))
        eslesen = {a: k - ortak_kok for a, k in eslesen.items()}

    adaylar = tuple(
        sorted(
            (Aday(adlar[a], len(k), tuple(yetenekler.get(a, ()))) for a, k in eslesen.items() if k or a in anilan),
            key=lambda x: (x.proje.casefold() not in anilan, -x.puan, x.proje.casefold()),
        )
    )
    havuz = [x for x in adaylar if x.proje.casefold() in anilan] or list(adaylar)
    one = [x.proje for x in havuz if x.puan == max(y.puan for y in havuz)]
    if len(one) == 1:
        return Yonlendirme(one[0], adaylar, hatalar=kat.hatalar)
    secenekler = tuple(one or sorted(adlar.values(), key=str.casefold))
    if not secenekler:
        soru = "Kayıtlı proje yok; bu iş için hangi proje açılsın?"
    else:
        soru = f"Bu iş hangi projeye ait: {', '.join(secenekler)}?"
    return Yonlendirme("", adaylar, soru, secenekler, kat.hatalar)
