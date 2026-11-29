"""Yeni sıra (MOT-BAS-2g, TASARIM §25): yarım projede önce kırığı onar, sonra en çok iş açan yarımı bitir, en son yeni dallar.

Girdi haritadır (2c taban sorunları, 2d yarım yaprakları, 2f ayıklama kararları). Açık yapraklar dört katmana ayrılır:

1. **kırık**: `oncelik:: P0` (taban / backend / engel sorununun çözümü). Önceliği zaten P0; yazılmaz.
2. **yarım**: `[/]` madde, 2d'nin yarım yaprağı (`ice:: yarim:…`) ya da 2f'de "bitir" denen madde. Önceliksizse P1 yazılır;
   motorun sırası P1 içinde önü açılan iş sayısına (`sira.acar`, kritik yol) bakar: en çok iş açan yarım önce.
3. **var olan dal**: ağaca dökülmüş dalın (`kaynak_tur: yarim`) öteki işi (borç, denetim bulgusu). Dokunulmaz.
4. **yeni dal**: ağaca dökülmemiş alanın işi. Önceliksizse P3 yazılır: önü açılan iş sayısı eşitse en sona düşer.
   Hiç ağaca dökülmüş dal yoksa (yarım proje değil) yeni dal katmanı yoktur; `--uygula` yazmaz.

Sıraya girmeyenler katmana girmez: başlangıç hattı maddeleri (`hat::` / `asama::`), kişi bekleyen (`kisi::` onaysız), havuz,
`[?] [!] [-]` üstün altındakiler, düğüm ve ataları. Kişinin (ya da başka adımın) yazdığı önceliğe dokunulmaz; katmanla çelişen
öncelik (yarımda P2 / P3, yeni dalda P0 / P1) "dokunulmadı" diye listelenir. Yeniden çalışınca yazacak bir şey kalmaz.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from . import olay, sira
from .bicim import BITMIS, Madde
from .harita import Harita
from .hata import YhHata

KATMANLAR = ("kirik", "yarim", "var", "yeni")
AD = {"kirik": "kırık", "yarim": "yarım", "var": "var olan dal", "yeni": "yeni dal"}
YAZ = {"yarim": "P1", "yeni": "P3"}
CELISEN = {"yarim": ("P2", "P3"), "yeni": ("P0", "P1")}
NEDEN = "yeni sıra (MOT-BAS-2g): önce kırık, sonra en çok iş açan yarım, en son yeni dal"
SONRAKI = "dal başına kod kapısı (MOT-BAS-2h): yh hat durum"


@dataclass
class Satir:
    id: str
    kod: str
    baslik: str
    katman: str
    oncelik: str | None
    acar: int
    yazilacak: str | None = None
    celiski: str = ""


def _hat_mi(h: Harita, m: Madde) -> bool:
    return any(x.deger("hat") or x.deger("asama") for x in [m, *h.atalar(m)])


def _katman(m: Madde, agacli: bool) -> str:
    if m.deger("oncelik") == "P0":
        return "kirik"
    if m.kutu == "/" or str(m.deger("ice") or "").startswith("yarim:") or str(m.deger("not") or "").startswith("ayıklama: bitir"):
        return "yarim"
    if not agacli:  # ağaca dökülmemiş proje: bütün dallar var olan
        return "var"
    return "var" if m.alan.on_str("kaynak_tur") == "yarim" else "yeni"


def yarim_dali_var(h: Harita) -> bool:
    return any(n.on_str("kaynak_tur") == "yarim" for n in h.notlar)


def siniflar(h: Harita, dugum: str | None = None) -> list[Satir]:
    """Açık yaprakların katmanı, motorun iş sırasıyla (katman → evre → önü açılan iş → not sırası)."""
    haric: set[str] = set()
    if dugum:
        dm = h.madde(dugum)
        haric = {dm.id, *(a.id for a in h.atalar(dm))}
    ters = h.ters_bagimli()
    agacli = yarim_dali_var(h)
    sonuc: list[Satir] = []
    for m in h.maddeler.values():
        if (
            m.id in haric
            or not m.yaprak
            or m.kutu not in " /"
            or h.etkin(m) in BITMIS
            or sira.havuzda(h, m)
            or (m.deger("kisi") and not sira.onayli(m))
            or any(a.kutu in "?!-" for a in h.atalar(m))
            or _hat_mi(h, m)
        ):
            continue
        k = _katman(m, agacli)
        p = m.deger("oncelik")
        s = Satir(m.id, m.kod, m.baslik, k, p, sira.acar(h, m, ters))
        if p is None and k in YAZ:
            s.yazilacak = YAZ[k]
        elif p in CELISEN.get(k, ()):
            s.celiski = f"{AD[k]} ama {p} (dokunulmadı)"
        sonuc.append(s)
    not_sirasi = {str(n.yol): i for i, n in enumerate(h.notlar)}
    satir = {m.id: (not_sirasi.get(str(m.alan.yol), 0), m.satir) for m in h.maddeler.values()}
    kaldik = {m.id for m in h.maddeler.values() if any(v.startswith("yarim:kaldik:") for v in m.alanlar.get("ice", []))}
    # kişinin defterindeki "sıradaki adım" yarım katmanın başında: ilk devir kaldığımız yerden (§22.4)
    # katman içinde evre (F-0029): temel → çekirdek (evresiz de) → yüzey → son; sonra kaldığımız yer, kritik yol
    evre = {m.id: sira.evre_sirasi(h, m) for m in h.maddeler.values()}
    sonuc.sort(key=lambda s: (KATMANLAR.index(s.katman), evre[s.id], s.id not in kaldik, -s.acar, *satir[s.id]))
    return sonuc


def uygula(ayar: Any, dugum: str) -> dict[str, Any]:
    """Önceliksiz yarıma P1, önceliksiz yeni dala P3 yazar (`yh ayarla` gibi günlüğe nedenle). Var olana dokunmaz."""
    from . import yeniden

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    if not yarim_dali_var(h):
        raise YhHata("yarım proje dalı yok (kaynak_tur: yarim): önce yh yarim agac --uygula")
    liste = siniflar(h, dm.id)
    yazilan = [s for s in liste if s.yazilacak]
    for s in yazilan:
        assert s.yazilacak
        yeniden.ayarla(ayar, s.id, "oncelik", s.yazilacak, f"{NEDEN} ({AD[s.katman]}; düğüm {dm.kod})")
    say = {k: sum(s.katman == k for s in liste) for k in KATMANLAR}
    olay.yaz(ayar.durum_dizini, "yarim_sira", dugum=dm.id, yazilan=len(yazilan), **say)
    return {"yazilan": yazilan, "liste": liste}


def _uygulanmis(h: Harita, liste: list[Satir]) -> Harita:
    """Göster kipinde yazılacak öncelikler yalnız bellekte uygulanır: gösterilen sıra, uygulanınca olacak sıradır."""
    for s in liste:
        if s.yazilacak:
            h.maddeler[s.id].alanlar["oncelik"] = [s.yazilacak]
    return h


def metin(liste: list[Satir], h: Harita, yazildi: list[Satir] | None = None) -> str:
    st = ["# Yeni sıra (MOT-BAS-2g)", ""]
    say = " · ".join(f"{AD[k]} {n}" for k in KATMANLAR if (n := sum(s.katman == k for s in liste))) or "—"
    st.append(f"**Açık iş:** {len(liste)} ({say}) · kural: önce kırık, sonra en çok iş açan yarım, en son yeni dal")
    tam = sira.tam_sira(_uygulanmis(h, liste))
    for s in liste[:40]:
        ek = []
        if s.acar:
            ek.append(f"{s.acar} iş açar")
        ek.append(f"öncelik {s.oncelik or '—'}" + (f" → {s.yazilacak}" if s.yazilacak and yazildi is None else ""))
        if s.celiski:
            ek.append(s.celiski)
        ek.append(f"sıra {tam[s.id]}" if s.id in tam else "sıra — (kapı / bekliyor)")
        st.append(f"- [{AD[s.katman]}] {s.kod} {s.baslik[:70]} · {' · '.join(ek)}")
    if len(liste) > 40:
        st.append(f"- … {len(liste) - 40} iş daha")
    st.append("")
    if not yarim_dali_var(h):
        st.append("Yarım proje dalı yok (kaynak_tur: yarim): önce yh yarim agac --uygula; yazılmaz.")
    elif yazildi is None:
        n = sum(1 for s in liste if s.yazilacak)
        st.append(f"Yazılacak: {n} öncelik · yh yarim sira --uygula --dugum <ID>")
    else:
        st.append(f"Yazıldı: {len(yazildi)} öncelik (yarım P1, yeni dal P3; var olana dokunulmadı)")
        st.append(f"Sıradaki: {SONRAKI}")
    return "\n".join(st)[:4096]


def calistir(ayar: Any, dugum: str | None, uygula_: bool) -> str:
    if not uygula_:
        h = Harita.yukle(ayar)
        return metin(siniflar(h, dugum), h)
    if not dugum:
        raise YhHata("--dugum <ID> gerekli (yeni sıranın kurulduğu madde)")
    r = uygula(ayar, dugum)
    h = Harita.yukle(ayar)
    return metin(siniflar(h, dugum), h, r["yazilan"])
