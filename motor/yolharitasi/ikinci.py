"""İkinci ajan denetimi (F-0022, MOT-KOS-41e): canlı `[/]` işlere karşı çakışma raporu.

Red: madde yok / bitmiş, canlı işin kendisi, üst ya da alt maddesi. UYARI: aynı alan, ortak dosya, bağımlılık.
Kokpit "Ajan başlat" düğmesi `yh ikinci KOD --kos --json` çağırır (`kosa_ver`): terminal yok, madde `/yh-kos` gibi
canlı koşuda yürür.
`yh ikinci KOD [--onay]` (MOT-KOS-41a): denetim; red varsa çıkış 1, UYARI var ve `--onay` yoksa çıkış 2 (başlatmaz);
temizse ya da onaylıysa madde bu oturumda `[/]` olur (onaylı alan / dosya çakışması `basla` engeline takılmaz).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import olay, sahiplik
from .ayar import Ayar
from .bicim import BITMIS, Madde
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
    devret: Callable[..., str] | None = None,
) -> tuple[int, str, dict[str, Any]]:
    """Kokpit "Ajan başlat" (`yh ikinci KOD --kos`): madde `/yh-kos` gibi canlı koşuda yürür, terminal yok.

    Denetim `denetle` ile aynı (red: 1, onaysız UYARI: 2). Sonra madde sıranın en önüne girer (`ajan_baslat` olayı;
    `sira.one_alinanlar`), kişinin bu tıkı eski dur isteğini kaldırır ve sürücü yoksa `kos devret --kip gece` başlar
    (kişi sohbete yazınca durmaz);
    sürücü zaten sürüyorsa madde ilk boş yuvada / eldeki madde bitince alınır."""
    import contextlib

    from . import kos

    r = denetle(Harita.yukle(ayar), kod, ayar)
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
    olay.yaz(ayar.durum_dizini, "ajan_baslat", madde=m.id, kaynak="panel")
    with contextlib.suppress(OSError):
        kos.dur_isareti(ayar).unlink()  # kişi panelden başlattı: sohbetten kalan dur isteği bu koşuyu durdurmasın
    sonuc = (devret or kos.devret)(ayar, kip="gece")
    suruyordu = sonuc.startswith("ZATEN SÜRÜYOR")
    ilk = hazir[0].kod
    yarim = [x.kod for x in sahiplik.yapilanlar(Harita.yukle(ayar)) if x.id not in {y.id for y in hazir}]
    if suruyordu:
        yazi = f"{ilk} sıranın önüne alındı; koşu sürüyor, ilk boş yuvada başlar"
    else:
        yazi = f"Koşu başladı: {ilk} ilk iş" + (f" (önce yarım {', '.join(yarim[:2])} sürebilir)" if yarim else "")
    ek = {"surucu": "suruyordu" if suruyordu else "basladi", "ilk": ilk, "devret": sonuc.splitlines()[0] if sonuc else ""}
    return 0, yazi, {**r, **ek}
