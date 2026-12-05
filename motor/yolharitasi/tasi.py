"""Taşıma çekirdeği (F-0063, MOT-DZN-1a): madde ya da dalı kaynaktan keser, hedef alanda yeni kimlikle yazar.

Kaynakta her taşınan maddenin yerinde yönlendirme satırı kalır: `[-]` ve `tasindi:: <proje>:<yeni kod>` (K-0289). Eski
kimlik çözülmeye devam eder, numarası yeniden kullanılmaz. Dalın kendi içindeki `dependsOn` bağları yeni kimliklere
yazılır. Dışarıdan gelen bağlar henüz yeniden yazılmaz (MOT-DZN-1b): açık bir madde ya da açık sorun dala bağlıysa
taşıma reddedilir, hiçbir şey yazılmaz.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from . import islem, olay
from .ayar import Ayar
from .bicim import (
    ALAN_SATIRI_RE,
    BAGIMLI_RE,
    BITMIS,
    BLOK_RE,
    GOREV_RE,
    KIMLIK_RE,
    Madde,
    Not,
    girinti_olc,
    kutu_degistir,
    not_yaz,
)
from .harita import Harita
from .hata import YhHata

_NUMARA = re.compile(r"\*\*[0-9][0-9a-z-]*\*\*\s*")


@dataclass
class Tasima:
    eslesme: dict[str, str]  # eski kimlik -> yeni kimlik
    satirlar: list[str]  # insan için: ne oldu / ne olacak
    hedef: Not  # dalın yazıldığı not (dolu alanda devam notu)


def yonlendirme_mi(m: Madde) -> bool:
    """Taşınmış maddenin kaynakta kalan satırı. `tasindi::` değerinde `:` yoksa eski alan işaretidir (`yh yeniden`)."""
    return m.kutu == "-" and ":" in (m.deger("tasindi") or "")


def _hedef_alani(ayar: Ayar, hedef: str) -> str:
    proje, ayrac, alan = hedef.strip().rpartition(":")
    if ayrac and proje.strip().casefold() not in {ayar.ad.casefold(), ayar.kod.casefold()}:
        raise YhHata(f"projeler arası taşıma henüz yok (MOT-DZN-2): {proje.strip()}")
    if not alan.strip():
        raise YhHata("--hedef [proje:]ALAN gerekli")
    return alan.strip()


def _dal(m: Madde) -> list[Madde]:
    """Madde ve altı (devam notundakiler dahil), ağaç sırasıyla. Daha önce taşınmış alt maddeler yerinde kalır."""
    sonuc = [m]
    for c in m.cocuklar:
        if not yonlendirme_mi(c):
            sonuc.extend(_dal(c))
    return sonuc


def _denetle(h: Harita, dal: list[Madde]) -> None:
    ids = {m.id for m in dal}
    for m in dal:
        if not m.id_satirda:
            raise YhHata(f"`[id:: …]` olmayan madde taşınamaz: {m.baslik[:40]} (yh dogrula)")
        if m.kutu == "/":
            raise YhHata(f"{m.kod} yapılıyor [/]: önce bitir ya da bırak")
    bagli = sorted(x.kod for x in h.maddeler.values() if x.id not in ids and h.etkin(x) not in BITMIS and ids & set(x.bagimli))
    if bagli:
        raise YhHata(f"dışarıdan bağlı açık madde var: {', '.join(bagli)} (bağ yeniden yazımı MOT-DZN-1b)")
    sorunlar = sorted(s.id for s in h.sorunlar.values() if s.durum == "acik" and (s.madde in ids or s.cozum in ids))
    if sorunlar:
        raise YhHata(f"dala bağlı açık sorun var: {', '.join(sorunlar)} (bağ yeniden yazımı MOT-DZN-1b)")


def _yeni_kimlikler(ayar: Ayar, h: Harita, hedef: Not, dal: list[Madde]) -> dict[str, Madde]:
    """Eski kimlik -> yeni numarasını ve kimliğini taşıyan kopya. Kök hedefte kök olur; alt numaralar sırayla verilir."""
    kullanilmis = islem.kullanilmis_kimlikler(ayar, h)
    onek = hedef.kod.lower() + "-"
    kok = dal[0]
    numara = islem.sonraki_numara(hedef, None, kullanilmis)
    yeni = {kok.id: replace(kok, id=onek + numara, numara=numara)}
    kullanilmis.add(onek + numara)
    sayac: dict[str, int] = {}
    for m in dal[1:]:
        assert m.ust is not None
        ust = yeni[m.ust.id]
        sira = sayac.get(ust.id, 0)
        while True:
            sira += 1
            numara = islem._numara(ust, sira)
            if onek + numara not in kullanilmis:
                break
        sayac[ust.id] = sira
        yeni[m.id] = replace(m, id=onek + numara, numara=numara)
        kullanilmis.add(onek + numara)
    return yeni


def _kendi_satirlari(m: Madde) -> list[int]:
    """Maddenin kendi notundaki satır numaraları; aynı nottaki alt maddelerin blokları hariç."""
    disarida: set[int] = set()
    for c in m.cocuklar:
        if c.alan is m.alan:
            disarida.update(range(c.satir, c.son_satir + 1))
    return [i for i in range(m.satir, m.son_satir + 1) if i not in disarida]


def _baslik_satiri(m: Madde, yeni: Madde, girinti: str, eslesme: dict[str, str]) -> str:
    g = GOREV_RE.match(m.alan.satirlar[m.satir])
    assert g is not None
    metin = g["metin"]
    numara = f"**{yeni.numara}** "
    metin = _NUMARA.sub(numara, metin, count=1) if m.numara else numara + metin
    metin = KIMLIK_RE.sub(f"[id:: {yeni.id}]", metin, count=1)
    bag = ", ".join(eslesme.get(d, d) for d in m.bagimli)
    metin = BAGIMLI_RE.sub(lambda _: f"[dependsOn:: {bag}]", metin, count=1)
    metin = BLOK_RE.sub("", " " + metin).strip()
    return f"{girinti}- [{m.kutu}] {metin} ^{yeni.id}"


def _hedef_blogu(dal: list[Madde], yeni: dict[str, Madde]) -> list[str]:
    eslesme = {eski: y.id for eski, y in yeni.items()}
    birim = "\t" if "\t" in "".join(m.girinti_ham for m in dal) else "  "
    derinlik: dict[str, int] = {}
    satirlar: list[str] = []
    for i, m in enumerate(dal):
        assert i == 0 or m.ust is not None
        derinlik[m.id] = 0 if i == 0 or m.ust is None else derinlik[m.ust.id] + 1
        girinti = birim * derinlik[m.id]
        satirlar.append(_baslik_satiri(m, yeni[m.id], girinti, eslesme))
        for j in _kendi_satirlari(m)[1:]:
            s = m.alan.satirlar[j]
            a = ALAN_SATIRI_RE.match(s)
            if a and a["ad"].lower() in ("ust", "tasindi"):
                continue  # yeni yerde üst bağı girintidir; eski alan işareti yeni kimlikte gereksiz
            if not s.strip():
                continue
            fazla = max(girinti_olc(s[: len(s) - len(s.lstrip())]) - m.girinti, 0)
            alt = birim if birim == "\t" and fazla else " " * fazla
            satirlar.append(girinti + alt + s.lstrip())
    return satirlar


def _yonlendirme_satirlari(m: Madde, proje: str, yeni_kod: str) -> list[str]:
    kopya = list(m.alan.satirlar)
    kutu_degistir(kopya, m, "-")
    bas = re.sub(r"\s*" + BAGIMLI_RE.pattern, "", kopya[m.satir])
    alt = m.girinti_ham + ("\t" if "\t" in m.girinti_ham else "  ")
    satirlar = [bas, f"{alt}- tasindi:: {proje}:{yeni_kod}"]
    if ust := m.deger("ust"):
        satirlar.append(f"{alt}- ust:: {ust}")  # devam notundaki yönlendirme satırı ağaçta kalsın
    return satirlar


def tasi(ayar: Ayar, kimlik: str, hedef: str, sim: bool = False) -> Tasima:
    """`kimlik` maddesini (altıyla) `hedef` alanına yeni kimlikle taşır. `sim`: hiçbir dosyaya yazmaz."""
    alan = _hedef_alani(ayar, hedef)
    if sim:
        return _tasi(ayar, kimlik, alan, yaz=False)
    with olay.Kilit(ayar.durum_dizini):
        sonuc = _tasi(ayar, kimlik, alan, yaz=True)
        islem._ustleri_kapat(ayar, next(iter(sonuc.eslesme)))
        return sonuc


def _tasi(ayar: Ayar, kimlik: str, alan: str, yaz: bool) -> Tasima:
    h = Harita.yukle(ayar)
    kok = h.madde(kimlik)
    n = h.alan_bul(alan)
    if not n.kod:
        raise YhHata(f"alan notunda kod yok: {n.yol.name}")
    if n.kod.lower() == kok.alan.kod.lower():
        raise YhHata(f"{kok.kod} zaten {n.kod} alanında")
    if yonlendirme_mi(kok):
        raise YhHata(f"{kok.kod} zaten taşınmış: {kok.deger('tasindi')}")
    dal = _dal(kok)
    _denetle(h, dal)
    yeni = _yeni_kimlikler(ayar, h, n, dal)
    blok = _hedef_blogu(dal, yeni)

    boyut = islem._bayt(n.satirlar) + islem._bayt(blok)
    if n.maddeler and boyut > islem.DEVAM_SINIRI:
        gerek = islem._bayt(blok)
        if yaz:
            n = islem._devam_notu(h, n, gerek)  # dolu not: dal devam notuna kök olarak gider (MOT-BAS-7)

    proje = ayar.ad
    kodlar = {m.id: n.kod.upper() + yeni[m.id].id[len(n.kod) :] for m in dal}
    metin = [f"{m.kod} -> {kodlar[m.id]} [{m.kutu}] {m.baslik}" for m in dal]
    metin.append(f"hedef: {n.kod} ({n.yol.name}); kaynakta {len(dal)} yönlendirme satırı kalır")
    sonuc = Tasima({m.id: yeni[m.id].id for m in dal}, metin, n)
    if not yaz:
        return sonuc

    # Kaynak değişiklikleri satır numaraları kaymadan önce hesaplanır; önce hedef yazılır (yarıda kalırsa kayıp olmaz).
    degisim: dict[int, tuple[Not, dict[int, list[str]]]] = {}
    for m in dal:
        _, satir_isi = degisim.setdefault(id(m.alan), (m.alan, {}))
        kendi = _kendi_satirlari(m)
        satir_isi[kendi[0]] = _yonlendirme_satirlari(m, proje, kodlar[m.id])
        for j in kendi[1:]:
            satir_isi[j] = []

    konum = islem._kok_sonu(n)
    n.satirlar[konum:konum] = blok
    not_yaz(n.yol, n.satirlar)
    for kaynak, satir_isi in degisim.values():
        for j in sorted(satir_isi, reverse=True):
            kaynak.satirlar[j : j + 1] = satir_isi[j]
        not_yaz(kaynak.yol, kaynak.satirlar)
    return sonuc
