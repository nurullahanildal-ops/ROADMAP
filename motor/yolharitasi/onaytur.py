"""Tek onay turu (MOT-BAS-26c): yarım hatta kişi gereken bütün onaylar tek soru turunda.

Zincirde (`yh yarim <eylem> --tur`, `yh sorgula uygula --tur`) kişi sorusu maddeye `[?]` olarak düşmez, ertelenir: amaç,
taban komutları, mimari bulgular, sorgu anlam bulguları (MOT-BAS-26d), boşluk, toplama (MOT-BAS-36a), ayıklama (ve araç
önerileri, MOT-BAS-26e)
`_durum/yarim.json` içinde `onaylar` altına yazılır; kişisiz adımlar sürer. Taban komutları da onaysız çalışmaz,
ertelenir. Ertelenen her konu hattın onay turu maddesine (`asama:: mot-bas-26c`) `bekleyen::` sayısı yazar: tur bitmeden
kod kapısı kapalıdır (`sira.kod_kapisi`): hat dışı maddeler bekler, hat adımları sürer.

`yh yarim tur` konuların hepsini numaralı tek soruda kişiye sorar (madde `[?]`). Cevap (`yh cevap <ID> "hepsi"` ya da
`"hepsi; 2: hayır"`, `"1: <cümle>; 3: hiçbiri"`) gelince her konu kendi yoluyla uygulanır (karar notu, bulgu / ayıklama
onayı, taban bir kez çalışır), zincir kaydı güncellenir; kalan konu yoksa tur maddesi kişi kanıtıyla kapanır ve zincir kod
kapısı adımından sürer. Cevapsız kalan konu bir sonraki `yh yarim tur`da yeniden sorulur.
"""

from __future__ import annotations

import contextlib
import hashlib
import re
from collections.abc import Callable, Iterator
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from . import olay, zincir
from .ayar import Ayar
from .bicim import BITMIS, alan_sil, alan_yaz, not_yaz
from .harita import Harita
from .hata import YhHata
from .metin import sade

ASAMA = "mot-bas-26c"
ISARET = "onay-turu"  # ertelenen sorunun yaprak maddesine yazılan kisi:: değeri (kos almasın)
KONU_ADI = {
    "amac": "amaç",
    "taban": "taban komutları",
    "bulgular": "mimari bulgular",
    "sorgu": "sorgu bulguları",
    "bosluk": "boşluk",
    "ayikla": "ayıklama",
    "topla": "toplama",
    "arac": "araç önerileri",
    "derinlik": "derinlik profili",
}
SECENEKLER = ["hepsi", "hepsi; <no>: <cevap>", "bekle"]
HEPSI = frozenset({"hepsi", "tamam", "evet", "onay", "onayla", "olur", "tumu", "tamami"})
NUMARA_RE = re.compile(r"^\s*(\d+)\s*[:=)]\s*(.+?)\s*$")


@dataclass
class Toplama:
    konu: str
    ertelenen: list[str] = field(default_factory=list)


_ETKIN: ContextVar[Toplama | None] = ContextVar("onaytur_etkin", default=None)


@contextlib.contextmanager
def toplama(konu: str) -> Iterator[Toplama]:
    """Bu blokta `suz` kişi sorusunu maddeye yazmaz, onay turuna erteler."""
    t = Toplama(konu)
    jeton = _ETKIN.set(t)
    try:
        yield t
    finally:
        _ETKIN.reset(jeton)


def etkin() -> Toplama | None:
    return _ETKIN.get()


def _anahtar(konu: str, hedef: str, soru: str) -> str:
    return f"{konu}:{hedef or '-'}:{hashlib.sha1(soru.encode('utf-8')).hexdigest()[:8]}"


def _kayitlar(ayar: Ayar) -> dict[str, Any]:
    return dict(zincir.oku(ayar).get("onaylar") or {})


def _kaydet(ayar: Ayar, onaylar: dict[str, Any]) -> None:
    v = zincir.oku(ayar)
    v["onaylar"] = onaylar
    zincir.yaz(ayar, v)


def ertele(
    ayar: Ayar,
    konu: str,
    soru: str,
    secenekler: list[str],
    oneri: str,
    hedef: str = "",
    suz_konu: str = "",
    dugum: str = "",
) -> str:
    """Kişi sorusunu onay turuna yazar (haritaya dokunmaz: `suz` kilidi içinden çağrılır). Anahtarı döndürür."""
    if konu not in KONU_ADI:
        raise YhHata(f"bilinmeyen onay konusu: {konu}")
    soru = " ".join(soru.split())
    a = _anahtar(konu, hedef, soru)
    onaylar = _kayitlar(ayar)
    eski = onaylar.get(a, {})
    if eski.get("durum") == "cevaplandi":
        return a
    onaylar[a] = {
        "konu": konu,
        "adim": zincir.adim_kodu(konu),
        "soru": soru,
        "secenekler": list(secenekler),
        "oneri": oneri,
        "hedef": hedef,
        "suz_konu": suz_konu,
        "dugum": dugum or eski.get("dugum", ""),
        "durum": "bekliyor",
        "zaman": olay.simdi(),
    }
    _kaydet(ayar, onaylar)
    t = etkin()
    if t is not None:
        t.ertelenen.append(a)
    return a


def bekleyenler(ayar: Ayar) -> list[tuple[str, dict[str, Any]]]:
    """Cevabı uygulanmamış konular (bekliyor + soruldu), yazılış sırasıyla."""
    return [(a, k) for a, k in _kayitlar(ayar).items() if k.get("durum") in ("bekliyor", "soruldu")]


def onayli(ayar: Ayar, konu: str) -> bool:
    """Konunun en az bir kaydı kişi onayıyla uygulandı mı (ör. taban komutları çalışsın)."""
    return any(k.get("konu") == konu and k.get("durum") == "cevaplandi" and k.get("onay") for k in _kayitlar(ayar).values())


def tur_maddesi(h: Harita, kurulum: str) -> Any:
    """Kurulumun onay turu maddesi: açık olan (sonraki tur) önce, yoksa ilki."""
    ust = h.madde(kurulum)
    turlar = [c for c in ust.cocuklar if c.deger("hat") == "yarim" and c.deger("asama") == ASAMA]
    return next((c for c in turlar if h.etkin(c) not in BITMIS), turlar[0] if turlar else None)


_ONBELLEK = "_onaytur_bekleyen"


def bekleyen_tur(h: Harita) -> Any:
    """Kod kapısını kapalı tutan onay turu maddesi: bitmemiş ve kişide ([?]) ya da ertelenmiş onay taşıyor; yoksa None.
    Sıralama her maddede sorar: sonuç yüklenmiş harita başına bir kez hesaplanır (harita yazımdan sonra yeniden yüklenir)."""
    if _ONBELLEK in vars(h):
        return vars(h)[_ONBELLEK]
    bulunan = None
    for m in h.maddeler.values():
        if m.deger("asama") != ASAMA or m.deger("hat") != "yarim" or h.etkin(m) in BITMIS:
            continue
        if m.kutu == "?" or str(m.deger("bekleyen") or "").strip() not in ("", "0"):
            bulunan = m
            break
    vars(h)[_ONBELLEK] = bulunan
    return bulunan


def _tur_kur(ayar: Ayar, kurulum: str) -> Any:
    from .yarim import hat_maddeleri

    h = Harita.yukle(ayar)
    tm = tur_maddesi(h, kurulum)
    if tm is None:
        hat_maddeleri(ayar, kurulum)
        h = Harita.yukle(ayar)
        tm = tur_maddesi(h, kurulum)
    if tm is None:
        raise YhHata(f"{kurulum}: onay turu maddesi açılamadı")
    kid = h.madde(kurulum).id
    if h.etkin(tm) in BITMIS and any(k.get("dugum") in ("", kid) for _, k in bekleyenler(ayar)):
        # MOT-BAS-46: cevaptan sonra yeniden koşan adım yeni konu erteledi; kapanan tur geçmişte kalır, sonraki tur açılır
        from . import islem

        n = sum(1 for c in h.madde(kurulum).cocuklar if c.deger("hat") == "yarim" and c.deger("asama") == ASAMA) + 1
        kod = islem.ekle(
            ayar,
            None,
            f"Yarım hat: onay turu ({n}. tur)",
            ust=kurulum,
            alanlar={
                "hat": "yarim",
                "asama": ASAMA,
                "kabul": f"Claude: yh yarim tur --dugum {h.madde(kurulum).kod}",
                "boyut": "S",
                "sade": "Önceki turdan sonra çıkan kişi onayları tek soruda sorulur.",
            },
        )
        tm = Harita.yukle(ayar).madde(kod)
    return tm


def isaretle(ayar: Ayar, kurulum: str) -> int:
    """Ertelenen konular haritaya: kuruluma bağlanır, yaprak hedefe `kisi:: onay-turu`, tur maddesine `bekleyen:: N`."""
    from . import islem

    h = Harita.yukle(ayar)
    kid = h.madde(kurulum).id
    onaylar = _kayitlar(ayar)
    for k in onaylar.values():  # düğüm kimliğe çevrilir (kod / kimlik karışmasın)
        if k.get("durum") in ("bekliyor", "soruldu"):
            d = h.maddeler.get(str(k.get("dugum") or "").lower())
            k["dugum"] = d.id if d is not None else kid
            if not k.get("hedef"):  # düğümsüz ertelenen (ağaçtan önceki amaç, MOT-BAS-46): cevap kurulum maddesine yazılır
                k["hedef"] = kid
    _kaydet(ayar, onaylar)
    for _, k in bekleyenler(ayar):
        m = h.maddeler.get(str(k.get("hedef") or ""))
        if m is not None and m.yaprak and not m.deger("kisi") and h.etkin(m) not in BITMIS:
            islem._alan(ayar, m.id, "kisi", ISARET)
    tm = _tur_kur(ayar, kid)
    n = konu_sayisi([(a, k) for a, k in bekleyenler(ayar) if k.get("dugum") == kid])
    if Harita.yukle(ayar).madde(tm.id).kutu not in BITMIS:
        islem._alan(ayar, tm.id, "bekleyen", str(n))
    return n


def numarala(sira: list[tuple[str, dict[str, Any]]]) -> list[int]:
    """Aynı süzgeç konusundaki sorular (ör. amaç adımı ve boşluktaki amaç) tek numarada: kişi bir kez cevaplar."""
    gruplar: dict[str, int] = {}

    def anahtar(a: str, k: dict[str, Any]) -> str:
        sk = str(k.get("suz_konu") or "")
        return a if sk in ("", "fikir") else sk  # "fikir" kategori, konu değil: fikir soruları birleşmez

    for a, k in sira:
        gruplar.setdefault(anahtar(a, k), len(gruplar) + 1)
    return [gruplar[anahtar(a, k)] for a, k in sira]


def konu_sayisi(sira: list[tuple[str, dict[str, Any]]]) -> int:
    """Kişinin göreceği konu sayısı: aynı süzgeç konusu tek sayılır (durma satırı ile soru metni aynı sayıyı verir)."""
    return max(numarala(sira), default=0)


def _metin(sira: list[tuple[str, dict[str, Any]]], bilinmeyen: list[str] | None = None) -> str:
    nolar = numarala(sira)
    st = [
        f"Tek onay turu: {max(nolar)} konu. Hepsi önerildiği gibi: \"hepsi\"; birini değiştirmek: \"hepsi; 2: <cevap>\";"
        ' yalnız bazıları: "1: <cevap>; 3: <cevap>" (öteki sonra yeniden sorulur); bekletmek: "bekle".'
    ]
    goruldu: set[int] = set()
    for i, (_, k) in zip(nolar, sira, strict=True):
        if i in goruldu:
            continue
        goruldu.add(i)
        oneri = k.get("oneri") or (k.get("secenekler") or [""])[0]
        st.append(f"{i}. {KONU_ADI[k['konu']]}: {k['soru']}" + (f" (öneri: {oneri})" if oneri else ""))
    if bilinmeyen:  # MOT-DVR-12a: bilgi, numarasız; cevap istemez
        st.append(f"Bilinmeyenler (cevap istemez): {'; '.join(bilinmeyen)}")
    return " | ".join(st)


def sor(ayar: Ayar, kurulum: str) -> str:
    """Bekleyen konuların hepsi tek soruda: tur maddesi `[?]`. Konu yoksa tur maddesi kapanır (kanıt: zincir kaydı)."""
    from . import islem
    from .bulgular import _alanlari_sil
    from .suzgec import suz

    h = Harita.yukle(ayar)
    kid = h.madde(kurulum).id
    if any(not k.get("hedef") or not k.get("dugum") for _, k in bekleyenler(ayar)):
        isaretle(ayar, kid)  # ağaçtan önce düğümsüz ertelenen konu (MOT-BAS-46) kuruluma bağlanır, cevabı yazılabilir
        h = Harita.yukle(ayar)
    tm = _tur_kur(ayar, kid)
    if tm.kutu == "?":
        return f"{tm.kod} [?] onay turu zaten kişide bekliyor (yh sor bekleyen_sorular)"
    if h.etkin(tm) in BITMIS:
        return f"{tm.kod} onay turu kapalı: bekleyen kişi onayı yok (yeni konu gelirse sonraki tur açılır)"
    if any(k.get("durum") == "soruldu" and k.get("tur") == tm.id for _, k in bekleyenler(ayar)) and tm.deger("karar"):
        return cevapla(ayar, tm.id)
    sira = [(a, k) for a, k in bekleyenler(ayar) if k.get("dugum") in ("", kid)]
    if not sira:
        v = zincir.oku(ayar)
        zincir.yaz(ayar, v)  # kanıt dosyası var olsun
        yol = (ayar.durum_dizini / zincir.DOSYA).relative_to(ayar.kok).as_posix()
        islem._alan(ayar, tm.id, "bekleyen", "0")
        try:
            islem.bitti(ayar, tm.id, f"dosya: {yol} · kişi onayı bekleyen konu yok")
        except YhHata as e:
            return f"{tm.kod} onay turu: bekleyen kişi onayı yok; madde önceki adımlar bitince kapanır ({e})"
        return f"{tm.kod} onay turu: bekleyen kişi onayı yok; kapandı, zincir kod kapısından sürer"
    _alanlari_sil(ayar, tm.id, {"soru", "secenek", "oneri", "karar"})
    jeton = _ETKIN.set(None)  # tur sorusunun kendisi ertelenmez
    try:
        mechul = [m for _, m in zincir.bilinmeyenler(ayar)]
        suz(ayar, _metin(sira, mechul), tm.kod, list(SECENEKLER), SECENEKLER[0], tur="plan", konu="onay_turu", geri_donussuz=True)
    finally:
        _ETKIN.reset(jeton)
    onaylar = _kayitlar(ayar)
    nolar = numarala(sira)
    for i, (a, _) in zip(nolar, sira, strict=True):
        onaylar[a].update({"durum": "soruldu", "tur": tm.id, "no": i})
    _kaydet(ayar, onaylar)
    islem._alan(ayar, tm.id, "bekleyen", str(max(nolar)))
    olay.yaz(ayar.durum_dizini, "onay_turu", id=tm.id, konu=max(nolar))
    adlar = ", ".join(dict.fromkeys(KONU_ADI[k["konu"]] for _, k in sira))
    return f'{tm.kod} [?] tek onay turu kişiye: {max(nolar)} konu ({adlar}) · cevap: yh cevap {tm.kod} "hepsi"'


def ayristir(cevap: str, sayi: int) -> dict[int, str]:
    """Tur cevabı → konu no → cevap. "hepsi" önerileri seçer ("" değer); "<no>: <cevap>" onu değiştirir."""
    secim: dict[int, str] = {}
    parcalar = [p for p in re.split(r"[;\n]+", cevap) if p.strip()]
    hepsi = False
    for p in parcalar:
        n = NUMARA_RE.match(p)
        if n:
            no = int(n[1])
            if not 1 <= no <= sayi:
                raise YhHata(f"onay turu cevabında {no}. konu yok (1..{sayi})")
            secim[no] = n[2]
        elif sade(p).split()[:1] and sade(p).split()[0].strip(".,!") in HEPSI:
            hepsi = True
        else:
            raise YhHata(f'onay turu cevabı anlaşılmadı: "{p.strip()}" (hepsi | hepsi; 2: <cevap> | 1: <cevap>; 3: <cevap>)')
    if hepsi:
        for no in range(1, sayi + 1):
            secim.setdefault(no, "")
    return secim


def _uygula_konu(ayar: Ayar, k: dict[str, Any], cevap: str, kid: str) -> str:
    from .bicim import alan_yaz, not_yaz
    from .bilgi import karar_yaz
    from .bulgular import _alanlari_sil
    from .suzgec import _onay_mi

    konu = k["konu"]
    if konu == "derinlik":
        return _derinlik_cevapla(ayar, k, cevap)
    if konu == "taban":
        if not _onay_mi(cevap):
            k["onay"] = False
            return f"taban komutları çalışmadı (kişi {kid}: {cevap})"
        from . import taban

        k["onay"] = True
        v = taban.al(ayar, True)
        yazildi = taban.sorunlar_yaz(ayar, v, k["dugum"]) if k.get("dugum") else None
        return taban.metin(ayar, v, yazildi)
    if konu == "sorgu":
        return _sorgu_cevapla(ayar, str(k.get("hedef") or ""), cevap)
    if konu == "arac":
        from . import arac

        return arac.cevapla(ayar, str(k.get("hedef") or ""), cevap)
    hedef = str(k.get("hedef") or "")
    h = Harita.yukle(ayar)
    m = h.maddeler.get(hedef)
    if m is None:
        raise YhHata(f"{KONU_ADI[konu]}: sorunun maddesi yok ({hedef})")
    kk = karar_yaz(ayar, k["soru"], cevap, "madde", m.id, str(k.get("suz_konu") or ""), "kisi", k.get("secenekler") or [])
    if m.deger("kisi") == ISARET:
        _alanlari_sil(ayar, m.id, {"kisi"})
    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(m.id)
        alan_yaz(mm.alan.satirlar, mm, "karar", kk.id)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    k["onay"] = _onay_mi(cevap)
    dugum = str(k.get("dugum") or "")
    if konu in LISTELI and dugum:  # MOT-BAS-36a: toplama kalem kararları yazılır, onaylılar uygulanır
        mod = _listeli_modul(konu)
        try:
            return str(mod.onay(ayar, dugum, tur=True) if konu == "ayikla" else mod.onay(ayar, dugum))
        except YhHata as e:
            if DEGISTI not in str(e):
                raise
            # MOT-BAS-60: liste soru ile cevap arasında değişti (ör. aynı turda toplama git'i değiştirdi); eski soru
            # kapanır, güncel liste yeni konu olarak turda sorulur. Eskiden konu bekliyor kalır, tur hiç bitmezdi.
            n = yeniden_sor(ayar, konu, dugum, lambda: mod.sor(ayar, dugum))
            return f"{KONU_ADI[konu]}: liste sorulduktan sonra değişti; güncel liste yeniden soruldu ({n} konu)"
    return f"{KONU_ADI[konu]}: {cevap} ({kk.id})"


LISTELI = ("bulgular", "ayikla", "topla")  # cevabı liste imzasına bağlı konular
DEGISTI = "sorulduktan sonra değişti"


def _listeli_modul(konu: str) -> Any:
    from . import ayikla, bulgular, yarim_topla

    return {"bulgular": bulgular, "ayikla": ayikla, "topla": yarim_topla}[konu]


def yeniden_sor(ayar: Ayar, konu: str, dugum: str, sor_: Callable[[], Any]) -> int:
    """Konunun sorusu onay turuna yeniden ertelenir (tur içinden): yeni kayıtlar düğüme bağlanır. Ertelenen sayı."""
    with toplama(konu) as t:
        sor_()
    if t.ertelenen:
        onaylar = _kayitlar(ayar)
        for a in t.ertelenen:
            if a in onaylar:
                onaylar[a]["dugum"] = dugum
        _kaydet(ayar, onaylar)
        izlenen = _YENIDEN.get()
        if izlenen is not None:  # tur cevabı uygulanırken: aynı anahtar (aynı soru metni) bellekteki kopyayla ezilmesin
            izlenen.extend(t.ertelenen)
    return konu_sayisi([(a, k) for a, k in _kayitlar(ayar).items() if a in t.ertelenen])


_YENIDEN: ContextVar[list[str] | None] = ContextVar("onaytur_yeniden", default=None)


def _derinlik_cevapla(ayar: Ayar, k: dict[str, Any], cevap: str) -> str:
    """Seçilen profil zincir kaydına yazılır (MOT-DVR-13a); büyük profilin eksik adımları sonraki `--hepsi`de koşar."""
    from .yarim import PROFILLER

    secim = next((w for w in sade(cevap).replace(",", " ").replace(".", " ").split() if w in PROFILLER), "")
    if not secim:
        raise YhHata(f"derinlik cevabı {' | '.join(PROFILLER)} olmalı: {cevap}")
    v = zincir.oku(ayar)
    v["derinlik"] = secim
    zincir.yaz(ayar, v)
    k["onay"] = True
    return f"derinlik profili: {secim}"


def derinlik_dusur(ayar: Ayar) -> None:
    """Kişi profili komutta verdi: henüz sorulmamış derinlik konusu düşer."""
    onaylar = _kayitlar(ayar)
    kalan = {a: k for a, k in onaylar.items() if not (k.get("konu") == "derinlik" and k.get("durum") == "bekliyor")}
    if len(kalan) != len(onaylar):
        _kaydet(ayar, kalan)


def _sorgu_cevapla(ayar: Ayar, no: str, cevap: str) -> str:
    """Sorgu anlam bulgusu (MOT-BAS-26d): cevap `yh sorgula uygula --cevap` yoluyla karar olur, bulgu kapanır."""
    from . import sorgu, sorgu_uygula

    if cevap.strip().lower() in ("hayır", "hayir", "hiçbiri", "hicbiri"):
        cevap = "koru"  # karar yazılır, düzeltme maddesi açılmaz
    veri = sorgu.oku(ayar)
    bul = veri.setdefault("bulgular", [])
    if not any(sorgu_uygula.no_esit(b, no) and b.get("durum") is not None for b in bul):
        sonuc = sorgu_uygula.cevapla(ayar, Harita.yukle(ayar), bul, no, cevap)
    else:
        sonuc = f"{no}: zaten cevaplı"
    veri["sorular"] = [s for s in veri.get("sorular", []) if s.get("no") != no]
    sorgu.yaz(ayar, veri)
    return f"sorgu {sonuc}"


def cevapla(ayar: Ayar, tur: str) -> str:
    """Tur maddesinin cevabını konulara dağıtır; kalan yoksa tur maddesi kapanır, zincir kod kapısından sürer."""
    from . import islem
    from .bilgi import kararlar_bul

    h = Harita.yukle(ayar)
    tm = h.madde(tur)
    kid = str(tm.deger("karar") or "")
    if not kid:
        raise YhHata(f"{tm.kod}: onay turu cevabı yok (yh cevap {tm.kod} \"hepsi\")")
    metin = kararlar_bul(ayar, kid).cevap
    onaylar = _kayitlar(ayar)
    sira = sorted(
        ((a, k) for a, k in onaylar.items() if k.get("durum") == "soruldu" and k.get("tur") == tm.id), key=lambda x: x[1]["no"]
    )
    secim = ayristir(metin, max((int(k["no"]) for _, k in sira), default=0))
    islem._alan(ayar, tm.id, "bekleyen", "0")  # uygularken kod kapısı karar maddelerini kapatabilsin
    ozet: dict[str, list[str]] = {}
    toplam = len({int(k["no"]) for _, k in sira})
    kalanlar: set[int] = set()
    hatalar: list[str] = []
    izlenen: list[str] = []
    jeton = _YENIDEN.set(izlenen)
    try:
        _konulari_uygula(ayar, sira, secim, kid, ozet, kalanlar, hatalar)
    finally:
        _YENIDEN.reset(jeton)
    # MOT-BAS-60: uygularken yeniden sorulan konular (liste değişti) dosyaya yazıldı; bellekteki kopya onları silmesin
    taze = _kayitlar(ayar)
    yeni = [a for a in taze if a not in onaylar or a in izlenen]
    for a in yeni:
        onaylar[a] = taze[a]
    _kaydet(ayar, onaylar)
    yeniden = [a for a in dict.fromkeys(yeni) if onaylar[a].get("durum") == "bekliyor"]
    for d in dict.fromkeys(str(onaylar[a].get("dugum") or "") for a in yeniden):
        if d:
            isaretle(ayar, d)  # yeni konu kuruluma bağlanır, yaprağına kisi:: onay-turu
    for adim, satirlar in ozet.items():
        if not any(x.get("adim") == adim and x.get("durum") != "cevaplandi" for x in onaylar.values()):
            zincir.kaydet(ayar, adim, f"onay turu {kid}", "\n".join(satirlar))
    uygulanan = toplam - len(kalanlar) - sum(1 for a in yeniden if a in {x for x, _ in sira})
    kalan = len(kalanlar) + len(yeniden)
    olay.yaz(ayar.durum_dizini, "onay_turu_cevap", id=tm.id, karar=kid, uygulanan=uygulanan, kalan=kalan)
    if kalan:
        islem._alan(ayar, tm.id, "bekleyen", str(kalan))
        ek = f" · {'; '.join(hatalar)}" if hatalar else ""
        ek += f" · {len(yeniden)} konu liste değiştiği için yeniden soruluyor" if yeniden else ""
        return f"{tm.kod} onay turu: {uygulanan} konu uygulandı, {kalan} kaldı (yeniden: yh yarim tur){ek}"
    try:
        islem.bitti(ayar, tm.id, f"kişi: {kid} · onay turu {toplam} konu uygulandı")
    except YhHata as e:  # önceki hat adımı açık: konular uygulandı, kapı açık; tur maddesi sırası gelince kapanır
        return f"{tm.kod} onay turu: {toplam} konu uygulandı, kod kapısı açık; madde sonra kapanır ({e})"
    return f"{tm.kod} onay turu kapandı ({kid}): {toplam} konu uygulandı · zincir kod kapısından sürer"


def _konulari_uygula(
    ayar: Ayar,
    sira: list[tuple[str, dict[str, Any]]],
    secim: dict[int, str],
    kid: str,
    ozet: dict[str, list[str]],
    kalanlar: set[int],
    hatalar: list[str],
) -> None:
    for _, k in sira:
        no = int(k["no"])
        if no not in secim:
            k["durum"] = "bekliyor"
            kalanlar.add(no)
            continue
        cevap = secim[no] or k.get("oneri") or (k.get("secenekler") or [""])[0]
        if not cevap:
            k["durum"] = "bekliyor"
            kalanlar.add(no)
            hatalar.append(f"{no}. öneri yok, cevap yazın")
            continue
        try:
            sonuc = _uygula_konu(ayar, k, cevap, kid)
        except YhHata as e:
            k["durum"] = "bekliyor"
            kalanlar.add(no)
            hatalar.append(f"{no}. {e}")
            continue
        k.update({"durum": "cevaplandi", "cevap": cevap, "karar": kid})
        if k.get("adim"):
            ozet.setdefault(k["adim"], []).append(sonuc.strip().splitlines()[0] if sonuc.strip() else cevap)


def taban_adimi(ayar: Ayar, yeniden: bool, uygula_: bool, dugum: str | None, alan: str | None) -> str:
    """Zincirde taban: komutlar kişi onayı olmadan çalışmaz; onay yoksa onay turuna ertelenir, zincir sürer."""
    from . import taban

    v = taban.oku(ayar)
    komut = taban.komutlar(ayar)
    if (v.get("sonuc") and not yeniden) or onayli(ayar, "taban") or not komut:
        return taban.calistir(ayar, True, yeniden, uygula_, dugum, alan)
    liste = " · ".join(f"{ad}: {k}" for ad, k in komut.items())
    soru = f"Taban komutları projede bir kez çalışsın mı? {liste}"
    if etki := taban.yan_etkiler(ayar, komut):  # onay verilen yerde görünsün (F-0068)
        soru += " · yan etki (onaydan önce bak): " + "; ".join(etki)
    ertele(ayar, "taban", soru, ["evet", "hayır"], "evet", dugum=dugum or "")
    return f"taban: {len(komut)} komut kişi onayına ertelendi (çalışmadı); onay turunda sorulur, öteki adımlar sürer"


# MOT-KOS-100c (F-0057): dış eylem onayı. Soru tam metinli, onay tek eyleme yeter ve yalnız onaylanan içeriğe geçer.
DIS_KULLANILDI = "onay_kullanildi"  # harcanan onayın karar kimliği: eski cevap `onay::` olarak geri yazılmaz


def dis_ozet(m: Any) -> str:
    """Kişinin onayladığı şeyin tamamı: iş, tür, hedef, tutar, içerik. Kısaltılmaz; tek satır."""

    def al(ad: str, yoksa: str = "") -> str:
        deger = " ".join(" ".join(str(v) for v in m.alanlar.get(ad, [])).split())
        return deger or yoksa

    tur = al("dis_eylem")
    return " · ".join(
        [
            f"iş: {' '.join(m.baslik.split())}",
            *([f"tür: {tur}"] if tur else []),
            f"hedef: {al('hedef', 'belirtilmemiş')}",
            f"tutar: {al('tutar', 'belirtilmemiş')}",
            f"içerik: {al('icerik') or al('sade', 'belirtilmemiş')}",
        ]
    )


def dis_soru(m: Any, ek: str) -> tuple[str, list[str], str]:
    """Dış eylem kapısının sorusu, seçenekleri ve önerisi (öneri güvenli taraf: bekle)."""
    soru = f"{m.kod} dış eylem onayı. {dis_ozet(m)}. Yalnız bu eylem bir kez yapılsın mı; onaylıyor musun? ({ek})"
    bekle = "Bekle: şimdi yapma, madde beklesin"
    return soru, ["Evet, yalnız bu eylemi bir kez yap", bekle, "Hayır: bu eylem yapılmasın"], bekle


def dis_onay_kullan(ayar: Ayar, kimlik: str) -> bool:
    """Onayı tek eylem için harcar: `onay::` ve `karar::` silinir, sonraki eylem yeniden sorulur. Onaylanan metinden
    sonra hedef / tutar / içerik değiştiyse onay geçmez (False), yine silinir. Onaysız madde: False."""
    from . import sira
    from .bilgi import kararlar_bul

    with olay.Kilit(ayar.durum_dizini):
        m = Harita.yukle(ayar).madde(kimlik)
        if not (sira.dis_eylem(m) and sira.onayli(m)):
            return False
        onay = str(m.deger("onay") or "")
        no = re.search(r"\((K-\d+)\)\s*$", onay)
        gecerli = no is None or dis_ozet(m) in kararlar_bul(ayar, no[1]).soru
        for ad in ("onay", "karar"):
            mm = Harita.yukle(ayar).madde(kimlik)
            if alan_sil(mm.alan.satirlar, mm, ad):
                not_yaz(mm.alan.yol, mm.alan.satirlar)
        if no:
            mm = Harita.yukle(ayar).madde(kimlik)
            alan_yaz(mm.alan.satirlar, mm, DIS_KULLANILDI, no[1], True)
            not_yaz(mm.alan.yol, mm.alan.satirlar)
        olay.yaz(ayar.durum_dizini, "dis_eylem_onay", id=m.id, karar=no[1] if no else None, gecerli=gecerli)
        return gecerli
