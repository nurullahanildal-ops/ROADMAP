"""Başlangıç hattı (F-0001, MOT-BAS-1a): kod yazılmadan önceki aşamalar sıralı maddedir.

`yh hat kur --alan <KAT-ALAN>` aşamaları şablondan (ya da projenin `[[asama]]` listesinden) üst madde + zincir olarak açar.
Son aşama `kapi:: kod` taşır: o bitmeden hat dışındaki hiçbir madde başlamaz (`sira.kod_kapisi`). `dal::` verilen kapı
yalnız o kategori / alanlara uygulanır. Dal başına kapı (MOT-BAS-2h): her dala ayrı hat kurulabilir; planı tam dalda kod
sürer, eksik dalda bekler. Dalları çakışan iki hat (ya da dalsız hat varken ikinci hat) kurulmaz.

Sonradan gelen ana dal (MOT-BAS-1p): bir hattın kapısı kapandıktan (kod başladıktan) sonra planda olmayan bir dalın maddesi
bekler (`sira.kod_kapisi`). O dal için `yh hat kur --dal KAT-ALAN` kısa hat açar: `[[dal_asama]]` ya da ana listeden
yalnız dallar → maddeler → kapanis. Kısa hat bitince o dalda kod sürer; planda olan dala ikinci hat kurulmaz.

Birden çok açık hat (MOT-BAS-11): aşama komutları (`yh hat dallar | maddeler | kapanis …`) ilk açık hattın aşamasını
seçer. İki kısa hat aynı anda açıkken `--hat <ID>` (hat üstü ya da aşamalarından biri) o hattı seçer (`secili_hat`).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import faktor
from .ayar import Ayar, sablon_oku
from .bicim import BITMIS, link_adi
from .harita import Harita
from .hata import YhHata
from .islem import ekle
from .metin import DUR_EN, kisa_ad, kokler
from .sira import baslangic_plani, dal_listesi, plan_dallari, plansiz_dallar

DAL_KISA = ("dallar", "maddeler", "kapanis")
_SECILI: ContextVar[str] = ContextVar("yh_secili_hat", default="")  # --hat: hat üstünün id'si


def asamalar(ayar: Ayar, sonradan: bool = False) -> list[tuple[str, str]]:
    """Hattın aşamaları; `sonradan` (kod başladıktan sonra gelen dal): `[[dal_asama]]`, yoksa ana listeden `DAL_KISA`."""
    sab = sablon_oku(ayar.sablon)
    liste: list[dict[str, Any]] = ayar.ham.get("asama") or sab.get("asama") or []
    if sonradan:
        kisa: list[dict[str, Any]] = ayar.ham.get("dal_asama") or sab.get("dal_asama") or []
        liste = kisa or [a for a in liste if str(a["kod"]) in DAL_KISA]
    sonuc = [(str(a["kod"]), str(a["baslik"])) for a in liste]
    if not sonuc:
        raise YhHata(f"aşama listesi yok: şablon {ayar.sablon} ya da .yolharitasi.toml [[asama]]")
    if sonuc[-1][0] != "kapanis":
        raise YhHata("son aşama `kapanis` olmalı (kod kapısını taşır)")
    return sonuc


def kesisir(a: str, b: str) -> bool:
    """İki dal kodu aynı yeri kapsıyor mu: aynı kod ya da biri ötekinin kategorisi (UI ↔ UI-AJN)."""
    return a == b or a.split("-")[0] == b or b.split("-")[0] == a


def hat_ustleri(h: Harita) -> list[Any]:
    return [m for m in h.maddeler.values() if m.deger("hat") and m.deger("hat") != "yarim"]  # yarim: MOT-BAS-26b adım maddeleri


def hat_ustu(h: Harita) -> Any:
    ustler = hat_ustleri(h)
    return ustler[0] if ustler else None


def hat_bul(h: Harita, kimlik: str) -> Any:
    """`--hat <ID>`: hat üstü ya da aşamalarından biri → hat üstü."""
    m = h.madde(kimlik)
    ust = m if m.deger("hat") else m.ust if m.ust is not None and m.ust.deger("hat") else None
    if ust is None:
        raise YhHata(f"hat değil: {m.kod} (hatlar: {', '.join(u.kod for u in hat_ustleri(h)) or 'yok'})")
    return ust


@contextmanager
def secili_hat(ayar: Ayar, kimlik: str = "") -> Iterator[Any]:
    """Blok içinde aşama komutları yalnız bu hatta çalışır; `kimlik` boşsa seçim yok (ilk açık hat)."""
    sablon_uygula(ayar)  # kişinin şablon cevabı aşama komutundan önce uygulanır (MOT-BAS-138a)
    if not kimlik:
        yield None
        return
    ust = hat_bul(Harita.yukle(ayar), kimlik)
    belirtec = _SECILI.set(ust.id)
    try:
        yield ust
    finally:
        _SECILI.reset(belirtec)


def acik_hatlar(h: Harita) -> list[Any]:
    """Kapısı kapanmamış (planı süren) hat üstleri."""
    return [u for u in hat_ustleri(h) if (k := kapi_maddesi(u)) is not None and h.etkin(k) not in BITMIS]


def kapi_maddesi(ust: Any) -> Any:
    return next((c for c in ust.cocuklar if c.deger("kapi") == "kod"), None)


def hat_dallari(ust: Any) -> list[str]:
    k = kapi_maddesi(ust)
    return dal_listesi(k) if k is not None else []


def kod_basladi(h: Harita, ust: Any) -> bool:
    """Hattın kapısı onayla kapandı mı (iptal sayılmaz)."""
    k = kapi_maddesi(ust)
    return k is not None and h.etkin(k) == "x"


PLAN_ALANI = ("YON-PLN", "Proje planı")  # boş projede hattın alanı (MOT-BAS-62)


def varsayilan_alan(ayar: Ayar) -> str:
    """`yh hat kur` alanı verilmezse (MOT-BAS-62; yarım hatta MOT-BAS-25 gibi kişi kod uydurmaz): tek alan varsa o; hiç alan
    yoksa (yeni proje, `yh init` sonrası) plan alanı açılır; birden çok alan varsa hangisi olacağı sorulur (YhHata)."""
    from . import islem

    h = Harita.yukle(ayar)
    alanlar = [n for n in h.notlar if n.kod]
    if len(alanlar) == 1:
        return alanlar[0].kod
    if alanlar:
        liste = ", ".join(sorted(n.kod for n in alanlar)[:10])
        raise YhHata(f"hat kur: hangi alanda kurulsun? --alan <KAT-ALAN> ({liste})")
    kategoriler = [k.ad for k in ayar.kategoriler]
    kategori = next((k for k in kategoriler if "yönetim" in k.lower()), kategoriler[0] if kategoriler else "Yönetim ve kararlar")
    islem.alan_ac(ayar, PLAN_ALANI[0], PLAN_ALANI[1], kategori, amac="Planın kendisi: başlangıç hattının aşamaları")
    return PLAN_ALANI[0]


def kur(ayar: Ayar, alan: str, baslik: str = "", dal: str = "") -> list[str]:
    """Hattı kurar. Kapanmış hat yalnız planına düşen dalı reddeder. Kod başladıysa (`sira.baslangic_plani`) planda
    olmayan dal için kısa hat kurulur (`--dal`)."""
    yeni = [d.strip().upper() for d in dal.split(",") if d.strip()]
    h = Harita.yukle(ayar)
    for ust in hat_ustleri(h):
        var = hat_dallari(ust)
        if kod_basladi(h, ust):
            if not yeni:
                raise YhHata(f"hat zaten kurulu: {ust.kod} (kod başladı; sonradan gelen dal için --dal KAT-ALAN)")
            planli = sorted({d for d in yeni for p in plan_dallari(h, kapi_maddesi(ust)) if kesisir(d, p)})
            if planli:
                raise YhHata(f"dal zaten planda: {', '.join(planli)} ({ust.kod}); maddeyi doğrudan ekle (yh ekle)")
            continue
        cakisan = sorted({d for d in yeni for v in var if kesisir(d, v)})
        if not var or not yeni or cakisan:
            yer = ", ".join(cakisan) or "bütün proje"
            raise YhHata(f"hat zaten kurulu: {ust.kod} ({yer}; yh hat durum)")
    sonradan = bool(baslangic_plani(h))
    liste = asamalar(ayar, sonradan)
    if not baslik:
        baslik = f"Sonradan dal {', '.join(yeni)}: plan bitince kod" if sonradan else "Başlangıç hattı: plan bitince kod"
    ust = ekle(ayar, alan, baslik, alanlar={"hat": "dal" if sonradan else "baslangic"})
    kimlikler = [ust]
    onceki: str | None = None
    for kod, ad in liste:
        ek = {"asama": kod}
        if kod == "kapanis":
            ek.update({"kapi": "kod", "kisi": "onay", **({"dal": ",".join(yeni)} if yeni else {})})
        onceki = ekle(ayar, None, ad, ust=ust, bagimli=[onceki] if onceki else None, alanlar=ek)
        kimlikler.append(onceki)
    if not sonradan:
        from . import sonmadde

        sonmadde.ac(ayar, alan)  # şablonun son evre maddeleri (MOT-BAS-39a): proje bitince sıraya girer
        sablon_sor(ayar, baslik)
    return kimlikler


# --- şablon önerisi (MOT-BAS-138a, F-0059): nottan / amaçtan öneri, kişiye tek soru ----------------------------------

SABLON_SORUSU = "Proje şablonu hangisi olsun?"
# `sade` metinde sözcük başı eşleşir; 2 puan tek başına yeter, 1 puanlık iz ikinci bir iz ister
SABLON_IZLERI: dict[str, tuple[tuple[str, int], ...]] = {
    "web-sitesi": (
        (r"web ?sitesi", 2), (r"internet sitesi", 2), (r"landing", 2), (r"portfolyo", 1), (r"tanitim", 1),
        (r"kurumsal", 1), (r"alan adi", 1), (r"site(si|ye|de|m)?\b", 1), (r"ziyaretci", 1), (r"blog", 1),
    ),
    "ticaret": (
        (r"e-?ticaret", 2), (r"dropshipping", 2), (r"urun (bul|sat|al)", 2), (r"magaza", 1), (r"sat(is|mak|ip)\b", 1),
        (r"tedarik", 1), (r"ilan", 1), (r"kargo", 1), (r"musteri", 1), (r"siparis", 1),
    ),
    "icerik": (
        (r"icerik uret", 2), (r"youtube", 2), (r"tiktok", 2), (r"instagram", 2), (r"podcast", 2), (r"sosyal medya", 2),
        (r"video", 1), (r"paylas", 1), (r"takipci", 1), (r"izleyici", 1), (r"bulten", 1),
    ),
    "donanim-3b": (
        (r"3b (model|baski|yazici)", 2), (r"3d (model|print|baski|yazici)", 2), (r"pcb", 2), (r"devre kart", 2),
        (r"stl\b", 1), (r"donanim", 1), (r"baski", 1), (r"montaj", 1), (r"sensor", 1),
    ),
    "yazilim": (
        (r"yazilim", 2), (r"mobil uygulama", 2), (r"masaustu uygulama", 2), (r"kutuphane", 1), (r"program", 1),
        (r"uygulama", 1), (r"api\b", 1), (r"komut satiri", 1), (r"veritabani", 1), (r"sunucu", 1),
    ),
}
SABLON_ESIGI = 2


def sablon_oner_metin(metin: str) -> tuple[str, str]:
    """Metinden (not, amaç) şablon önerisi ve gerekçesi. İz zayıfsa ya da iki şablon eşitse ("", ""): soru sorulmaz."""
    from .metin import sade

    s = sade(metin)
    puanlar: list[tuple[int, str, list[str]]] = []
    for ad, izler in SABLON_IZLERI.items():
        bulunan = [(m.group(0), p) for desen, p in izler if (m := re.search(rf"\b(?:{desen})", s))]
        puanlar.append((sum(p for _, p in bulunan), ad, [b for b, _ in bulunan]))
    puanlar.sort(key=lambda x: -x[0])
    puan, ad, sozler = puanlar[0]
    if puan < SABLON_ESIGI or puan == puanlar[1][0]:
        return "", ""
    return ad, "metinde geçen: " + ", ".join(sozler[:4])


def sablon_sor(ayar: Ayar, metin: str = "") -> str:
    """Not / amaç mevcut şablondan başkasını gösteriyorsa kişiye tek soru (önerilen önde); bir kez sorulur.
    Metin: `[proje] amac`, amaç kararları ve verilen not. Soru açık ilk `amac` ya da `skill` aşamasına bağlanır."""
    from . import olay
    from .suzgec import suz

    parcalar = [str(ayar.ham.get("proje", {}).get("amac", "")), amac_sorgusu(ayar), metin]
    oneri, neden = sablon_oner_metin("\n".join(parcalar))
    if not oneri or oneri == ayar.sablon:
        return ""
    if any(o.get("olay") == "sablon_soruldu" for o in olay.oku(ayar.durum_dizini)):
        return ""
    h = Harita.yukle(ayar)
    asama = _asama(h, "amac") or _asama(h, "skill")
    if asama is None or asama.kutu == "?":  # aşamada başka soru bekliyor: üstüne yazılmaz, sonraki çağrıda sorulur
        return ""
    sonuc = suz(
        ayar,
        f"{SABLON_SORUSU} Öneri {oneri} ({neden}); şimdiki {ayar.sablon}.",
        str(asama.kod),
        [oneri, ayar.sablon],
        oneri,
        tur="sablon",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        olay.yaz(ayar.durum_dizini, "sablon_soruldu", id=asama.id, oneri=oneri)
    if sonuc.karar != "SOR":
        return ""
    return f"şablon önerisi: {oneri} ({neden}); kişiye soruldu ({asama.kod}), cevap: yh cevap {asama.kod} \"<şablon>\""


def sablon_uygula(ayar: Ayar) -> str:
    """Kişinin şablon cevabını bir kez uygular: `.yolharitasi.toml` `sablon`, eksik kategori notları, açık aşama başlıkları.
    `ayar` yerinde tazelenir. Cevap yoksa, şablon adı değilse ya da daha önce uygulandıysa "" döner."""
    from . import olay
    from .ayar import AYAR_ADI, SABLON_KOKU, yukle
    from .bicim import not_yaz
    from .bilgi import kararlar
    from .islem import kategori_not_adi

    cevaplar = [k for k in kararlar(ayar) if k.kaynak == "kisi" and k.soru.startswith(SABLON_SORUSU)]
    if not cevaplar:
        return ""
    k = max(cevaplar, key=lambda x: x.id)
    sozler = k.cevap.split()
    yeni = sozler[0].strip(".,:;!\"'").lower() if sozler else ""
    if not (SABLON_KOKU / yeni / "sablon.toml").is_file():
        return ""
    if any(o.get("olay") == "sablon_secildi" and o.get("karar") == k.id for o in olay.oku(ayar.durum_dizini)):
        return ""
    eski = ayar.sablon
    with olay.Kilit(ayar.durum_dizini):
        if yeni == eski:
            olay.yaz(ayar.durum_dizini, "sablon_secildi", eski=eski, yeni=yeni, karar=k.id)
            return ""
        _sablon_yaz(ayar.kok / AYAR_ADI, yeni)
        taze = yukle(ayar.kok)
        for alan in ("ham", "sablon", "kategoriler", "kisi_gereken", "efor", "bitti_tanimi"):
            if hasattr(taze, alan):
                setattr(ayar, alan, getattr(taze, alan))
        var = {n.kod for n in Harita.yukle(ayar).notlar if n.kod}
        for kat in ayar.kategoriler:
            yol = ayar.harita / "kategoriler" / f"{kategori_not_adi(kat.ad)}.md"
            if not yol.exists() and kat.kod not in var:
                not_yaz(yol, ["---", "tur: kategori", f"kod: {kat.kod}", "---", f"# {kat.ad}", ""])
        _asama_basliklari(ayar, eski, yeni)
        olay.yaz(ayar.durum_dizini, "sablon_secildi", eski=eski, yeni=yeni, karar=k.id)
    return f"şablon: {eski} yerine {yeni} ({k.id})"


def _sablon_yaz(yol: Path, ad: str) -> None:
    """`[proje]` bölümündeki `sablon` satırını değiştirir (yoksa ekler); başka satıra dokunmaz."""
    from .bicim import not_yaz

    satirlar = yol.read_text(encoding="utf-8").splitlines()
    bas = next((i for i, s in enumerate(satirlar) if s.strip() == "[proje]"), None)
    if bas is None:
        raise YhHata(f"[proje] bölümü yok: {yol}")
    for i in range(bas + 1, len(satirlar)):
        if satirlar[i].lstrip().startswith("["):
            break
        if re.match(r"\s*sablon\s*=", satirlar[i]):
            satirlar[i] = f'sablon = "{ad}"'
            break
    else:
        i = len(satirlar)
    if not any(s == f'sablon = "{ad}"' for s in satirlar):
        satirlar.insert(bas + 1, f'sablon = "{ad}"')
    not_yaz(yol, satirlar)


def _asama_basliklari(ayar: Ayar, eski: str, yeni: str) -> None:
    """Açık hattın bitmemiş aşamalarında eski şablonun başlığı yenisiyle değişir; elle değiştirilmiş başlık kalır."""
    from .bicim import not_yaz

    eskiler = {str(a["kod"]): str(a["baslik"]) for a in sablon_oku(eski).get("asama", [])}
    yeniler = {str(a["kod"]): str(a["baslik"]) for a in sablon_oku(yeni).get("asama", [])}
    h = Harita.yukle(ayar)
    for kimlik in [c.id for u in acik_hatlar(h) for c in u.cocuklar]:
        h = Harita.yukle(ayar)
        m = h.madde(kimlik)
        kod = str(m.deger("asama") or "")
        a, b = eskiler.get(kod), yeniler.get(kod)
        if a and b and a != b and h.etkin(m) not in BITMIS and a in m.alan.satirlar[m.satir]:
            m.alan.satirlar[m.satir] = m.alan.satirlar[m.satir].replace(a, b)
            not_yaz(m.alan.yol, m.alan.satirlar)


def durum(ayar: Ayar) -> str:
    h = Harita.yukle(ayar)
    ustler = hat_ustleri(h)
    if not ustler:
        return "hat kurulu değil (yh hat kur --alan <KAT-ALAN>)"
    bloklar = [_hat_durumu(h, u) for u in ustler]
    if len(ustler) > 1:
        ozet = []
        for u in ustler:
            k = kapi_maddesi(u)
            acik = k is None or h.etkin(k) in BITMIS
            ozet.append(f"{', '.join(hat_dallari(u)) or 'bütün proje'}: {'kod sürer' if acik else 'bekler'}")
        bloklar.append("dallar: " + " · ".join(ozet))
    suren = acik_hatlar(h)
    if len(suren) > 1:
        bloklar.append(
            f"birden çok açık hat: aşama komutları ilk açık hattı seçer ({suren[0].kod}); başkası için --hat <ID>: "
            + ", ".join(u.kod for u in suren)
        )
    if baslangic_plani(h):
        yeni = plansiz_dallar(h)
        alan = ustler[0].alan.kod or "<KAT-ALAN>"
        if yeni:
            bloklar.append(
                f"yeni dal, planı yok (kodu bekler): {', '.join(yeni)} · kısa hat: yh hat kur --alan {alan} --dal {yeni[0]}"
            )
        else:
            bloklar.append(f"sonradan gelen dal: yh hat kur --alan {alan} --dal KAT-ALAN (kısa hat; plan bitmeden kod yok)")
    return "\n\n".join(bloklar)


def _hat_durumu(h: Harita, ust: Any) -> str:
    dallar = hat_dallari(ust)
    tur = "kısa hat, " if ust.deger("hat") == "dal" else ""
    satirlar = [f"{ust.kod} {ust.baslik}" + (f" ({tur}dal: {', '.join(dallar)})" if dallar else "")]
    simdiki = None
    kapi_acik = True
    for m in ust.cocuklar:
        bitti = h.etkin(m) in BITMIS
        if not bitti and simdiki is None:
            simdiki = m
        if m.deger("kapi") == "kod" and not bitti:
            kapi_acik = False
        isaret = "▶" if m is simdiki else " "
        satirlar.append(f"{isaret} [{m.kutu}] {m.deger('asama') or '-':9} {m.kod} {m.baslik[:80]}")
    satirlar.append("kod kapısı: " + ("AÇIK" if kapi_acik else f"kapalı (sıradaki aşama {simdiki.kod if simdiki else '-'})"))
    if simdiki is not None and simdiki.deger("asama"):  # MOT-VRM-3b: bütün hat.md değil, yalnız bu aşamanın bölümü
        satirlar.append(f"talimat: yh hat bolum {simdiki.deger('asama')} (≤ 4 KB)")
    return "\n".join(satirlar)


# --- aşama talimatı (MOT-VRM-3b, R-04): reference/hat.md'den yalnız bir bölüm ----------------------------------------

HAT_BELGESI = Path(__file__).resolve().parents[2] / "skills" / "yh" / "reference" / "hat.md"
BOLUM_SINIRI = 4096


def _siradaki_asama(h: Harita) -> str:
    """Seçili ya da ilk açık hattın bitmemiş ilk aşamasının kodu; yoksa boş."""
    secili = _SECILI.get()
    ustler = [h.madde(secili)] if secili else acik_hatlar(h) or hat_ustleri(h)
    for ust in ustler:
        for m in ust.cocuklar:
            if h.etkin(m) not in BITMIS and m.deger("asama"):
                return str(m.deger("asama"))
    return ""


def bolum(ayar: Ayar, ad: str = "", yol: Path | None = None) -> str:
    """`yh hat bolum [aşama]`: hat.md'den yalnız bir `## ` bölümü (≤ 4 KB) ve kaynak satırı. `ad` boşsa açık hattın sıradaki
    aşaması. Önce aşama kodu (`## <kod>:`), sonra başlıkta geçen metin (büyük / küçük harf duyarsız)."""
    yol = yol or HAT_BELGESI
    if not ad:
        ad = _siradaki_asama(Harita.yukle(ayar))
        if not ad:
            return "açık hat aşaması yok: yh hat bolum <aşama> (ör. amac, dallar, kapanis)"
    try:
        metin = yol.read_text(encoding="utf-8")
    except OSError:
        return f"hat belgesi okunamadı: {yol}"
    parcalar = [p for p in re.split(r"(?m)^(?=## )", metin) if p.startswith("## ")]
    aranan = " ".join(ad.split()).lower()
    secim = next((p for p in parcalar if p.lower().startswith(f"## {aranan}:")), None)
    asama = dict(asamalar(ayar))
    if secim is None and aranan in asama:  # aşama kodu ama ayrı bölümü yok: başka bölümün metnine düşülmez
        return f"{ad}: hat.md'de ayrı bölüm yok · aşama: {asama[aranan]}"
    secim = secim or next((p for p in parcalar if aranan in p.splitlines()[0].lower()), None)
    if secim is None:
        kodlar = [m.group(1) for p in parcalar if (m := re.match(r"## (\w+):", p))]
        return f"bölüm yok: {ad} · aşamalar: {', '.join(kodlar)}"
    satir = metin[: metin.index(secim)].count("\n") + 1
    kaynak = f"\n\n(kaynak: skills/yh/reference/hat.md satır {satir})"
    govde = secim.strip()
    sinir = BOLUM_SINIRI - len(kaynak.encode("utf-8")) - 4
    if len(govde.encode("utf-8")) > sinir:
        govde = govde.encode("utf-8")[:sinir].decode("utf-8", errors="ignore") + " …"
    return govde + kaynak


# --- skill aşaması (MOT-BAS-1b): kurulu skill'ler + `npx skills find`; kurma kişiye sorulur ---------------------------


@dataclass
class Skill:
    ad: str
    aciklama: str
    yol: Path
    puan: float = 0.0


def skill_kokleri(ayar: Ayar, ev: Path | None = None) -> list[Path]:
    """Skill aranan yerler: proje `.claude/skills`, kullanıcı `~/.claude/skills`, eklenti önbelleği (`plugins/cache`)."""
    ev = ev or Path.home()
    return [ayar.kok / ".claude" / "skills", ev / ".claude" / "skills", ev / ".claude" / "plugins" / "cache"]


def _on_bilgi(yol: Path) -> tuple[str, str]:
    """SKILL.md ön bilgisinden `name` ve `description` (YAML ayrıştırıcısız; tek satır ya da `>` / `|` blok)."""
    try:
        satirlar = yol.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "", ""
    if not satirlar or satirlar[0].strip() != "---":
        return "", ""
    alan: dict[str, str] = {}
    son = ""
    for s in satirlar[1:]:
        if s.strip() == "---":
            break
        m = re.match(r"([A-Za-z_-]+):\s*(.*)$", s)
        if m and not s.startswith((" ", "\t")):
            son = m.group(1)
            deger = m.group(2).strip()
            alan[son] = "" if deger in (">", "|", ">-", "|-") else deger.strip("\"'")
        elif son and s.startswith((" ", "\t")):
            alan[son] = (alan[son] + " " + s.strip()).strip()
    return alan.get("name", ""), alan.get("description", "")


def kurulu_skiller(koklar: list[Path]) -> list[Skill]:
    gorulen: set[str] = set()
    sonuc: list[Skill] = []
    for kok in koklar:
        if not kok.is_dir():
            continue
        for y in sorted(kok.rglob("SKILL.md")):
            ad, aciklama = _on_bilgi(y)
            ad = ad or y.parent.name
            if ad in gorulen:
                continue
            gorulen.add(ad)
            sonuc.append(Skill(ad, aciklama, y))
    return sonuc


def amac_sorgusu(ayar: Ayar) -> str:
    """`amac` konulu kararların yalnız cevapları, kayıt sırasıyla (ilki amaç cümlesi); soru metni okunaksızlaştırdığı için
    girmez. Boş ve tekrar eden cevap atlanır; cevaplar `; ` ile birleşir (benzer kartı Amaç, tasarım istemi, skill sorgusu)."""
    from .bilgi import kararlar

    cevaplar: list[str] = []
    for k in kararlar(ayar):
        c = " ".join(k.cevap.split()).rstrip(" .;")
        if k.konu == "amac" and c and c.casefold() not in (x.casefold() for x in cevaplar):
            cevaplar.append(c)
    return "; ".join(cevaplar)


SKILL_EN_AZ_KOK = 2
SKILL_YOK = "skill: yok · hat skill öner"


def paket_skill_satiri(
    ayar: Ayar, baslik: str, dosyalar: list[str], kimlik: str = "", turler: frozenset[str] = frozenset()
) -> str:
    """MOT-KOS-64c: işçi paketinin `skill:` satırı. Madde başlığı ve dosya adı sözcükleri projedeki (`.claude/skills`)
    skill açıklamasıyla eşleşirse en iyi skill'in adı, yoksa `SKILL_YOK` (başlangıç hattı skill aşamasına yönlendirir).
    MOT-BAS-119: adı maddenin iş türü olan skill (`mot-bas`) o türün her paketine gider; adı başka bir iş türü olan skill
    (`turler`) sözcükle eşleşmez. Satır skill dosyasının yolunu taşır: işçinin Skill aracı yok, dosyayı okur."""
    from .olcum import is_turu

    tur = is_turu(kimlik) if kimlik else ""
    skiller = kurulu_skiller([ayar.kok / ".claude" / "skills"])
    sorgu = f"{baslik} " + " ".join(Path(d).stem.replace("_", " ") for d in dosyalar)
    en: tuple[float, Skill | None] = (0.0, None)
    for s in skiller:
        if tur and s.ad == tur:
            en = (float("inf"), s)
            break
        if s.ad in turler:
            continue
        p = skill_puani(sorgu, f"{s.ad} {s.ad.replace('-', ' ')} {s.aciklama}")
        if p > en[0]:
            en = (p, s)
    if en[1] is None:
        return SKILL_YOK
    yol = en[1].yol
    goreli = yol.relative_to(ayar.kok).as_posix() if yol.is_relative_to(ayar.kok) else yol.as_posix()
    return f"skill: {en[1].ad} · önce oku: {goreli}"


def skill_puani(sorgu: str, metin: str) -> float:
    """Sorgu köklerinin skill metninde geçen oranı; İngilizce dolgu sözcükleri sayılmaz ve en az
    `SKILL_EN_AZ_KOK` ortak kök gerekir (sorgu tek kökse bir kök yeter). Tek ortak sözcük (text, notes) eşleşme değildir."""
    ks = kokler(sorgu, ek_dur=DUR_EN)
    if not ks:
        return 0.0
    ortak = len(ks & kokler(metin, ek_dur=DUR_EN))
    if ortak < min(SKILL_EN_AZ_KOK, len(ks)):
        return 0.0
    return ortak / len(ks)


def skill_tara(ayar: Ayar, sorgu: str = "", koklar: list[Path] | None = None, sinir: int = 8) -> str:
    sorgu = sorgu.strip() or amac_sorgusu(ayar)
    if not sorgu:
        raise YhHata('skill: sorgu yok (--sorgu "…" ya da önce amaç kararı: yh karar … konu amac)')
    skiller = kurulu_skiller(koklar if koklar is not None else skill_kokleri(ayar))
    for s in skiller:
        s.puan = skill_puani(sorgu, f"{s.ad} {s.ad.replace('-', ' ')} {s.aciklama}")
    adaylar = sorted((s for s in skiller if s.puan > 0), key=lambda s: (-s.puan, s.ad))[:sinir]
    satirlar = [f"sorgu: {sorgu[:120]}", f"kurulu: {len(skiller)} skill, eşleşen {len(adaylar)}"]
    if sablon := sablon_sor(ayar):  # amaç kararları artık yazılı (MOT-BAS-138a)
        satirlar.append(sablon)
    for s in adaylar:
        satirlar.append(f"  {s.puan:.2f} {s.ad} · {kisa_ad(s.aciklama, 90)}")
    ag = str(ayar.ham.get("arastirma", {}).get("ag", "sor"))
    komut = f'npx skills find "{sorgu[:80]}"'
    if ag == "kapali":
        satirlar.append("dış arama: ağ kapalı ([arastirma] ag = kapali); yalnız kurulu skill'ler")
    else:
        once = "çalıştır" if ag == "izinli" else "önce kişiye sor (ağ + npx indirir), sonra çalıştır"
        satirlar.append(f"dış arama: {komut}  ({once})")
    dugum = _skill_asamasi(ayar)
    satirlar.append(
        'kurma kişiye sorulur: yh sor --kisiye "Şu skill kurulsun mu: <ad>?"'
        + (f" --dugum {dugum}" if dugum else "")
        + " --secenek kur --secenek kurma --oneri kur"
    )
    # EKL-KUR-6e / MOT-BAS-71e: skill aşaması araç aşamasına genişler; yarım zincirle aynı yol (arac.tara: profil +
    # envanter + kullanım + karar), kapatma önerisi kişi onayına gider
    from . import arac

    r = arac.tara(ayar)
    satirlar.append(
        f"araç aşaması: {len(r['kapat'])} kapat, {len(r['koru'])} koru, {len(r['ekle'])} ekle önerisi"
        " (kanca / MCP / LSP / skill / ajan; yh arac denetle, kapatma kişi onayında)"
    )
    satirlar.append(arac.profil_metni(r["profil"]))
    satirlar += [f"  {t} {a}: {n} → {arac.EKLE_YER[t]}" for t, a, n in r["ekle"]]
    # MOT-BAS-19: eksik aday yoksa kapanış ölçüm kanıtıyla (kişi beyanı uydurulmaz); kanit.denetle bunu tanır
    kullan = ", ".join(s.ad for s in adaylar[:5]) or "yok"
    satirlar.append(
        f"aday yoksa kapanış: yh bitti {dugum or '<aşama ID>'} --kanit "
        f'"ölçüm: {len(skiller)} kurulu skill, eşleşen {len(adaylar)} · kullanılır: {kullan} · aday yok"'
    )
    return "\n".join(satirlar)


def _skill_asamasi(ayar: Ayar) -> str:
    m = _asama(Harita.yukle(ayar), "skill")
    return str(m.kod) if m is not None else ""


def _asama(h: Harita, kod: str) -> Any:
    """Hattın açık (bitmemiş) `asama:: <kod>` maddesi; yoksa None. `--hat` seçiliyse yalnız o hat, değilse ilk açık hat."""
    secili = _SECILI.get()
    for ust in hat_ustleri(h):
        if secili and ust.id != secili:
            continue
        for c in ust.cocuklar:
            if c.deger("asama") == kod and h.etkin(c) not in BITMIS:
                return c
    return None


# --- benzer aşaması (MOT-BAS-1c): fikir merdiveni projenin ana fikrine ------------------------------------------------


def benzer(ayar: Ayar, boyut: str = "L") -> str:
    """Benzer aşamasına fikir kartı bağlar (`fikir:: F-NNNN`); kart yoksa amaç kararlarından açar, varsa durumunu söyler."""
    from . import fikir, olay
    from .bicim import alan_yaz, not_yaz

    m = _asama(Harita.yukle(ayar), "benzer")
    if m is None:
        raise YhHata("açık `benzer` aşaması yok (yh hat durum)")
    fid = m.deger("fikir")
    if fid:
        k = fikir.kart_bul(ayar, str(fid))
    else:
        amac = amac_sorgusu(ayar)
        if not amac:
            raise YhHata("amaç kararı yok: önce `amac` aşaması (yh karar … konu amac)")
        k = fikir.ac(ayar, f"Benzer yazılım: {ayar.ad}", amac=amac, boyut=boyut, kaynak="ajan")
        with olay.Kilit(ayar.durum_dizini):
            m = Harita.yukle(ayar).madde(m.id)
            alan_yaz(m.alan.satirlar, m, "fikir", k.id)
            not_yaz(m.alan.yol, m.alan.satirlar)
    satirlar = [f"{m.kod} benzer · {k.id} ({k.durum}, boyut {k.boyut or '-'}) · {k.yol.name}"]
    if k.durum in ("kanitli", "yerlesti"):
        satirlar.append(f'aşama kapanabilir: yh bitti {m.kod} --kanit "fikir: {k.id} {k.durum}"')
    else:
        en_az = fikir.EN_AZ_DEPO.get(k.boyut, 3)
        if str(ayar.ham.get("arastirma", {}).get("ag", "sor")) == "kapali":
            # MOT-BAS-20: ağ kapalı; depo hafızadan yazılmaz, kart iç taramayla kanıtlanır (yerleştirme kişi onayına düşer)
            dis = "dış tarama yok (ag = kapali: `Dış tarama` bölümüne yalnız 'ağ kapalı, yapılmadı' yaz)"
        else:
            dis = f"dış tarama (en az {en_az} depo)"
        satirlar += [
            f"1. merdiven (reference/fikir.md): iç tarama, {dis}, seçilen yol",
            "2. kapalı benzer program varsa tersine mühendislik yalnız önerilir (yasal kopya, kod kopyalanmaz):",
            f'   yh sor --kisiye "Kapalı benzer <ad> için tersine mühendislik yapılsın mı?" --dugum {m.kod}'
            " --secenek yap --secenek yapma --oneri yapma --tur tersine",
            f"3. yh fikir dogrula {k.id}; kanıtlı olunca: yh hat benzer (kapanış komutu verir)",
        ]
    return "\n".join(satirlar)


# --- indirme aşaması (MOT-BAS-1d): gereken dosya / paket / model sorulur, onayla iner, yeri `yh yer indirme` ---------

INDIR_TURLERI = ("paket", "model", "dosya", "depo")
ONAY_SOZLERI = frozenset({"indir", "evet", "onay", "tamam"})


def _indirme_asamasi(h: Harita) -> Any:
    m = _asama(h, "indirme")
    if m is None:
        raise YhHata("açık `indirme` aşaması yok (yh hat durum)")
    return m


def indirme_ekle(ayar: Ayar, ad: str, tur: str, adres: str) -> str:
    """İndirme listesine madde (aşamanın çocuğu) ekler ve onay sorusunu süzgeçten geçirir: her zaman kişiye (madde [?])."""
    from .suzgec import suz

    if tur not in INDIR_TURLERI:
        raise YhHata(f"indirme türü {' | '.join(INDIR_TURLERI)}")
    if not adres.strip():
        raise YhHata("indirme: --adres gerekli (URL, paket@sürüm, model adı)")
    asama = _indirme_asamasi(Harita.yukle(ayar))
    kimlik = ekle(ayar, None, f"İndir ({tur}): {ad}", ust=asama.id, alanlar={"indir": tur, "adres": adres.strip()})
    kod = Harita.yukle(ayar).madde(kimlik).kod
    eylem = "indirilip kurulsun" if tur == "paket" else "indirilsin"
    suz(
        ayar,
        f"Şu {eylem} mı: {ad} ({tur}, {adres.strip()})?",
        kod,
        ["indir", "indirilmesin"],
        "indir",
        tur="indirme",
        geri_donussuz=True,
    )
    return str(kod)


def _onay_kaynagi(ayar: Ayar, kid: str) -> str:
    """Kanit etiketi: vekil onayında 'kişi (vekil)', kişi onayında 'kişi'."""
    from .bilgi import kararlar_bul

    try:
        k = kararlar_bul(ayar, kid)
    except Exception:
        return "kişi"
    return "kişi (vekil)" if k.kaynak == "vekil" else "kişi"


def _onayli(ayar: Ayar, m: Any) -> bool:
    from .bilgi import kararlar_bul
    from .metin import sade

    kid = m.deger("karar")
    if not kid:
        return False
    sozler = sade(kararlar_bul(ayar, str(kid)).cevap).split()
    return bool(sozler) and sozler[0].strip(".,:;!") in ONAY_SOZLERI


def indirme_listesi(ayar: Ayar) -> str:
    from . import dosya

    h = Harita.yukle(ayar)
    asama = _indirme_asamasi(h)
    liste = [c for c in asama.cocuklar if c.deger("indir")]
    satirlar = [f"{asama.kod} indirme · {len(liste)} kayıt"]
    if not liste:
        satirlar += [
            "liste boş. Kişiye tek turda sor: amaca göre gereken dosya / paket / model / depo var mı?",
            '  her biri: yh hat indirme ekle "<ad>" --tur paket|model|dosya|depo --adres <URL | paket@sürüm>',
            f'  hiç yoksa: yh bitti {asama.kod} --kanit "kişi: indirme gerekmez"',
        ]
        return "\n".join(satirlar)
    motor = dosya.motor(ayar)
    for c in liste:
        tur = str(c.deger("indir"))
        durum = h.etkin(c)
        if durum in BITMIS:
            ne = "indi" if durum == "x" else "atlandı"
        elif c.kutu == "?":
            ne = "kişi onayı bekliyor (yh sor bekleyen_sorular)"
        elif not c.deger("karar"):
            ne = f'onay sorusu yok: yh sor --kisiye "…" --dugum {c.kod} --tur indirme --geri-donussuz'
        elif not _onayli(ayar, c):
            ne = f"kişi istemedi ({c.deger('karar')}): yh hat indirme kapat ile iptal edilir"
        elif c.deger("olcum"):
            ne = "kaydedildi: yh hat indirme kapat ile kapanır"
        elif tur == "paket":
            ne = f'onaylı: paket yöneticisiyle kur, sonra yh hat indirme kaydet {c.kod} --kanit "ölçüm: <ad> <sürüm> kurulu"'
        else:
            yer = motor.yer("indirme", str(c.kod))
            ne = f"onaylı: buraya indir {yer} · sonra yh hat indirme kaydet {c.kod} --yol <dosya | klasör>"
        isaret = "x" if durum == "x" else c.kutu
        satirlar.append(f"  [{isaret}] {c.kod} {tur}: {c.deger('adres')} · {ne}")
    if any(c.deger("indir") in ("depo", "dosya") for c in liste):
        satirlar.append("indirilen kod çalıştırılmaz ve kurulmaz; Python ile okunacaksa -I (TASARIM §10)")
    if not _indirme_bekleyen(ayar, h, liste):
        satirlar.append("liste hazır: yh hat indirme kapat (aşama tek seferde kapanır; sonra ekle reddedilir)")
    return "\n".join(satirlar)


def _indirme_bekleyen(ayar: Ayar, h: Harita, liste: list[Any]) -> list[str]:
    """Kapanışı bekleten kayıtlar: kişi cevabı yok ya da onaylı ama ölçülmemiş."""
    return [
        str(c.kod)
        for c in liste
        if h.etkin(c) not in BITMIS and (c.kutu == "?" or not c.deger("karar") or (_onayli(ayar, c) and not c.deger("olcum")))
    ]


def _olc(yol: Path) -> tuple[str, int, int]:
    """Dosyanın sha256'sı; klasörde göreli yol + dosya sha256 satırlarının sha256'sı. (özet, bayt, dosya sayısı)"""
    import hashlib

    def tek(p: Path) -> str:
        s = hashlib.sha256()
        with p.open("rb") as f:
            for parca in iter(lambda: f.read(1 << 20), b""):
                s.update(parca)
        return s.hexdigest()

    if yol.is_file():
        return tek(yol), yol.stat().st_size, 1
    dosyalar = sorted(p for p in yol.rglob("*") if p.is_file())
    if not dosyalar:
        raise YhHata(f"klasör boş: {yol}")
    ozet = hashlib.sha256()
    bayt = 0
    for p in dosyalar:
        ozet.update(f"{p.relative_to(yol).as_posix()}\0{tek(p)}\n".encode())
        bayt += p.stat().st_size
    return ozet.hexdigest(), bayt, len(dosyalar)


def indirme_kaydet(ayar: Ayar, kimlik: str, yol: str = "", kanit: str = "") -> str:
    """Onaylı indirmeyi ölçer (sha256, bayt), `yer::` `ozet::` `olcum::` yazar; kapatmaz (`yh hat indirme kapat`). Dosya
    `yh yer indirme <ID>` altında olmalı."""
    from . import dosya

    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    tur = m.deger("indir")
    if not tur or not any(a.deger("asama") == "indirme" for a in h.atalar(m)):
        raise YhHata(f"{m.kod} indirme listesinde değil (yh hat indirme)")
    if not _onayli(ayar, m):
        raise YhHata(f'{m.kod} kişi onayı yok: önce soru + yh cevap {m.kod} "indir"')
    if h.etkin(m) in BITMIS:
        raise YhHata(f"{m.kod} zaten kapalı [{h.etkin(m)}]")
    if not yol:
        if tur != "paket" or not kanit.strip():
            raise YhHata("kaydet: --yol <dosya | klasör> (paket için --kanit da olur)")
        return _indirme_yaz(ayar, m, (("olcum", kanit.strip()),), kanit.strip())
    yer = dosya.motor(ayar).yer("indirme", str(m.kod)).resolve()
    p = Path(yol).resolve()
    if not p.exists():
        raise YhHata(f"yol yok: {p}")
    if p != yer and yer not in p.parents:
        raise YhHata(f"indirilen yer dışında: {p}\n  yeri: {yer} (yh yer indirme {m.kod})")
    ozet, bayt, adet = _olc(p)
    kanit_metni = f"ölçüm: sha256 {ozet} · {bayt} bayt · {adet} dosya · onay {m.deger('karar')}"
    return _indirme_yaz(ayar, m, (("yer", str(p)), ("ozet", ozet), ("olcum", kanit_metni)), kanit_metni)


def _indirme_yaz(ayar: Ayar, m: Any, alanlar: tuple[tuple[str, str], ...], kanit_metni: str) -> str:
    """Ölçümü maddeye yazar, kapatmaz: ilk kayıt aşamayı erken bitirmesin (kapanış toplu, `yh hat indirme kapat`)."""
    from . import olay
    from .bicim import alan_yaz, not_yaz

    with olay.Kilit(ayar.durum_dizini):
        for ad, deger in alanlar:
            mm = Harita.yukle(ayar).madde(m.id)
            alan_yaz(mm.alan.satirlar, mm, ad, deger)
            not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{m.kod} kaydedildi: {kanit_metni}; liste bitince yh hat indirme kapat"


def indirme_kapat(ayar: Ayar) -> str:
    """Kaydedilenleri ölçüm kanıtıyla kapatır, kişinin istemediklerini iptal eder. Cevapsız ya da ölçülmemiş kayıt varsa
    hiçbirine dokunmaz (aşama tek seferde kapanır, kararlar gibi)."""
    from .islem import bitti, iptal

    h = Harita.yukle(ayar)
    asama = _indirme_asamasi(h)
    liste = [c for c in asama.cocuklar if c.deger("indir")]
    if not liste:
        raise YhHata(f'liste boş: indirme gerekmiyorsa yh bitti {asama.kod} --kanit "kişi: indirme gerekmez"')
    bekleyen = _indirme_bekleyen(ayar, h, liste)
    if bekleyen:
        raise YhHata(f"bekleyen kayıt: {', '.join(bekleyen)} (yh hat indirme)")
    acik = [c for c in liste if h.etkin(c) not in BITMIS]
    for c in acik:
        if _onayli(ayar, c):
            bitti(ayar, c.id, str(c.deger("olcum")))
        else:
            iptal(ayar, c.id, f"kişi: indirilmesin {c.deger('karar')}")
    return f"{len(acik)} kayıt kapandı; aşama kapandı (yh hat durum)"


# --- dallar aşaması (MOT-BAS-1e): şablon önerisi + Claude'un eklediği dallar, tek turda kişi onayı, alan notları ---------

ONAY_DAL = ONAY_SOZLERI | {"onayla", "onaylandı", "olur"}
EVRE_ADLARI = ("temel", "cekirdek", "yuzey", "son")
DAL_KODU = re.compile(r"[A-Z0-9ÇĞİÖŞÜ]+(-[A-Z0-9ÇĞİÖŞÜ]+)+")


def _dallar_asamasi(h: Harita) -> Any:
    m = _asama(h, "dallar")
    if m is None:
        raise YhHata("açık `dallar` aşaması yok (yh hat durum)")
    return m


def dal_evresi(ayar: Ayar, kat: str) -> tuple[str, bool]:
    """Kategorinin evresi, sürekli mi: `[proje] profil` adlı evre profili önde, yoksa kategorinin (ya da şablonun) evresi."""
    ad = str(ayar.ham.get("proje", {}).get("profil", "")).strip()
    prof = (ayar.ham.get("evre_profil") or sablon_oku(ayar.sablon).get("evre_profil") or {}).get(ad) if ad else None
    k = next((x for x in ayar.kategoriler if x.kod == kat), None)
    if prof and kat in prof.get("evre", {}):
        return str(prof["evre"][kat]), kat in [str(x) for x in prof.get("surekli", [])]
    if prof and k is not None:
        return k.evre, kat in [str(x) for x in prof.get("surekli", [])]
    if k is not None and k.evre:
        return k.evre, k.surekli
    # projede yoksa şablonun
    sk: dict[str, Any] = next((x for x in sablon_oku(ayar.sablon).get("kategori", []) if x.get("kod") == kat), {})
    return str(sk.get("evre", "")), bool(sk.get("surekli", False))


def dal_onerileri(ayar: Ayar) -> list[dict[str, str]]:
    """Şablonun (ya da projenin) `[[dal]]` önerileri: kod (KAT-ALAN), ad, amac; kategori projede yoksa adı (`yenikat`)."""
    sab = sablon_oku(ayar.sablon)
    liste: list[dict[str, Any]] = ayar.ham.get("dal") or sab.get("dal") or []
    sab_kat = {str(k["kod"]): str(k["ad"]) for k in sab.get("kategori", [])}
    var = {k.kod for k in ayar.kategoriler}
    sonuc = []
    for d in liste:
        kod = str(d["kod"]).upper()
        kat = kod.split("-")[0]
        yenikat = "" if kat in var else str(d.get("kategori_ad") or sab_kat.get(kat, ""))
        evre, surekli = dal_evresi(ayar, kat)
        evre = str(d.get("evre") or evre)
        sonuc.append({"kod": kod, "ad": str(d["ad"]), "amac": str(d.get("amac", "")), "yenikat": yenikat, "evre": evre,
                      "surekli": "1" if (surekli or d.get("surekli")) else ""})
    return sonuc


def _dal_cocuklari(h: Harita, asama: Any, acik: bool = True) -> list[Any]:
    return [c for c in asama.cocuklar if c.deger("anadal") and (not acik or h.etkin(c) not in BITMIS)]


def _dal_kodlari(h: Harita, asama: Any) -> str:
    return ",".join(sorted(str(c.deger("anadal")).upper() for c in _dal_cocuklari(h, asama)))


def _hat_siniri(asama: Any) -> list[str]:
    """Aşamanın hattı dal hattıysa (`dal::`) dalları: o hatta yalnız bu dallara düşen ana dal önerilir. Boş: sınır yok."""
    return hat_dallari(asama.ust) if asama.ust is not None else []


def dal_ekle(
    ayar: Ayar, ad: str, kod: str, amac: str = "", kategori_ad: str = "", evre: str = "", surekli: bool | None = None
) -> str:
    """Ana dal önerisi: aşamanın çocuğu (`anadal:: KAT-ALAN`). Kategori projede yoksa `kategori_ad` ile yeni kategori önerilir."""
    kod = kod.strip().upper()
    if not DAL_KODU.fullmatch(kod):
        raise YhHata(f"dal kodu `KAT-ALAN` biçiminde olmalı: {kod or '(boş)'}")
    if not ad.strip():
        raise YhHata("dal: ad gerekli")
    h = Harita.yukle(ayar)
    asama = _dallar_asamasi(h)
    if kod in _dal_kodlari(h, asama).split(","):
        raise YhHata(f"dal zaten önerili: {kod}")
    sinir = _hat_siniri(asama)
    if sinir and not any(kesisir(kod, d) for d in sinir):
        raise YhHata(f"dal hattı yalnız kendi dalını önerir ({', '.join(sinir)}): {kod}")
    kat = kod.split("-")[0]
    alanlar = {"anadal": kod}
    if amac.strip():
        alanlar["amac"] = amac.strip()
    if kat not in {k.kod for k in ayar.kategoriler}:
        if not kategori_ad.strip():
            raise YhHata(f'kategori yok: {kat} (yeni kategori için --kategori-ad "<ad>")')
        alanlar["yenikat"] = kategori_ad.strip()
    ev, sur = dal_evresi(ayar, kat)
    ev = evre.strip() or ev
    if ev not in ("", *EVRE_ADLARI):
        raise YhHata(f"geçersiz evre: {ev} (geçerli: {', '.join(EVRE_ADLARI)})")
    if ev:
        alanlar["evre"] = ev
    if (sur if surekli is None else surekli) and ev != "son":
        alanlar["surekli"] = "evet"
    kimlik = ekle(ayar, None, f"Dal: {kod} {ad.strip()}", ust=asama.id, alanlar=alanlar)
    return str(Harita.yukle(ayar).madde(kimlik).kod)


def dal_sablondan(ayar: Ayar) -> list[str]:
    """Şablon önerilerini ekler; aynı kodlu öneri ya da var olan alan atlanır. Claude sonra projeye göre ekler / iptal eder."""
    h = Harita.yukle(ayar)
    asama = _dallar_asamasi(h)
    var = set(_dal_kodlari(h, asama).split(",")) | {n.kod.upper() for n in h.notlar if n.kod}
    oneriler = _sinirda(dal_onerileri(ayar), _hat_siniri(asama))
    return [
        dal_ekle(ayar, d["ad"], d["kod"], d["amac"], d["yenikat"], d["evre"], bool(d["surekli"]))
        for d in oneriler
        if d["kod"] not in var
    ]


def _sinirda(oneriler: list[dict[str, str]], sinir: list[str]) -> list[dict[str, str]]:
    return [d for d in oneriler if not sinir or any(kesisir(d["kod"], s) for s in sinir)]


def _dal_adi(c: Any) -> str:
    return str(c.baslik).removeprefix("Dal: ").removeprefix(str(c.deger("anadal"))).strip()


def _dal_satiri(c: Any) -> str:
    kod = str(c.deger("anadal"))
    ek = f" (yeni kategori {kod.split('-')[0]} {c.deger('yenikat')})" if c.deger("yenikat") else ""
    ev = f" [{c.deger('evre')}{', sürekli' if c.deger('surekli') else ''}]" if c.deger("evre") else ""
    return f"{kod} {_dal_adi(c)}{ev}{ek}"


def dal_sor(ayar: Ayar) -> str:
    """Bütün açık önerileri tek soruda kişiye sorar (her zaman kişiye). Sorulan liste `dallar::` olarak aşamaya yazılır."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    h = Harita.yukle(ayar)
    asama = _dallar_asamasi(h)
    liste = _dal_cocuklari(h, asama)
    if not liste:
        raise YhHata("dal önerisi yok: yh hat dallar ekle --sablon, sonra projeye göre ekle")
    kodlar = _dal_kodlari(h, asama)
    sonuc = suz(
        ayar,
        "Ana dallar şunlar olsun mu: " + "; ".join(_dal_satiri(c) for c in liste) + "?",
        str(asama.kod),
        ["onayla", "değiştir"],
        "onayla",
        tur="dallar",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(asama.id)
        alan_yaz(mm.alan.satirlar, mm, "dallar", kodlar)
        if sonuc.karar == "OTONOM":
            alan_yaz(mm.alan.satirlar, mm, "karar", sonuc.kaynak)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{asama.kod} [?] onay sorusu kişiye: {len(liste)} dal ({kodlar})"


def _dal_onayi(ayar: Ayar, h: Harita, asama: Any) -> tuple[str, str]:
    """(durum, karar); durum: yok | bekliyor | degisti | red | onay. Onaydan sonra liste değişirse onay geçmez."""
    from .bilgi import kararlar_bul
    from .metin import sade

    if asama.kutu == "?":
        return "bekliyor", ""
    kid = asama.deger("karar")
    if not kid or not asama.deger("dallar"):
        return "yok", ""
    if _dal_kodlari(h, asama) != str(asama.deger("dallar")):
        return "degisti", str(kid)
    sozler = sade(kararlar_bul(ayar, str(kid)).cevap).split()
    return ("onay" if sozler and sozler[0].strip(".,:;!") in ONAY_DAL else "red"), str(kid)


SONRAKI_DAL = {
    "yok": "sıradaki: yh hat dallar sor (bütün liste tek soruda kişiye)",
    "bekliyor": 'kişi onayı bekliyor (yh sor bekleyen_sorular); cevap: yh cevap <aşama> "onayla" | "<değişiklik>"',
    "degisti": "liste onaydan sonra değişti: yh hat dallar sor (yeniden)",
    "red": "kişi değişiklik istedi: listeyi düzelt (ekle / yh iptal <ID>), sonra yh hat dallar sor",
    "onay": "onaylı: yh hat dallar uygula (alan notları açılır, aşama kapanır)",
}


def dal_listesi_metni(ayar: Ayar) -> str:
    h = Harita.yukle(ayar)
    asama = _dallar_asamasi(h)
    liste = _dal_cocuklari(h, asama, acik=False)
    durum, kid = _dal_onayi(ayar, h, asama)
    satirlar = [f"{asama.kod} dallar · {len(liste)} öneri · onay: {durum}{f' ({kid})' if kid else ''}"]
    if not liste:
        sinir = _hat_siniri(asama)
        if sinir:
            satirlar.append(f"dal hattı: yalnız {', '.join(sinir)} önerilir")
        satirlar.append("liste boş. Şablon önerileri (yh hat dallar ekle --sablon):")
        for d in _sinirda(dal_onerileri(ayar), sinir):
            yeni = f" (yeni kategori {d['yenikat']})" if d["yenikat"] else ""
            ev = f" [{d['evre']}{', sürekli' if d['surekli'] else ''}]" if d["evre"] else ""
            satirlar.append(f"  {d['kod']} {d['ad']}{ev}{yeni} · {d['amac']}")
        satirlar.append('projeye göre ekle: yh hat dallar ekle "<ad>" --kod KAT-ALAN --amac "…" [--kategori-ad "<ad>"]')
        return "\n".join(satirlar)
    for c in liste:
        e = h.etkin(c)
        amac = f" · {c.deger('amac')}" if c.deger("amac") else ""
        satirlar.append(f"  [{e if e in BITMIS else c.kutu}] {c.kod} {_dal_satiri(c)}{amac}")
    satirlar.append(SONRAKI_DAL[durum])
    return "\n".join(satirlar)


def _kategori_ekle(ayar: Ayar, kod: str, ad: str) -> None:
    """`[[kategori]]` + kategori notu; projede liste yoksa şablonunki de yazılır (proje listesi yerine geçer)."""
    from .ayar import AYAR_ADI
    from .bicim import not_yaz
    from .islem import kategori_not_adi

    yol = ayar.kok / AYAR_ADI
    satirlar = yol.read_text(encoding="utf-8").splitlines()
    while satirlar and not satirlar[-1].strip():
        satirlar.pop()
    onceki = [] if ayar.ham.get("kategori") else [(k.kod, k.ad) for k in ayar.kategoriler]
    for k, a in [*onceki, (kod, ad)]:
        satirlar += ["", "[[kategori]]", f'kod = "{k}"', f'ad = "{a}"']
    not_yaz(yol, satirlar)
    kat_not = ayar.harita / "kategoriler" / f"{kategori_not_adi(ad)}.md"
    if not kat_not.exists():
        not_yaz(kat_not, ["---", "tur: kategori", f"kod: {kod}", "---", f"# {ad}", ""])


def _kategori_evre_yaz(ayar: Ayar, kod: str, evre: str, surekli: bool) -> None:
    """Kategori bloğunun `evre` / `surekli` satırını yazar (liste projede yoksa önce şablonunki kopyalanır)."""
    from .ayar import AYAR_ADI
    from .bicim import not_yaz

    yol = ayar.kok / AYAR_ADI
    satirlar = yol.read_text(encoding="utf-8").splitlines()
    if not ayar.ham.get("kategori"):
        while satirlar and not satirlar[-1].strip():
            satirlar.pop()
        for k in ayar.kategoriler:
            satirlar += ["", "[[kategori]]", f'kod = "{k.kod}"', f'ad = "{k.ad}"']
    bas = next(
        (i for i, x in enumerate(satirlar) if i and x.strip() == f'kod = "{kod}"' and satirlar[i - 1].strip() == "[[kategori]]"),
        None,
    )
    if bas is None:
        return
    son = bas + 1
    while son < len(satirlar) and satirlar[son].strip() and not satirlar[son].startswith("["):
        son += 1
    blok = [x for x in satirlar[bas:son] if not re.match(r"\s*(evre|surekli)\s*=", x)]
    blok += [f'evre = "{evre}"', *(["surekli = true"] if surekli else [])]
    satirlar[bas:son] = blok
    not_yaz(yol, satirlar)


def dal_uygula(ayar: Ayar) -> str:
    """Onaylı listeden alan notlarını açar (yeni kategori önce ayara yazılır); her öneri kanıtla kapanır, aşama kendiliğinden."""
    from .ayar import yukle
    from .islem import alan_ac, bitti

    h = Harita.yukle(ayar)
    asama = _dallar_asamasi(h)
    durum, kid = _dal_onayi(ayar, h, asama)
    if durum != "onay":
        raise YhHata(f"dallar onaylı değil ({durum}): yh hat dallar")
    acilan = []
    for c in _dal_cocuklari(h, asama):
        kod = str(c.deger("anadal")).upper()
        kat = kod.split("-")[0]
        if kat not in {k.kod for k in ayar.kategoriler}:
            if not c.deger("yenikat"):
                raise YhHata(f"{c.kod}: kategori yok {kat} ve yeni kategori adı yok")
            _kategori_ekle(ayar, kat, str(c.deger("yenikat")))
            ayar = yukle(ayar.kok)
        if c.deger("evre"):
            _kategori_evre_yaz(ayar, kat, str(c.deger("evre")), bool(c.deger("surekli")))
            ayar = yukle(ayar.kok)
        var = next((n for n in Harita.yukle(ayar).notlar if (n.kod or "").upper() == kod), None)
        if var is not None:
            kanit = f"{_onay_kaynagi(ayar, kid)}: onay {kid} · alan var {var.yol.name}"
        else:
            yol = alan_ac(ayar, kod, _dal_adi(c), kat, amac=str(c.deger("amac") or ""))
            kanit = f"{_onay_kaynagi(ayar, kid)}: onay {kid} · alan {yol.relative_to(ayar.harita).as_posix()}"
        bitti(ayar, c.id, kanit)
        acilan.append(kod)
    return f"{asama.kod} dallar: {len(acilan)} alan ({', '.join(acilan)}); aşama kapandı (yh hat durum)"


# --- kararlar aşaması (MOT-BAS-1f): şablon konuları (dil, altyapı, tasarım) önerili soru; brandkit yoksa örnek istemi -----

BRANDKIT_RE = re.compile(r"(?i)brand|marka|design[-_ ]?system|tasar[ıi]m[-_ ]?dili|design[-_ ]?tokens|tokens\.json")
ATLA_DIZIN = frozenset({".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".obsidian"})


def _kararlar_asamasi(h: Harita) -> Any:
    m = _asama(h, "kararlar")
    if m is None:
        raise YhHata("açık `kararlar` aşaması yok (yh hat durum)")
    return m


def karar_konulari(ayar: Ayar) -> list[dict[str, str]]:
    """Şablonun (ya da projenin) `[[hat_karar]]` konuları: konu, soru, ipucu."""
    liste: list[dict[str, Any]] = ayar.ham.get("hat_karar") or sablon_oku(ayar.sablon).get("hat_karar") or []
    return [{"konu": str(d["konu"]), "soru": str(d["soru"]), "ipucu": str(d.get("ipucu", ""))} for d in liste]


def brandkit_bul(ayar: Ayar, derinlik: int = 3) -> list[Path]:
    """Projede brandkit / tasarım dili izi: `[tasarim] brandkit` ayarı ya da adı eşleşen dosya / klasör (harita dışı, sığ)."""
    ayarli = ayar.ham.get("tasarim", {}).get("brandkit")
    if ayarli:
        p = Path(str(ayarli))
        p = p if p.is_absolute() else ayar.kok / p
        return [p] if p.exists() else []
    bulunan: list[Path] = []
    harita = ayar.harita.resolve()

    def gez(d: Path, kalan: int) -> None:
        try:
            ogeler = sorted(d.iterdir())
        except OSError:
            return
        for p in ogeler:
            if p.name in ATLA_DIZIN or p.resolve() == harita:
                continue
            if BRANDKIT_RE.search(p.name):
                bulunan.append(p)
            elif p.is_dir() and kalan > 1:
                gez(p, kalan - 1)

    gez(ayar.kok, derinlik)
    return bulunan[:5]


YON_SAYISI = 3
YON_SORUSU = "Tasarım dili hangi yönde olsun?"
# MOT-BAS-72d (F-0039): her ürüne uyan boş tarif sözcükleri yön adında / ruhunda yasak; ad değiştir testi istemde
YASAK_TARIF = ("temiz", "modern", "şık", "minimal")
_YASAK_RE = re.compile(r"(?<!\w)(?:" + "|".join(YASAK_TARIF) + r")\w*", re.IGNORECASE)
AD_TESTI = (
    "Ad değiştir testi: ürünün adını başka bir ürünün adıyla değiştir; ekran ve yön yine uyuyorsa yön bu ürüne özgü"
    " değil, yeniden kur."
)


def yasak_tarif(metin: str) -> list[str]:
    """Metindeki yasak tarif sözcükleri (ekli biçimler dahil: "minimalist", "şıklık"), sırayla, tekrarsız."""
    bulunan: list[str] = []
    for m in _YASAK_RE.finditer(metin):
        if (k := m.group(0).casefold()) not in bulunan:
            bulunan.append(k)
    return bulunan


def tasarim_istemi(ayar: Ayar) -> str:
    """Brandkit yoksa: amaçtan 3 tasarım yönü istemi (görsel / tasarım aracına verilir). Her yön tek satır `YÖN n: ad — ruh`
    biçiminde döner; satırlar olduğu gibi `yh hat kararlar yon` seçeneği olur, kişi tek soruda birini seçer (MOT-BAS-43a)."""
    amac = amac_sorgusu(ayar) or f"{ayar.ad} (amaç kararı yok: önce `amac` aşaması)"
    return "\n".join(
        [
            f"Bir yazılım ürünü için birbirinden belirgin ayrılan {YON_SAYISI} tasarım yönü üret.",
            f"Ürün ve amaç: {amac}",
            "Yönler amaçtan çıksın: kullanıcının kim olduğu, ürünü nerede ve ne sıklıkla kullandığı, ne hissetmesi gerektiği.",
            "Her yön için:",
            "- ad ve tek cümle ruh (ör. sakin, teknik, oyunsu) + bu amaca neden uyduğu;",
            "- renk paleti: 5 renk, hex, rolüyle (ana, ikincil, vurgu, yüzey, metin); açık ve koyu tema;",
            "- yazı tipleri: başlık + gövde, ücretsiz lisanslı;",
            "- köşe yarıçapı, boşluk ölçeği, gölge; ikon tarzı;",
            "- ana ekranın kısa tarifi ve bir örnek görsel.",
            "Metin / arka plan karşıtlığı en az 4.5:1. Var olan bir markayı taklit etme.",
            AD_TESTI,
            f"Yasak tarif sözcükleri (her ürüne uyar, bir şey söylemez): {', '.join(YASAK_TARIF)}. Yerine somut özellik yaz"
            " (ör. yoğun tablo, tek renk vurgu, el yazısı başlık).",
            "Sonda her yönü tek satırda özetle, en uygun olan önde:",
            *(f"YÖN {n}: <ad> — <ruh, en çok 8 sözcük>" for n in range(1, YON_SAYISI + 1)),
            "Bu satırlar kişiye tek soruda sorulur: "
            + "yh hat kararlar yon "
            + " ".join(f'--secenek "<YÖN {n}>"' for n in range(1, YON_SAYISI + 1))
            + ' --gerekce "<öndekinin neden uyduğu>"',
            # MOT-BAS-72d: yeni hatta arayüz yazıldıkça aynı denetim (yarım hatta yapı adımı özetler)
            "Arayüz dosyası yazıldıkça: yh hat kararlar iz (yapay görünüm izleri; düzeltme kişi onayıyla tasarım skill'inde).",
        ]
    )


def yon_sec(ayar: Ayar, yonler: list[str], oneri: str = "", gerekce: str = "") -> str:
    """İstemden gelen 3 yönü `tasarim` konusunda tek önerili soruya çevirir (öneri verilmezse ilk yön). Brandkit izi varsa
    yön üretilmez: öneri ona uymalı (`yh hat kararlar ekle tasarim`)."""
    temiz = [re.sub(r"^\s*YÖN\s*\d+\s*:\s*", "", y, flags=re.IGNORECASE).strip() for y in yonler]
    temiz = [y for y in temiz if y]
    if len(temiz) != YON_SAYISI or len({y.casefold() for y in temiz}) != YON_SAYISI:
        raise YhHata(f"yön seçimi: tam {YON_SAYISI} ayrı --secenek gerekli (yh hat kararlar istem çıktısındaki YÖN satırları)")
    if yasak := [f"{y} ({', '.join(k)})" for y in temiz if (k := yasak_tarif(y))]:
        raise YhHata(f"yön boş tarif sözcüğü taşıyor: {'; '.join(yasak)}; somut özellik yaz ({AD_TESTI})")
    iz = brandkit_bul(ayar)
    if iz:
        yollar = ", ".join(str(p.relative_to(ayar.kok)) if p.is_relative_to(ayar.kok) else str(p) for p in iz)
        raise YhHata(f"brandkit izi var: {yollar}; yön üretilmez, öneri ona uysun (yh hat kararlar ekle tasarim)")
    oneri = re.sub(r"^\s*YÖN\s*\d+\s*:\s*", "", oneri, flags=re.IGNORECASE).strip() or temiz[0]
    if oneri not in temiz:
        raise YhHata(f"öneri seçeneklerden biri olmalı: {oneri}")
    sirali = [oneri, *(y for y in temiz if y != oneri)]
    return karar_ekle(ayar, "tasarim", YON_SORUSU, sirali, oneri, gerekce or "amaca en uyan yön önde (yh hat kararlar istem)")


def _karar_cocuklari(h: Harita, asama: Any) -> list[Any]:
    return [c for c in asama.cocuklar if c.deger("konu")]


def karar_ekle(
    ayar: Ayar, konu: str, soru: str, secenekler: list[str], oneri: str, gerekce: str = "", kapsam: str = "proje"
) -> str:
    """Konu sorusu (aşamanın çocuğu, `konu::`) açar ve süzgeçten geçirir. Önceki karar / otonom kapsam cevaplarsa `karar::`
    yazılır; SOR ise madde [?] olur, cevap `yh cevap` (konu karar notuna geçer). Kapanış toplu: `yh hat kararlar kapat`
    (konular tek tek kapanırsa aşama erken biter)."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    konu = konu.strip().lower()
    if not re.fullmatch(r"[a-zçğıöşü0-9_-]+", konu):
        raise YhHata(f"konu tek sözcük olmalı: {konu or '(boş)'}")
    if not soru.strip():
        raise YhHata("karar: --soru gerekli")
    if len([s for s in secenekler if s.strip()]) < 2 or not oneri.strip():
        raise YhHata("karar önerili sorulur: en az 2 --secenek ve --oneri")
    h = Harita.yukle(ayar)
    asama = _kararlar_asamasi(h)
    if any(c.deger("konu") == konu and h.etkin(c) not in BITMIS for c in _karar_cocuklari(h, asama)):
        raise YhHata(f"konu zaten açık: {konu} (yh hat kararlar)")
    alanlar = {"konu": konu, **({"gerekce": gerekce.strip()} if gerekce.strip() else {})}
    kimlik = ekle(ayar, None, f"Karar ({konu}): {soru.strip()}", ust=asama.id, alanlar=alanlar)
    kod = str(Harita.yukle(ayar).madde(kimlik).kod)
    s = suz(ayar, soru.strip(), kod, secenekler, oneri.strip(), tur="karar", konu=konu)
    if s.karar == "SOR":
        return f"{kod} [?] kişiye: {soru.strip()} (öneri {oneri.strip()})"
    kid = s.kaynak.split()[0]
    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(kimlik)
        alan_yaz(mm.alan.satirlar, mm, "karar", kid)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{kod} {s.karar}: {s.metin} ({s.kaynak}); sorulmadı, yh hat kararlar kapat ile kapanır"


def _karar_kaniti(ayar: Ayar, kid: str) -> str:
    from .bilgi import kararlar_bul

    k = kararlar_bul(ayar, kid)
    if k.kaynak == "kisi":
        return f"kişi: karar {k.id} · {k.cevap[:80]}"
    return f"kişi: otonom kapsam izni ([kurallar] otonom_kapsam) · karar {k.id} ({k.kaynak})"


def karar_gec(ayar: Ayar, konu: str, neden: str) -> str:
    """Şablon konusu bu projede gereksizse: `gec::` nedenli madde açılır (konu eksik sayılmaz), `kapat` iptal eder."""
    if not neden.strip():
        raise YhHata("geç: --neden gerekli")
    konu = konu.strip().lower()
    h = Harita.yukle(ayar)
    asama = _kararlar_asamasi(h)
    if any(c.deger("konu") == konu and h.etkin(c) not in BITMIS for c in _karar_cocuklari(h, asama)):
        raise YhHata(f"konu zaten açık: {konu} (yh hat kararlar)")
    kimlik = ekle(ayar, None, f"Karar ({konu}): gerekmez", ust=asama.id, alanlar={"konu": konu, "gec": neden.strip()})
    return f"{Harita.yukle(ayar).madde(kimlik).kod} geçilecek: {neden.strip()} (yh hat kararlar kapat)"


def karar_kapat(ayar: Ayar) -> str:
    """Cevaplanmış konuları kanıtla kapatır, geçilenleri iptal eder. Şablon konusu eksikse ya da cevapsız konu varsa hiçbirine
    dokunmaz (aşama tek seferde kapanır)."""
    from .islem import bitti, iptal

    h = Harita.yukle(ayar)
    asama = _kararlar_asamasi(h)
    cocuklar = _karar_cocuklari(h, asama)
    eksik = [k["konu"] for k in karar_konulari(ayar) if k["konu"] not in {c.deger("konu") for c in cocuklar}]
    if eksik:
        raise YhHata(f"şablon konusu eksik: {', '.join(eksik)} (yh hat kararlar ekle | gec)")
    acik = [c for c in cocuklar if h.etkin(c) not in BITMIS]
    bekleyen = [str(c.kod) for c in acik if not c.deger("gec") and (c.kutu == "?" or not c.deger("karar"))]
    if bekleyen:
        raise YhHata(f"cevapsız konu: {', '.join(bekleyen)} (yh sor bekleyen_sorular)")
    for c in acik:
        if c.deger("gec"):
            iptal(ayar, c.id, f"geçildi: {c.deger('gec')}")
        else:
            bitti(ayar, c.id, _karar_kaniti(ayar, str(c.deger("karar"))))
    return f"{len(acik)} konu kapandı; aşama kapandı (yh hat durum)"


def kararlar_listesi(ayar: Ayar) -> str:
    from .bilgi import kararlar_bul

    h = Harita.yukle(ayar)
    asama = _kararlar_asamasi(h)
    cocuklar = _karar_cocuklari(h, asama)
    satirlar = [f"{asama.kod} kararlar · {len(cocuklar)} konu"]
    for c in cocuklar:
        e = h.etkin(c)
        if e == "-":
            ne = f"geçildi ({c.deger('iptal') or '-'})"
        elif c.deger("gec"):
            ne = f"geçilecek: {c.deger('gec')}"
        elif e == "x":
            ne = f"karar {c.deger('karar')}"
        elif c.kutu == "?":
            ne = "kişi cevabı bekliyor (yh sor bekleyen_sorular)"
        elif c.deger("karar"):
            kr = kararlar_bul(ayar, str(c.deger("karar")))
            ne = f"cevaplandı {kr.id}: {kr.cevap[:60]} · yh hat kararlar kapat"
        else:
            ne = "soru yok"
        satirlar.append(f"  [{e if e in BITMIS else c.kutu}] {c.kod} {c.deger('konu')}: {ne}")
    var = {c.deger("konu") for c in cocuklar}
    for k in karar_konulari(ayar):
        if k["konu"] in var:
            continue
        satirlar.append(f"  eksik {k['konu']}: {k['soru']} · {k['ipucu']}")
        satirlar.append(
            f'    yh hat kararlar ekle {k["konu"]} --soru "…" --secenek <önerilen> --secenek <diğer> --oneri <önerilen>'
            ' --gerekce "…"  |  yh hat kararlar gec ' + f'{k["konu"]} --neden "…"'
        )
    tasarim_acik = any(k["konu"] == "tasarim" for k in karar_konulari(ayar)) and not any(
        c.deger("konu") == "tasarim" and h.etkin(c) in BITMIS for c in cocuklar
    )
    if tasarim_acik:
        iz = brandkit_bul(ayar)
        if iz:
            satirlar.append(
                "brandkit izi: " + ", ".join(str(p.relative_to(ayar.kok)) for p in iz) + " (önce oku, öneri buna uysun)"
            )
        else:
            satirlar.append(
                "brandkit yok: yh hat kararlar istem (amaçtan 3 yön) → yh hat kararlar yon --secenek … ×3 (tek soru)"
                " → seçilince yh hat kararlar brandkit --renk ana=#hex …"
            )
    satirlar.append("projeye özgü karar (dallardan): yh hat kararlar ekle <konu> --soru … (en çok 3 seçenek, öneri önde)")
    return "\n".join(satirlar)


# --- maddeler aşaması (MOT-BAS-1g): ana dal sırayla alt dal + madde, dal başına tek onay; Harita.canvas + Obsidian -----


def _maddeler_asamasi(h: Harita) -> Any:
    m = _asama(h, "maddeler")
    if m is None:
        raise YhHata("açık `maddeler` aşaması yok (yh hat durum)")
    return m


def _onayli_dallar(h: Harita, asama: Any) -> list[str]:
    """Aynı hattın `dallar` aşamasında onayla kapanmış ana dallar (not sırasıyla)."""
    ust = asama.ust
    dal_asamasi = next((c for c in ust.cocuklar if c.deger("asama") == "dallar"), None) if ust is not None else None
    if dal_asamasi is None:
        return []
    return [str(c.deger("anadal")).upper() for c in dal_asamasi.cocuklar if c.deger("anadal") and h.etkin(c) == "x"]


def _dal_notu(h: Harita, kod: str) -> Any:
    return next((n for n in h.notlar if (n.kod or "").upper() == kod.upper()), None)


def _alt_cocuklari(asama: Any) -> list[Any]:
    return [c for c in asama.cocuklar if c.deger("altdal")]


def _canli(n: Any) -> list[Any]:
    return [m for m in n.maddeler if m.kutu != "-"] if n is not None else []


def _imza(n: Any) -> str:
    """Dal notundaki iptal olmayan maddelerin (kimlik + başlık) özeti: onaydan sonra ağaç değişirse onay geçmez."""
    import hashlib

    satirlar = sorted(f"{m.id}\t{m.baslik}" for m in _canli(n))
    return hashlib.sha256("\n".join(satirlar).encode("utf-8")).hexdigest()[:12]


def _sayim(n: Any) -> tuple[int, int]:
    """(alt dal, madde): alt dal = notun üst düzey maddesi, madde = onun altındakiler (her derinlik)."""
    canli = _canli(n)
    alt = [m for m in canli if m.ust is None]
    return len(alt), len(canli) - len(alt)


def maddeler_ac(ayar: Ayar, kodlar: str = "") -> list[str]:
    """Her ana dal için aşamanın altına sıralı onay maddesi (`altdal:: KAT-ALAN`, öncekine bağımlı) açar. Dallar `dallar`
    aşamasında onaylananlardır; yoksa `kodlar` (virgüllü KAT-ALAN). Var olan dal atlanır, yeni dal zincirin sonuna eklenir."""
    h = Harita.yukle(ayar)
    asama = _maddeler_asamasi(h)
    istenen = [k.strip().upper() for k in kodlar.split(",") if k.strip()] or _onayli_dallar(h, asama)
    if not istenen:
        raise YhHata("ana dal yok: önce `dallar` aşaması (yh hat dallar) ya da --kod KAT-ALAN,…")
    eksik = [k for k in istenen if _dal_notu(h, k) is None]
    if eksik:
        raise YhHata(f"alan notu yok: {', '.join(eksik)} (yh hat dallar uygula ya da yh alan)")
    cocuklar = _alt_cocuklari(asama)
    var = {str(c.deger("altdal")).upper() for c in cocuklar}
    onceki: str | None = cocuklar[-1].id if cocuklar else None
    acilan = []
    for kod in istenen:
        if kod in var:
            continue
        n = _dal_notu(h, kod)
        baslik = next((s[2:].strip() for s in n.satirlar if s.startswith("# ")), "") or n.yol.stem
        onceki = ekle(
            ayar,
            None,
            f"Alt dallar ve maddeler: {kod} {baslik}",
            ust=asama.id,
            bagimli=[onceki] if onceki else None,
            alanlar={"altdal": kod},
        )
        var.add(kod)
        acilan.append(kod)
    return acilan


def _alt_onayi(ayar: Ayar, h: Harita, c: Any) -> tuple[str, str]:
    """(durum, karar); durum: yok | bekliyor | degisti | red | onay (dallar aşamasıyla aynı kural)."""
    from .bilgi import kararlar_bul
    from .metin import sade

    if c.kutu == "?":
        return "bekliyor", ""
    kid = c.deger("karar")
    if not kid or not c.deger("imza"):
        return "yok", ""
    if _imza(_dal_notu(h, str(c.deger("altdal")))) != str(c.deger("imza")):
        return "degisti", str(kid)
    sozler = sade(kararlar_bul(ayar, str(kid)).cevap).split()
    return ("onay" if sozler and sozler[0].strip(".,:;!") in ONAY_DAL else "red"), str(kid)


def _sira_isareti(m: Any) -> bool:
    """MOT-BAS-110b: kardeşler arası sıra açık mı: `dependsOn` ya da `paralel::` alanı."""
    return bool(m.bagimli) or "paralel" in m.alanlar


def dosya_kapisi(ayar: Ayar, h: Harita, maddeler: list[Any]) -> tuple[list[str], list[str]]:
    """MOT-BAS-110b: (eksikler, uyarılar). Eksik = `dosyalar::` listesi olmayan yaprak (tahminiyle); uyarı = iki ve
    daha çok kardeşi olan grupta ilki dışında sıra işareti (dependsOn ya da paralel) olmayan yaprak."""
    from . import dosya_tahmin

    canli = [m for m in maddeler if m.kutu != "-"]
    yapraklar = [m for m in canli if not any(c.kutu != "-" for c in m.cocuklar)]
    eksik = []
    for m in yapraklar:
        ip = dosya_tahmin.ipucu(ayar, h, m)
        if ip:
            eksik.append(f"{m.kod} {kisa_ad(m.baslik, 50)}: {ip}")
    uyari = []
    gruplar: dict[str, list[Any]] = {}
    for m in canli:
        gruplar.setdefault(m.ust.id if m.ust is not None else "", []).append(m)
    for kardes in gruplar.values():
        if len(kardes) < 2:
            continue
        for m in kardes[1:]:
            if m in yapraklar and not _sira_isareti(m):
                uyari.append(f"{m.kod} {kisa_ad(m.baslik, 50)}: kardeş sırası yok (--dependsOn <önceki> ya da paralel)")
    return eksik, uyari


ESIK_HIZ = 0.67  # MOT-BAS-112a: `[paralel] esik_hiz` varsayılanı (oran × erişilebilir tavan)


def _bolme_onerisi(darbogaz: str) -> str:
    if darbogaz.startswith("ortak dosya"):
        return "aynı dosyaya dokunan maddeleri ayrı dosyalara böl ya da dal sonuna tek toplama maddesi koy"
    if darbogaz.startswith("dosya bilgisi yok"):
        return "maddelere dar dosyalar:: yaz; paralel:: hayir gerçekten gerekli mi bak"
    if darbogaz.startswith("kritik yol"):
        return "bağımlılık zincirini kısalt: zincirdeki büyük maddeyi birbirini beklemeyen parçalara böl"
    if darbogaz.startswith("çözülmeyen"):
        return "döngüsel bağımlılığı kaldır"
    return "maddeleri birbirinden bağımsız, dosyaları ayrık parçalara böl"


def dal_genisligi(ayar: Ayar, h: Harita, kokler: list[Any], tavan: int | None = None) -> list[str]:
    """MOT-BAS-112a (F-0054): verilen kök maddelerin altındaki açık yapraklar için şerit simülasyonu; kök başına en çok
    eş zamanlı ajan ve hızlanma satırı. Hızlanma eşiğin (`[paralel] esik_hiz`, varsayılan 0,67 × erişilebilir tavan;
    erişilebilir = min(tavan, iş sayısı)) altındaysa uyarı + yeniden bölme önerisi. Engellemez (K-0220); tavan 1 iken
    uyarı yok (bölmek kazandırmaz)."""
    from . import olay, sahiplik, serit, yuva

    if tavan is None:
        tavan, neden = yuva.genislik_neden(ayar)
    else:
        neden = "elle"
    kume: dict[str, str] = {}

    def soy(m: Any, kok: str) -> None:
        kume[m.kod] = kok
        for c in m.cocuklar:
            soy(c, kok)

    for k in kokler:
        soy(k, k.kod)
    agirlik = serit.efor_agirliklari(olay.oku(ayar.durum_dizini))
    isler = [i for i in serit.harita_isleri(h, agirlik, sahiplik.ortak_dosyalar(ayar)) if i.kod in kume]
    if not isler:
        return []
    for i in isler:
        i.dal = kume[i.kod]
    s = serit.simule(isler, tavan, neden)
    ajan = ", ".join(f"{k.kod} {s.dal_ajan.get(k.kod, 0)}" for k in kokler if k.kod in s.dal_ajan)
    satir = [f"dal genişliği: tavan {s.tavan} ({neden}) · hızlanma {s.hizlanma:.2f}× · ajan: {ajan}"]
    try:
        oran = float(ayar.ham.get("paralel", {}).get("esik_hiz", ESIK_HIZ))
    except (TypeError, ValueError):
        oran = ESIK_HIZ
    esik = oran * min(s.tavan, len(isler))
    if s.tavan > 1 and s.hizlanma + 1e-9 < esik:
        satir.append(
            f"uyarı: hızlanma {s.hizlanma:.2f}× eşik {esik:.2f}× altında ({s.darbogaz})"
            f" · yeniden bölme önerisi: {_bolme_onerisi(s.darbogaz)}"
        )
    return satir


def _siradaki_dal(h: Harita, asama: Any) -> Any:
    return next((c for c in _alt_cocuklari(asama) if h.etkin(c) not in BITMIS), None)


def _agac_satirlari(n: Any) -> list[str]:
    satirlar = []
    for m in _canli(n):
        derinlik, u = 0, m.ust
        while u is not None:
            derinlik, u = derinlik + 1, u.ust
        satirlar.append(f"  {'  ' * derinlik}[{m.kutu}] {m.kod} {kisa_ad(m.baslik, 70)}")
    return satirlar


SONRAKI_ALT = {
    "yok": "sıradaki: yh hat maddeler sor (bu dalın ağacı tek soruda kişiye)",
    "bekliyor": 'kişi onayı bekliyor (yh sor bekleyen_sorular); cevap: yh cevap <ID> "onayla" | "<değişiklik>"',
    "degisti": "ağaç onaydan sonra değişti: yh hat maddeler sor (yeniden)",
    "red": "kişi değişiklik istedi: ağacı düzelt (yh ekle / yh iptal), sonra yh hat maddeler sor",
    "onay": "onaylı: yh hat maddeler kapat (dal kapanır, sıradaki dala geçilir)",
}


def maddeler_listesi(ayar: Ayar) -> str:
    h = Harita.yukle(ayar)
    asama = _maddeler_asamasi(h)
    cocuklar = _alt_cocuklari(asama)
    satirlar = [f"{asama.kod} maddeler · {len(cocuklar)} dal"]
    if not cocuklar:
        dallar = _onayli_dallar(h, asama)
        satirlar.append(
            f"dal sırası açılmadı. Onaylı ana dallar: {', '.join(dallar) or 'yok'} · yh hat maddeler ac"
            + ("" if dallar else " --kod KAT-ALAN,…")
        )
        return "\n".join(satirlar)
    simdiki = _siradaki_dal(h, asama)
    for c in cocuklar:
        kod = str(c.deger("altdal"))
        alt, madde = _sayim(_dal_notu(h, kod))
        e = h.etkin(c)
        if e in BITMIS:
            ne = f"bitti ({c.deger('karar') or '-'})"
        elif c is simdiki:
            ne = "sırada · onay: " + _alt_onayi(ayar, h, c)[0]
        else:
            ne = "bekler (önceki dal bitmeden sorulmaz)"
        isaret = "▶" if c is simdiki else " "
        satirlar.append(f"{isaret} [{e if e in BITMIS else c.kutu}] {c.kod} {kod}: {alt} alt dal, {madde} madde · {ne}")
    if simdiki is None:
        satirlar.append("bütün dallar onaylı; aşama kapandı (yh hat durum)")
        return "\n".join(satirlar)
    kod = str(simdiki.deger("altdal"))
    satirlar.append(f"{kod} ağacı (alt dal = üst düzey madde, madde = altındakiler):")
    satirlar += _agac_satirlari(_dal_notu(h, kod)) or ["  (boş)"]
    satirlar.append(
        f'  alt dal: yh ekle {kod} "<alt dal>" [--kilometre <taş>]  ·  madde: yh ekle {kod} "<madde>" --ust <alt dal ID>'
        " [--dependsOn <önceki>]"
    )
    if plan := faktor.ozet_satiri(ayar):  # MOT-BAS-40c: onaylı faktör planı bölümleri madde kaynağı olur
        kaynaksiz = sum(1 for m in _canli(_dal_notu(h, kod)) if not m.deger("kaynak"))
        satirlar.append(plan)
        satirlar.append(
            f'  kaynak: yh ekle … --kaynak "[[planlar/<faktör>#<bölüm>]]" · kaynaksız {kaynaksiz} madde, sor adımı en uygun'
            " onaylı bölüme bağlar"
        )
    # MOT-BAS-21: alt dal taşa bağlanmazsa plan sonunda kilometre ilerlemesi 0/0 kalır (madde taşı üstünden alır)
    dal = _dal_notu(h, kod)
    if (ayar.harita / "kilometre").is_dir() and dal is not None and not link_adi(dal.on_str("kilometre")):
        satirlar.append("  kilometre: alan notunda taş yok; her alt dalı --kilometre ile bağla (yoksa ilerleme 0/0)")
    satirlar.append(SONRAKI_ALT[_alt_onayi(ayar, h, simdiki)[0]].replace("<ID>", str(simdiki.kod)))
    return "\n".join(satirlar)


def _gorunum_yenile(ayar: Ayar) -> Path:
    """Görünümleri üretir (maddeler aşaması başladıysa alt dal seviyesini taşır); kokpit sayfası (Harita.html) yolu."""
    from . import gorunum, harita_sayfa

    gorunum.uret(ayar)
    return harita_sayfa.yaz(ayar, Harita.yukle(ayar))


def maddeler_sor(ayar: Ayar) -> str:
    """Sıradaki dalın alt dal + madde ağacını tek soruda kişiye sorar (her zaman kişiye); sorulan ağacın imzası yazılır."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    h = Harita.yukle(ayar)
    asama = _maddeler_asamasi(h)
    c = _siradaki_dal(h, asama)
    if c is None:
        raise YhHata("sorulacak dal yok: yh hat maddeler ac (ya da bütün dallar bitti)")
    if c.kutu == "?":
        raise YhHata(f"{c.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    kod = str(c.deger("altdal"))
    n = _dal_notu(h, kod)
    alt = [m for m in _canli(n) if m.ust is None]
    if not alt:
        raise YhHata(f'{kod} dalında alt dal yok: yh ekle {kod} "<alt dal>", maddeler --ust ile')
    with olay.Kilit(ayar.durum_dizini):  # MOT-BAS-40c: kaynaksız maddeler onaylı plan bölümüne bağlanır (soru öncesi)
        n = _dal_notu(Harita.yukle(ayar), kod)  # P02: not kilit alındıktan sonra yeniden okunur
        bagli = faktor.bagla(ayar, n, _canli(n))
    if bagli:
        n = _dal_notu(Harita.yukle(ayar), kod)
        alt = [m for m in _canli(n) if m.ust is None]
    eksik, uyari = dosya_kapisi(ayar, h, _canli(n))
    if eksik:  # MOT-BAS-110b: dosya listesi olmayan yaprak varken onay sorusu açılmaz
        raise YhHata(
            f"{kod}: {len(eksik)} yaprakta dosya listesi yok, onay sorusu açılmadı"
            f" (yh ekle … --dosyalar '<yol,yol>' ya da notta dosyalar::):\n  " + "\n  ".join(eksik)
        )
    parcalar = []
    for m in alt:
        cocuk = [x for x in m.cocuklar if x.kutu != "-"]
        ic = f" ({'; '.join(f'{x.numara} {kisa_ad(x.baslik, 40)}' for x in cocuk)})" if cocuk else ""
        parcalar.append(f"{m.numara} {kisa_ad(m.baslik, 50)}{ic}")
    kaynak = f" · plan kaynağı: {len(bagli)} madde ({', '.join(sorted({b for _, b in bagli}))})" if bagli else ""
    genislik = dal_genisligi(ayar, Harita.yukle(ayar), alt)  # MOT-BAS-112a: kişi onaylarken ajan sayısını görür
    sonuc = suz(
        ayar,
        f"{kod} alt dalları ve maddeleri şunlar olsun mu: "
        + " · ".join(parcalar)
        + kaynak
        + "".join(f" · {g}" for g in genislik)
        + "?",
        str(c.kod),
        ["onayla", "değiştir"],
        "onayla",
        tur="maddeler",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(c.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", _imza(n))
        if sonuc.karar == "OTONOM":
            alan_yaz(mm.alan.satirlar, mm, "karar", sonuc.kaynak)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    url = _gorunum_yenile(ayar).resolve().as_uri()
    alt_s, madde_s = _sayim(n)
    cikti = f"{c.kod} [?] onay sorusu kişiye: {kod} {alt_s} alt dal, {madde_s} madde · soy ağacı: {url}"
    return cikti + "".join(f"\n  {g}" for g in genislik) + "".join(f"\n  uyarı: {u}" for u in uyari)


def maddeler_kapat(ayar: Ayar, ac: bool = True) -> str:
    """Sıradaki dal onaylıysa kanıtla kapatır; son dal kapanınca aşama kendiliğinden biter, Harita.html açılır."""
    from . import harita_sayfa
    from .islem import bitti

    h = Harita.yukle(ayar)
    asama = _maddeler_asamasi(h)
    c = _siradaki_dal(h, asama)
    if c is None:
        raise YhHata("kapanacak dal yok (yh hat maddeler)")
    durum, kid = _alt_onayi(ayar, h, c)
    if durum != "onay":
        raise YhHata(f"{c.deger('altdal')} onaylı değil ({durum}): yh hat maddeler")
    alt, madde = _sayim(_dal_notu(h, str(c.deger("altdal"))))
    bitti(ayar, c.id, f"{_onay_kaynagi(ayar, kid)}: onay {kid} · {c.deger('altdal')} {alt} alt dal, {madde} madde")
    sayfa = _gorunum_yenile(ayar)
    url = sayfa.resolve().as_uri()
    h = Harita.yukle(ayar)
    sonraki = _siradaki_dal(h, h.madde(asama.id))
    if sonraki is not None:
        return f"{c.kod} kapandı; sıradaki dal {sonraki.deger('altdal')} ({sonraki.kod}): yh hat maddeler · soy ağacı: {url}"
    if ac:
        harita_sayfa.ac(sayfa, harita_sayfa.ACICI)
    return f"{c.kod} kapandı; bütün dallar onaylı, aşama kapandı · harita{'' if ac else ' (açılmadı)'}: {url}"


# --- düzen aşaması (MOT-BAS-1h): klasör iskeleti + CLAUDE.md taslağı, tek onayla yazılır (§12) ------------------------

TASLAK_BAS, TASLAK_SON = "<!-- taslak:basla -->", "<!-- taslak:bitir -->"
KARAR_SATIRLARI = (("dil", "Dil"), ("altyapi", "Altyapı"), ("tasarim", "Tasarım dili"))
VARSAYILAN_SOR = ["push", "gizli dosya", "silme", "paket kurulumu"]


def _duzen_asamasi(h: Harita) -> Any:
    m = _asama(h, "duzen")
    if m is None:
        raise YhHata("açık `duzen` aşaması yok (yh hat durum)")
    return m


def duzen_onerileri(ayar: Ayar) -> list[dict[str, str]]:
    """Şablonun (ya da projenin) `[[duzen]]` klasör önerileri: yol, amac."""
    liste: list[dict[str, Any]] = ayar.ham.get("duzen") or sablon_oku(ayar.sablon).get("duzen") or []
    return [{"yol": str(d["yol"]), "amac": str(d.get("amac", ""))} for d in liste]


def _klasor_cocuklari(h: Harita, asama: Any, acik: bool = True) -> list[Any]:
    return [c for c in asama.cocuklar if c.deger("klasor") and (not acik or h.etkin(c) not in BITMIS)]


def _taslak_cocugu(asama: Any) -> Any:
    return next((c for c in asama.cocuklar if c.deger("taslak") and c.kutu != "-"), None)


def _klasor_yolu(ayar: Ayar, yol: str) -> str:
    """Proje köküne göreli, `/` ayraçlı klasör yolu. Kök dışı, `.git`, harita kasası ve korunan yollar reddedilir."""
    from pathlib import PurePosixPath

    ham = yol.strip().replace("\\", "/").strip("/")
    p = PurePosixPath(ham)
    if not ham or re.match(r"^[A-Za-z]:", ham) or yol.strip().startswith(("/", "\\")) or ".." in p.parts:
        raise YhHata(f"klasör proje köküne göreli olmalı: {yol or '(boş)'}")
    if p.parts[0] == ".git":
        raise YhHata(f"klasör .git altında olamaz: {ham}")
    harita = ayar.harita.relative_to(ayar.kok).as_posix() if ayar.harita.is_relative_to(ayar.kok) else ""
    if harita and harita != "." and (ham == harita or ham.startswith(harita + "/")):
        raise YhHata(f"klasör yol haritası kasasında olamaz: {ham}")
    for k in ayar.korunan:
        kk = k.replace("\\", "/").strip("/")
        if kk and (ham == kk or ham.startswith(kk + "/")):
            raise YhHata(f"korunan yol: {ham} ({k})")
    return ham


def duzen_ekle(ayar: Ayar, yol: str, amac: str = "") -> str:
    """Klasör önerisi: aşamanın çocuğu (`klasor:: yol`, `amac::`)."""
    ham = _klasor_yolu(ayar, yol)
    h = Harita.yukle(ayar)
    asama = _duzen_asamasi(h)
    if ham in {str(c.deger("klasor")) for c in _klasor_cocuklari(h, asama)}:
        raise YhHata(f"klasör zaten önerili: {ham}")
    alanlar = {"klasor": ham, **({"amac": amac.strip()} if amac.strip() else {})}
    kimlik = ekle(ayar, None, f"Klasör: {ham}/", ust=asama.id, alanlar=alanlar)
    return str(Harita.yukle(ayar).madde(kimlik).kod)


def duzen_sablondan(ayar: Ayar) -> list[str]:
    """Şablon klasörlerini ekler; önerili olan atlanır. Claude sonra dile / kararlara göre ekler ya da iptal eder."""
    h = Harita.yukle(ayar)
    var = {str(c.deger("klasor")) for c in _klasor_cocuklari(h, _duzen_asamasi(h))}
    return [duzen_ekle(ayar, d["yol"], d["amac"]) for d in duzen_onerileri(ayar) if d["yol"].strip("/") not in var]


def _son_karar(ayar: Ayar, konu: str) -> Any:
    from .bilgi import kararlar

    return next((k for k in reversed(kararlar(ayar)) if k.konu == konu and k.cevap), None)


def claude_taslagi(ayar: Ayar, klasorler: list[tuple[str, str]]) -> list[str]:
    """CLAUDE.md taslağı (§12): yalnız CLAUDE.md'nin evi olan kurallar (amaç, kararlar, klasörler, komutlar, sınır, kanıt)
    + işaretli `yh` bloğu. Sıradaki iş, devir, dosya yeri skill'de kalır; burada tekrar edilmez."""
    from .bilgi import kararlar
    from .katman import tarif
    from .saglik import YH_BLOGU

    st = [f"# {ayar.ad}: depo kuralları", ""]
    amaclar = [k for k in kararlar(ayar) if k.konu == "amac" and k.cevap]  # ilki amaç, sonrakiler kapsam (kapsam dışı …)
    if amaclar:
        st.append(f"Amaç: {amaclar[0].cevap} ({amaclar[0].id})")
        st += [f"- {k.soru.rstrip(' ?')}: {k.cevap} ({k.id})" for k in amaclar[1:]]
        st.append("")
    for konu, ad in KARAR_SATIRLARI:
        k = _son_karar(ayar, konu)
        if k is not None:
            st.append(f"- **{ad}:** {k.cevap} ({k.id})")
    if klasorler:
        st.append("- **Klasörler:** " + " · ".join(f"`{y}/`" + (f" {a}" if a else "") for y, a in klasorler))
    komutlar = [(ad, t["komut"]) for ad, t in tarif(ayar).items()][:5]
    if komutlar:
        st.append("- **Komutlar:** " + " · ".join(f"{ad}: `{k}`" for ad, k in komutlar))
    else:
        st.append("- **Komutlar:** test / lint / doğrulama komutları test aşamasında yazılır (`[tarif]`).")
    st.append(f"- **Sınır:** {', '.join(ayar.her_zaman_sor or VARSAYILAN_SOR)} kişiye sorulur.")
    st.append("- **Kanıt:** test sonucu, commit, ölçüm uydurulmaz; yarım iş yarım diye yazılır.")
    return [*st, "", *YH_BLOGU]


def _taslak_yolu(ayar: Ayar, c: Any) -> Path:
    return ayar.kok / str(c.deger("taslak"))


def _taslak_govdesi(yol: Path) -> list[str]:
    """Taslak notundaki işaretler arasındaki CLAUDE.md metni (kişi notu düzenleyebilir)."""
    if not yol.is_file():
        raise YhHata(f"taslak dosyası yok: {yol} (yh hat duzen taslak)")
    satirlar = yol.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    if TASLAK_BAS not in satirlar or TASLAK_SON not in satirlar:
        raise YhHata(f"taslak işaretleri yok ({TASLAK_BAS} … {TASLAK_SON}): {yol}")
    govde = satirlar[satirlar.index(TASLAK_BAS) + 1 : satirlar.index(TASLAK_SON)]
    while govde and not govde[0].strip():
        govde.pop(0)
    while govde and not govde[-1].strip():
        govde.pop()
    if not govde:
        raise YhHata(f"taslak boş: {yol}")
    return govde


def duzen_taslak(ayar: Ayar) -> str:
    """CLAUDE.md taslağını plan klasörüne yazar ve aşamaya `taslak::` maddesi açar. Var olan taslağın üstüne yazmaz."""
    from .bicim import not_yaz
    from .bilgi import klasor

    h = Harita.yukle(ayar)
    asama = _duzen_asamasi(h)
    c = _taslak_cocugu(asama)
    if c is not None and _taslak_yolu(ayar, c).is_file():
        raise YhHata(f"taslak var: {c.deger('taslak')} (elle düzenle; baştan üretmek için dosyayı sil)")
    klasorler = [(str(k.deger("klasor")), str(k.deger("amac") or "")) for k in _klasor_cocuklari(h, asama)]
    govde = claude_taslagi(ayar, klasorler)
    yol = klasor(ayar, "plan") / f"{asama.kod}-claude-md-taslagi.md"
    var = (ayar.kok / "CLAUDE.md").is_file()
    not_yaz(
        yol,
        [
            "---",
            "tur: plan",
            f"dugum: {asama.id}",
            "konu: CLAUDE.md taslağı",
            "---",
            f"# {asama.kod} CLAUDE.md taslağı (§12)",
            "",
            "Kişi onaylamadan CLAUDE.md yazılmaz. İşaretler arasını düzenleyebilirsin; onaydan sonra değişirse onay geçmez.",
            "Var olan CLAUDE.md'nin üstüne yazılmaz: yalnız `yh` bloğu eklenir, öteki satırlar elle taşınır."
            if var
            else "Projede CLAUDE.md yok: onaydan sonra işaretler arası olduğu gibi yazılır.",
            "",
            TASLAK_BAS,
            *govde,
            TASLAK_SON,
        ],
    )
    goreli = yol.relative_to(ayar.kok).as_posix()
    if c is None:
        ekle(ayar, None, "CLAUDE.md taslağı", ust=asama.id, alanlar={"taslak": goreli})
    return f"taslak: {goreli} ({len(govde)} satır{', CLAUDE.md var: yalnız yh bloğu eklenir' if var else ''})"


def _duzen_imzasi(ayar: Ayar, h: Harita, asama: Any) -> str:
    """Klasör listesi + taslak gövdesinin özeti: onaydan sonra biri değişirse onay geçmez."""
    import hashlib

    klasorler = sorted(f"{c.deger('klasor')}\t{c.deger('amac') or ''}" for c in _klasor_cocuklari(h, asama))
    c = _taslak_cocugu(asama)
    govde = _taslak_govdesi(_taslak_yolu(ayar, c)) if c is not None else []
    return hashlib.sha256("\n".join([*klasorler, "--", *govde]).encode("utf-8")).hexdigest()[:12]


def _imzali_onay(ayar: Ayar, asama: Any, imza: Callable[[], str]) -> tuple[str, str]:
    """(durum, karar); durum: yok | bekliyor | degisti | red | onay. Sorulanın imzası (`imza::`) şimdikinden farklıysa onay
    geçmez (dallar aşamasıyla aynı kural)."""
    from .bilgi import kararlar_bul
    from .metin import sade

    if asama.kutu == "?":
        return "bekliyor", ""
    kid = asama.deger("karar")
    if not kid or not asama.deger("imza"):
        return "yok", ""
    try:
        simdi = imza()
    except YhHata:
        return "degisti", str(kid)
    if simdi != str(asama.deger("imza")):
        return "degisti", str(kid)
    sozler = sade(kararlar_bul(ayar, str(kid)).cevap).split()
    return ("onay" if sozler and sozler[0].strip(".,:;!") in ONAY_DAL else "red"), str(kid)


def _duzen_onayi(ayar: Ayar, h: Harita, asama: Any) -> tuple[str, str]:
    return _imzali_onay(ayar, asama, lambda: _duzen_imzasi(ayar, h, asama))


SONRAKI_DUZEN = {
    "yok": "sıradaki: yh hat duzen sor (klasörler + CLAUDE.md taslağı tek soruda kişiye)",
    "bekliyor": 'kişi onayı bekliyor (yh sor bekleyen_sorular); cevap: yh cevap <aşama> "onayla" | "<değişiklik>"',
    "degisti": "klasörler ya da taslak onaydan sonra değişti: yh hat duzen sor (yeniden)",
    "red": "kişi değişiklik istedi: düzelt (ekle / yh iptal <ID> / taslağı düzenle), sonra yh hat duzen sor",
    "onay": "onaylı: yh hat duzen uygula (klasörler açılır, CLAUDE.md yazılır, aşama kapanır)",
}


def duzen_listesi(ayar: Ayar) -> str:
    h = Harita.yukle(ayar)
    asama = _duzen_asamasi(h)
    liste = _klasor_cocuklari(h, asama, acik=False)
    durum, kid = _duzen_onayi(ayar, h, asama)
    satirlar = [f"{asama.kod} duzen · {len(liste)} klasör · onay: {durum}{f' ({kid})' if kid else ''}"]
    if not liste:
        satirlar.append("klasör yok. Şablon önerileri (yh hat duzen ekle --sablon):")
        satirlar += [f"  {d['yol']}/ · {d['amac']}" for d in duzen_onerileri(ayar)]
        satirlar.append('dile / kararlara göre: yh hat duzen ekle "<yol>" --amac "…"')
    for c in liste:
        e = h.etkin(c)
        var = " (var)" if (ayar.kok / str(c.deger("klasor"))).is_dir() else ""
        amac = f" · {c.deger('amac')}" if c.deger("amac") else ""
        satirlar.append(f"  [{e if e in BITMIS else c.kutu}] {c.kod} {c.deger('klasor')}/{var}{amac}")
    t = _taslak_cocugu(asama)
    if t is None or not _taslak_yolu(ayar, t).is_file():
        satirlar.append("CLAUDE.md taslağı yok: yh hat duzen taslak (klasörlerden sonra; amaç ve kararlar içine girer)")
        return "\n".join(satirlar)
    govde = _taslak_govdesi(_taslak_yolu(ayar, t))
    hedef = "var, yalnız yh bloğu eklenir" if (ayar.kok / "CLAUDE.md").is_file() else "yok, taslak yazılır"
    satirlar.append(f"  [{h.etkin(t)}] {t.kod} CLAUDE.md taslağı: {t.deger('taslak')} ({len(govde)} satır; CLAUDE.md {hedef})")
    if liste:
        satirlar.append(SONRAKI_DUZEN[durum])
    return "\n".join(satirlar)


def duzen_sor(ayar: Ayar) -> str:
    """Klasör listesi + CLAUDE.md taslağı tek soruda kişiye (her zaman kişiye, §12 onaylı yazım); imza aşamaya yazılır."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    h = Harita.yukle(ayar)
    asama = _duzen_asamasi(h)
    if asama.kutu == "?":
        raise YhHata(f"{asama.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    liste = _klasor_cocuklari(h, asama)
    if not liste:
        raise YhHata("klasör önerisi yok: yh hat duzen ekle --sablon, sonra dile göre ekle")
    t = _taslak_cocugu(asama)
    if t is None:
        raise YhHata("CLAUDE.md taslağı yok: yh hat duzen taslak")
    govde = _taslak_govdesi(_taslak_yolu(ayar, t))
    var = (ayar.kok / "CLAUDE.md").is_file()
    hedef = "var olan CLAUDE.md'ye yalnız yh bloğu eklensin" if var else "CLAUDE.md taslaktaki gibi yazılsın"
    klasorler = ", ".join(f"{c.deger('klasor')}/" for c in liste)
    sonuc = suz(
        ayar,
        f"Dosya düzeni şu olsun mu: klasörler {klasorler}; {hedef} (taslak {t.deger('taslak')}, {len(govde)} satır)?",
        str(asama.kod),
        ["onayla", "değiştir"],
        "onayla",
        tur="duzen",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        hh = Harita.yukle(ayar)
        mm = hh.madde(asama.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", _duzen_imzasi(ayar, hh, mm))
        if sonuc.karar == "OTONOM":
            alan_yaz(mm.alan.satirlar, mm, "karar", sonuc.kaynak)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{asama.kod} [?] onay sorusu kişiye: {len(liste)} klasör, CLAUDE.md taslağı {len(govde)} satır"


def duzen_uygula(ayar: Ayar) -> str:
    """Onaylıysa klasörleri açar (yeni klasöre `.gitkeep`), CLAUDE.md'yi yazar (varsa yalnız `yh` bloğu, §12.4); her madde
    kanıtla kapanır, aşama kendiliğinden."""
    from .islem import bitti
    from .saglik import uyarla_uygula

    h = Harita.yukle(ayar)
    asama = _duzen_asamasi(h)
    durum, kid = _duzen_onayi(ayar, h, asama)
    if durum != "onay":
        raise YhHata(f"dosya düzeni onaylı değil ({durum}): yh hat duzen")
    t = _taslak_cocugu(asama)
    govde = _taslak_govdesi(_taslak_yolu(ayar, t))
    acilan = 0
    for c in _klasor_cocuklari(h, asama):
        hedef = ayar.kok / str(c.deger("klasor"))
        if hedef.is_dir():
            kanit = f"{_onay_kaynagi(ayar, kid)}: onay {kid} · klasör vardı {c.deger('klasor')}/"
        else:
            hedef.mkdir(parents=True)
            (hedef / ".gitkeep").write_bytes(b"")
            acilan += 1
            kanit = f"{_onay_kaynagi(ayar, kid)}: onay {kid} · klasör açıldı {c.deger('klasor')}/"
        bitti(ayar, c.id, kanit)
    claude = ayar.kok / "CLAUDE.md"
    if claude.is_file():
        uyarla_uygula(ayar, claude)
        ne = "CLAUDE.md vardı, yalnız yh bloğu eklendi"
    else:
        claude.write_text("\n".join(govde) + "\n", encoding="utf-8", newline="\n")
        ne = f"CLAUDE.md yazıldı ({len(govde)} satır)"
    bitti(ayar, t.id, f"{_onay_kaynagi(ayar, kid)}: onay {kid} · {ne}")
    return f"{asama.kod} duzen: {acilan} klasör açıldı, {ne}; aşama kapandı (yh hat durum)"


# --- test aşaması (MOT-BAS-1l): test / lint / doğrulama komutları, bitti tanımı, kanıt biçimi; kod başlamadan iskelet ----

TARIF_ADI = re.compile(r"^[a-z][a-z0-9_-]*$")
TEST_ADLARI = ("test", "lint", "tip", "bicim")
KANIT_BICIMI = (
    "`test N/N` (geçen = toplam)",
    "commit SHA (depoda var)",
    "`ölçüm … sayı`",
    "`dosya: yol` (var)",
    "`kişi: …`",
)
SONRAKI_TEST = {
    "yok": "sıradaki: yh hat test sor [--alan TST-…] (komutlar + bitti tanımı + iskelet tek soruda kişiye)",
    "bekliyor": 'kişi onayı bekliyor (yh sor bekleyen_sorular); cevap: yh cevap <aşama> "onayla" | "<değişiklik>"',
    "degisti": "komutlar, bitti tanımı ya da iskelet yeri onaydan sonra değişti: yh hat test sor (yeniden)",
    "red": "kişi değişiklik istedi: düzelt (ekle / yh iptal <ID> / yh hat test tanim …), sonra yh hat test sor",
    "onay": "onaylı: yh hat test uygula ([tarif] + bitti tanımı ayara, test iskeleti ilk kod maddesi, aşama kapanır)",
}


def _test_asamasi(h: Harita) -> Any:
    m = _asama(h, "test")
    if m is None:
        raise YhHata("açık `test` aşaması yok (yh hat durum)")
    return m


def _komut_cocuklari(h: Harita, asama: Any, acik: bool = True) -> list[Any]:
    return [c for c in asama.cocuklar if c.deger("tarif") and (not acik or h.etkin(c) not in BITMIS)]


def test_onerileri(ayar: Ayar) -> list[dict[str, str]]:
    """Komut önerileri: projede bilinen (`[tarif]`, profil, geçen doğrulama) önde; eksik ad şablonun (ya da projenin)
    `[[test_komut]]` listesinden, `dil` kararına uyan."""
    from .katman import tarif
    from .metin import sade

    oneriler: dict[str, dict[str, str]] = {}
    for ad, t in tarif(ayar).items():
        if ad in TEST_ADLARI:
            oneriler[ad] = {"ad": ad, "komut": t["komut"], "kaynak": t["kaynak"]}
    k = _son_karar(ayar, "dil")
    dil = sade(k.cevap) if k is not None else ""
    liste: list[dict[str, Any]] = ayar.ham.get("test_komut") or sablon_oku(ayar.sablon).get("test_komut") or []
    for d in liste:
        ad = str(d["ad"])
        if ad not in oneriler and dil and re.search(rf"\b{re.escape(sade(str(d['dil'])))}\b", dil):
            oneriler[ad] = {"ad": ad, "komut": str(d["komut"]), "kaynak": f"şablon ({d['dil']})"}
    return list(oneriler.values())


def test_ekle(ayar: Ayar, ad: str, komut: str) -> str:
    """Komut önerisi: aşamanın çocuğu (`tarif:: ad`, `komut::`). Ad `[tarif]` anahtarı olur."""
    ad, komut = ad.strip().lower(), " ".join(komut.split()).strip("`")
    if not TARIF_ADI.match(ad):
        raise YhHata(f"komut adı küçük harf, rakam, - ya da _ olmalı: {ad or '(boş)'} (ör. test, lint, tip)")
    if not komut:
        raise YhHata(f'komut boş: yh hat test ekle {ad} --komut "…"')
    h = Harita.yukle(ayar)
    asama = _test_asamasi(h)
    if ad in {str(c.deger("tarif")) for c in _komut_cocuklari(h, asama)}:
        raise YhHata(f"komut zaten önerili: {ad} (değiştirmek için önce yh iptal <ID>)")
    kimlik = ekle(ayar, None, f"Komut: {ad}", ust=asama.id, alanlar={"tarif": ad, "komut": komut})
    return str(Harita.yukle(ayar).madde(kimlik).kod)


def test_sablondan(ayar: Ayar) -> list[str]:
    """Önerileri ekler; önerili ad atlanır. Claude sonra projeye göre ekler ya da iptal eder."""
    h = Harita.yukle(ayar)
    var = {str(c.deger("tarif")) for c in _komut_cocuklari(h, _test_asamasi(h))}
    return [test_ekle(ayar, o["ad"], o["komut"]) for o in test_onerileri(ayar) if o["ad"] not in var]


def test_tanim(ayar: Ayar, metin: str) -> str:
    """Projeye özgü bitti tanımı (`;` ayraçlı maddeler) aşamaya yazılır; verilmezse ayarın / şablonun tanımı geçerlidir."""
    from . import olay
    from .bicim import alan_yaz, not_yaz

    maddeler = [s.strip(" -") for s in metin.split(";") if s.strip(" -")]
    if not maddeler:
        raise YhHata('bitti tanımı boş: yh hat test tanim "<madde>; <madde>"')
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m = _test_asamasi(h)
        alan_yaz(m.alan.satirlar, m, "tanim", "; ".join(maddeler))
        not_yaz(m.alan.yol, m.alan.satirlar)
    return f"bitti tanımı: {len(maddeler)} madde (yh hat test)"


def _bitti_maddeleri(ayar: Ayar, asama: Any) -> tuple[list[str], str]:
    """(maddeler, kaynak): aşamanın `tanim::` alanı ya da ayarın / şablonun bitti tanımı."""
    t = asama.deger("tanim")
    if t:
        return [s.strip() for s in str(t).split(";") if s.strip()], "aşama"
    satirlar = [s.strip().lstrip("-").strip() for s in ayar.bitti_tanimi.splitlines()]
    return [s for s in satirlar if s], "ayar"


def _iskelet_alani(h: Harita, asama: Any, alan: str = "") -> str:
    """Test iskeleti maddesinin alanı: verilen, yoksa ilk `TST-` alanı (dallar aşaması açar), yoksa hattın alanı."""
    if alan.strip():
        return str(h.alan_bul(alan.strip()).kod)
    tst = next((n for n in h.notlar if (n.kod or "").upper().startswith("TST-")), None)
    return str((tst or asama.alan).kod)


def _iskelet_maddesi(h: Harita) -> Any:
    return next((m for m in h.maddeler.values() if m.deger("iskelet") == "test" and m.kutu != "-"), None)


def _test_imzasi(h: Harita, asama: Any, maddeler: list[str]) -> str:
    import hashlib

    komutlar = sorted(f"{c.deger('tarif')}\t{c.deger('komut')}" for c in _komut_cocuklari(h, asama))
    parca = [*komutlar, "--", *maddeler, "--", str(asama.deger("iskelet") or "")]
    return hashlib.sha256("\n".join(parca).encode("utf-8")).hexdigest()[:12]


def _test_onayi(ayar: Ayar, h: Harita, asama: Any) -> tuple[str, str]:
    return _imzali_onay(ayar, asama, lambda: _test_imzasi(h, asama, _bitti_maddeleri(ayar, asama)[0]))


def test_listesi(ayar: Ayar) -> str:
    h = Harita.yukle(ayar)
    asama = _test_asamasi(h)
    liste = _komut_cocuklari(h, asama, acik=False)
    durum, kid = _test_onayi(ayar, h, asama)
    satirlar = [f"{asama.kod} test · {len(liste)} komut · onay: {durum}{f' ({kid})' if kid else ''}"]
    for c in liste:
        e = h.etkin(c)
        satirlar.append(f"  [{e if e in BITMIS else c.kutu}] {c.kod} {c.deger('tarif')}: `{c.deger('komut')}`")
    if not liste:
        oneriler = test_onerileri(ayar)
        if oneriler:
            satirlar.append("komut yok. Öneriler (yh hat test ekle --sablon):")
            satirlar += [f"  {o['ad']}: `{o['komut']}` ({o['kaynak']})" for o in oneriler]
        else:
            satirlar.append("komut yok, öneri de yok (dil kararı yok ya da şablonda o dil yok)")
        satirlar.append('projeye göre: yh hat test ekle <ad> --komut "…" (ad: test, lint, tip, bicim …)')
    maddeler, kaynak = _bitti_maddeleri(ayar, asama)
    satirlar.append(f'bitti tanımı ({kaynak}; değiştir: yh hat test tanim "<madde>; <madde>"):')
    satirlar += [f"  - {s}" for s in maddeler] or ["  (yok)"]
    satirlar.append("kanıt biçimi (yh bitti --kanit): " + " · ".join(KANIT_BICIMI))
    var = _iskelet_maddesi(h)
    if var is not None:
        satirlar.append(f"test iskeleti: {var.kod} (var)")
    else:
        yer = _iskelet_alani(h, asama, str(asama.deger("iskelet") or ""))
        satirlar.append(f"test iskeleti: ilk kod maddesi {yer} alanında (P0, komutlar geçince kapanır)")
    if liste:
        satirlar.append(SONRAKI_TEST[durum])
    return "\n".join(satirlar)


def test_sor(ayar: Ayar, alan: str = "") -> str:
    """Komutlar + bitti tanımı + kanıt biçimi + iskelet yeri tek soruda kişiye (her zaman); imza aşamaya yazılır."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    h = Harita.yukle(ayar)
    asama = _test_asamasi(h)
    if asama.kutu == "?":
        raise YhHata(f"{asama.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    liste = _komut_cocuklari(h, asama)
    if not liste:
        raise YhHata('komut önerisi yok: yh hat test ekle --sablon ya da yh hat test ekle <ad> --komut "…"')
    yer = _iskelet_alani(h, asama, alan or str(asama.deger("iskelet") or ""))
    maddeler, _ = _bitti_maddeleri(ayar, asama)
    komutlar = ", ".join(f"{c.deger('tarif')}: `{c.deger('komut')}`" for c in liste)
    test_yok = "" if any(c.deger("tarif") == "test" for c in liste) else " (test komutu yok)"
    sonuc = suz(
        ayar,
        f"Test stratejisi şu olsun mu: komutlar {komutlar}{test_yok}; bitti tanımı {len(maddeler)} madde; kanıt "
        f"{' · '.join(KANIT_BICIMI)}; ilk kod maddesi test iskeleti {yer} alanında (komutlar geçince kapanır)?",
        str(asama.kod),
        ["onayla", "değiştir"],
        "onayla",
        tur="test",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(asama.id)
        alan_yaz(mm.alan.satirlar, mm, "iskelet", yer)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
        hh = Harita.yukle(ayar)
        mm = hh.madde(asama.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", _test_imzasi(hh, mm, _bitti_maddeleri(ayar, mm)[0]))
        if sonuc.karar == "OTONOM":
            alan_yaz(mm.alan.satirlar, mm, "karar", sonuc.kaynak)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{asama.kod} [?] onay sorusu kişiye: {len(liste)} komut, bitti tanımı {len(maddeler)} madde, iskelet {yer}"


def _toml_bolum_yaz(ayar: Ayar, bolum: str, degerler: dict[str, str]) -> None:
    """`.yolharitasi.toml` `[bolum]` içindeki anahtarları yazar (var olanı değiştirir, çok satırlı değer dahil); yoksa bölüm
    sona eklenir. Sonuç TOML olarak okunamıyorsa hiçbir şey yazılmaz."""
    import json
    import tomllib

    from .ayar import AYAR_ADI
    from .bicim import not_yaz

    yol = ayar.kok / AYAR_ADI
    satirlar = yol.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    while satirlar and not satirlar[-1].strip():
        satirlar.pop()
    yeni = {k: f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in degerler.items()}
    bas = next((i for i, s in enumerate(satirlar) if s.strip() == f"[{bolum}]"), None)
    if bas is None:
        satirlar += ["", f"[{bolum}]", *yeni.values()]
    else:
        i = bas + 1
        while i < len(satirlar) and not satirlar[i].lstrip().startswith("["):
            m = re.match(r"\s*([A-Za-z0-9_-]+)\s*=\s*(.*)$", satirlar[i])
            if m and m.group(1) in yeni:
                son = i
                ayrac = next((a for a in ('"""', "'''") if m.group(2).startswith(a)), "")
                if ayrac and m.group(2).count(ayrac) == 1:
                    son = next((j for j in range(i + 1, len(satirlar)) if ayrac in satirlar[j]), i)
                satirlar[i : son + 1] = [yeni.pop(m.group(1))]
            i += 1
        konum = i
        while konum > bas + 1 and not satirlar[konum - 1].strip():
            konum -= 1
        satirlar[konum:konum] = list(yeni.values())
    try:
        tomllib.loads("\n".join(satirlar))
    except tomllib.TOMLDecodeError as e:
        raise YhHata(f"{AYAR_ADI} yazılamadı (TOML bozulurdu, dokunulmadı): {e}") from e
    not_yaz(yol, satirlar)


def test_uygula(ayar: Ayar) -> str:
    """Onaylıysa: komutlar `[tarif]`'e, projeye özgü bitti tanımı `[bitti] tanim`'e yazılır; test iskeleti ilk kod maddesi
    olarak açılır (`oncelik:: P0`, `dogrulama::` komutlar: kod kapısı açılınca önce o, komutlar geçmeden kapanmaz). Komut
    maddeleri kanıtla kapanır, aşama kendiliğinden."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .islem import bitti

    h = Harita.yukle(ayar)
    asama = _test_asamasi(h)
    durum, kid = _test_onayi(ayar, h, asama)
    if durum != "onay":
        raise YhHata(f"test stratejisi onaylı değil ({durum}): yh hat test")
    liste = _komut_cocuklari(h, asama)
    komutlar = {str(c.deger("tarif")): str(c.deger("komut")) for c in liste}
    _toml_bolum_yaz(ayar, "tarif", komutlar)
    ne = [f"[tarif] {len(komutlar)} komut"]
    if asama.deger("tanim"):
        maddeler, _ = _bitti_maddeleri(ayar, asama)
        _toml_bolum_yaz(ayar, "bitti", {"tanim": "\n".join(f"- {s}" for s in maddeler) + "\n"})
        ne.append(f"bitti tanımı {len(maddeler)} madde")
    var = _iskelet_maddesi(h)
    if var is None:
        sirali = sorted(komutlar.items(), key=lambda t: (t[0] != "test", t[0]))
        yer = _iskelet_alani(h, asama, str(asama.deger("iskelet") or ""))
        kimlik = ekle(
            ayar,
            yer,
            f"Test iskeleti: {' / '.join(a for a, _ in sirali)} boş projede geçer (ilk kod maddesi)",
            alanlar={"iskelet": "test", "oncelik": "P0", "dogrulama": sirali[0][1]},
        )
        with olay.Kilit(ayar.durum_dizini):
            for _, komut in sirali[1:]:
                m = Harita.yukle(ayar).madde(kimlik)
                alan_yaz(m.alan.satirlar, m, "dogrulama", komut, coklu=True)
                not_yaz(m.alan.yol, m.alan.satirlar)
        iskelet = str(Harita.yukle(ayar).madde(kimlik).kod)
        ne.append(f"iskelet {iskelet}")
    else:
        iskelet = str(var.kod)
        ne.append(f"iskelet vardı {iskelet}")
    for c in liste:
        bitti(ayar, c.id, f"{_onay_kaynagi(ayar, kid)}: onay {kid} · [tarif] {c.deger('tarif')} yazıldı · iskelet {iskelet}")
    return f"{asama.kod} test: {', '.join(ne)}; aşama kapandı (yh hat durum)"


# --- hesap aşaması (MOT-BAS-1m): hesaplar, maliyet, gizli bilgi adları, .env düzeni, lisans; her zaman kişiye --------------

HESAP_TURLERI = {
    "hesap": "kullanıcı / kuruluş hesabı (GitHub, mağaza, bulut)",
    "anahtar": "API anahtarı / belirteç",
    "barindirma": "sunucu, barındırma, veritabanı",
    "servis": "ücretli servis / abonelik",
    "alanadi": "alan adı, e-posta, sertifika",
}
LISANS_ONERI = ("MIT", "Apache-2.0", "GPL-3.0-or-later", "kapali")
GIZLI_ADI = re.compile(r"^[A-Z][A-Z0-9_]*$")
SPDX_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+-]*$")
UCRETSIZ = frozenset({"0", "yok", "ucretsiz", "bedava", "free"})
ENV_ORNEK = (".env.example", ".env.sample", ".env.template")
LISANS_DOSYALARI = ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")
LISANS_IZLERI = (
    ("MIT License", "MIT"),
    ("Apache License", "Apache-2.0"),
    ("GNU AFFERO GENERAL PUBLIC LICENSE", "AGPL-3.0"),
    ("GNU LESSER GENERAL PUBLIC LICENSE", "LGPL-3.0"),
    ("GNU GENERAL PUBLIC LICENSE", "GPL-3.0"),
    ("Mozilla Public License", "MPL-2.0"),
    ("BSD 3-Clause", "BSD-3-Clause"),
    ("The Unlicense", "Unlicense"),
)
SONRAKI_HESAP = {
    "yok": "sıradaki: yh hat hesap sor (kalemler + gizli adlar + lisans tek soruda kişiye)",
    "bekliyor": 'kişi onayı bekliyor (yh sor bekleyen_sorular); cevap: yh cevap <aşama> "onayla" | "<değişiklik>"',
    "degisti": "kalemler, gizli adlar ya da lisans onaydan sonra değişti: yh hat hesap sor (yeniden)",
    "red": "kişi değişiklik istedi: düzelt (yh hat hesap ekle / lisans / yh iptal <ID>), sonra yh hat hesap sor",
    "onay": "onaylı: yh hat hesap uygula (.env.example + .gitignore + [proje] lisans, aşama kapanır)",
}


def _hesap_asamasi(h: Harita) -> Any:
    m = _asama(h, "hesap")
    if m is None:
        raise YhHata("açık `hesap` aşaması yok (yh hat durum)")
    return m


def _hesap_cocuklari(h: Harita, asama: Any, acik: bool = True) -> list[Any]:
    return [c for c in asama.cocuklar if c.deger("hesap") and (not acik or h.etkin(c) not in BITMIS)]


def _lisans_cocugu(h: Harita, asama: Any, acik: bool = True) -> Any:
    return next((c for c in asama.cocuklar if c.deger("lisans") and (not acik or h.etkin(c) not in BITMIS)), None)


def _gizli_adlar(c: Any) -> list[str]:
    return [g for g in (s.strip() for s in str(c.deger("gizli") or "").split(",")) if g]


def _tum_gizli(h: Harita, asama: Any) -> list[str]:
    return list(dict.fromkeys(g for c in _hesap_cocuklari(h, asama) for g in _gizli_adlar(c)))


def ucretsiz(maliyet: str) -> bool:
    from .metin import sade

    s = sade(maliyet).strip()
    return s in UCRETSIZ or bool(re.match(r"^0([.,]0+)?(\s|$)", s))


def env_yok_sayiliyor(kok: Path) -> bool:
    """Kökteki `.gitignore` `.env`'i git dışında tutuyor mu (son eşleşen satır geçerli; `!` olumsuzlar)."""
    import fnmatch

    yol = kok / ".gitignore"
    if not yol.is_file():
        return False
    durum = False
    for satir in yol.read_text(encoding="utf-8", errors="replace").splitlines():
        s = satir.strip()
        if not s or s.startswith("#"):
            continue
        desen = s.lstrip("!").lstrip("/").rstrip("/")
        if desen and fnmatch.fnmatchcase(".env", desen):
            durum = not s.startswith("!")
    return durum


def env_ornek_adlari(kok: Path) -> list[str]:
    """Örnek env dosyalarındaki adlar (örnek dosya gizli değildir); `.env`'in kendisi okunmaz."""
    adlar: list[str] = []
    for ad in ENV_ORNEK:
        yol = kok / ad
        if not yol.is_file():
            continue
        for satir in yol.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", satir)
            if m and m.group(1) not in adlar:
                adlar.append(m.group(1))
    return adlar


def lisans_bul(kok: Path) -> tuple[str, str]:
    """(dosya, SPDX tahmini): kökteki lisans dosyası; yoksa ("", "")."""
    for ad in LISANS_DOSYALARI:
        yol = kok / ad
        if yol.is_file():
            bas = yol.read_text(encoding="utf-8", errors="replace")[:2000].lower()
            return ad, next((s for iz, s in LISANS_IZLERI if iz.lower() in bas), "")
    return "", ""


def hesap_ekle(ayar: Ayar, ad: str, tur: str, maliyet: str, gizli: str = "") -> str:
    """Kalem (aşamanın çocuğu): `hesap:: tür`, `maliyet::`, `gizli::` (yalnız ortam değişkeni adları; değer yazılmaz)."""
    ad, maliyet = " ".join(ad.split()), " ".join(maliyet.split())
    if tur not in HESAP_TURLERI:
        raise YhHata(f"hesap türü {' | '.join(HESAP_TURLERI)}")
    if not ad:
        raise YhHata('hesap: ad boş (yh hat hesap ekle "<ad>" --tur … --maliyet …)')
    adlar = [g.strip() for g in gizli.split(",") if g.strip()]
    for g in adlar:
        if "=" in g or not GIZLI_ADI.match(g):
            raise YhHata(f"gizli: yalnız ortam değişkeni adı (BÜYÜK_HARF), değer yazılmaz: {g.split('=')[0]}")
    if not maliyet:
        raise YhHata('maliyet gerekli: --maliyet 0 | "ücretsiz katman" | "20 USD/ay"')
    from .metin import sade

    h = Harita.yukle(ayar)
    asama = _hesap_asamasi(h)
    baslik = f"{tur}: {ad}"
    if any(sade(c.baslik) == sade(baslik) for c in _hesap_cocuklari(h, asama)):
        raise YhHata(f"kalem zaten var: {baslik} (değiştirmek için önce yh iptal <ID>)")
    alanlar = {"hesap": tur, "maliyet": maliyet}
    if adlar:
        alanlar["gizli"] = ",".join(dict.fromkeys(adlar))
    kimlik = ekle(ayar, None, baslik, ust=asama.id, alanlar=alanlar)
    return str(Harita.yukle(ayar).madde(kimlik).kod)


def hesap_lisans(ayar: Ayar, lisans: str) -> str:
    """Projenin lisansı (SPDX kimliği ya da `kapali`): aşamanın çocuğu `lisans::`."""
    from .metin import sade

    lisans = lisans.strip()
    if sade(lisans) in {"kapali", "proprietary", "unlicensed"}:
        lisans = "kapali"
    if not SPDX_RE.match(lisans):
        raise YhHata(f"lisans SPDX kimliği ya da kapali olmalı: {lisans or '(boş)'} (öneri: {', '.join(LISANS_ONERI)})")
    h = Harita.yukle(ayar)
    asama = _hesap_asamasi(h)
    var = _lisans_cocugu(h, asama)
    if var is not None:
        raise YhHata(f"lisans zaten önerili: {var.deger('lisans')} (değiştirmek için önce yh iptal {var.kod})")
    kimlik = ekle(ayar, None, f"Lisans: {lisans}", ust=asama.id, alanlar={"lisans": lisans})
    return str(Harita.yukle(ayar).madde(kimlik).kod)


def _hesap_imzasi(h: Harita, asama: Any) -> str:
    import hashlib

    kalemler = sorted(
        f"{c.deger('hesap')}\t{c.baslik}\t{c.deger('maliyet')}\t{c.deger('gizli') or ''}" for c in _hesap_cocuklari(h, asama)
    )
    lis = _lisans_cocugu(h, asama)
    parca = [*kalemler, "--", str(lis.deger("lisans")) if lis is not None else ""]
    return hashlib.sha256("\n".join(parca).encode("utf-8")).hexdigest()[:12]


def _hesap_onayi(ayar: Ayar, h: Harita, asama: Any) -> tuple[str, str]:
    return _imzali_onay(ayar, asama, lambda: _hesap_imzasi(h, asama))


def hesap_listesi(ayar: Ayar) -> str:
    h = Harita.yukle(ayar)
    asama = _hesap_asamasi(h)
    liste = _hesap_cocuklari(h, asama, acik=False)
    durum, kid = _hesap_onayi(ayar, h, asama)
    satirlar = [f"{asama.kod} hesap · {len(liste)} kalem · onay: {durum}{f' ({kid})' if kid else ''}"]
    for c in liste:
        e = h.etkin(c)
        gizli = f" · gizli: {c.deger('gizli')}" if c.deger("gizli") else ""
        satirlar.append(f"  [{e if e in BITMIS else c.kutu}] {c.kod} {c.baslik} · maliyet: {c.deger('maliyet')}{gizli}")
    if not liste:
        satirlar.append("kalem yok. Kontrol listesi (projeye göre; hiçbiri gerekmiyorsa kalem açılmaz):")
        satirlar += [f"  {t}: {a}" for t, a in HESAP_TURLERI.items()]
        satirlar.append('  yh hat hesap ekle "<ad>" --tur <tür> --maliyet "0 | 20 USD/ay" [--gizli AD_1,AD_2]')
    acik = [c for c in liste if h.etkin(c) not in BITMIS]
    ucretli = [f"{c.baslik} ({c.deger('maliyet')})" for c in acik if not ucretsiz(str(c.deger("maliyet")))]
    satirlar.append("ücretli: " + ("; ".join(ucretli) if ucretli else "yok"))
    adlar = _tum_gizli(h, asama)
    bagsiz = [a for a in env_ornek_adlari(ayar.kok) if a not in adlar]
    satirlar.append(
        f"gizli adlar: {', '.join(adlar) or '-'} · .env git dışı: {'evet' if env_yok_sayiliyor(ayar.kok) else 'hayır'}"
        + (f" · örnek env'de kalemsiz: {', '.join(bagsiz)}" if bagsiz else "")
    )
    lis = _lisans_cocugu(h, asama, acik=False)
    dosya, spdx = lisans_bul(ayar.kok)
    yer = f" · dosya {dosya}{f' ({spdx})' if spdx else ''}" if dosya else " · lisans dosyası yok"
    if lis is None:
        oneri = spdx or LISANS_ONERI[0]
        satirlar.append(f"lisans: önerilmedi{yer}; yh hat hesap lisans <SPDX|kapali> (öneri {oneri}; {', '.join(LISANS_ONERI)})")
    else:
        satirlar.append(f"lisans: {lis.deger('lisans')} ({lis.kod}){yer}")
        satirlar.append(SONRAKI_HESAP[durum])
    return "\n".join(satirlar)


def hesap_sor(ayar: Ayar) -> str:
    """Kalemler + maliyet + gizli adlar + .env düzeni + lisans tek soruda kişiye (her zaman, §8); imza aşamaya yazılır."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    h = Harita.yukle(ayar)
    asama = _hesap_asamasi(h)
    if asama.kutu == "?":
        raise YhHata(f"{asama.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    lis = _lisans_cocugu(h, asama)
    if lis is None:
        raise YhHata(f"lisans önerisi yok: yh hat hesap lisans <SPDX|kapali> (öneri: {', '.join(LISANS_ONERI)})")
    liste = _hesap_cocuklari(h, asama)
    ucretli = [f"{c.baslik} ({c.deger('maliyet')})" for c in liste if not ucretsiz(str(c.deger("maliyet")))]
    adlar = _tum_gizli(h, asama)
    if liste:
        kalem = f"{len(liste)} kalem ({', '.join(c.baslik for c in liste)}), ücretli: {'; '.join(ucretli) or 'yok'}"
    else:
        kalem = "hesap / ücretli servis yok"
    env = f"gizli adlar {', '.join(adlar)} .env'de (git dışı), .env.example'a yalnız ad" if adlar else "gizli bilgi yok"
    sonuc = suz(
        ayar,
        f"Hesap ve lisans şu olsun mu: {kalem}; {env}; lisans {lis.deger('lisans')}?",
        str(asama.kod),
        ["onayla", "değiştir"],
        "onayla",
        tur="gizli",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        hh = Harita.yukle(ayar)
        mm = hh.madde(asama.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", _hesap_imzasi(hh, mm))
        if sonuc.karar == "OTONOM":
            alan_yaz(mm.alan.satirlar, mm, "karar", sonuc.kaynak)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return (
        f"{asama.kod} [?] onay sorusu kişiye: {len(liste)} kalem, {len(ucretli)} ücretli, {len(adlar)} gizli ad, "
        f"lisans {lis.deger('lisans')}"
    )


def _satir_ekle(yol: Path, yeni: list[str], bas: list[str] | None = None) -> None:
    """Dosyanın sonuna satır ekler (LF; dosya yoksa önce `bas`); var olan satıra dokunmaz."""
    from .bicim import not_yaz

    satirlar = yol.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n") if yol.is_file() else list(bas or [])
    while satirlar and not satirlar[-1].strip():
        satirlar.pop()
    not_yaz(yol, [*satirlar, *yeni])


def hesap_uygula(ayar: Ayar) -> str:
    """Onaylıysa: gizli adlar `.env.example`'a (yalnız ad; eksik olan eklenir), `.env` `.gitignore`'a (git dışı değilse),
    lisans `[proje] lisans`'a yazılır; lisans dosyası yoksa (kapalı değilse) `iskelet:: lisans` maddesi açılır. Kalemler
    kanıtla kapanır, aşama kendiliğinden. `.env`'in kendisi okunmaz, yazılmaz."""
    from .islem import bitti

    h = Harita.yukle(ayar)
    asama = _hesap_asamasi(h)
    durum, kid = _hesap_onayi(ayar, h, asama)
    if durum != "onay":
        raise YhHata(f"hesap / lisans onaylı değil ({durum}): yh hat hesap")
    liste = _hesap_cocuklari(h, asama)
    lis = _lisans_cocugu(h, asama)
    lisans = str(lis.deger("lisans"))
    adlar = _tum_gizli(h, asama)
    ne: list[str] = []
    if adlar:
        ornek = ayar.kok / ".env.example"
        var = set(env_ornek_adlari(ayar.kok)) if ornek.is_file() else set()
        eksik = [a for a in adlar if a not in var]
        if eksik:
            _satir_ekle(ornek, [f"{a}=" for a in eksik], ["# Gizli bilgi adları (yh hat hesap); değerler .env'de, git'e girmez"])
        ne.append(f".env.example +{len(eksik)} ad")
        if not env_yok_sayiliyor(ayar.kok):
            _satir_ekle(ayar.kok / ".gitignore", [".env"])
            ne.append(".gitignore +.env")
    _toml_bolum_yaz(ayar, "proje", {"lisans": lisans})
    ne.append(f"[proje] lisans {lisans}")
    dosya, _ = lisans_bul(ayar.kok)
    lic_var = any(m.deger("iskelet") == "lisans" and m.kutu != "-" for m in h.maddeler.values())
    if lisans != "kapali" and not dosya and not lic_var:
        bel = next((n for n in h.notlar if (n.kod or "").upper().startswith("BEL-")), None)
        kimlik = ekle(
            ayar,
            str((bel or asama.alan).kod),
            f"Lisans dosyası: kökte LICENSE ({lisans})",
            alanlar={"iskelet": "lisans", "lisans": lisans},
        )
        ne.append(f"LICENSE maddesi {Harita.yukle(ayar).madde(kimlik).kod}")
    kanit = f"{_onay_kaynagi(ayar, kid)}: onay {kid} · " + " · ".join(ne)
    for c in [*liste, lis]:
        bitti(ayar, c.id, kanit)
    return f"{asama.kod} hesap: {', '.join(ne)}; aşama kapandı (yh hat durum)"


# --- risk aşaması (MOT-BAS-1n): belirsiz teknik karar için küçük deneme (spike); sonucu karar olur, sonra kod -----------

RISK_TURLERI = {
    "uyum": "kitaplık / sürüm / platform birlikte çalışır mı (Windows, mobil, tarayıcı)",
    "basarim": "hız, bellek, gecikme hedefe yeter mi",
    "entegrasyon": "dış API / servis / donanım beklendiği gibi yanıt verir mi",
    "veri": "biçim, boyut, kodlama, göç; gerçek veriyle çalışır mı",
    "secim": "iki aday kitaplık / yaklaşım arasında hangisi",
}
SURE_RE = re.compile(r"^\d+\s*(dk|sa|saat|g|gün|gun)$")
DENEME_KANITI = frozenset({"test", "ölçüm", "dosya", "commit"})
SONRAKI_RISK = 'sıradaki: denemeyi yap (atılır kod, ürüne girmez), yh hat risk sonuc <ID> --karar "…" --kanit "…"'


def _risk_asamasi(h: Harita) -> Any:
    m = _asama(h, "risk")
    if m is None:
        raise YhHata("açık `risk` aşaması yok (yh hat durum)")
    return m


def _deneme_cocuklari(h: Harita, asama: Any, acik: bool = True) -> list[Any]:
    return [c for c in asama.cocuklar if c.deger("deneme") and (not acik or h.etkin(c) not in BITMIS)]


def _alan_koy(ayar: Ayar, kimlik: str, ad: str, deger: str) -> None:
    from . import olay
    from .bicim import alan_yaz, not_yaz

    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(kimlik)
        alan_yaz(mm.alan.satirlar, mm, ad, deger)
        not_yaz(mm.alan.yol, mm.alan.satirlar)


def risk_ekle(ayar: Ayar, konu: str, soru: str, olcut: str, sure: str = "1g") -> str:
    """Deneme maddesi (aşamanın çocuğu): `deneme:: <konu>`, `soru::`, `olcut::` (neyi görünce evet), `sure::` (zaman kutusu).
    Aşamanın altında olduğu için kod kapısına takılmaz; deneme kodu atılır, ürün koduna girmez."""
    from .metin import sade

    konu, soru, olcut, sure = konu.strip().lower(), " ".join(soru.split()), " ".join(olcut.split()), sure.strip().lower()
    if not re.fullmatch(r"[a-zçğıöşü0-9_-]+", konu):
        raise YhHata(f"konu tek sözcük olmalı: {konu or '(boş)'}")
    if not soru:
        raise YhHata("deneme: --soru gerekli (deneme hangi soruyu cevaplar)")
    if not olcut:
        raise YhHata('deneme: --olcut gerekli (neyi görünce evet: ör. "1000 kayıt < 200 ms")')
    if not SURE_RE.match(sure):
        raise YhHata(f"süre zaman kutusu olmalı: 30dk | 2sa | 1g ({sure or '(boş)'})")
    h = Harita.yukle(ayar)
    asama = _risk_asamasi(h)
    if asama.kutu == "?":
        raise YhHata(f"{asama.kod} kişide bekliyor (risk yok sorusu); önce yh cevap")
    if any(c.deger("deneme") == konu or sade(str(c.deger("soru"))) == sade(soru) for c in _deneme_cocuklari(h, asama)):
        raise YhHata(f"deneme zaten açık: {konu} (yh hat risk)")
    alanlar = {"deneme": konu, "soru": soru, "olcut": olcut, "sure": sure}
    kimlik = ekle(ayar, None, f"Deneme ({konu}): {soru}", ust=asama.id, alanlar=alanlar)
    return str(Harita.yukle(ayar).madde(kimlik).kod)


def risk_sonuc(ayar: Ayar, kimlik: str, karar: str, kanit: str) -> str:
    """Deneme sonucu: kanıt (test / ölçüm / dosya / commit; yalnız `kişi:` olmaz) önce denetlenir, sonuç karar notu olur
    (`kaynak: deneme`, konu = deneme konusu), madde kanıt + karar ile kapanır. Son deneme kapanınca aşama kendiliğinden."""
    from . import kanit as kanit_mod
    from .bilgi import karar_yaz
    from .islem import bitti

    karar, kanit = " ".join(karar.split()), kanit.strip()
    h = Harita.yukle(ayar)
    asama = _risk_asamasi(h)
    asama_id = asama.id
    m = h.madde(kimlik)
    if not m.deger("deneme") or m.ust is not asama:
        raise YhHata(f"{m.kod} risk aşamasının deneme maddesi değil (yh hat risk)")
    if h.etkin(m) in BITMIS:
        raise YhHata(f"{m.kod} zaten kapandı")
    if not karar:
        raise YhHata('sonuç: --karar gerekli (deneme neyi gösterdi, ne seçildi: "evet: X kullanılır")')
    if not set(kanit_mod.denetle(kanit, ayar.kok)) & DENEME_KANITI:
        raise YhHata("deneme kanıtı ölçüm / test / dosya / commit olur (yalnız kişi: değil; kanıt uydurulmaz)")
    gerekce = f"ölçüt: {m.deger('olcut')} · kanıt: {kanit}"
    k = karar_yaz(ayar, str(m.deger("soru")), karar, "proje", m.id, str(m.deger("deneme")), "deneme", gerekce=gerekce)
    _alan_koy(ayar, m.id, "karar", k.id)
    bitti(ayar, m.id, f"{kanit} · karar {k.id}")
    hh = Harita.yukle(ayar)
    kalan = len(_deneme_cocuklari(hh, hh.madde(asama_id)))
    ek = f"{kalan} deneme açık" if kalan else "aşama kapandı (yh hat durum)"
    return f"{m.kod} deneme kapandı · karar {k.id}: {karar[:80]} · {ek}"


def risk_yok(ayar: Ayar, neden: str) -> str:
    """Deneme gerektiren belirsiz karar yoksa: nedenli soru süzgeçten (otonom kapsam cevaplayabilir; yoksa kişiye, [?])."""
    from .suzgec import suz

    neden = " ".join(neden.split())
    if not neden:
        raise YhHata('risk yok: --neden gerekli (ör. "bütün kitaplıklar önceki projede denendi")')
    h = Harita.yukle(ayar)
    asama = _risk_asamasi(h)
    if _deneme_cocuklari(h, asama, acik=False):
        raise YhHata(f"{asama.kod} deneme maddesi var; risk yok denemez (yh hat risk)")
    if asama.kutu == "?":
        raise YhHata(f"{asama.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    _alan_koy(ayar, asama.id, "gec", neden)
    soru = f"Deneme gerektiren belirsiz teknik karar yok ({neden}); risk aşaması denemesiz kapansın mı?"
    s = suz(ayar, soru, str(asama.kod), ["onayla", "deneme ekle"], "onayla", tur="karar", konu="risk")
    if s.karar == "SOR":
        return f"{asama.kod} [?] kişiye: {soru}"
    _alan_koy(ayar, asama.id, "karar", s.kaynak.split()[0])
    return f"{asama.kod} {s.karar}: {s.metin} ({s.kaynak}); yh hat risk kapat"


def _risk_yok_durumu(ayar: Ayar, asama: Any) -> str:
    """Denemesiz kapanış: yok | bekliyor | red | onay."""
    from .bilgi import kararlar_bul
    from .metin import sade

    if asama.kutu == "?":
        return "bekliyor"
    kid = asama.deger("karar")
    if not asama.deger("gec") or not kid:
        return "yok"
    sozler = sade(kararlar_bul(ayar, str(kid)).cevap).split()
    return "onay" if sozler and sozler[0].strip(".,:;!") in ONAY_DAL else "red"


def risk_kapat(ayar: Ayar) -> str:
    """Denemesiz aşamayı onaylı `risk yok` kararıyla kapatır. Deneme varsa aşama son denemeyle kendiliğinden kapanır."""
    from .islem import bitti

    h = Harita.yukle(ayar)
    asama = _risk_asamasi(h)
    acik = _deneme_cocuklari(h, asama)
    if acik:
        raise YhHata(f"açık deneme: {', '.join(str(c.kod) for c in acik)} (yh hat risk sonuc <ID> --karar … --kanit …)")
    durum = _risk_yok_durumu(ayar, asama)
    if durum == "yok":
        raise YhHata('deneme de risk yok kararı da yok: yh hat risk ekle <konu> … | yh hat risk yok --neden "…"')
    if durum == "bekliyor":
        raise YhHata(f"{asama.kod} kişi cevabı bekliyor (yh sor bekleyen_sorular)")
    if durum == "red":
        raise YhHata("kişi deneme istedi: yh hat risk ekle <konu> --soru … --olcut …")
    bitti(ayar, asama.id, _karar_kaniti(ayar, str(asama.deger("karar"))))
    return f"{asama.kod} risk: deneme gerekmedi ({asama.deger('gec')}); aşama kapandı (yh hat durum)"


def risk_listesi(ayar: Ayar) -> str:
    from .bilgi import kararlar_bul

    h = Harita.yukle(ayar)
    asama = _risk_asamasi(h)
    liste = _deneme_cocuklari(h, asama, acik=False)
    satirlar = [f"{asama.kod} risk · {len(liste)} deneme"]
    for c in liste:
        e = h.etkin(c)
        if e in BITMIS and c.deger("karar"):
            ne = f"karar {c.deger('karar')}: {kararlar_bul(ayar, str(c.deger('karar'))).cevap[:60]}"
        elif e in BITMIS:
            ne = "kapandı"
        else:
            ne = f"ölçüt: {c.deger('olcut')} · süre {c.deger('sure')}"
        satirlar.append(f"  [{e if e in BITMIS else c.kutu}] {c.kod} {c.deger('deneme')}: {c.deger('soru')} · {ne}")
    if liste:
        if any(h.etkin(c) not in BITMIS for c in liste):
            satirlar.append(SONRAKI_RISK)
        return "\n".join(satirlar)
    durum = _risk_yok_durumu(ayar, asama)
    if durum != "yok":
        satirlar.append(f"risk yok: {asama.deger('gec')} · {durum}" + (" · yh hat risk kapat" if durum == "onay" else ""))
        return "\n".join(satirlar)
    satirlar.append("deneme yok. Kontrol listesi (kararlar, dallar, indirmeler; cevabı bilinmeyen teknik soru deneme olur):")
    satirlar += [f"  {t}: {a}" for t, a in RISK_TURLERI.items()]
    satirlar.append('  yh hat risk ekle <konu> --soru "…" --olcut "neyi görünce evet" [--sure 30dk|2sa|1g]')
    satirlar.append('  hiçbiri yoksa: yh hat risk yok --neden "…"')
    return "\n".join(satirlar)


# --- kapanış aşaması (MOT-BAS-1o): bütün ağaç gözden geçirilir, dogrula + kapsam temiz, kişi onayı; kod kapısı açılır ---

SONRAKI_KAPANIS = {
    "yok": "sıradaki: yh hat kapanis sor (ağaç + doğrulama tek soruda kişiye)",
    "bekliyor": 'kişi onayı bekliyor (yh sor bekleyen_sorular); cevap: yh cevap <aşama> "onayla" | "<değişiklik>"',
    "degisti": "ağaç onaydan sonra değişti: yh hat kapanis sor (yeniden)",
    "red": "kişi değişiklik istedi: ağacı düzelt (yh ekle / yh iptal <ID>), sonra yh hat kapanis sor",
    "onay": "onaylı: yh hat kapanis uygula (onay:: yazılır, aşama kapanır, kod kapısı açılır)",
}


def sorgu_listesi(ayar: Ayar) -> str:
    """Hat `sorgu` aşaması (MOT-SRG-1f): kapıdan önce yanlış karar / yanıltıcı belge taraması; durum + sıradaki adım."""
    from . import sorgu
    from .sorgu_uygula import bulgu_no

    h = Harita.yukle(ayar)
    m = _asama(h, "sorgu")
    if m is None:
        raise YhHata("açık `sorgu` aşaması yok (yh hat durum)")
    veri = sorgu.oku(ayar)
    bul = veri.get("bulgular", [])
    satirlar = [f"{m.kod} sorgu · {sorgu.durum(ayar)}"]
    if "motor" not in veri:
        satirlar.append("sıradaki: yh sorgula tara (motor taraması), sonra yh sorgula uygula")
        return "\n".join(satirlar)
    acik = [b for b in bul if b.get("durum") is None]
    kritik = sorgu.kritik_acik(ayar)
    satirlar.append(f"açık {len(acik)} · KRİTİK açık {len(kritik)}")
    satirlar += [f"  {bulgu_no(b)} {b.get('ozet', '')[:80]}" for b in kritik[:5]]
    if kritik:
        satirlar.append("sıradaki: yh sorgula uygula (KRİTİK cevaplanmadan aşama kapanmaz, kos DUR)")
    else:
        kanit = f"sorgu: tara {len(bul)} bulgu, KRİTİK açık 0, açık {len(acik)}"
        satirlar.append(f'aşama kapanabilir: yh bitti {m.kod} --kanit "{kanit}"')
    return "\n".join(satirlar)


def _kapanis_asamasi(h: Harita) -> Any:
    m = _asama(h, "kapanis")
    if m is None:
        raise YhHata("açık `kapanis` aşaması yok (yh hat durum)")
    return m


def _kod_agaci(h: Harita, asama: Any) -> list[Any]:
    """Kapının kapsadığı plan maddeleri: hat dışında, iptal olmayan, kapının dalında (dalsız hat: bütün proje)."""
    from .sira import dalda_mi

    dallar = dal_listesi(asama)
    return [
        m
        for m in h.maddeler.values()
        if m.kutu != "-" and not any(x.deger("hat") or x.deger("asama") for x in [m, *h.atalar(m)]) and dalda_mi(h, m, dallar)
    ]


def _kapanis_imzasi(h: Harita, asama: Any) -> str:
    """Kod ağacının (kimlik + başlık) özeti: onaydan sonra madde eklenir / çıkar / adı değişirse onay geçmez."""
    import hashlib

    satirlar = sorted(f"{m.id}\t{m.baslik}" for m in _kod_agaci(h, asama))
    return hashlib.sha256("\n".join(satirlar).encode("utf-8")).hexdigest()[:12]


@dataclass
class Kapanis:
    asama: Any
    asamalar: list[tuple[str, str, str]]  # (aşama, kod, etkin)
    alanlar: list[tuple[str, int, int]]  # (alan kodu, açık yaprak, bitmiş yaprak)
    hata: int
    uyari: int
    kapsam: int
    sorular: list[str]
    engeller: list[str]


def kapanis_ozeti(ayar: Ayar) -> Kapanis:
    """Plan kapanışı denetimi: önceki aşamalar bitti mi, kod ağacında iş var mı, kişide bekleyen soru var mı, `yh dogrula`
    hatası ve `yh kapsam` birimi sıfır mı. Engel varsa kişiye sorulmaz."""
    from .dogrula import dogrula
    from .ice import kapsam

    h = Harita.yukle(ayar)
    asama = _kapanis_asamasi(h)
    ust = asama.ust
    asamalar = [(str(c.deger("asama") or "-"), str(c.kod), h.etkin(c)) for c in ust.cocuklar if c is not asama]
    agac = _kod_agaci(h, asama)
    sayim: dict[str, list[int]] = {}
    for m in agac:
        if m.yaprak:
            s = sayim.setdefault(str(m.alan.kod or m.alan.yol.stem), [0, 0])
            s[1 if h.etkin(m) in BITMIS else 0] += 1
    alanlar = [(k, a, b) for k, (a, b) in sayim.items()]
    bulgular = dogrula(ayar, h)
    hata = sum(1 for b in bulgular if b.seviye == "hata")
    eksik = len(kapsam(ayar))
    sorular = [str(m.kod) for m in agac if m.kutu == "?"]
    engeller = [f"aşama bitmedi: {a} {k}" for a, k, e in asamalar if e not in BITMIS]
    if not any(a for _, a, _ in alanlar):
        engeller.append("kod ağacında açık madde yok (yh hat maddeler)")
    from .sorgu import kritik_metni

    if kritik := kritik_metni(ayar):
        engeller.append(f"sorgu: {kritik}")
    if hata:
        engeller.append(f"yh dogrula: {hata} hata")
    if eksik:
        engeller.append(f"yh kapsam: {eksik} birim maddesiz (yh ice)")
    if sorular:
        engeller.append(f"kişide bekleyen soru: {', '.join(sorular)} (yh sor bekleyen_sorular)")
    return Kapanis(asama, asamalar, alanlar, hata, len(bulgular) - hata, eksik, sorular, engeller)


def _kapanis_onayi(ayar: Ayar, h: Harita, asama: Any) -> tuple[str, str]:
    return _imzali_onay(ayar, asama, lambda: _kapanis_imzasi(h, asama))


def kapanis_listesi(ayar: Ayar) -> str:
    k = kapanis_ozeti(ayar)
    h = Harita.yukle(ayar)
    asama = h.madde(k.asama.id)
    durum, kid = _kapanis_onayi(ayar, h, asama)
    acik = sum(a for _, a, _ in k.alanlar)
    satirlar = [f"{asama.kod} kapanis · onay: {durum}{f' ({kid})' if kid else ''}"]
    satirlar.append("aşamalar: " + " · ".join(f"{a} {'✓' if e in BITMIS else '…'}" for a, _, e in k.asamalar))
    satirlar.append(f"kod ağacı: {len(k.alanlar)} alan, {acik} açık madde")
    satirlar += [f"  {kod}: {a} açık, {b} bitti" for kod, a, b in k.alanlar]
    satirlar.append(f"yh dogrula: {k.hata} hata, {k.uyari} uyarı · yh kapsam: {'boş' if not k.kapsam else k.kapsam}")
    if k.engeller:
        satirlar.append("engel (kişiye sorulmaz):")
        satirlar += [f"  {e}" for e in k.engeller]
        return "\n".join(satirlar)
    satirlar.append(SONRAKI_KAPANIS[durum])
    return "\n".join(satirlar)


def kapanis_sor(ayar: Ayar) -> str:
    """Engel yoksa planın tamamı tek soruda kişiye (her zaman kişiye, geri dönüşsüz: kod kapısı açılır); imza yazılır."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    k = kapanis_ozeti(ayar)
    if k.asama.kutu == "?":
        raise YhHata(f"{k.asama.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    if k.engeller:
        raise YhHata("plan kapanmaz: " + "; ".join(k.engeller))
    acik = sum(a for _, a, _ in k.alanlar)
    alanlar = ", ".join(f"{kod} {a}" for kod, a, _ in k.alanlar if a)
    soru = (
        f"Plan bitti mi, kod başlasın mı: {len(k.asamalar)} aşama tamam; kod ağacı {acik} açık madde ({alanlar}); "
        f"yh dogrula {k.hata} hata, {k.uyari} uyarı; yh kapsam boş. Onaylanırsa kod kapısı açılır."
    )
    sonuc = suz(ayar, soru, str(k.asama.kod), ["onayla", "değiştir"], "onayla", tur="kapanis", geri_donussuz=True)
    with olay.Kilit(ayar.durum_dizini):
        hh = Harita.yukle(ayar)
        mm = hh.madde(k.asama.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", _kapanis_imzasi(hh, mm))
        if sonuc.karar == "OTONOM":
            alan_yaz(mm.alan.satirlar, mm, "karar", sonuc.kaynak)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{k.asama.kod} [?] onay sorusu kişiye: {acik} açık madde, {len(k.alanlar)} alan"


def kapanis_uygula(ayar: Ayar) -> str:
    """Onaylıysa denetimi yeniden çalıştırır (engel çıkarsa kapanmaz), `onay::` alanına kişi kararını yazar ve aşamayı
    kanıtla kapatır: kod kapısı açılır."""
    from datetime import date

    from .islem import bitti

    h = Harita.yukle(ayar)
    asama = _kapanis_asamasi(h)
    durum, kid = _kapanis_onayi(ayar, h, asama)
    if durum != "onay":
        raise YhHata(f"plan kapanışı onaylı değil ({durum}): yh hat kapanis")
    k = kapanis_ozeti(ayar)
    if k.engeller:
        raise YhHata("plan kapanmaz (onaydan sonra): " + "; ".join(k.engeller))
    kaynagi = _onay_kaynagi(ayar, kid)
    _alan_koy(ayar, asama.id, "onay", f"{kaynagi} {kid} {date.today().isoformat()}")
    acik = sum(a for _, a, _ in k.alanlar)
    bitti(ayar, asama.id, f"{kaynagi}: onay {kid} · yh dogrula {k.hata} hata · yh kapsam boş · {acik} açık madde")
    return f"{asama.kod} plan kapandı (onay {kid}); kod kapısı AÇIK (yh hat durum)"
