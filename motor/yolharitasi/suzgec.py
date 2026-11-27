"""Soru süzgeci ve karar hafızası (TASARIM §8.3): CEVAP | OTONOM | SOR."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import alan_yaz, kutu_degistir, not_yaz
from .bilgi import Karar, karar_yaz, kararlar
from .harita import Harita
from .hata import YhHata
from .metin import benzerlik, sade

BENZERLIK_ESIGI = 0.5


@dataclass
class Sonuc:
    karar: str  # CEVAP | OTONOM | SOR
    metin: str
    kaynak: str = ""
    secenekler: list[str] = field(default_factory=list)
    oneri: str = ""


def _her_zaman_sor(ayar: Ayar, soru: str, tur: str) -> str | None:
    s = sade(soru)
    for k in ayar.her_zaman_sor:
        if tur and sade(tur) == sade(k):
            return k
        if sade(k) in s:
            return k
    return None


def _kapsar(h: Harita, k: Karar, dugum: str) -> bool:
    if k.kapsam in ("proje", "hepsi"):
        return True
    if not dugum or not k.dugum:
        return False
    if k.kapsam == "madde":
        return k.dugum == dugum
    a, b = h.maddeler.get(k.dugum), h.maddeler.get(dugum)
    return a is not None and b is not None and a.alan is b.alan


def onceki_karar(ayar: Ayar, h: Harita, soru: str, dugum: str = "", konu: str = "") -> Karar | None:
    en: tuple[float, Karar | None] = (0.0, None)
    for k in kararlar(ayar):
        if not _kapsar(h, k, dugum):
            continue
        # "fikir" konu değil kategori: her fikir sorusu aynı konuya düşmesin, yalnız soru benzerliği
        ayni_konu = konu and konu != "fikir" and k.konu and sade(konu) == sade(k.konu)
        puan = 1.0 if ayni_konu else benzerlik(soru, k.soru)
        if puan >= BENZERLIK_ESIGI and puan > en[0]:
            en = (puan, k)
    return en[1]


def suz(
    ayar: Ayar,
    soru: str,
    dugum: str = "",
    secenekler: list[str] | None = None,
    oneri: str = "",
    tur: str = "",
    konu: str = "",
    geri_donussuz: bool = False,
) -> Sonuc:
    """Claude kişiye sormadan önce çağırır. SOR ise madde [?] olur, iş başka maddeyle sürer."""
    secenekler = [s.strip() for s in (secenekler or []) if s.strip()]
    if len(secenekler) > 3:
        raise YhHata("en çok 3 seçenek (önerilen önde)")
    if oneri and secenekler and oneri not in secenekler:
        raise YhHata("öneri seçeneklerden biri olmalı")
    if oneri and secenekler and secenekler[0] != oneri:
        secenekler.remove(oneri)
        secenekler.insert(0, oneri)
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m = h.madde(dugum) if dugum else None
        kimlik = m.id if m else ""
        zorunlu = _her_zaman_sor(ayar, soru, tur)
        if zorunlu is None and not geri_donussuz:
            k = onceki_karar(ayar, h, soru, kimlik, konu)
            if k is not None:
                olay.yaz(ayar.durum_dizini, "suzgec", sonuc="CEVAP", id=kimlik or None, karar=k.id)
                return Sonuc("CEVAP", k.cevap, kaynak=f"{k.id} ({k.tarih})")
            if tur and tur in ayar.otonom_kapsam:
                secim = oneri or (secenekler[0] if secenekler else "")
                if not secim:
                    raise YhHata("otonom karar için --oneri ya da seçenek gerekli")
                kk = karar_yaz(
                    ayar,
                    soru,
                    secim,
                    "madde" if kimlik else "proje",
                    kimlik,
                    konu,
                    "operator",
                    secenekler,
                    f"otonom kapsam: {tur}",
                )
                olay.yaz(ayar.durum_dizini, "operator_karari", id=kimlik or None, karar=kk.id, tur=tur)
                return Sonuc("OTONOM", secim, kaynak=kk.id)
        if m is None and konu == "fikir":
            # /yh-fikir: henüz madde yok; soru aynı turda kişiye sorulur, cevap `yh karar … --konu fikir` olur
            olay.yaz(ayar.durum_dizini, "soru", id=None, neden="fikir: maddesiz, aynı turda")
            return Sonuc("SOR", soru.strip(), secenekler=secenekler, oneri=oneri)
        if m is None:
            raise YhHata("kişiye sorulacak soru bir maddeye bağlanmalı: --dugum <ID> (fikir sorusu: --konu fikir)")
        if m.kutu == "x":
            raise YhHata(f"{m.kod} bitmiş; soru için yeni madde ya da sorun açın")
        satirlar = m.alan.satirlar
        kutu_degistir(satirlar, m, "?")
        not_yaz(m.alan.yol, satirlar)
        for ad, deger, coklu in [
            ("soru", soru.strip(), False),
            *(("secenek", s, True) for s in secenekler),
            *([("oneri", oneri, False)] if oneri else []),
        ]:
            mm = Harita.yukle(ayar).madde(m.id)
            alan_yaz(mm.alan.satirlar, mm, ad, deger, coklu)
            not_yaz(mm.alan.yol, mm.alan.satirlar)
        olay.yaz(ayar.durum_dizini, "soru", id=m.id, neden=f"her_zaman_sor: {zorunlu}" if zorunlu else "kapsam dışı")
        return Sonuc("SOR", soru.strip(), secenekler=secenekler, oneri=oneri)


def cevap(ayar: Ayar, kimlik: str, cevap_metni: str, kapsam: str = "madde", konu: str = "") -> dict[str, Any]:
    """Kişinin cevabı: karar notu olur, madde [?] -> [ ], açık `karar` sorunu kapanır."""
    from .islem import _sorun_kapat

    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m = h.madde(kimlik)
        if m.kutu != "?":
            raise YhHata(f"{m.kod} kişi kararı beklemiyor [{m.kutu}]")
        soru = m.deger("soru") or m.baslik
        konu = konu or str(m.deger("konu") or "")
        k = karar_yaz(ayar, soru, cevap_metni, kapsam, m.id, konu, "kisi", m.alanlar.get("secenek", []))
        # aynı soru başka maddelerde de bekliyorsa tek cevapla hepsi kapanır (MOT-AG-1d)
        ayni = [x.id for x in h.maddeler.values() if x.kutu == "?" and x.id != m.id and (x.deger("soru") or x.baslik) == soru]
        kapanan: list[str] = []
        for mid in [m.id, *ayni]:
            mm = Harita.yukle(ayar).madde(mid)
            alan_yaz(mm.alan.satirlar, mm, "karar", k.id)
            kutu_degistir(mm.alan.satirlar, mm, " ")
            not_yaz(mm.alan.yol, mm.alan.satirlar)
            h = Harita.yukle(ayar)
            for s in list(h.sorunlar.values()):
                if s.durum == "acik" and s.madde == mid and s.tur == "karar":
                    _sorun_kapat(ayar, h, s, f"karar {k.id}", "")
                    kapanan.append(s.id)
                    h = Harita.yukle(ayar)
        olay.yaz(ayar.durum_dizini, "cevap", id=m.id, karar=k.id, ayni=ayni or None)
        kodlar = [Harita.yukle(ayar).madde(i).kod for i in ayni]
        return {"karar": k.id, "madde": m.kod, "kapanan_sorun": kapanan, "ayni_soru": kodlar}
