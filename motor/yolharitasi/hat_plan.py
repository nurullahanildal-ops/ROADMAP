"""Başlangıç hattı `planlar` aşaması (F-0031, MOT-BAS-40b): faktör planları tek turda onaylanır, onay imzayla kaydedilir.

Akış: `ekle <faktör> | ekle --sablon` (aşamanın çocuğu, `faktor::`) · `taslak [<faktör>]` (`planlar/<faktör>.md`, ortak bölüm
başlıklarıyla; Claude benzer kartı ve kararlarla doldurur) · `gec <faktör> --neden` (bu projede gereksiz) · `sor` (bütün planlar
tek soruda kişiye; aşamaya `imza::`) · `uygula` (onaylıysa her plan dosyasına `imza:` + `onay:`, maddeler kanıtla kapanır,
geçilenler iptal, aşama kendiliğinden). Onaydan sonra plan gövdesi değişirse aşama onayı da plan onayı da geçmez.
"""

from __future__ import annotations

import hashlib
from typing import Any

from . import faktor
from .ayar import Ayar
from .bicim import BITMIS
from .harita import Harita
from .hata import YhHata
from .islem import ekle


def _asama(h: Harita) -> Any:
    from .hat import _asama as hat_asamasi

    m = hat_asamasi(h, "planlar")
    if m is None:
        raise YhHata("açık `planlar` aşaması yok (yh hat durum)")
    return m


def _cocuklar(h: Harita, asama: Any, acik: bool = True) -> list[Any]:
    return [c for c in asama.cocuklar if c.deger("faktor") and (not acik or h.etkin(c) not in BITMIS)]


def _cocuk(h: Harita, asama: Any, kod: str) -> Any:
    return next((c for c in _cocuklar(h, asama) if c.deger("faktor") == kod), None)


def _tanim(ayar: Ayar, kod: str) -> faktor.Tanim:
    t = faktor.tanim(ayar, kod.strip().lower())
    if t is None:
        raise YhHata(f"faktör yok: {kod} (tablo: {', '.join(faktor.kodlar(ayar))})")
    return t


def _dolu(ayar: Ayar, kod: str) -> list[str]:
    """Planın dolu, kaynak olabilecek bölümleri (`Açık sorular` sayılmaz)."""
    return [b.baslik for b in faktor.bolumler(ayar, kod) if b.baslik.casefold() not in faktor.BAGLANMAZ]


def _goreli(ayar: Ayar, kod: str) -> str:
    return faktor.plan_yolu(ayar, kod).relative_to(ayar.kok).as_posix()


def ekle_faktor(ayar: Ayar, kod: str) -> str:
    """Faktör planı maddesi açar (`faktor::`). Aynı faktör açıksa ya da tabloda yoksa hata."""
    t = _tanim(ayar, kod)
    h = Harita.yukle(ayar)
    asama = _asama(h)
    if _cocuk(h, asama, t.kod) is not None:
        raise YhHata(f"faktör zaten açık: {t.kod} (yh hat planlar)")
    kimlik = ekle(ayar, None, f"Faktör planı: {t.baslik}", ust=asama.id, alanlar={"faktor": t.kod})
    return str(Harita.yukle(ayar).madde(kimlik).kod)


def ekle_sablondan(ayar: Ayar) -> list[str]:
    """Tablodaki faktörlerden açık maddesi olmayanları ekler."""
    h = Harita.yukle(ayar)
    var = {c.deger("faktor") for c in _cocuklar(h, _asama(h))}
    return [ekle_faktor(ayar, k) for k in faktor.kodlar(ayar) if k not in var]


def gec(ayar: Ayar, kod: str, neden: str) -> str:
    """Faktör bu projede gereksiz: `gec::` nedenli madde (varsa var olana yazılır); `uygula` iptal eder."""
    from . import olay
    from .bicim import alan_yaz, not_yaz

    if not neden.strip():
        raise YhHata("geç: --neden gerekli")
    t = _tanim(ayar, kod)
    h = Harita.yukle(ayar)
    asama = _asama(h)
    c = _cocuk(h, asama, t.kod)
    if c is None:
        kimlik = ekle(ayar, None, f"Faktör planı: {t.baslik} (gerekmez)", ust=asama.id, alanlar={"faktor": t.kod})
    else:
        kimlik = c.id
    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(kimlik)
        alan_yaz(mm.alan.satirlar, mm, "gec", neden.strip())
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{Harita.yukle(ayar).madde(kimlik).kod} {t.kod} geçilecek: {neden.strip()} (yh hat planlar uygula)"


def taslak(ayar: Ayar, kod: str = "") -> str:
    """Açık (geçilmeyen) faktör maddelerinin plan dosyasını ortak bölüm başlıklarıyla yazar; var olanın üstüne yazmaz."""
    h = Harita.yukle(ayar)
    asama = _asama(h)
    hedef = [c for c in _cocuklar(h, asama) if not c.deger("gec")]
    if kod:
        t = _tanim(ayar, kod)
        hedef = [c for c in hedef if c.deger("faktor") == t.kod]
        if not hedef:
            raise YhHata(f"{t.kod} için açık plan maddesi yok: yh hat planlar ekle {t.kod}")
    if not hedef:
        raise YhHata("plan maddesi yok: yh hat planlar ekle --sablon (ya da ekle <faktör>)")
    satirlar = []
    for c in hedef:
        f = str(c.deger("faktor"))
        _, yazildi = faktor.taslak_yaz(ayar, f, str(c.id))
        satirlar.append(f"  {f}: {_goreli(ayar, f)} ({'taslak yazıldı' if yazildi else 'var, dokunulmadı'})")
    return "\n".join(
        [f"{asama.kod} planlar taslak · {len(hedef)} plan", *satirlar]
        + ["doldur: bölümleri amaç, benzer kartı, kararlar ve dallardan yaz; boş bölüm kaynak olmaz · sonra yh hat planlar sor"]
    )


def _eksik(ayar: Ayar, h: Harita, asama: Any) -> list[str]:
    var = {c.deger("faktor") for c in _cocuklar(h, asama, acik=False)}
    return [k for k in faktor.kodlar(ayar) if k not in var]


def imza(ayar: Ayar, h: Harita, asama: Any) -> str:
    """Planlanan faktörlerin gövde imzaları + geçilenler: onaydan sonra biri değişirse onay geçmez."""
    parca = []
    for c in sorted(_cocuklar(h, asama), key=lambda x: str(x.deger("faktor"))):
        f = str(c.deger("faktor"))
        if c.deger("gec"):
            parca.append(f"gec\t{f}\t{c.deger('gec')}")
            continue
        yol = faktor.plan_yolu(ayar, f)
        if not yol.is_file():
            raise YhHata(f"plan dosyası yok: {_goreli(ayar, f)} (yh hat planlar taslak)")
        parca.append(f"{f}\t{faktor.govde_imzasi(yol.read_text(encoding='utf-8'))}")
    return hashlib.sha256("\n".join(parca).encode("utf-8")).hexdigest()[:12]


def onay(ayar: Ayar, h: Harita, asama: Any) -> tuple[str, str]:
    from .hat import _imzali_onay

    return _imzali_onay(ayar, asama, lambda: imza(ayar, h, asama))


SONRAKI = {
    "yok": "sıradaki: yh hat planlar sor (bütün planlar tek soruda kişiye)",
    "bekliyor": 'kişi onayı bekliyor (yh sor bekleyen_sorular); cevap: yh cevap <aşama> "onayla" | "<değişiklik>"',
    "degisti": "plan ya da geçilen faktör onaydan sonra değişti: yh hat planlar sor (yeniden)",
    "red": "kişi değişiklik istedi: planı düzelt (ya da gec), sonra yh hat planlar sor",
    "onay": "onaylı: yh hat planlar uygula (planlara imza yazılır, aşama kapanır)",
}


def liste(ayar: Ayar) -> str:
    h = Harita.yukle(ayar)
    asama = _asama(h)
    cocuklar = _cocuklar(h, asama, acik=False)
    durum, kid = onay(ayar, h, asama)
    satirlar = [f"{asama.kod} planlar · {len(cocuklar)} faktör · onay: {durum}{f' ({kid})' if kid else ''}"]
    for c in cocuklar:
        f = str(c.deger("faktor"))
        e = h.etkin(c)
        kutu = e if e in BITMIS else c.kutu
        if c.deger("gec"):
            satirlar.append(f"  [{kutu}] {c.kod} {f}: geçilecek · {c.deger('gec')}")
            continue
        pd = faktor.durum(ayar, f)
        if pd == "yok":
            satirlar.append(f"  [{kutu}] {c.kod} {f}: dosya yok (yh hat planlar taslak {f})")
            continue
        dolu = _dolu(ayar, f)
        bolum = f"{len(dolu)} dolu bölüm ({', '.join(dolu)})" if dolu else "bölümler boş"
        satirlar.append(f"  [{kutu}] {c.kod} {f}: {_goreli(ayar, f)} · plan {pd} · {bolum}")
    eksik = _eksik(ayar, h, asama)
    if eksik:
        satirlar.append(f"faktör eksik: {', '.join(eksik)} · yh hat planlar ekle <faktör> | ekle --sablon | gec <faktör> --neden")
    elif cocuklar:
        satirlar.append(SONRAKI[durum])
    return "\n".join(satirlar)


def sor(ayar: Ayar) -> str:
    """Bütün faktör planları tek soruda kişiye (her zaman kişiye: plan karardır); imza aşamaya yazılır."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    h = Harita.yukle(ayar)
    asama = _asama(h)
    if asama.kutu == "?":
        raise YhHata(f"{asama.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    eksik = _eksik(ayar, h, asama)
    if eksik:
        raise YhHata(f"faktör eksik: {', '.join(eksik)} (yh hat planlar ekle | gec)")
    cocuklar = _cocuklar(h, asama)
    plan = [c for c in cocuklar if not c.deger("gec")]
    gecilen = [c for c in cocuklar if c.deger("gec")]
    if not plan:
        raise YhHata("onaylanacak plan yok (hepsi geçilecek): yh hat planlar uygula")
    ozet = []
    for c in plan:
        f = str(c.deger("faktor"))
        if faktor.durum(ayar, f) == "yok":
            raise YhHata(f"plan dosyası yok: {f} (yh hat planlar taslak)")
        dolu = _dolu(ayar, f)
        if not dolu:
            raise YhHata(f"plan boş: {_goreli(ayar, f)} (en az bir bölüm doldur)")
        ozet.append(f"{f} ({', '.join(dolu)})")
    gec_metni = f"; geçilen: {', '.join(str(c.deger('faktor')) for c in gecilen)}" if gecilen else ""
    yer = faktor.klasor(ayar).relative_to(ayar.kok).as_posix()
    sonuc = suz(
        ayar,
        f"Faktör planları onaylansın mı: {'; '.join(ozet)}{gec_metni} (dosyalar {yer}/)?",
        str(asama.kod),
        ["onayla", "değiştir"],
        "onayla",
        tur="plan",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        hh = Harita.yukle(ayar)
        mm = hh.madde(asama.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", imza(ayar, hh, mm))
        if sonuc.karar == "OTONOM":
            alan_yaz(mm.alan.satirlar, mm, "karar", sonuc.kaynak)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{asama.kod} [?] onay sorusu kişiye: {len(plan)} plan{f', {len(gecilen)} geçilen' if gecilen else ''}"


def uygula(ayar: Ayar) -> str:
    """Onaylıysa her plan dosyasına `imza:` + `onay:` yazar, maddesini kanıtla kapatır; geçilenler iptal; aşama kendiliğinden.
    Bütün faktörler geçildiyse onay gerekmez (kararlar `gec` gibi)."""
    from .hat import _onay_kaynagi
    from .islem import bitti, iptal

    h = Harita.yukle(ayar)
    asama = _asama(h)
    eksik = _eksik(ayar, h, asama)
    if eksik:
        raise YhHata(f"faktör eksik: {', '.join(eksik)} (yh hat planlar ekle | gec)")
    cocuklar = _cocuklar(h, asama)
    plan = [c for c in cocuklar if not c.deger("gec")]
    gecilen = [c for c in cocuklar if c.deger("gec")]
    if not cocuklar:
        raise YhHata("plan maddesi yok: yh hat planlar ekle --sablon")
    kid = ""
    if plan:
        durum, kid = onay(ayar, h, asama)
        if durum != "onay":
            raise YhHata(f"planlar onaylı değil ({durum}): yh hat planlar")
    for c in gecilen:
        iptal(ayar, c.id, f"geçildi: {c.deger('gec')}")
    imzalar = []
    for c in plan:
        f = str(c.deger("faktor"))
        im = faktor.imza_yaz(ayar, f, kid)
        # imza kanıta yazılmaz: 12 haneli onaltılık değer commit sanılır (kanıt denetimi); dosyanın ön bilgisinde durur
        bitti(ayar, c.id, f"{_onay_kaynagi(ayar, kid)}: onay {kid} · dosya: {_goreli(ayar, f)} (imzalı)")
        imzalar.append(f"{f} {im}")
    ne = f"{len(plan)} plan imzalandı ({', '.join(imzalar)})" if plan else "plan yok"
    son = "aşama kapandı" if plan else "aşama geçildi (plan yok)"
    return f"{asama.kod} planlar: {ne}, {len(gecilen)} geçildi; {son} (yh hat durum)"
