"""İkinci ajan denetimi (F-0022, MOT-KOS-41e): canlı `[/]` işlere karşı çakışma raporu.

Red: madde yok / bitmiş, canlı işin kendisi, üst ya da alt maddesi. UYARI: aynı alan, ortak dosya, bağımlılık.
Kokpit "Ajan başlat" düğmesi `yh ikinci KOD --denetle --json` çağırır; red yoksa terminale `claude "/yh-ikinci KOD"` yazar.
`yh ikinci KOD [--onay]` (MOT-KOS-41a): denetim; red varsa çıkış 1, UYARI var ve `--onay` yoksa çıkış 2 (başlatmaz);
temizse ya da onaylıysa madde bu oturumda `[/]` olur (onaylı alan / dosya çakışması `basla` engeline takılmaz).
`yh ikinci KOD --makine <ad>` (MOT-KOS-105a, K-0268): burada başlatmaz; maddeye `makine:: <ad>` yazar, açık bırakır,
sürücünün yuvası alır. `makine::` yalnız uzak yuvaları sınırlar: yerel yuva 1 de alabilir.
"""

from __future__ import annotations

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
