"""İkinci ajan denetimi (F-0022, MOT-KOS-41e): canlı `[/]` işlere karşı çakışma raporu.

Red: madde yok / bitmiş, canlı işin kendisi, üst ya da alt maddesi. UYARI: aynı alan, ortak dosya, bağımlılık.
Kokpit "Ajan başlat" düğmesi `yh ikinci KOD --kos --json` çağırır (`kosa_ver`): terminal yok, madde `/yh-kos` gibi
canlı koşuda yürür.
`yh ikinci KOD [--onay]` (MOT-KOS-41a): denetim; red varsa çıkış 1, UYARI var ve `--onay` yoksa çıkış 2 (başlatmaz);
temizse ya da onaylıysa madde bu oturumda `[/]` olur (onaylı alan / dosya çakışması `basla` engeline takılmaz).
`yh ikinci KOD --makine <ad>` (MOT-KOS-105a, K-0268): burada başlatmaz; maddeye `makine:: <ad>` yazar, açık bırakır,
sürücünün yuvası alır. `makine::` yalnız uzak yuvaları sınırlar: yerel yuva 1 de alabilir.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import olay, sahiplik
from .ayar import Ayar
from .bicim import BITMIS, Madde, alan_yaz, not_yaz
from .harita import Harita


def _cakisma(ayar: Ayar | None, m: Madde, x: Madde) -> str | None:
    ortak = sahiplik.ortak_dosyalar(ayar) if ayar else []
    return sahiplik.cakisma(m, x, ortak, sahiplik.paralel_acik(ayar))  # kural tek: sahiplik.cakisma


def denetle(h: Harita, kod: str, ayar: Ayar | None = None) -> dict[str, Any]:
    """`{kod, red: [...], uyari: [...]}`; madde bulunamazsa red."""
    kod = kod.strip()
    try:
        m = h.madde(kod)
    except Exception:
        return {"kod": kod, "red": [f"madde yok: {kod}"], "uyari": []}
    red: list[str] = []
    uyari: list[str] = []
    if h.etkin(m) in BITMIS:
        red.append(f"{m.kod} zaten bitmiş / kapalı")
    m_atalar = {id(a) for a in h.atalar(m)}
    for x in sahiplik.yapilanlar(h):
        if x is m:
            red.append(f"{m.kod} canlı koşuda zaten yapılıyor")
            continue
        if id(x) in m_atalar:
            red.append(f"{m.kod}, canlı işin ({x.kod}) alt maddesi")
            continue
        if m.id in {a.id for a in h.atalar(x)}:
            red.append(f"{m.kod}, canlı işin ({x.kod}) üst maddesi")
            continue
        neden = _cakisma(ayar, m, x)
        if neden:
            uyari.append(f"{x.kod} ile " + neden.replace("aynı dosya", "ortak dosya"))
        if x.id in m.bagimli:
            uyari.append(f"{m.kod}, canlı işe ({x.kod}) bağlı")
        if m.id in x.bagimli:
            uyari.append(f"canlı iş ({x.kod}), {m.kod} maddesine bağlı")
    return {"kod": m.kod, "red": red, "uyari": uyari}


def makine_engeli(ayar: Ayar, kod: str, ad: str) -> str:
    """MOT-KOS-105a: madde seçilen makinede başlatılamaz mı? Dönüş: neden (boş: olur). Kural uzak yuvanınkiyle aynı
    (`uzak_yuva.madde_engeli`); yük ve SSH burada yoklanmaz (denetim ağa çıkmaz)."""
    from . import makine, uzak_yuva
    from .hata import YhHata

    try:
        acik = makine.yukle(ayar.ham)
    except (YhHata, OSError) as e:
        return str(e)
    m = acik.get(ad)
    if m is None:
        return f"makine açık değil: {ad} (açık: {', '.join(acik) or 'yok'}; `[kos] makineler`)"
    if not m.cikti:
        return f"{ad} makinesinde `cikti` klasörü yok, iş almaz"
    h = Harita.yukle(ayar)
    madde = h.madde(kod)
    madde.alanlar.pop("makine", None)  # kişi yeni makine seçiyor: eski atama engel değil
    return uzak_yuva.madde_engeli(h, madde, m)


def makine_denetle(ayar: Ayar, kod: str, ad: str) -> dict[str, Any]:
    """`--makine` denetimi: madde / canlı iş reddi + makine engeli. Canlı işle çakışma uyarısı onay istemez: iş burada
    başlamaz, sürücü çakışan maddeyi kendisi bekletir."""
    r = denetle(Harita.yukle(ayar), kod, ayar)
    if not r["red"] and (neden := makine_engeli(ayar, r["kod"], ad)):
        r["red"] = [neden]
    return {**r, "uyari": [], "makine": ad}


def makineye_ver(ayar: Ayar, kod: str, ad: str) -> tuple[int, str, dict[str, Any]]:
    """Maddeye `makine:: <ad>` yazar, kutuya dokunmaz. `(çıkış, metin, denetim)`; red: 1."""
    with olay.Kilit(ayar.durum_dizini):
        r = makine_denetle(ayar, kod, ad)
        if r["red"]:
            return 1, metin(r), r
        m = Harita.yukle(ayar).madde(r["kod"])
        alan_yaz(m.alan.satirlar, m, "makine", ad)
        not_yaz(m.alan.yol, m.alan.satirlar)
        olay.yaz(ayar.durum_dizini, "makine_ata", id=m.id, makine=ad)
    return 0, f"{m.kod}: `makine:: {ad}` yazıldı, madde açık; sürücü yuvası alır (yerel yuva 1 de alabilir)", r


def metin(r: dict[str, Any]) -> str:
    if r["red"]:
        return "RED: " + "; ".join(r["red"])
    if r["uyari"]:
        return "UYARI (--onay gerekir): " + "; ".join(r["uyari"])
    return f"{r['kod']}: çakışma yok"


def baslat(ayar: Ayar, kod: str, onay: bool = False, oturum: str | None = None) -> tuple[int, str, dict[str, Any]]:
    """Denetle; red: 1, onaysız UYARI: 2, yoksa bu oturumda başlat: 0. `(çıkış, metin, denetim)`."""
    from . import islem

    r = denetle(Harita.yukle(ayar), kod, ayar)
    if r["red"]:
        return 1, metin(r), r
    if r["uyari"] and not onay:
        return 2, metin(r) + f"; onaylıysan: yh ikinci {r['kod']} --onay", r
    m = islem.basla(ayar, r["kod"], oturum=oturum, cakisma_onayli=bool(r["uyari"]))
    ek = f" (onaylı uyarı: {'; '.join(r['uyari'])})" if r["uyari"] else ""
    return 0, f"[/] {m.kod} {m.baslik}{ek}", r


def _hazir_yapraklar(h: Harita, m: Madde) -> tuple[list[Madde], str]:
    """Maddenin (üstse açık yapraklarının) sürücüye hazır olanları; hiçbiri hazır değilse ilk bekleme nedeni."""
    from .sira import bekleme_nedeni

    yapraklar: list[Madde] = []
    yigin = [m]
    while yigin:
        x = yigin.pop()
        if x.cocuklar:
            yigin.extend(reversed(x.cocuklar))
        elif h.etkin(x) not in BITMIS:
            yapraklar.append(x)
    hazir = [x for x in yapraklar if bekleme_nedeni(h, x, True) is None]
    if hazir or not yapraklar:
        return hazir, ""
    return [], f"{yapraklar[0].kod}: {bekleme_nedeni(h, yapraklar[0], True)}"


def kosa_ver(
    ayar: Ayar,
    kod: str,
    onay: bool = False,
    makine_adi: str = "",
    devret: Callable[..., str] | None = None,
) -> tuple[int, str, dict[str, Any]]:
    """Kokpit "Ajan başlat" (`yh ikinci KOD --kos`): madde `/yh-kos` gibi canlı koşuda yürür, terminal yok.

    Denetim `denetle` ile aynı (red: 1, onaysız UYARI: 2). Sonra madde sıranın en önüne girer (`ajan_baslat` olayı;
    `sira.one_alinanlar`), kişinin bu tıkı eski dur isteğini kaldırır ve sürücü yoksa `kos devret --kip kos` başlar;
    sürücü zaten sürüyorsa madde ilk boş yuvada / eldeki madde bitince alınır. `makine_adi`: önce `makine::` yazılır."""
    import contextlib

    from . import kos

    r = makine_denetle(ayar, kod, makine_adi) if makine_adi else denetle(Harita.yukle(ayar), kod, ayar)
    if r["red"]:
        return 1, metin(r), r
    if r["uyari"] and not onay:
        return 2, metin(r), r
    h = Harita.yukle(ayar)
    m = h.madde(r["kod"])
    hazir, neden = _hazir_yapraklar(h, m)
    if not hazir:
        r["red"] = [f"koşu bu işi alamaz: {neden or 'açık adım yok'}"]
        return 1, metin(r), r
    if makine_adi:
        from . import yuva

        n, neden_n = yuva.genislik_taban(ayar)
        if n < 2:
            r["red"] = [f"koşu tek ajanlı ({neden_n}): uzak yuva açılmaz; `yh kos sina` ya da `/yh-kos hiz 2`"]
            return 1, metin(r), r
        cikis, yazi, r2 = makineye_ver(ayar, m.kod, makine_adi)
        if cikis:
            return cikis, yazi, r2
    if makine_adi:  # seçilen makineye ayrılır: öne alınan işi yerel yuva kapmasın
        olay.yaz(ayar.durum_dizini, "uzak_baslat", madde=m.id, makine=makine_adi, kaynak="panel")
    olay.yaz(ayar.durum_dizini, "ajan_baslat", madde=m.id, kaynak="panel", **({"makine": makine_adi} if makine_adi else {}))
    with contextlib.suppress(OSError):
        kos.dur_isareti(ayar).unlink()  # kişi panelden başlattı: sohbetten kalan dur isteği bu koşuyu durdurmasın
    sonuc = (devret or kos.devret)(ayar, kip="kos")
    suruyordu = sonuc.startswith("ZATEN SÜRÜYOR")
    ilk = hazir[0].kod
    yarim = [x.kod for x in sahiplik.yapilanlar(Harita.yukle(ayar)) if x.id not in {y.id for y in hazir}]
    if suruyordu:
        yazi = f"{ilk} sıranın önüne alındı; koşu sürüyor, ilk boş yuvada başlar"
    else:
        yazi = f"Koşu başladı: {ilk} ilk iş" + (f" (önce yarım {', '.join(yarim[:2])} sürebilir)" if yarim else "")
    ek = {"surucu": "suruyordu" if suruyordu else "basladi", "ilk": ilk, "devret": sonuc.splitlines()[0] if sonuc else ""}
    return 0, yazi, {**r, **ek}


# --- Kokpit "Laptopta başlat": boşta, çakışmasız işi koşunun uzak yuvasında başlat ---------------------------------------
# K-0268'e göre `makine::` yalnız uzak yuvaları sınırlar, yerel yuva da alabilir. Kişi panelden "bu iş laptopta" dediğinde
# iş o makineye AYRILIR (`uzak_baslat` olayı): yerel yuva ve sohbetler onu geçer (`sahiplik.engel`). Ayırma iş başlayınca,
# uzak hazır değilken yerele düşünce (`uzak_yerele`) ya da makine projede kapanınca kendiliğinden düşer.


def uzak_ayrilanlar(ayar: Ayar, olaylar: list[dict[str, Any]] | None = None) -> dict[str, str]:
    """Panelden makineye ayrılmış işler: madde kimliği → makine adı. `[kos] makineler` kapalıysa boş (dosya okunmaz)."""
    from . import makine
    from .hata import YhHata

    try:
        acik = makine.acik_adlar(ayar.ham)
    except YhHata:
        return {}
    if acik == ():
        return {}
    s: dict[str, str] = {}
    for o in olay.oku(ayar.durum_dizini) if olaylar is None else olaylar:
        ne = o.get("olay")
        if ne == "uzak_baslat" and isinstance(o.get("madde"), str) and isinstance(o.get("makine"), str):
            s[o["madde"]] = o["makine"]
        elif ne in ("uzak_iptal", "uzak_yerele"):
            s.pop(str(o.get("madde") or o.get("id") or ""), None)
    return {k: v for k, v in s.items() if acik is None or v in acik}


def uzak_baslat(
    ayar: Ayar, kod: str = "", makine_adi: str = "", devret: Callable[..., str] | None = None
) -> tuple[int, str, dict[str, Any]]:
    """`yh kos uzak [KOD] [--makine AD]`: işi koşunun uzak yuvasında başlatır. KOD yoksa sıradaki boşta (`[ ]`), canlı
    işlerle çakışmayan ve makineye gidebilen ilk iş seçilir. İş makineye ayrılır, öne alınır, sürücü yoksa
    `kos devret --kip kos` başlar. Red: 1 (`[kos] makineler` kapalı, paralel tavanı 1, uygun iş yok, madde engeli)."""
    import contextlib

    from . import kos, makine, uzak_yuva, yuva
    from .hata import YhHata
    from .sira import sirala

    r: dict[str, Any] = {"kod": kod, "red": [], "uyari": []}
    try:
        acik = {a: x for a, x in makine.yukle(ayar.ham).items() if x.cikti}
    except (YhHata, OSError) as e:
        r["red"] = [f"makine ayarı okunamadı: {e}"]
        return 1, metin(r), r
    if not acik:
        r["red"] = ["uzak makine açık değil: `.yolharitasi.toml` [kos] makineler = [\"laptop\"] (makineler.toml'da `cikti`lı)"]
        return 1, metin(r), r
    ad = makine_adi or next(iter(acik))
    if ad not in acik:
        r["red"] = [f"makine açık değil: {ad} (açık: {', '.join(acik)})"]
        return 1, metin(r), r
    if acik[ad].yuva < 1:
        r["red"] = [f"{ad}: ajan yuvası kapalı (makineler.toml `yuva = 0`): makine yalnız test / `yh uzak` için açık"]
        return 1, metin(r), r
    n, neden = yuva.genislik_taban(ayar)
    if n < 2:
        r["red"] = [f"koşu tek ajanlı ({neden}): uzak yuva açılmaz; `yh kos sina` ya da `/yh-kos hiz 2`"]
        return 1, metin(r), r
    h = Harita.yukle(ayar)
    if not kod:
        ayrilan = uzak_ayrilanlar(ayar)
        for x in sirala(h, True):
            if not x.yaprak or x.kutu != " " or x.id in ayrilan:
                continue
            d = denetle(h, x.kod, ayar)
            if d["red"] or d["uyari"] or uzak_yuva.madde_engeli(h, x, acik[ad]):
                continue
            kod = x.kod
            break
        if not kod:
            r["red"] = [f"{ad} için boşta, çakışmasız iş yok"]
            return 1, metin(r), r
    cikis, yazi, r = makineye_ver(ayar, kod, ad)
    if cikis:
        return cikis, yazi, r
    m = Harita.yukle(ayar).madde(r["kod"])
    olay.yaz(ayar.durum_dizini, "uzak_baslat", madde=m.id, makine=ad, kaynak="panel")
    olay.yaz(ayar.durum_dizini, "ajan_baslat", madde=m.id, kaynak="panel", makine=ad)
    with contextlib.suppress(OSError):
        kos.dur_isareti(ayar).unlink()  # kişi panelden başlattı: sohbetten kalan dur isteği koşuyu durdurmasın
    sonuc = (devret or kos.devret)(ayar, kip="kos")
    suruyordu = sonuc.startswith("ZATEN SÜRÜYOR")
    yazi = f"{m.kod} {ad} makinesine ayrıldı; " + ("koşu sürüyor, uzak yuva boşalınca başlar" if suruyordu else "koşu başladı")
    ek = {"surucu": "suruyordu" if suruyordu else "basladi", "ilk": m.kod, "makine": ad}
    return 0, yazi, {**r, **ek}
