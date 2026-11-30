"""İkinci ajan denetimi (F-0022, MOT-KOS-41e): canlı `[/]` işlere karşı çakışma raporu.

Red: madde yok / bitmiş, canlı işin kendisi, üst ya da alt maddesi. UYARI: aynı alan, ortak dosya, bağımlılık.
Kokpit "Ajan başlat" düğmesi `yh ikinci KOD --denetle --json` çağırır; red yoksa terminale `claude "/yh-ikinci KOD"` yazar.
`yh ikinci KOD [--onay]` (MOT-KOS-41a): denetim; red varsa çıkış 1, UYARI var ve `--onay` yoksa çıkış 2 (başlatmaz);
temizse ya da onaylıysa madde bu oturumda `[/]` olur (onaylı alan / dosya çakışması `basla` engeline takılmaz).
"""

from __future__ import annotations

from typing import Any

from . import sahiplik
from .ayar import Ayar
from .bicim import BITMIS, Madde
from .harita import Harita
from .sira import dosyalar


def _alan_kodu(m: Madde) -> str:
    return m.alan.kod or m.alan.yol.stem


def _ortak_dosya(m: Madde, x: Madde) -> str | None:
    return sahiplik._ortak_yol(dosyalar(m), dosyalar(x))


def denetle(h: Harita, kod: str) -> dict[str, Any]:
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
        if m.alan is x.alan or _alan_kodu(m) == _alan_kodu(x):
            uyari.append(f"{x.kod} ile aynı alan ({_alan_kodu(m)})")
        ortak = _ortak_dosya(m, x)
        if ortak:
            uyari.append(f"{x.kod} ile ortak dosya ({ortak})")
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

    r = denetle(Harita.yukle(ayar), kod)
    if r["red"]:
        return 1, metin(r), r
    if r["uyari"] and not onay:
        return 2, metin(r) + f"; onaylıysan: yh ikinci {r['kod']} --onay", r
    m = islem.basla(ayar, r["kod"], oturum=oturum, cakisma_onayli=bool(r["uyari"]))
    ek = f" (onaylı uyarı: {'; '.join(r['uyari'])})" if r["uyari"] else ""
    return 0, f"[/] {m.kod} {m.baslik}{ek}", r
