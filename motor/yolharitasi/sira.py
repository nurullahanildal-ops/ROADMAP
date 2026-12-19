"""Sıralama, kapılar ve imleç (TASARIM §5)."""

from __future__ import annotations

import contextlib
import fnmatch
import functools
import re
from collections.abc import Iterator
from contextvars import ContextVar
from pathlib import Path
from typing import Any

from . import evre, olay
from .bicim import BITMIS, Madde
from .harita import Harita
from .metin import sade

ONCELIK_ELLE = {"P2": 0, None: 1, "P3": 2}


_RET_ONEK = ("ret", "hayir", "olmaz", "bekle", "simdilik degil", "iptal")
_ELLE_IZ = ("acik izin", "gece yapilmaz")
# "ayrı oturum" ve araya en çok 3 kelime girmiş hali ("ayrı bir Claude oturumu", K-0346); noktalama aşılmaz
_ELLE_OTURUM = re.compile(r"\bayri(?:\s+[\w'’-]+){0,3}?\s+oturum")
# "koşu dışında, açık oturumda …" (MOT-KOS-130, K-0449); "koşu dışındaki …" nesne anlatır, sayılmaz
_ELLE_KOSU_DISI = re.compile(r"\bkosu(?:nun)?\s+disinda\b|\bacik\s+(?:[\w'’-]+\s+)?oturumda\b")
# "ben uygularım / kartı ben yaparım" (MOT-KOS-128e, K-0423): "ben" + en çok 2 kelime + birinci tekil iş fiili
_ELLE_BEN = re.compile(r"\bben(?:\s+[\w'’-]+){0,2}?\s+(?:uygula|yap|kos|kur|halled|calistir)(?!m[ae])\w*[iu]m\b")
# "elle oturuma izin veriyorum / elle oturumda yap" (S-0195, K-0811); "izin vermiyorum", "elle oturuma gerek yok" sayılmaz
_ELLE_ELLE = re.compile(r"\belle\s+oturum(?:da\b|a\s+izin\s+ver(?!m[aei]))")
# "kuyruktan çıkarılsın … birlikte yapılsın", "koşu durdurulup" (MOT-KOS-145, K-0869): iş koşu dururken elle yapılır
_ELLE_KUYRUK = re.compile(r"\bkosu\s+durdurulup\b|\bkuyruktan\s+cikar\w*[^.;]*?\bbirlikte\s+yap(?!m[ae])")
_ONAY_ONEK = re.compile(r"^\s*kisi\s+\d{4}-\d{2}-\d{2}(?:\s+panelden)?\s*:?\s*")


# Olumsuz sonuç bildiren cevap (MOT-KOS-40, MOT-KOS-125): "Düzende sorun var", "takıldı", "hata verdi" onay değildir
_OLUMSUZ_IZ = ("sorun var", "bozuk", "olmadi", "calismiyor", "takildi", "hata verdi", "hata aldi", "coktu")
_OLUMLU_ONEK = ("evet", "simdi yap", "tamam", "onay")


def onay_cevabi_mi(cevap: str) -> bool:
    """Kişi cevabı kapıyı açar mı: ret / hayır / olmaz / bekle / şimdilik değil / iptal ile başlayan cevap açmaz;
    "sorun var / bozuk / olmadı / çalışmıyor" diyen cevap da açmaz (evet / şimdi yap / tamam ile başlamıyorsa)."""
    s = sade(cevap).strip()
    if s.startswith(_RET_ONEK):
        return False
    return s.startswith(_OLUMLU_ONEK) or not any(iz in s for iz in _OLUMSUZ_IZ)


def elle_oturum_mu(metin: str) -> bool:
    """Cevap "ayrı oturumda açık izinle", "koşu dışında, açık oturumda" ya da "ben uygularım" gibi işi
    gözetimsiz sürücüden (kos) dışarıda tutuyor mu
    (S-0032, MOT-KOS-128e)."""
    s = sade(metin)
    desenler = (_ELLE_OTURUM, _ELLE_KOSU_DISI, _ELLE_BEN, _ELLE_ELLE, _ELLE_KUYRUK)
    return any(iz in s for iz in _ELLE_IZ) or any(k.search(s) for k in desenler)


def _onay_cevabi(v: str) -> str:
    return _ONAY_ONEK.sub("", sade(v), count=1)


def onayli(m: Madde) -> bool:
    """`onay::` dolu ve cevabı onay. `kişi <tarih>: bekle …` ya da `ret …` onay sayılmaz (kos kişi maddesini almasın)."""
    v = m.deger("onay")
    if not v or v == "havuz":
        return False
    return onay_cevabi_mi(_onay_cevabi(v))


def dis_eylem(m: Madde) -> bool:
    """`tur:: dis_eylem`: yayın, paylaşım, para, hesap, gönderim gibi dışa giden iş (F-0057). Kişi onayı (`onay::`) olmadan
    otomatik yürümez; kapı kişi sorusuna döner."""
    return sade(m.deger("tur") or "").strip().replace("-", "_").replace(" ", "_") == "dis_eylem"


def elle_oturum(m: Madde) -> bool:
    """Madde yalnız kişinin açık izin verdiği etkileşimli oturumda yapılır: `oturum:: elle` ya da onay cevabı
    "ayrı oturum / açık izin" diyor. Gözetimsiz sürücü onay olsa da almaz (S-0032)."""
    if sade(m.deger("oturum") or "").strip() == "elle":
        return True
    return elle_oturum_mu(m.deger("onay") or "")


def havuzda(h: Harita, m: Madde) -> bool:
    if m.alan.on_str("durum") == "havuz":
        return True
    return any(x.deger("onay") == "havuz" for x in [m, *h.atalar(m)])


def dosyalar(m: Madde) -> list[str]:
    sonuc: list[str] = []
    for v in m.alanlar.get("dosyalar", []):
        sonuc += [p.strip().strip("`").replace("\\", "/") for p in v.split(",") if p.strip()]
    return sonuc


def korunan_mu(yol: str, korunan: list[str]) -> bool:
    y = yol.lstrip("./")
    for k in korunan:
        kk = k.lstrip("./")
        if y == kk.rstrip("/") or y.startswith(kk.rstrip("/") + "/") or fnmatch.fnmatch(y, kk):
            return True
    return False


def kapi(h: Harita, m: Madde, otomatik: bool = False) -> str | None:
    """Güvenlik kapıları: kişi alanı, korunan yol, kişi kategorisi (otomatik sürücüde)."""
    if otomatik and elle_oturum(m):
        return "kapı: kişi (elle oturum)"
    if onayli(m):
        return son_kapisi(h, m)  # onay son evre kapısını açmaz (MOT-KOS-60a)
    kisi = m.deger("kisi")
    if kisi:
        return f"kapı: kişi ({kisi})"
    if dis_eylem(m):
        return "kapı: kişi (dış eylem, onay yok)"  # yürüyen koşu bunu `[?]` + kutu sorusuna çevirir (askiya_al)
    korunan = korunan_kapisi(h, m)
    if korunan:
        return korunan
    if otomatik and h.not_kategori_kodu(m.alan) in h.ayar.kisi_gereken:
        return "kapı: kişi kategorisi"
    return plan_kapisi(h, m)


def korunan_kapisi(h: Harita, m: Madde) -> str | None:
    """`dosyalar::` korunan yola dokunan madde `onay::` olmadan başlamaz / kapanmaz."""
    if onayli(m):
        return None
    korunan = [d for d in dosyalar(m) if korunan_mu(d, h.ayar.korunan)]
    return f"kapı: korunan yol ({korunan[0]})" if korunan else None


def plan_kapisi(h: Harita, m: Madde) -> str | None:
    """Plan kapıları: başlangıç hattının kod kapısı, faz (kilometre taşı) kapısı, son evre kapısı."""
    return kod_kapisi(h, m) or faz_kapisi(h, m) or son_kapisi(h, m)


def evre_degeri(h: Harita, m: Madde) -> str:
    """Maddenin evresi: kendi ya da üstlerinin `evre::` alanı, yoksa alan ön bilgisindeki `evre`; boş = ana evre. Şablonun
    son evre maddesi (`sonmadde::`, yayın, son güvenlik denetimi) her zaman `son`: `evre::` silinse ya da değişse de
    (MOT-KOS-60d)."""
    if m.deger("sonmadde"):
        return "son"
    for x in [m, *h.atalar(m)]:
        v = sade(str(x.deger("evre") or "")).strip()
        if v:
            return v
    on = sade(m.alan.on_str("evre")).strip()
    if on:
        return on
    kod = h.not_kategori_kodu(m.alan)
    return next((k.evre for k in h.ayar.kategoriler if k.kod == kod), "")


EVRE_SIRASI = {"temel": 0, "cekirdek": 1, "ana": 1, "yuzey": 2, "son": 3}


def son_evre_sonda(h: Harita, m: Madde) -> int:
    """Son evre (yayın gibi) maddesi onaylı ya da kişi cevaplı olsa da sıranın en sonunda durur: 1, öteki 0. Kişi cevabı,
    öncelik ve kritik yol bunun ardından gelir (kişi isteği 2026-11-29: yayın harita bitince)."""
    return 1 if evre_degeri(h, m) == "son" else 0


def evre_sirasi(h: Harita, m: Madde) -> int:
    """Evre sırası: temel 0, çekirdek (evresiz de) 1, yüzey 2, son 3."""
    return EVRE_SIRASI.get(evre_degeri(h, m), 1)


def son_kapisi(h: Harita, m: Madde) -> str | None:
    """Son evre kapısı (F-0028): `evre:: son` maddesi, son dışı açık yaprak varken sıraya girmez. `onay::` ya da kişi cevabı
    kapıyı açmaz (MOT-KOS-60a, F-0040); yalnız son `evre_acildi` olayı (evre `son`, `yh evre ac`) ya da proje bitişi açar;
    `yh evre kapat` olayı geri kapatır."""
    if evre_degeri(h, m) != "son":
        return None
    if evre.acik_mi(olay.oku(h.ayar.durum_dizini), "son"):
        return None
    acik = [
        x
        for x in h.maddeler.values()
        if x.yaprak and x.kutu not in ("-", "x") and not havuzda(h, x) and evre_degeri(h, x) != "son"
    ]
    return f"son evre: proje bitmedi ({len(acik)} açık)" if acik else None


def son_evre_bekleyenler(h: Harita) -> list[Madde]:
    """Yalnız son evre kapısı yüzünden bekleyen açık yapraklar (başka engeli olmayanlar)."""
    return [
        x
        for x in h.maddeler.values()
        if x.yaprak
        and x.kutu in " /"
        and evre_degeri(h, x) == "son"
        and son_kapisi(h, x)
        and bekleme_nedeni(h, x, kapilar=False) is None
    ]


def son_evre_aciklama(neden: str) -> str:
    """Kapı kısa nedenini kişiye düz Türkçe anlatır (`neden_bekliyor`, devir kartı)."""
    return f"{neden}. Son evre işleri proje bitince ya da kişi `yh evre ac son` deyince sıraya girer"


_FAZ_ESNEK: ContextVar[bool] = ContextVar("yh_faz_esnek", default=False)


@contextlib.contextmanager
def faz_esnek(acik: bool = True) -> Iterator[None]:
    """Boşta faz kapısı (kişi isteği 2026-12-11, "bekleme olmasın"): blok içinde faz kapısı sayılmaz; bağımlılık, kişi
    kapısı, son evre ve sahiplik kuralları aynen. Yalnız makinede alınabilir başka iş kalmayınca kullanılır."""
    onceki = _FAZ_ESNEK.set(acik)
    try:
        yield
    finally:
        _FAZ_ESNEK.reset(onceki)


def bosta_faz_acik(h: Harita) -> bool:
    """`[kos] bosta_faz_ac = true` (makine tablosu önce gelir): alınabilir iş kalmayınca sonraki fazdan iş alınır."""
    ozel = _makine_ayari(h).get("bosta_faz_ac")
    if isinstance(ozel, bool):
        return ozel
    return h.ayar.ham.get("kos", {}).get("bosta_faz_ac") is True


def _faz_esnek_suruyor(h: Harita, m: Madde) -> bool:
    """Boşta faz esnemesiyle başlatılan (`kos_faz_esnek`, yerel günlük) `[/]` madde bitene kadar kapıdan geçer."""
    if m.kutu != "/" or not bosta_faz_acik(h):
        return False
    return any(k.get("olay") == "kos_faz_esnek" and k.get("id") == m.id for k in olay.oku(h.ayar.durum_dizini))


def faz_kapisi(h: Harita, m: Madde) -> str | None:
    """Faz = kilometre taşı (K-0008): `kapi: sirali` kilometresinin maddesi, daha küçük `sira`lı kilometre bitmeden başlamaz.
    `faz_esnek` bloğunda ya da boşta esnemeyle başlamış `[/]` maddede kapı yok."""
    if _FAZ_ESNEK.get():
        return None
    km = h.kilometre(m)
    bilgi = h.kilometre_bilgi()
    sira, kapi_turu = bilgi.get(km, (None, "")) if km else (None, "")
    if sira is None or kapi_turu != "sirali":
        return None
    for ad, (s, _) in bilgi.items():
        if s is None or s >= sira:
            continue
        yap = [x for x in h.maddeler.values() if x.yaprak and x.kutu != "-" and not havuzda(h, x) and h.kilometre(x) == ad]
        acik = [x for x in yap if x.kutu != "x"]
        if acik:
            if _faz_esnek_suruyor(h, m):
                return None
            return f"faz kapısı: {ad} bitmedi ({len(yap) - len(acik)} / {len(yap)})"
    return None


def kapali_faz_hedefi(h: Harita, km: str) -> str | None:
    """`km` bitmiş bir fazsa ve ona yeni iş eklemek sonraki sıralı fazı yeniden kilitleyecekse (EKO-KSF-44): işin yazılacağı,
    şu an çalışılan faz (daha büyük `sira`lı, açık işi olan ilk kilometre). Öteki durumda None."""
    bilgi = h.kilometre_bilgi()
    sira = bilgi.get(km, (None, ""))[0]
    if sira is None:
        return None
    yapraklar = [(h.kilometre(x), x.kutu) for x in h.maddeler.values() if x.yaprak and x.kutu != "-" and not havuzda(h, x)]
    kendi = [kutu for ad, kutu in yapraklar if ad == km]
    if not kendi or any(kutu != "x" for kutu in kendi):
        return None
    acik = {ad for ad, kutu in yapraklar if kutu != "x"}
    sonraki = sorted((s, ad, kapi) for ad, (s, kapi) in bilgi.items() if s is not None and s > sira and ad in acik)
    if not any(kapi == "sirali" for _, _, kapi in sonraki):
        return None
    return sonraki[0][1]


def dal_listesi(k: Madde) -> list[str]:
    return [d.strip().upper() for d in (k.deger("dal") or "").split(",") if d.strip()]


def dalda_mi(h: Harita, m: Madde, dallar: list[str]) -> bool:
    """Dal = kategori kodu (UI) ya da alan kodu (UI-AJN); boş liste bütün proje."""
    if not dallar:
        return True
    kodlar = {h.not_kategori_kodu(m.alan).upper(), (m.alan.kod or "").upper()}
    return bool(kodlar & set(dallar))


def plan_dallari(h: Harita, k: Madde) -> list[str]:
    """Kapanmış kapının planladığı dallar (MOT-BAS-1p): aynı hattın `dallar` aşamasında onaylanan ana dallar + `maddeler`
    aşamasında onaylanan alt dal ağaçları; ikisi de yoksa kapının `dal::` listesi. Boş liste: plan bilinmiyor."""
    kodlar: list[str] = []
    for c in k.ust.cocuklar if k.ust is not None else []:
        alan = {"dallar": "anadal", "maddeler": "altdal"}.get(str(c.deger("asama") or ""), "")
        for x in c.cocuklar if alan else []:
            kod = str(x.deger(alan) or "").upper()
            if kod and h.etkin(x) == "x" and kod not in kodlar:
                kodlar.append(kod)
    return kodlar or dal_listesi(k)


_BASLANGIC_PLANI = "_sira_baslangic_plani"
_AKTIF_KOD_KAPILAR = "_sira_aktif_kod_kapilar"


def baslangic_plani(h: Harita) -> list[str]:
    """Kod başladıysa planlı dallar: bütün projenin (dalsız) hattı onayla kapandı ve planı biliniyor; sonuç kapanmış her
    hattın planı + hat alanları. Kod başlamadıysa, yalnız dal hatları kapandıysa (yarım proje, MOT-BAS-2h) ya da plan
    bilinmiyorsa boş: yeni dal kapısı uygulanmaz."""
    if _BASLANGIC_PLANI in vars(h):
        return list(vars(h)[_BASLANGIC_PLANI])
    kapanan = [k for k in h.maddeler.values() if k.deger("kapi") == "kod" and h.etkin(k) == "x"]
    if not any(not dal_listesi(k) and plan_dallari(h, k) for k in kapanan):
        vars(h)[_BASLANGIC_PLANI] = []
        return []
    plan: list[str] = []
    for k in kapanan:
        plan += [p for p in [*plan_dallari(h, k), (k.alan.kod or "").upper()] if p and p not in plan]
    vars(h)[_BASLANGIC_PLANI] = plan
    return list(plan)


def _aktif_kod_kapilar(h: Harita) -> list[tuple[Madde, list[str]]]:
    """Aktif (bitmemiş) `kapi:: kod` maddelerini (madde, dallar) listesi; harita başına önbellekli."""
    if _AKTIF_KOD_KAPILAR in vars(h):
        return vars(h)[_AKTIF_KOD_KAPILAR]  # type: ignore[no-any-return]
    sonuc: list[tuple[Madde, list[str]]] = [
        (k, dal_listesi(k)) for k in h.maddeler.values() if k.deger("kapi") == "kod" and h.etkin(k) not in BITMIS
    ]
    vars(h)[_AKTIF_KOD_KAPILAR] = sonuc
    return sonuc


_KRITIK = "_sira_yarim_kritik"


def yarim_kritik(h: Harita) -> str:
    """Yarım hatlı projede açık KRİTİK sorgu bulgusu metni; yoksa boş. Harita başına bir kez okunur (sıralama her maddede
    sorar)."""
    if _KRITIK not in vars(h):
        metin = ""
        if any(x.deger("hat") == "yarim" for x in h.maddeler.values()):
            from .sorgu import kritik_metni

            metin = kritik_metni(h.ayar)
        vars(h)[_KRITIK] = metin
    return str(vars(h)[_KRITIK])


def kod_kapisi(h: Harita, m: Madde) -> str | None:
    """Başlangıç hattı (hat.py): `kapi:: kod` bitmeden hat dışındaki madde başlamaz.

    Dal başına kapı (MOT-BAS-2h): `dal::` verilen kapı yalnız o kategori / alanlara uygulanır; planı tam dalda kod sürer,
    eksik dalda bekler. Birden çok hat olabilir; maddeyi kapsayan her açık kapı bekletir.

    Sonradan gelen ana dal (MOT-BAS-1p): kod başladıysa (`baslangic_plani`) ve maddenin alanı hiçbir hattın planında yoksa
    madde bekler: o dal için kısa hat (`yh hat kur --dal`) kurulup kapanana kadar o dalda kod yok.
    """
    if any(x.deger("hat") or x.deger("asama") for x in [m, *h.atalar(m)]):
        return None
    from .onaytur import bekleyen_tur

    tur = bekleyen_tur(h)  # yarım hat (MOT-BAS-26c): cevapsız onay turu kod kapısını kapalı tutar
    if tur is not None:
        return f"kod kapısı: onay turu cevapsız ({tur.kod})"
    if kritik := yarim_kritik(h):  # yarım hat (MOT-BAS-26d): açık KRİTİK sorgu bulgusu üstüne kod yazılmaz
        return f"kod kapısı: {kritik}"
    for k, dallar in _aktif_kod_kapilar(h):
        if not dalda_mi(h, m, dallar):
            continue
        yer = f"{', '.join(dallar)} dalı " if dallar else ""
        return f"kod kapısı: {yer}planı bitmedi ({k.kod})"
    kod = (m.alan.kod or "").upper()
    plan = baslangic_plani(h) if kod else []
    if plan and not dalda_mi(h, m, plan):
        return f"kod kapısı: yeni dal {kod} planı yok (yh hat kur --alan <KAT-ALAN> --dal {kod})"
    return None


def plansiz_dallar(h: Harita) -> list[str]:
    """Kod başladıktan sonra açılan, hiçbir hattın planında olmayan dallar (açık maddesi olan alan kodları, sırayla)."""
    kodlar: list[str] = []
    for m in h.maddeler.values():
        kod = (m.alan.kod or "").upper()
        if m.yaprak and kod not in kodlar and h.etkin(m) not in BITMIS and "yeni dal" in (kod_kapisi(h, m) or ""):
            kodlar.append(kod)
    return kodlar


@functools.lru_cache(maxsize=8)
def _makine_ad(kok: str) -> str:
    from .ekip import makine_adi

    return makine_adi(Path(kok))


def _makine_ayari(h: Harita) -> dict[str, Any]:
    """Bu makinenin `[kos.makine.<ad>]` tablosu; hiç makine tablosu yoksa git'e sorulmaz."""
    makineler = h.ayar.ham.get("kos", {}).get("makine", {})
    if not isinstance(makineler, dict) or not makineler:
        return {}
    ozel = makineler.get(_makine_ad(str(h.ayar.kok)), {})
    return ozel if isinstance(ozel, dict) else {}


_GENIS: ContextVar[bool] = ContextVar("yh_genis_kapsam", default=False)


@contextlib.contextmanager
def genis_kapsam(acik: bool = True) -> Iterator[None]:
    """Ödünç seçim (MOT-KOS-132): blok içinde `[kos] yalniz` sayılmaz; öbür kapılar ve sahiplik kuralları aynen."""
    onceki = _GENIS.set(acik)
    try:
        yield
    finally:
        _GENIS.reset(onceki)


def odunc_acik(h: Harita) -> bool:
    """`[kos.makine.<ad>] bosta_hepsi = true`: kapsamında alınabilir iş kalmayan makine bütün projeden iş alır."""
    return _makine_ayari(h).get("bosta_hepsi") is True and bool(kapsam(h))


def _odunc_suruyor(h: Harita, m: Madde) -> bool:
    """Bu makinenin ödünç başlattığı (`kos_odunc`, yerel günlük) `[/]` madde bitene kadar kapsam içi sayılır."""
    if m.kutu != "/" or not odunc_acik(h):
        return False
    return any(k.get("olay") == "kos_odunc" and k.get("id") == m.id for k in olay.oku(h.ayar.durum_dizini))


def kapsam(h: Harita) -> list[str]:
    """`[kos] yalniz`: koşunun yalnız alacağı kategori / alan kodları (kişi isteği 2026-12-05); boş = bütün proje.
    `[kos.makine.<ad>] yalniz` o makinede bunun yerine geçer (`git config yh.makine`; kişi isteği 2026-12-07: laptop
    EKO alanı boşalmadan Motor işi alsın). Makine tablosu yoksa git'e sorulmaz."""
    v = _makine_ayari(h).get("yalniz", h.ayar.ham.get("kos", {}).get("yalniz", []))
    v = [v] if isinstance(v, str) else v
    return [str(x).strip().upper() for x in v if str(x).strip()] if isinstance(v, list) else []


def kapsam_disi(h: Harita, m: Madde) -> str | None:
    """Koşu kapsamı dışındaki madde için neden. `bekliyor:` ile başlar: `[/]` kalmışsa sürücü onu bırakıp yeniden seçer."""
    if _GENIS.get():
        return None
    dallar = kapsam(h)
    if dalda_mi(h, m, dallar) or _odunc_suruyor(h, m):
        return None
    return f"bekliyor: kapsam dışı ([kos] yalniz = {', '.join(dallar)})"


def bekleme_nedeni(h: Harita, m: Madde, otomatik: bool = False, kapilar: bool = True) -> str | None:
    """Madde sıraya giremiyorsa nedeni; girebiliyorsa None. Otomatik seçimde `[kos] yalniz` dışı madde girmez."""
    if m.cocuklar:
        return "üst madde (yapraklar çalışılır)"
    if m.kutu not in " /":
        return f"durum [{m.kutu}]"
    if otomatik and (dis := kapsam_disi(h, m)):
        return dis
    if h.dongude(m.id):
        return "döngüde"
    for a in h.atalar(m):
        if a.kutu in "?!-":
            return f"üstü [{a.kutu}] {a.kod}"
    if havuzda(h, m):
        return "havuzda"
    from . import ic_onarim

    if ic_onarim.bekler(h, m):
        return ic_onarim.NEDEN
    for x in [m, *h.atalar(m)]:
        for d in x.bagimli:
            dm = h.maddeler.get(d)
            if dm is None:
                return f"bilinmeyen bağımlılık: {d}"
            if h.etkin(dm) not in BITMIS:
                return f"bekliyor: {dm.kod}"
    if m.id in _duraklatilanlar(h):
        # 2026-12-10: koşu duraklatmada artık durmuyor (öteki işlerle sürer); duraklatılan madde `yh devam`a kadar seçilmez
        return f"bekliyor: duraklatıldı (yh devam {m.kod})"
    if kapilar:
        return kapi(h, m, otomatik)
    return None


def _duraklatilanlar(h: Harita) -> frozenset[str]:
    """Duraklatma işareti olan madde kimlikleri; harita başına bir dizin okuması (her madde için stat yok)."""
    onbellek = getattr(h, "_duraklat_onbellek", None)
    if isinstance(onbellek, frozenset):
        return onbellek
    from . import duraklat

    kimlikler: set[str] = set()
    with contextlib.suppress(OSError):
        d = duraklat.isaret_dizini(h.ayar)
        if d.is_dir():
            adlar = {f.stem for f in d.glob("*.json")}
            if adlar:
                kimlikler = {k for k in h.maddeler if duraklat.isaret_yolu(h.ayar, k).stem in adlar}
    sonuc = frozenset(kimlikler)
    with contextlib.suppress(AttributeError):
        h._duraklat_onbellek = sonuc  # type: ignore[attr-defined]
    return sonuc


def acilanlar(h: Harita, m: Madde, ters: dict[str, list[str]]) -> list[Madde]:
    """Bu madde bitince (doğrudan ya da dolaylı) önü açılan bitmemiş maddeler, bulunma sırasıyla."""
    gorulen: dict[str, Madde] = {}
    yigin = [m]
    while yigin:
        x = yigin.pop()
        for a in [x, *h.atalar(x)]:
            for d in ters.get(a.id, []):
                dm = h.maddeler.get(d)
                if dm is not None and d not in gorulen and h.etkin(dm) not in BITMIS:
                    gorulen[d] = dm
                    yigin.append(dm)
    return list(gorulen.values())


def acar(h: Harita, m: Madde, ters: dict[str, list[str]]) -> int:
    """Bu madde bitince (doğrudan ya da dolaylı) önü açılan bitmemiş madde sayısı (kritik yol)."""
    return len(acilanlar(h, m, ters))


def son_alan(h: Harita) -> str | None:
    for m in h.maddeler.values():
        if m.kutu == "/" and m.yaprak:
            return str(m.alan.yol)
    for kayit in reversed(olay.oku(h.ayar.durum_dizini)):
        kim = kayit.get("id")
        if isinstance(kim, str) and kim in h.maddeler:
            return str(h.maddeler[kim].alan.yol)
    return None


def one_alinanlar(h: Harita) -> dict[str, int]:
    """Kişi cevabı sonrası öne giren maddeler (MOT-KOS-35d): cevaplanan açık madde 0, onun önünü açtığı bağlılar 1.
    Ön cevap (`onden_cevap`) sayılmaz: sırası gelmemiş işi öne çekmez. Kokpit "Ajan başlat" (`ajan_baslat` olayı) en öne
    girer (-1); üst madde seçildiyse açık yaprakları."""
    cevaplanan: list[str] = []
    istekten: list[str] = []
    ajandan: list[str] = []
    for k in olay.oku(h.ayar.durum_dizini):
        if k.get("olay") == "ajan_baslat" and isinstance(k.get("madde"), str):
            ajandan.append(k["madde"])
            continue
        if k.get("olay") == "istek_madde" and isinstance(k.get("madde"), str):
            istekten.append(k["madde"])  # panel isteği (MOT-KOS-37b): açık maddesi sıranın önüne girer
            continue
        if k.get("olay") != "cevap":
            continue
        for kim in [k.get("id"), *(k.get("ayni") or [])]:
            if isinstance(kim, str) and kim in h.maddeler and kim not in cevaplanan:
                cevaplanan.append(kim)
    ters = h.ters_bagimli()
    sonuc: dict[str, int] = {}
    for kim in istekten:
        if kim in h.maddeler and h.maddeler[kim].kutu in " /" and not son_evre_sonda(h, h.maddeler[kim]):
            sonuc[kim] = 0
    for kim in cevaplanan:
        m = h.maddeler[kim]
        if m.kutu not in " /" or m.cocuklar or son_evre_sonda(h, m):
            continue  # son evre cevapla ya da istekle öne girmez (MOT-KOS-60b)
        sonuc[kim] = 0
        for x in acilanlar(h, m, ters):
            if not son_evre_sonda(h, x):
                sonuc.setdefault(x.id, 1)
    for kim in ajandan:
        if kim not in h.maddeler:
            continue
        yigin = [h.maddeler[kim]]
        while yigin:
            m = yigin.pop()
            if m.cocuklar:
                yigin.extend(m.cocuklar)
            elif m.kutu in " /" and not son_evre_sonda(h, m):
                sonuc[m.id] = -1
    return sonuc


def yurutme_kipi(h: Harita) -> str:
    """`[kos] yurutme_kipi`: `madde` (varsayılan, geriye uyumlu) veya `alt_dal` (alt dal bitmeden zıplamaz)."""
    ham = str(h.ayar.ham.get("kos", {}).get("yurutme_kipi") or "madde").strip().lower()
    return "alt_dal" if ham == "alt_dal" else "madde"


def alt_dal_anahtari(m: Madde) -> str:
    """Maddenin bağlı olduğu atomik teslimat birimi (alt dal: üst madde ID'si, yoksa alan notu yolu)."""
    return m.ust.id if m.ust is not None else str(m.alan.yol)


def _p0_bloker_mi(h: Harita, m: Madde, aktif_anahtar: str) -> bool:
    """Aktif alt dalı doğrudan kıran veya engelleyen P0 madde araya girebilir."""
    if m.deger("oncelik") != "P0":
        return False
    if alt_dal_anahtari(m) == aktif_anahtar:
        return True
    for s in h.sorunlar.values():
        if s.durum != "acik" or s.tur != "engel":
            continue
        if s.cozum == m.id or m.baslik.lower().startswith(f"çözüm: {s.baslik.lower()[:24]}"):
            hedef = h.maddeler.get(s.madde)
            if hedef is not None and alt_dal_anahtari(hedef) == aktif_anahtar:
                return True
    return False


def aktif_alt_dal(h: Harita, hazir: list[Madde] | None = None) -> str | None:
    """Kilitlenilecek aktif alt dal anahtarını bulur: önce `[/]` içeren, sonra kısmen bitmiş açık hazır alt dal."""
    for m in h.maddeler.values():
        if m.kutu == "/" and m.yaprak and not (son_evre_sonda(h, m) and son_kapisi(h, m)):
            return alt_dal_anahtari(m)

    aday_listesi = hazir if hazir is not None else [m for m in h.maddeler.values() if bekleme_nedeni(h, m) is None]
    aday_anahtarlar = {alt_dal_anahtari(m) for m in aday_listesi if not son_evre_sonda(h, m)}
    if not aday_anahtarlar:
        return None

    kismi: set[str] = set()
    for m in h.maddeler.values():
        if not m.yaprak or m.kutu == "-":
            continue
        k = alt_dal_anahtari(m)
        if k in aday_anahtarlar and h.etkin(m) in BITMIS:
            kismi.add(k)
    if not kismi:
        return None

    # En son olay gören kısmi alt dalı seç; yoksa not sırasına göre belirlenimci seçim
    son_zaman: dict[str, int] = {}
    for idx, kayit in enumerate(olay.oku(h.ayar.durum_dizini)):
        kim = kayit.get("id")
        if isinstance(kim, str) and kim in h.maddeler:
            k = alt_dal_anahtari(h.maddeler[kim])
            if k in kismi:
                son_zaman[k] = idx
    not_sirasi = {id(n): i for i, n in enumerate(h.notlar)}

    def _sira_anahtar(k: str) -> tuple[int, int, str]:
        ilk_m = next((m for m in aday_listesi if alt_dal_anahtari(m) == k), None)
        ns = not_sirasi.get(id(ilk_m.alan), 9999) if ilk_m is not None else 9999
        return (-son_zaman.get(k, -1), ns, k)

    return min(kismi, key=_sira_anahtar)


def alt_dal_ozet(h: Harita) -> list[dict[str, Any]]:
    """Tüm alt dalların ilerleme, kilit durumu ve `teslimat_kapisi` özetini döner."""
    gruplar: dict[str, dict[str, Any]] = {}
    aktif = aktif_alt_dal(h)
    for m in h.maddeler.values():
        if not m.yaprak or m.kutu == "-" or havuzda(h, m):
            continue
        k = alt_dal_anahtari(m)
        if k not in gruplar:
            ust = m.ust
            baslik = ust.baslik if ust is not None else m.alan.yol.stem
            kapi_komut = (ust.deger("teslimat_kapisi") if ust is not None else "") or m.alan.on_str("teslimat_kapisi")
            gruplar[k] = {
                "anahtar": k,
                "kod": ust.kod if ust is not None else m.alan.kod,
                "baslik": baslik,
                "alan": m.alan.kod,
                "bitti": 0,
                "toplam": 0,
                "aktif": k == aktif,
                "teslimat_kapisi": kapi_komut,
            }
        gruplar[k]["toplam"] += 1
        if h.etkin(m) in BITMIS:
            gruplar[k]["bitti"] += 1
    return list(gruplar.values())


def sirala(h: Harita, otomatik: bool = False) -> list[Madde]:
    hazir = [m for m in h.maddeler.values() if bekleme_nedeni(h, m, otomatik) is None]
    ters = h.ters_bagimli()
    alan = son_alan(h)
    not_sirasi = {id(n): i for i, n in enumerate(h.notlar)}
    once = one_alinanlar(h)
    kip = yurutme_kipi(h)
    aktif = aktif_alt_dal(h, hazir) if kip == "alt_dal" else None

    def anahtar(m: Madde) -> tuple[int, ...]:
        p = m.deger("oncelik")
        ust = 0 if p == "P0" else 1 if p == "P1" else 2
        if aktif is not None:
            kilit = 0 if alt_dal_anahtari(m) == aktif else 1
            bloker = 0 if _p0_bloker_mi(h, m, aktif) else 1
            return (
                son_evre_sonda(h, m),
                bloker,
                kilit,
                once.get(m.id, 2),
                ust,
                evre_sirasi(h, m),
                -acar(h, m, ters),
                ONCELIK_ELLE.get(p, 1),
                0 if alan is not None and str(m.alan.yol) == alan else 1,
                not_sirasi.get(id(m.alan), 0),
                m.satir,
            )
        return (
            son_evre_sonda(h, m),
            once.get(m.id, 2),
            ust,
            evre_sirasi(h, m),
            -acar(h, m, ters),
            ONCELIK_ELLE.get(p, 1),
            0 if alan is not None and str(m.alan.yol) == alan else 1,
            not_sirasi.get(id(m.alan), 0),
            m.satir,
        )

    return sorted(hazir, key=anahtar)


def kapali_son_imlecler(h: Harita) -> list[Madde]:
    """Kapı kapalıyken `[/]` kalmış son evre yaprakları (MOT-KOS-60c): imleç olmaz, devir kartı `[ ]`'e çevirir."""
    return [m for m in h.maddeler.values() if m.kutu == "/" and m.yaprak and son_evre_sonda(h, m) and son_kapisi(h, m)]


def imlec(h: Harita, otomatik: bool = False) -> Madde | None:
    """Aynı anda tek `[/]`: varsa odur (kapısı kapalı son evre maddesi hariç); yoksa sıranın başı."""
    for m in h.maddeler.values():
        if m.kutu == "/" and m.yaprak and not (son_evre_sonda(h, m) and son_kapisi(h, m)):
            return m
    s = sirala(h, otomatik)
    return s[0] if s else None


def tam_sira(h: Harita) -> dict[str, int]:
    """Bütün açık yaprakların iş sırası (Roadmap'taki `sıra N`): hazırı al, bitmiş say, yeniden sırala.

    Kişi kararı, engel, havuz ya da kapı arkasında kalanlar sıra almaz ("—").
    """
    import heapq

    ters = h.ters_bagimli()
    not_sirasi = {id(n): i for i, n in enumerate(h.notlar)}
    bitmis: set[str] = {m.id for m in h.maddeler.values() if h.etkin(m) in BITMIS}

    once = one_alinanlar(h)

    def anahtar(m: Madde) -> tuple[int, ...]:
        p = m.deger("oncelik")
        ust = 0 if m.kutu == "/" else 1 if p == "P0" else 2 if p == "P1" else 3
        return (
            son_evre_sonda(h, m),
            once.get(m.id, 2),
            ust,
            evre_sirasi(h, m),
            -acar(h, m, ters),
            ONCELIK_ELLE.get(p, 1),
            not_sirasi.get(id(m.alan), 0),
            m.satir,
            0,
        )

    def hazir(m: Madde) -> bool:
        if m.cocuklar or m.kutu not in " /" or m.id in bitmis or h.dongude(m.id) or havuzda(h, m) or kapi(h, m):
            return False
        if any(a.kutu in "?!-" for a in h.atalar(m)):
            return False
        return all(d in bitmis for x in [m, *h.atalar(m)] for d in x.bagimli)

    yigin = [(anahtar(m), m.id) for m in h.maddeler.values() if hazir(m)]
    heapq.heapify(yigin)
    sira: dict[str, int] = {}
    kuyrukta = {k for _, k in yigin}
    while yigin:
        _, kim = heapq.heappop(yigin)
        sira[kim] = len(sira) + 1
        bitmis.add(kim)
        biten = [kim]
        x: Madde | None = h.maddeler[kim]
        while x is not None and x.ust is not None and all(c.id in bitmis for c in x.ust.cocuklar):
            bitmis.add(x.ust.id)
            biten.append(x.ust.id)
            x = x.ust
        adaylar: list[Madde] = []
        for b in biten:
            for d in ters.get(b, []):
                yig = [h.maddeler[d]] if d in h.maddeler else []
                while yig:
                    y = yig.pop()
                    adaylar.append(y)
                    yig.extend(y.cocuklar)
        for m in adaylar:
            if m.id not in kuyrukta and hazir(m):
                kuyrukta.add(m.id)
                heapq.heappush(yigin, (anahtar(m), m.id))
    return sira
