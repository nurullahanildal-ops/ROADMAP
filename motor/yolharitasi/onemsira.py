"""Önem sırası (K-0205, MOT-KOS-61a): açık yapraklara önem katmanına göre öncelik yazar.

Katmanlar (önemliden aza): dış sorun çözümü (P0; koşucunun kendi bulduğu iş hariç) > kişinin "hemen" dediği fikir
(P1) > çok iş açan (P2) > öteki (P3) > koşucunun kendi bulduğu iç onarım (`bulundu::`; P3, tavanlı, K-0232) > en sonda son
evre (yayın, son güvenlik denetimi; P3, sırada zaten en sonda). Kişinin (ya da başka adımın) yazdığı öncelik
korunur ve "dokunulmadı" diye listelenir. Yeniden çalışınca yazacak bir şey kalmaz.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from . import ic_onarim, olay, sira
from .bicim import BITMIS, Madde
from .harita import Harita
from .yenisira import _hat_mi

KATMANLAR = ("sorun", "hemen", "cok", "oteki", "ic", "son")
AD = {
    "sorun": "sorun çözümü",
    "hemen": "hemen",
    "cok": "çok iş açan",
    "oteki": "öteki",
    "ic": "iç onarım",
    "son": "son evre",
}
YAZ = {"sorun": "P0", "hemen": "P1", "cok": "P2", "oteki": "P3", "ic": "P3", "son": "P3"}
ESIK = 2  # en az bu kadar işin önünü açan "çok iş açan" sayılır
NEDEN = "önem sırası (K-0205, K-0232): sorun > hemen fikir > çok iş açan > öteki > iç onarım > son evre"


@dataclass
class Satir:
    id: str
    kod: str
    baslik: str
    katman: str
    oncelik: str | None
    yazilacak: str | None = None


FIKIR_RE = re.compile(r"F-\d+", re.IGNORECASE)


def hemen_fikirler(h: Harita) -> set[str]:
    """Hemen önceliği olan fikir kimlikleri: kart `oncelik: hemen` ya da `--konu fikir` kararının cevabı hemen."""
    onbellek: set[str] | None = getattr(h, "_hemen_fikirler", None)
    if onbellek is not None:
        return onbellek
    from . import bilgi, fikir

    sonuc = {k.id.upper() for k in fikir.kartlar(h.ayar) if str(k.on.get("oncelik", "")).strip().lower() == "hemen"}
    for k in bilgi.kararlar(h.ayar):
        if k.konu == "fikir" and "hemen" in k.cevap.lower() and (d := FIKIR_RE.search(k.dugum or k.soru)):
            sonuc.add(d.group(0).upper())
    h._hemen_fikirler = sonuc  # type: ignore[attr-defined]
    return sonuc


def hemen_mi(h: Harita, m: Madde) -> bool:
    """Madde kişinin "hemen" dediği fikirden mi geldi (`kaynak:: [[F-nnnn …]]`)."""
    kaynaklar = m.alanlar.get("kaynak", []) or ([m.alan.on_str("kaynak")] if m.alan.on_str("kaynak") else [])
    hemen = hemen_fikirler(h)
    return any((f := FIKIR_RE.search(str(v))) and f.group(0).upper() in hemen for v in kaynaklar)


def katman(h: Harita, m: Madde, ters: dict[str, list[str]]) -> str:
    if ic_onarim.mi(m) and m.deger("oncelik") != "P0":
        return "ic"  # koşucunun kendi bulduğu kırık sırayı beslemez (K-0232); `sorun::` taşısa da P0 olmaz
    if m.deger("sorun") or m.deger("oncelik") == "P0":
        return "sorun"
    if sira.evre_degeri(h, m) == "son":
        return "son"
    if hemen_mi(h, m):
        return "hemen"
    return "cok" if sira.acar(h, m, ters) >= ESIK else "oteki"


def acik_yapraklar(h: Harita) -> list[Madde]:
    return [
        m
        for m in h.maddeler.values()
        if m.yaprak
        and m.kutu in " /"
        and h.etkin(m) not in BITMIS
        and not sira.havuzda(h, m)
        and not (m.deger("kisi") and not sira.onayli(m))
        and not any(a.kutu in "?!-" for a in h.atalar(m))
        and not _hat_mi(h, m)
    ]


def siniflar(h: Harita) -> list[Satir]:
    ters = h.ters_bagimli()
    sonuc = []
    for m in acik_yapraklar(h):
        k = katman(h, m, ters)
        p = m.deger("oncelik")
        sonuc.append(Satir(m.id, m.kod, m.baslik, k, p, YAZ[k] if p is None else None))
    sonuc.sort(key=lambda s: KATMANLAR.index(s.katman))
    return sonuc


def duzenle(ayar: Any, uygula: bool = True) -> dict[str, Any]:
    from . import yeniden

    h = Harita.yukle(ayar)
    liste = siniflar(h)
    yazilan = [s for s in liste if s.yazilacak]
    if uygula:
        for s in yazilan:
            assert s.yazilacak
            yeniden.ayarla(ayar, s.id, "oncelik", s.yazilacak, f"{NEDEN} ({AD[s.katman]})")
        if yazilan:
            olay.yaz(
                ayar.durum_dizini,
                "sira_duzenle",
                sayi=len(yazilan),
                maddeler=[{"kod": s.kod, "oncelik": s.yazilacak, "katman": s.katman} for s in yazilan],
            )
    return {"yazilan": yazilan, "liste": liste, "dokunulmadi": [s for s in liste if not s.yazilacak]}


def metin(r: dict[str, Any], uygulandi: bool) -> str:
    n = len(r["yazilan"])
    if uygulandi:
        st = [f"sıra: {n} madde yeniden düzenlendi"]
    else:
        st = [f"sıra: {n} madde düzenlenecek (yazmak için: yh sira duzenle --uygula)"]
    for s in r["yazilan"][:30]:
        st.append(f"- {s.kod} {s.baslik[:60]} → {s.yazilacak} ({AD[s.katman]})")
    if n > 30:
        st.append(f"- … {n - 30} madde daha")
    st.append(f"dokunulmadı: {len(r['dokunulmadi'])} madde (öncelik zaten yazılı)")
    return "\n".join(st)


def calistir(ayar: Any, uygula: bool) -> str:
    return metin(duzenle(ayar, uygula), uygula)
