"""EKO-VRZ-7b: üst iş DAG'ı (F-0090).

Şirket haritasındaki üst işin dalları proje haritalarında alt iş olarak açılır ve üste `alt::` ile bağlanır. İkinci
zamanlayıcı yok: aynı projedeki bağımlılık yh'nin `dependsOn`u olur; projeler arası bağımlılıkta alt iş `[!]` +
`bekle:: <proje>:<ID>` ile bekler ve `ilerlet` beklenen bitince açar. Bağımsız dallar her projenin kendi sırasında
aynı anda hazırdır. Yalnız şirket haritasının yanındaki proje haritalarına yazılır.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter

from .. import islem, olay
from ..ayar import Ayar, yukle
from ..bicim import alan_sil, alan_yaz, kutu_degistir, not_yaz
from ..harita import Harita
from ..hata import YhHata
from . import sirket

BEKLE = "bekle"


@dataclass(frozen=True)
class Dal:
    ad: str  # plan içi kısa ad
    proje: str
    alan: str
    baslik: str
    bagimli: tuple[str, ...] = ()  # öteki dalların adı


def _ayar(ayar: Ayar, proje: str) -> Ayar:
    return yukle(ayar.kok.parent / proje)


def _baslik(metin: str) -> str:
    return " ".join(metin.split())


def _sirala(plan: Sequence[Dal]) -> list[Dal]:
    dallar = {d.ad: d for d in plan}
    if not plan:
        raise YhHata("plan boş")
    if len(dallar) != len(plan):
        raise YhHata("plan: aynı adlı iki dal")
    if len({(d.proje, _baslik(d.baslik)) for d in plan}) != len(plan):
        raise YhHata("plan: aynı projede aynı başlıklı iki dal")
    for d in plan:
        yok = [b for b in d.bagimli if b not in dallar]
        if yok:
            raise YhHata(f"dal {d.ad}: bağımlı olduğu dal yok: {', '.join(yok)}")
    try:
        sira = TopologicalSorter({d.ad: d.bagimli for d in plan}).static_order()
        return [dallar[ad] for ad in sira]
    except CycleError as e:
        raise YhHata(f"plan döngülü: {' -> '.join(e.args[1])}") from e


def _denetle(ayar: Ayar, plan: Sequence[Dal]) -> None:
    """Yazmadan önce her dalın hedefi doğrulanır: yarım plan haritaya düşmez."""
    for d in plan:
        if not _baslik(d.baslik):
            raise YhHata(f"dal {d.ad}: başlık boş")
        sirket.coz(f"{d.proje}:X-1")  # proje adı tek klasör adı olmalı
        h = sirket._proje(ayar, d.proje)
        if not h.alan_bul(d.alan).kod:
            raise YhHata(f"dal {d.ad}: alan notunda kod yok: {d.alan}")


def _bagli(h: Harita, ust: str) -> list[sirket.Alt]:
    return list(sirket.baglar(h).altlar(h.madde(ust).id))


def _beklet(ayar: Ayar, kimlik: str, beklenen: list[sirket.Alt]) -> None:
    with olay.Kilit(ayar.durum_dizini):
        m = Harita.yukle(ayar).madde(kimlik)
        kutu_degistir(m.alan.satirlar, m, "!")
        alan_yaz(m.alan.satirlar, m, BEKLE, ", ".join(a.metin() for a in beklenen))
        not_yaz(m.alan.yol, m.alan.satirlar)


def ac(ayar: Ayar, ust: str, plan: Sequence[Dal]) -> dict[str, sirket.Alt]:
    """Dalları proje haritalarında açıp üst işe bağlar; dal adı -> alt iş döner.

    Üste zaten bağlı, aynı başlıklı alt iş yeniden açılmaz. Her yeni alt iş yalnız bu üste bağlanır (tek sahip).
    """
    if ayar.salt_okuma:
        raise YhHata("salt okunur ayar: DAG açılmaz")
    sirali = _sirala(plan)
    _denetle(ayar, sirali)
    var: dict[tuple[str, str], sirket.Alt] = {}
    for alt in _bagli(Harita.yukle(ayar), ust):
        var[(alt.proje, _baslik(sirket.hedef(ayar, alt).baslik))] = alt
    acilan: dict[str, sirket.Alt] = {}
    for d in sirali:
        eski = var.get((d.proje, _baslik(d.baslik)))
        if eski is not None:
            acilan[d.ad] = eski
            continue
        proje = _ayar(ayar, d.proje)
        onceki = [acilan[b] for b in d.bagimli]
        ici = [a.kimlik for a in onceki if a.proje == d.proje]
        disi = [a for a in onceki if a.proje != d.proje and sirket.hedef(ayar, a).kutu != "x"]
        kimlik = islem.ekle(proje, d.alan, d.baslik, bagimli=ici)
        if disi:
            _beklet(proje, kimlik, disi)
        acilan[d.ad] = sirket.Alt(d.proje, kimlik)
        sirket.bagla(ayar, ust, acilan[d.ad].metin())
    return acilan


def _beklenenler(deger: str) -> list[sirket.Alt]:
    """`bekle::` değeri bütünüyle alt iş bağıysa bağlar; kişi yazısıysa boş (o engele dokunulmaz)."""
    try:
        return [sirket.coz(p) for p in deger.split(",")]
    except YhHata:
        return []


def ilerlet(ayar: Ayar, ust: str) -> list[sirket.Alt]:
    """Beklediği alt işlerin hepsi biten dalları `[ ]` yapar; açılanları döner."""
    if ayar.salt_okuma:
        raise YhHata("salt okunur ayar: DAG ilerlemez")
    acilan: list[sirket.Alt] = []
    for alt in _bagli(Harita.yukle(ayar), ust):
        proje = _ayar(ayar, alt.proje)
        with olay.Kilit(proje.durum_dizini):
            m = Harita.yukle(proje).madde(alt.kimlik)
            beklenen = _beklenenler(m.deger(BEKLE) or "")
            if m.kutu != "!" or m.deger("sorun") or not beklenen:
                continue
            try:
                bitti = all(sirket.hedef(ayar, a).kutu == "x" for a in beklenen)
            except YhHata:
                continue  # beklenen iş okunamıyor: bekleme sürer
            if bitti:
                kutu_degistir(m.alan.satirlar, m, " ")
                alan_sil(m.alan.satirlar, m, BEKLE)
                not_yaz(m.alan.yol, m.alan.satirlar)
                acilan.append(alt)
    return acilan
