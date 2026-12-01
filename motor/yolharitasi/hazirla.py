"""Kos hazırlığı (MOT-KOS-62, F-0042): açık sorunları kos teşhis sınıflarıyla sınıflar.
62a: hata / bağımlılık / büyük sınıfı, çözümü olmayan sorun → P0 çözüm maddesi. Çözüm maddesi zaten varsa
(sorunun `cozum` alanı, maddenin `sorun::` alanı ya da bekleyen istek) yenisi açılmaz; çalıştırma tekrarında aynı
sorun için ikinci madde olmaz. 62b: dış sorun (kurulum, hesap, kişinin işi; K-0203) madde açmaz, yeni teşhis ya da sorun
yazmaz; yalnız tek satır "senden bekleyen" olarak anılır, madde sorun kapanana kadar bekler.
Ders (62c) ve devret bağlaması (62d) ayrı maddelerdir."""

from __future__ import annotations

from dataclasses import dataclass

from . import istek, olay
from .ayar import Ayar
from .harita import Harita, Sorun

COZULEBILIR = ("hata", "bagimlilik", "buyuk")
_TUR_SINIF = {"hata": "hata"}  # sınıfı yazılmamış eski kayıtlar: sorun türünden


@dataclass
class Plan:
    sorun: str
    sinif: str
    madde: str
    yeni: bool  # False: var olan madde sorunun çözümü olarak bağlandı


def sinif_of(s: Sorun) -> str:
    return s.sinif or _TUR_SINIF.get(s.tur, "")


def _var_olan(ayar: Ayar, h: Harita, s: Sorun) -> str | None:
    """Sorun için zaten açık bir çözüm yolu var mı: maddenin `sorun::` alanı ya da bekleyen istek."""
    for m in h.maddeler.values():
        if s.id in m.alanlar.get("sorun", []) and m.id != s.madde and not h.bitmis(m.id) and m.alanlar.get("oncelik"):
            return m.id
    for i in istek.liste(ayar):
        if i.durum != "çözüldü" and i.hedef.strip().upper() == s.id:
            return i.madde or "istek"
    return None


def sorunlari_planla(ayar: Ayar, uygula: bool = True) -> list[Plan]:
    """Açık, çözümsüz, sınıfı hata / bağımlılık / büyük sorunlar için P0 çözüm maddesi açar (uygula=False: yalnız liste)."""
    from . import islem

    sonuc: list[Plan] = []
    h = Harita.yukle(ayar)
    for s in istek.cozumsuz(h):
        sinif = sinif_of(s)
        if sinif not in COZULEBILIR:
            continue
        m = h.maddeler.get(s.madde)
        if m is None:
            continue
        var = _var_olan(ayar, h, s)
        if var is not None:
            if uygula and var in h.maddeler:
                islem._on_ayarla(s.yol, "cozum", var)
            sonuc.append(Plan(s.id, sinif, var, False))
            continue
        if not uygula:
            sonuc.append(Plan(s.id, sinif, "", True))
            continue
        alanlar = {"oncelik": "P0", "sorun": s.id, "kaynak": f"sorun {s.id}", "sade": "Açık sorun için çözüm yapılır."}
        baslik = f"Çözüm: {s.baslik}"[:120]
        kimlik = islem.ekle(ayar, m.alan.kod, baslik, bulundu=m.id, alanlar=alanlar)
        if s.tur != "hata" and not h.bitmis(m.id):
            islem._bagimli(ayar, m.id, kimlik)  # engel sorunu: madde çözüm bitince açılır
        islem._on_ayarla(s.yol, "cozum", kimlik)
        olay.yaz(ayar.durum_dizini, "sorun_planla", sorun=s.id, sinif=sinif, madde=kimlik)
        sonuc.append(Plan(s.id, sinif, kimlik, True))
        h = Harita.yukle(ayar)
    return sonuc


def dis_bekleyenler(ayar: Ayar) -> list[Sorun]:
    """Açık dış sorunlar (K-0203): kişiden bekleyenler. Yalnız okur; madde ve sorun açmaz. Aynı madde + aynı başlık bir kez."""
    h = Harita.yukle(ayar)
    gorulen: set[tuple[str, str]] = set()
    sonuc: list[Sorun] = []
    for _, s in sorted(h.sorunlar.items()):
        if s.durum != "acik" or (sinif_of(s) != "dis" and s.tur != "dis"):
            continue
        anahtar = (s.madde, s.baslik.strip().casefold())
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        sonuc.append(s)
    return sonuc


def dis_satiri(ayar: Ayar) -> str:
    """Tek satır hatırlatma; bekleyen dış sorun yoksa boş."""
    d = dis_bekleyenler(ayar)
    if not d:
        return ""
    ilk = "; ".join(f"{s.id} {s.baslik}" for s in d[:2]) + (f" (+{len(d) - 2})" if len(d) > 2 else "")
    return f"senden bekleyen: {ilk} · madde bekler, yeni sorun açılmaz"


def metin(planlar: list[Plan]) -> str:
    if not planlar:
        return "sorun planı: çözülecek sorun yok"
    st = [f"sorun planı: {len(planlar)} sorun"]
    for p in planlar:
        st.append(f"- {p.sorun} ({p.sinif}) → {p.madde or 'yeni P0 madde'}{'' if p.yeni else ' (var olan)'}")
    return "\n".join(st)
