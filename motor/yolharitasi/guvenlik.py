"""Güvenlik açıkları: kayıtlı `guvenlik` sorunlarının durum listesi (MOT-BAS-37b, F-0030).

Durum sorun kaydından türetilir, ayrı dosya tutulmaz:
- `acik`: `durum: acik`.
- `duzeldi`: `durum: kapali`, genel denetim eşlemesi yok.
- `dogrulandi`: `durum: kapali` + `dogrulama: dogrulandi` (düzeltme genel denetimle doğrulandı).
- `curutuldu`: `durum: kapali` + `dogrulama: curutuldu` (denetim açığın gerçek olmadığını gösterdi).

`dogrulama:` alanını genel denetim eşlemesi yazar (`yh guvenlik al`, MOT-BAS-39d). Açık kayıtta eşleme varsa durum `acik`
kalır, satıra `denetim:` olarak eklenir.
"""

from __future__ import annotations

from .harita import Harita, Sorun
from .hata import YhHata
from .islem import CIDDIYETLER

DURUMLAR = ("acik", "duzeldi", "dogrulandi", "curutuldu")
DURUM_ADI = {"acik": "Açık", "duzeldi": "Düzeldi", "dogrulandi": "Doğrulandı", "curutuldu": "Çürütüldü"}
DOGRULAMALAR = ("dogrulandi", "curutuldu")


def durum(s: Sorun) -> str:
    if s.durum == "acik":
        return "acik"
    return s.dogrulama if s.dogrulama in DOGRULAMALAR else "duzeldi"


def _sira(s: Sorun) -> tuple[int, str]:
    c = CIDDIYETLER.index(s.ciddiyet) if s.ciddiyet in CIDDIYETLER else len(CIDDIYETLER)
    return c, s.id


def acikler(h: Harita) -> dict[str, list[Sorun]]:
    """Durum → ciddiyet sırasıyla (kritik önce) güvenlik sorunları; boş durum da anahtar olarak bulunur."""
    gruplar: dict[str, list[Sorun]] = {d: [] for d in DURUMLAR}
    for s in h.sorunlar.values():
        if s.tur == "guvenlik":
            gruplar[durum(s)].append(s)
    for liste_ in gruplar.values():
        liste_.sort(key=_sira)
    return gruplar


def _satir(h: Harita, s: Sorun) -> str:
    m = h.maddeler.get(s.madde)
    st = f"- {s.id} [{s.ciddiyet or '?'}] {s.baslik} · madde {m.kod if m else s.madde}"
    c = h.maddeler.get(s.cozum)
    if c is not None:
        st += f" · çözüm {c.kod}"
    if s.durum == "acik" and s.dogrulama:
        st += f" · denetim: {s.dogrulama}"
    return st


def liste(h: Harita, suzgec: str = "") -> str:
    """`yh guvenlik liste [--durum X]`: kayıtlı açıklar tek listede, durumlara göre gruplu (boş grup yazılmaz)."""
    if suzgec and suzgec not in DURUMLAR:
        raise YhHata(f"--durum {'|'.join(DURUMLAR)}")
    gruplar = acikler(h)
    toplam = sum(len(v) for v in gruplar.values())
    if not toplam:
        return "Kayıtlı güvenlik açığı yok."
    ozet = " · ".join(f"{DURUM_ADI[d].lower()} {len(v)}" for d, v in gruplar.items() if v)
    st = [f"Güvenlik açıkları: {toplam} ({ozet})"]
    for d in (suzgec,) if suzgec else DURUMLAR:
        if gruplar[d]:
            st.append(f"## {DURUM_ADI[d]} ({len(gruplar[d])})")
            st.extend(_satir(h, s) for s in gruplar[d])
    if suzgec and not gruplar[suzgec]:
        st.append(f"{DURUM_ADI[suzgec]} durumunda açık yok.")
    return "\n".join(st)
