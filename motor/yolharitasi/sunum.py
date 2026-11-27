"""Sunum verisi (MOT-GOR-5c): `_durum/agac.json` içindeki `sunum` anahtarı.

ana dal > alan > madde, durum, ilerleme, kilometre durağı, sade satır, bağımlılık, şu anki madde.
Yüzde kuralı devir kartıyla aynı: yaprak, iptal değil, havuzda değil; biten = `[x]`.
Eski anahtarlar (`dugumler`, `cizgiler`) cizim.agac_json'da olduğu gibi kalır; bu yalnız ekler.
"""

from __future__ import annotations

from typing import Any

from .ayar import Ayar
from .bicim import Madde
from .harita import Harita
from .sira import havuzda, imlec

DURUM = {" ": "bekliyor", "/": "yapiliyor", "x": "bitti", "-": "iptal", "!": "engelli", "?": "karar"}
DIGER = ("DIGER", "Diğer")


def yuzde(biten: int, toplam: int) -> int:
    return 100 * biten // toplam if toplam else 0


def _sayilar(h: Harita, yap: list[Madde]) -> tuple[int, int]:
    """(biten, toplam): devir kartıyla aynı sayım."""
    say = [m for m in yap if m.yaprak and m.kutu != "-" and not havuzda(h, m)]
    return sum(1 for m in say if m.kutu == "x"), len(say)


def _yapraklar(m: Madde) -> list[Madde]:
    return [m] if not m.cocuklar else [y for c in m.cocuklar for y in _yapraklar(c)]


def _madde(h: Harita, m: Madde, simdi: Madde | None) -> dict[str, Any]:
    yap = _yapraklar(m)
    b, t = _sayilar(h, yap)
    return {
        "kod": m.kod,
        "id": m.id,
        "numara": m.numara,
        "baslik": m.baslik,
        "sade": m.deger("sade") or "",
        "durum": DURUM.get(m.kutu, "bekliyor"),
        "havuz": havuzda(h, m),
        "kilometre": h.kilometre(m),
        "bagimli": [h.maddeler[d].kod for d in m.bagimli if d in h.maddeler],
        "simdi": simdi is not None and (m is simdi or simdi in yap),
        "biten": b,
        "toplam": t,
        "yuzde": yuzde(b, t),
        "alt": [_madde(h, c, simdi) for c in m.cocuklar],
    }


def _kilometreler(h: Harita, simdi: Madde | None) -> list[dict[str, Any]]:
    simdi_km = h.kilometre(simdi) if simdi is not None else ""
    sonuc = []
    for ad in h.kilometre_bilgi():
        yap = [m for m in h.maddeler.values() if m.yaprak and h.kilometre(m) == ad]
        b, t = _sayilar(h, yap)
        durum = "gecildi" if t and b == t else "simdi" if ad == simdi_km else "ileri"
        sonuc.append({"ad": ad, "biten": b, "toplam": t, "yuzde": yuzde(b, t), "durum": durum})
    return sonuc


def sunum(ayar: Ayar, h: Harita) -> dict[str, Any]:
    simdi = imlec(h)
    tum = [m for m in h.maddeler.values() if m.yaprak]
    b, t = _sayilar(h, tum)
    dallar: dict[str, dict[str, Any]] = {}
    for d in ayar.ana_dallar:
        dallar[d.kod] = {"kod": d.kod, "ad": d.ad, "alanlar": []}
    for n in h.notlar:
        ad_kod = ayar.ana_dal(n.kod) if n.kod else None
        kod, ad = (ad_kod.kod, ad_kod.ad) if ad_kod else DIGER
        dal = dallar.setdefault(kod, {"kod": kod, "ad": ad, "alanlar": []})
        ust = [m for m in n.maddeler if m.ust is None]
        yap = [y for m in ust for y in _yapraklar(m)]
        ab, at = _sayilar(h, yap)
        dal["alanlar"].append(
            {
                "kod": n.kod,
                "ad": n.yol.stem,
                "not": n.yol.name,
                "biten": ab,
                "toplam": at,
                "yuzde": yuzde(ab, at),
                "simdi": simdi is not None and simdi in yap,
                "maddeler": [_madde(h, m, simdi) for m in ust],
            }
        )
    liste = []
    for dal in dallar.values():
        if not dal["alanlar"]:
            continue
        db = sum(a["biten"] for a in dal["alanlar"])
        dt = sum(a["toplam"] for a in dal["alanlar"])
        liste.append({**dal, "biten": db, "toplam": dt, "yuzde": yuzde(db, dt), "simdi": any(a["simdi"] for a in dal["alanlar"])})
    return {
        "proje": {"ad": ayar.ad, "biten": b, "toplam": t, "yuzde": yuzde(b, t)},
        "simdi": (
            {"kod": simdi.kod, "baslik": simdi.baslik, "sade": simdi.deger("sade") or "", "kilometre": h.kilometre(simdi)}
            if simdi is not None
            else None
        ),
        "kilometreler": _kilometreler(h, simdi),
        "anadallar": liste,
    }
