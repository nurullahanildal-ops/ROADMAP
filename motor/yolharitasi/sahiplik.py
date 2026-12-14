"""Oturum başına tek `[/]` (EKL-KUR-3d, TASARIM §5).

`[/]` maddenin sahibi onu başlatan (ya da devralan) oturumdur: `basla` / `devral` olayının `oturum` alanı
(`CLAUDE_CODE_SESSION_ID`; terminalde boş = kişi). Kurallar:

- bir oturumda en çok bir `[/]` yaprak;
- farklı oturumlar paralel yürür, ama aynı alanda ya da ortak `dosyalar` yolunda iki `[/]` olmaz (çakışma reddi);
- başka oturumun `[/]` maddesi yalnız sahibi kapanınca devralınır.

Kapanmış oturum: `SessionEnd` kancası `oturum_kapandi` yazmış (sonra etkinlik yok) ya da son etkinliği (olay ya da Claude
Code kaydının değişme zamanı) `[kos] oturum_sn`'den (3600) eski. Sahibi bilinmeyen eski `[/]` kapanmış sayılır.

Ekip kipinde (MOT-EKP-1b) `engel` / `sec`'e verilen uzak sahiplikler (`ekip.liste`) de sayılır: başka makinenin sahip
olduğu madde alınamaz, onunla çakışan madde başlamaz. Bayat sahiplik de engeller; önce `ekip.devral` ile alınır.
"""

from __future__ import annotations

import contextlib
import os
import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

from . import ekip, olay
from .ayar import Ayar
from .bicim import Madde
from .harita import Harita

SAHIP_OLAYLARI = ("basla", "devral")
KAPANDI = "oturum_kapandi"
PAY_SN = 5.0  # kapanış olayı ile kaydın son yazımı arasındaki zaman payı (sn)


def kimlik() -> str:
    """Bu sürecin oturumu (Claude Code Bash aracı `CLAUDE_CODE_SESSION_ID` verir; terminalde boş)."""
    return os.environ.get("CLAUDE_CODE_SESSION_ID", "")


def sahipler(olaylar: list[dict[str, Any]]) -> dict[str, str]:
    """Madde kimliği → son `basla` / `devral` olayındaki oturum."""
    s: dict[str, str] = {}
    for k in olaylar:
        if k.get("olay") in SAHIP_OLAYLARI and k.get("id"):
            s[str(k["id"])] = str(k.get("oturum") or "")
    return s


def _zaman(k: dict[str, Any]) -> float:
    try:
        return datetime.fromisoformat(str(k.get("zaman"))).timestamp()
    except ValueError:
        return 0.0


def kapanmis(ayar: Ayar, oturum: str, olaylar: list[dict[str, Any]], saat: Callable[[], float] = time.time) -> bool:
    if not oturum:
        return True
    son = 0.0
    kapandi = 0.0
    for k in olaylar:
        if k.get("oturum") != oturum:
            continue
        z = _zaman(k)
        if k.get("olay") == KAPANDI:
            kapandi = max(kapandi, z)
        else:
            son = max(son, z)
    from .devir import transcript_yolu

    yol = transcript_yolu(ayar, oturum)
    if yol is not None:
        with contextlib.suppress(OSError):
            son = max(son, yol.stat().st_mtime)
    if kapandi and son <= kapandi + PAY_SN:  # `--resume` ile yeniden açılan oturum sonra yazar: açık sayılır
        return True
    sn = int(ayar.ham.get("kos", {}).get("oturum_sn", 3600))
    return saat() - son > sn


def oturum_kapat(ayar: Ayar, oturum: str, mid: str, neden: str) -> None:
    """Oturumu dışarıdan kapanmış sayar (MOT-KOS-112: düşen uzak iş `SessionEnd` yazamaz); aynı oturum adı sonra yeniden
    olay yazarsa açık sayılır."""
    if oturum:
        olay.yaz(ayar.durum_dizini, KAPANDI, oturum=oturum, id=mid or None, neden=neden)


def _ortak_yol(a: list[str], b: list[str]) -> str | None:
    for x in a:
        xx = x.strip("/").lstrip("./")
        for y in b:
            yy = y.strip("/").lstrip("./")
            if xx and yy and (xx == yy or xx.startswith(yy + "/") or yy.startswith(xx + "/")):
                return x
    return None


def ortak_dosyalar(ayar: Ayar) -> list[str]:
    """`[paralel] ortak`: her işin dokunduğu ortak dosyalar (harita, durum); çakışma sayılmaz."""
    v = ayar.ham.get("paralel", {}).get("ortak", [])
    return [str(x) for x in ([v] if isinstance(v, str) else v)]


def paralel_hayir(m: Madde) -> bool:
    return any(v.strip().lower() in ("hayir", "hayır") for v in m.alanlar.get("paralel", []))


def paralel_acik(ayar: Ayar | None) -> bool:
    """Etkin yuva sayısı > 1: dosya bilgisine dayalı yeni çakışma kuralı; 1 iken bugünkü alan / dosya kuralı aynen.
    Tek kaynak `yuva.genislik` (MOT-KOS-79): `paralel = "oto"` tamsayı değil; eskiden `int()` hatası sessizce False
    dönüyordu, oto kipte üç ajan eski (dosyasız işi serbest bırakan) kuralla yürüyordu."""
    if ayar is None:
        return False
    from . import yuva

    return yuva.genislik(ayar) > 1


def cakisma(
    m: Madde,
    x: Madde,
    ortak_say: list[str] | None = None,
    paralel: bool = False,
    tahmin: dict[str, list[str]] | None = None,
) -> str | None:
    """İki madde aynı anda `[/]` olamaz mı. `paralel` kapalıyken: aynı alan ya da ortak dosya / klasör (eski kural).
    `paralel` açıkken (MOT-KOS-67b): `paralel:: hayir` herkesle çakışır; birinde `dosyalar::` yoksa herkesle çakışır; ikisi de
    dosya bilgiliyse alan önemsiz, yalnız ortak dosya / klasör çakışır (`ortak_say` = `[paralel] ortak`, sayılmaz).
    `tahmin` (MOT-KOS-76a): kesin `dosyalar::` yoksa seçim tahmini (`dosya_tahmin.json`) dosya bilgisi sayılır; tahminle
    başlayan iş gerçekte başkasının dosyasına yazarsa sürücü onu birleştirmez, seri sıraya döndürür (78c / is_birlestir)."""
    from .sira import dosyalar

    a, b = dosyalar(m), dosyalar(x)
    if not paralel:
        if m.alan is x.alan or (m.alan.kod and m.alan.kod == x.alan.kod):
            return f"aynı alan ({m.alan.kod or m.alan.yol.stem})"
        eski = _ortak_yol(a, b)
        return f"aynı dosya ({eski})" if eski else None
    t = tahmin or {}
    a, b = a or t.get(m.kod, []), b or t.get(x.kod, [])
    for y, liste in ((m, a), (x, b)):
        if paralel_hayir(y):
            return f"paralel:: hayir ({y.kod})"
        if not liste:
            return f"dosya bilgisi yok ({y.kod})"
    skip = [p.strip().replace("\\", "/").strip("/").lstrip("./") for p in (ortak_say or [])]
    ak = [p for p in a if p.strip("/").lstrip("./") not in skip]
    bk = [p for p in b if p.strip("/").lstrip("./") not in skip]
    ortak = _ortak_yol(ak, bk)
    return f"aynı dosya ({ortak})" if ortak else None


def yapilanlar(h: Harita) -> list[Madde]:
    return [x for x in h.maddeler.values() if x.kutu == "/" and x.yaprak]


def benim(ayar: Ayar, h: Harita, oturum: str | None = None) -> Madde | None:
    """Bu oturumun `[/]` yaprağı (yoksa None)."""
    sid = kimlik() if oturum is None else oturum
    s = sahipler(olay.oku(ayar.durum_dizini))
    return next((x for x in yapilanlar(h) if s.get(x.id, "") == sid), None)


def _makine_siniri(m: Madde, ayar: Ayar | None = None) -> str | None:
    """Maddenin `makine::` alanı; yoksa ust zincirinde aranır (EKO-GIT-5a). O da yoksa `[kos] makine_alan` alan
    kodunu makineye bağlar (kişi kuralı 2026-12-10: masaüstüne planlanmış iş laptopa gitmez; işaretsiz eklenen ya da
    bölünen notta kalan madde de bağlı kalır). Anahtar alan kodu ya da öneki: "EKO-DSK" = "ana"."""
    cur: Madde | None = m
    while cur is not None:
        v = cur.deger("makine")
        if v:
            return v.strip()
        cur = cur.ust
    kos_ayar = ayar.ham.get("kos", {}) if ayar is not None else {}
    tablo = kos_ayar.get("makine_alan")
    if isinstance(tablo, dict) and m.not_ is not None:
        kod = m.alan.kod.upper()
        for onek, rol in sorted(tablo.items(), key=lambda x: -len(str(x[0]))):
            o = str(onek).upper()
            if rol and (kod == o or kod.startswith(o + "-")):
                return str(rol).strip()
    # `[kos] makine_faz`: faz (kilometre) adı öneki makineye bağlı (kişi kuralı 2026-12-10: "FAZ 6 gibi yalnız
    # masaüstünde yapılacak iş laptopa gitmez"). Alan kodu bilinmeyen yeni notta da geçerli.
    faz = kos_ayar.get("makine_faz")
    if isinstance(faz, dict) and m.not_ is not None:
        km = _kilometre_adi(m).casefold()
        for onek, rol in sorted(faz.items(), key=lambda x: -len(str(x[0]))):
            o = str(onek).strip().casefold()
            if rol and o and (km == o or km.startswith((o + " ", o + "-"))):
                return str(rol).strip()
    return None


def _kilometre_adi(m: Madde) -> str:
    """Maddenin faz (kilometre) adı; `Harita.kilometre` ile aynı kural, harita yüklemeden."""
    from .bicim import link_adi

    cur: Madde | None = m
    while cur is not None:
        v = cur.deger("kilometre")
        if v:
            return link_adi(v).strip()
        cur = cur.ust
    return link_adi(m.alan.on_str("kilometre")).strip()


def engel(
    ayar: Ayar,
    h: Harita,
    m: Madde,
    oturum: str | None = None,
    saat: Callable[[], float] = time.time,
    devral: bool = False,
    cakisma_onayli: bool = False,
    uzak: list[ekip.Sahiplik] | None = None,
) -> str | None:
    """`m` bu oturumda `[/]` olamazsa neden metni; olabilirse None (`m` zaten bu oturumunsa da None). `devral`: kişi
    "sahibi kapandı" diyor (`--devral` / `kos --zorla`): `m`'nin sahibi canlı görünse de devralınır. `cakisma_onayli`:
    kişi canlı işle alan / dosya çakışmasını onayladı (`yh ikinci KOD --onay`, MOT-KOS-41a); oturum başına tek `[/]` kalır.
    `uzak`: ekip kipinde uzaktaki sahiplikler; `devral` / `cakisma_onayli` başka makinenin sahip olduğu `m`'yi açmaz."""
    sid = kimlik() if oturum is None else oturum
    olaylar = olay.oku(ayar.durum_dizini)
    s = sahipler(olaylar)
    sahip_m = s.get(m.id, "")
    if m.kutu == "/" and sahip_m != sid and not devral and not kapanmis(ayar, sahip_m, olaylar, saat):
        return f"{m.kod} başka oturumda sürüyor (oturum {s.get(m.id, '')[:8]}); yalnız sahibi kapanınca devralınır"
    paralel = paralel_acik(ayar)
    tahmin = _tahmin(ayar) if paralel and not cakisma_onayli else None
    for x in yapilanlar(h):
        if x is m:
            continue
        sahip = s.get(x.id, "")
        if sahip == sid:
            return f"aynı anda tek [/]: bu oturumda {x.kod} yapılıyor (önce bitti / sorun)"
        neden = None if cakisma_onayli else cakisma(m, x, ortak_dosyalar(ayar), paralel, tahmin)
        if neden:
            if kapanmis(ayar, sahip, olaylar, saat):
                return f"{m.kod} başlatılamaz: {x.kod} ile {neden}; {x.kod} sahibi kapanmış, önce onu devral (yh basla {x.kod})"
            return f"{m.kod} başlatılamaz: {x.kod} ile {neden}, o iş başka oturumda sürüyor (oturum {sahip[:8]})"
    if uzak:
        uzak_neden = _uzak_engel(ayar, h, m, uzak, paralel, tahmin, saat, cakisma_onayli)
        if uzak_neden:
            return uzak_neden
    rol = ekip.makine_rolu(ayar.kok)
    if rol:
        sinir = _makine_siniri(m, ayar)
        if sinir and sinir != rol:
            return f"{m.kod} bu makinenin değil: makine:: {sinir} gerekiyor (bu makine {rol})"
    if m.kutu == " ":  # P22: koşu seçiminde (koordinator.yerlestirme bağlamı) yeni iş en uygun düğüme bırakılır
        from .eko import koordinator

        return koordinator.yerlestirme_engeli(ayar, m)
    return None


def _uzak_engel(
    ayar: Ayar,
    h: Harita,
    m: Madde,
    uzak: list[ekip.Sahiplik],
    paralel: bool,
    tahmin: dict[str, list[str]] | None,
    saat: Callable[[], float],
    cakisma_onayli: bool,
) -> str | None:
    """Başka makinelerin sahiplikleri. Bu makineninkiler yerel `[/]` kuralıyla zaten sayılır; yerel haritada olmayan
    maddenin alanı / dosyaları bilinmez, yalnız kimliği karşılaştırılır.

    Kişi kararı 2026-12-10 ("illa bir sıra olmasına gerek yok; müsait olan madde alınabilsin"): sıra zinciri (K-0323)
    makineler arasında kilit değil, yalnız sahibine öncelik verir (`sec`). Kalan kilitler gerçek çakışmayı önler: aynı
    madde, bağımlılık, aynı alan notu (yeni madde numarası iki makinede çakışmasın), aynı dosya."""
    biz = ekip.makine_adi(ayar.kok)
    maddeler = {x.id.lower(): x for x in h.maddeler.values()}
    gerek = bagimlilar(h, m)
    for s in uzak:
        if s.makine == biz or s.terk == "madde":
            continue
        x = maddeler.get(s.id)
        if s.id == m.id.lower():
            neden = f"{m.kod} başka makinede sahipli"
        elif cakisma_onayli or x is None or not x.yaprak:  # bölünmüş üst madde alan tutmaz (yerel kural gibi)
            continue
        elif s.id in gerek:
            neden = f"{m.kod} başlatılamaz: {x.kod} işine bağlı, o iş başka makinede"
        elif s.terk:  # öteki makinede koşu yok: aynı alan / dosya bu makineyi bekletmez
            continue
        else:
            ortak = uzak_cakisma(ayar, m, x, paralel, tahmin)
            if not ortak:
                continue
            neden = f"{m.kod} başlatılamaz: {x.kod} ile {ortak}, {x.kod} başka makinede sahipli"
        ek = f"; bayat: önce devral (yh ekip devral {s.id})" if ekip.bayat(s, saat()) else ""
        return f"{neden} (makine {s.makine or '?'}, {s.zaman or '?'}){ek}"
    return None


def zincir(m: Madde) -> str:
    """Maddenin sıra zinciri (K-0323): `ust::` alanı, yoksa üst maddesi; üstü yoksa kendisi. Aynı zincirin maddeleri
    sırayla tek makinede yürür: biri zincire girince öteki o zincirden iş almaz."""
    u = (m.deger("ust") or "").strip().lower()
    return u or (m.ust.id if m.ust else m.id).lower()


def bagimlilar(h: Harita, m: Madde) -> set[str]:
    """`m`'nin geçişli bağımlılıkları (`dependsOn`), küçük harf kimlik."""
    gorulen: set[str] = set()
    yigin = [b.lower() for b in m.bagimli]
    while yigin:
        k = yigin.pop()
        if k in gorulen:
            continue
        gorulen.add(k)
        x = h.maddeler.get(k) or next((y for y in h.maddeler.values() if y.id.lower() == k), None)
        if x is not None:
            yigin.extend(b.lower() for b in x.bagimli)
    return gorulen


def uzak_cakisma(
    ayar: Ayar, m: Madde, x: Madde, paralel: bool, tahmin: dict[str, list[str]] | None = None
) -> str | None:
    """Başka makinenin işiyle çakışma (kişi isteği 2026-12-11: "bekleme olmasın"). İki madde de dosya bilgiliyse (kesin
    `dosyalar::` ya da seçim tahmini) yalnız ortak dosya / klasör çakışır, alan önemsiz; bu makinenin yuva sayısı (`hiz`)
    bunu değiştirmez. Eskiden hız 1 iken yerel alan kuralı makineler arasında da geçiyordu: laptop EKO-BYN-1b'yi tutunca
    masaüstü ayrık dosyalı EKO-BYN-5a / 6a / 7'yi alamadı, hazır iş varken bekledi. Alan notunu iki makinenin aynı anda
    yazması birleştirme sürücüsünde madde birimi başına çözülür (`birlesim_surucu`). Dosya bilgisi eksikse ya da
    `paralel:: hayir` varsa eski kural."""
    from .sira import dosyalar

    t = tahmin if tahmin is not None else _tahmin(ayar)
    bilgili = all(dosyalar(y) or t.get(y.kod) for y in (m, x))
    if bilgili and not paralel_hayir(m) and not paralel_hayir(x):
        return cakisma(m, x, ortak_dosyalar(ayar), True, t)
    return cakisma(m, x, ortak_dosyalar(ayar), paralel, tahmin)


def _tahmin(ayar: Ayar) -> dict[str, list[str]]:
    from .dosya_tahmin import tahmin_oku

    return tahmin_oku(ayar)


def devralinacak(ayar: Ayar, h: Harita, m: Madde, oturum: str | None = None) -> str | None:
    """`m` başka (kapanmış) oturumun `[/]` maddesiyse onun oturumu; değilse None."""
    if m.kutu != "/":
        return None
    sid = kimlik() if oturum is None else oturum
    sahip = sahipler(olay.oku(ayar.durum_dizini)).get(m.id, "")
    return sahip if sahip != sid else None


def kilitli_birak(
    ayar: Ayar, h: Harita, oturum: str | None = None, saat: Callable[[], float] = time.time
) -> list[str]:
    """Sahibi kapanmış `[/]` yapraklar öteki işleri çakışma kapısında kilitler (iki sahipsiz madde birbirini bekler,
    `--devral` çakışmayı geçmez). Koşu bunda durmaz: böyle madde `[?]` olur, zorla sahiplik kişiye soru gider
    (`yh sor bekleyen_sorular`); sıra başka maddeyle sürer. Canlı oturumun işine ve bu oturumunkine dokunulmaz.
    Dönüş: askıya alınan kodlar."""
    from . import islem

    sid = kimlik() if oturum is None else oturum
    olaylar = olay.oku(ayar.durum_dizini)
    s = sahipler(olaylar)
    kodlar: list[str] = []
    for x in yapilanlar(h):
        sahip = s.get(x.id, "")
        if sahip == sid or not kapanmis(ayar, sahip, olaylar, saat):
            continue
        islem._kutu(ayar, x.id, " ")
        olay.yaz(ayar.durum_dizini, "kos_geri_birakildi", id=x.id, neden="sahibi kapanmış, çakışma kilidi")
        islem.sorun(
            ayar, x.id, f"{x.kod}: sahibi kapanmış, başka işleri kilitliyor; sahipliği zorla alalım mı?", "karar",
            belirti="gözetimsiz koşu sahibi kapanmış [/] işte durmadı; sıradakine geçti",
        )
        kodlar.append(x.kod)
    return kodlar


def sec(
    ayar: Ayar,
    h: Harita,
    otomatik: bool = False,
    oturum: str | None = None,
    devral: bool = False,
    uzak: list[ekip.Sahiplik] | None = None,
) -> tuple[Madde | None, str | None]:
    """ID'siz başlatma: bu oturumun `[/]` işi; yoksa sıradaki ilk madde ki bu oturum onu alabilir (başka oturumun canlı
    işi ya da onunla çakışan geçilir). Dönüş (madde, None) ya da (None, neden); sıra boşsa (None, None)."""
    from .sira import imlec, sirala

    sid = kimlik() if oturum is None else oturum
    m = benim(ayar, h, sid)
    bas = imlec(h, otomatik) if m is None and uzak else None
    if m is None and uzak and not (bas and bas.deger("oncelik") == "P0"):  # ekip (K-0323): önce kendi zincirin; P0 öne geçer
        biz = ekip.makine_adi(ayar.kok)
        maddeler = {x.id.lower(): x for x in h.maddeler.values()}
        bizim = {zincir(x) for s in uzak if s.makine == biz and (x := maddeler.get(s.id)) is not None}
        bizim -= {s.id for s in uzak if s.makine == biz}  # zinciri olmayan tek madde kendi kendine zincir sayılmaz
        for x in sirala(h, otomatik) if bizim else ():
            if x.yaprak and x.kutu == " " and zincir(x) in bizim and engel(ayar, h, x, sid, uzak=uzak) is None:
                return x, None
    m = m or imlec(h, otomatik)
    if m is None:
        return None, None
    ilk = engel(ayar, h, m, sid, devral=devral, uzak=uzak)
    if ilk is None:
        return m, None
    for x in sirala(h, otomatik):
        if x.yaprak and engel(ayar, h, x, sid, uzak=uzak) is None:
            return x, None
    return None, ilk


def faz_esnek_sec(ayar: Ayar, h: Harita, uzak: list[ekip.Sahiplik] | None = None) -> Madde | None:
    """Bu makinede alınabilir iş kalmayınca faz kapısı sayılmadan seçim (`[kos] bosta_faz_ac`, kişi isteği 2026-12-11).
    Bağımlılık, kişi kapısı, son evre, uzak sahiplik ve dosya çakışması `sec` ile aynı; ayar kapalıysa None."""
    from .sira import bosta_faz_acik, faz_esnek

    if not bosta_faz_acik(h):
        return None
    with faz_esnek():
        return sec(ayar, h, otomatik=True, uzak=uzak)[0]


def odunc_sec(ayar: Ayar, h: Harita, uzak: list[ekip.Sahiplik] | None = None) -> Madde | None:
    """Kapsamında alınabilir iş kalmayan makinenin ödünç işi (MOT-KOS-132); ayar kapalıysa ya da uygun iş yoksa None.
    Yalnız kapsam genişler: `makine::`, uzak sahiplik, sıra zinciri, bağımlılık, alan / dosya çakışması `sec` ile aynı;
    canlı sahipten devralma yok."""
    from .sira import genis_kapsam, odunc_acik

    if not odunc_acik(h):
        return None
    with genis_kapsam():
        return sec(ayar, h, otomatik=True, uzak=uzak)[0]
