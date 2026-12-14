"""`yh gorevler [--json]` (P08): bütün kayıtlı projelerin (`eko.sirket.kayitli_projeler`) açık işleri dört grupta.

- `calisiyor`: `[/]` yaprak ya da canlı işçide (koşunun canlı kaydındaki madde / yuvalar).
- `seni_bekliyor`: `[?]`, kutuda bekleyen sorusu olan, `kisi::` alanı (ör. `el`) taşıyan ya da kişi onayı bekleyen
  (`sira.kapi`: dış eylem, korunan yol, kişi kategorisi) açık madde.
- `durdu`: `[!]` ya da açık sorun kaydı bağlı madde.
- `bitti_son_24s`: son 24 saatte `bitti` olayı yazılmış `[x]` madde.

Satır: proje, kod, başlık, durum (grup), neyi beklediği (tek cümle), son değişiklik (maddenin son olayının zamanı). Projeler
salt okunur. Okunamayan proje `hatalar`a düşer, rapor sürer. JSON biçimi `docs/sozlesme.v1.md`'dedir.
"""

from __future__ import annotations

import dataclasses
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar, yukle
from .bicim import Madde
from .harita import Harita

GRUPLAR = ("calisiyor", "seni_bekliyor", "durdu", "bitti_son_24s")
BASLIKLAR = {
    "calisiyor": "Çalışıyor", "seni_bekliyor": "Seni bekliyor", "durdu": "Durdu", "bitti_son_24s": "Son 24 saatte biten",
}
GUN_SN = 24 * 3600
SATIR_SINIRI = 140


def _tek_satir(metin: str) -> str:
    m = " ".join(str(metin).split())
    return m if len(m) <= SATIR_SINIRI else m[: SATIR_SINIRI - 1] + "…"


def _zaman(z: Any) -> float | None:
    try:
        return datetime.fromisoformat(str(z)).timestamp()
    except ValueError:
        return None


def _canli_isler(ayar: Ayar) -> dict[str, str]:
    """Canlı işçideki maddeler: kimlik → yer (yuva ya da oturum)."""
    from . import kos

    v = kos.canli_oku(ayar)
    sonuc: dict[str, str] = {}
    yuvalar = v.get("yuvalar")
    if isinstance(yuvalar, dict):
        for no, y in yuvalar.items():
            if isinstance(y, dict) and y.get("id"):
                sonuc[str(y["id"]).lower()] = f"yuva {no}"
    tek = v.get("madde")
    if isinstance(tek, dict) and tek.get("id") and not tek.get("kapandi"):
        sonuc.setdefault(str(tek["id"]).lower(), "canlı işçi")
    return sonuc


def _kutu_sorulari(ayar: Ayar) -> dict[str, str]:
    from . import kutu

    kok = str(ayar.kok.resolve()).casefold()
    sonuc: dict[str, str] = {}
    for k in kutu.bekleyenler():
        if k.get("madde") and str(Path(str(k.get("kok", ""))).resolve()).casefold() == kok:
            sonuc[str(k["madde"]).lower()] = str(k.get("soru", ""))
    return sonuc


def _grup(
    h: Harita, m: Madde, canli: dict[str, str], sorunlar: dict[str, str], sorular: dict[str, str]
) -> tuple[str, str] | None:
    """(grup, neyi beklediği) ya da None (dört gruba girmiyor)."""
    from .sira import kapi

    durum = h.etkin(m)
    if m.id in canli or durum == "/":
        yer = canli.get(m.id)
        return "calisiyor", f"İşçi çalışıyor ({yer}); sonucu bekleniyor." if yer else "Yürüyor; kapanış kanıtı bekleniyor."
    if durum == "!" or m.id in sorunlar:
        return "durdu", f"Engel: {sorunlar[m.id]}" if m.id in sorunlar else "Engelli; sorun kaydı çözülmeli."
    if durum == "?" or m.id in sorular:
        soru = sorular.get(m.id) or str(m.deger("soru") or "")
        return "seni_bekliyor", f"Cevabın bekleniyor: {soru}" if soru else "Cevabın bekleniyor."
    if durum == " ":
        if kisi := m.deger("kisi"):
            return "seni_bekliyor", f"Elle yapman bekleniyor (kisi:: {kisi})."
        neden = kapi(h, m, otomatik=True) or ""
        if neden.startswith(("kapı: kişi", "kapı: korunan")):
            return "seni_bekliyor", f"Onayın bekleniyor ({neden.removeprefix('kapı: ')})."
    return None


def proje_gorevleri(ad: str, ayar: Ayar, simdi: float) -> dict[str, list[dict[str, str]]]:
    h = Harita.yukle(dataclasses.replace(ayar, salt_okuma=True))
    son: dict[str, str] = {}
    bitis: dict[str, str] = {}
    for o in olay.oku(ayar.durum_dizini):
        if kimlik := str(o.get("id") or "").lower():
            son[kimlik] = str(o.get("zaman") or "")
            if o.get("olay") == "bitti":
                bitis[kimlik] = str(o.get("zaman") or "")
    canli = _canli_isler(ayar)
    sorunlar = {s.madde.lower(): s.baslik for s in h.sorunlar.values() if s.durum == "acik" and s.madde}
    sorular = _kutu_sorulari(ayar)
    gruplar: dict[str, list[dict[str, str]]] = {g: [] for g in GRUPLAR}
    for m in h.maddeler.values():
        if not m.yaprak:
            continue
        satir = {"proje": ad, "kod": str(m.kod), "baslik": m.baslik, "son_degisiklik": son.get(m.id, "")}
        if h.etkin(m) == "x":
            z = _zaman(bitis.get(m.id))
            if z is not None and 0 <= simdi - z <= GUN_SN:
                kanit = str(m.deger("kanit") or "")
                gruplar["bitti_son_24s"].append(
                    {**satir, "durum": "bitti_son_24s", "bekledigi": _tek_satir(f"Bitti: {kanit}" if kanit else "Bitti."),
                     "son_degisiklik": bitis[m.id]})
            continue
        if h.etkin(m) == "-":
            continue
        if (g := _grup(h, m, canli, sorunlar, sorular)) is not None:
            gruplar[g[0]].append({**satir, "durum": g[0], "bekledigi": _tek_satir(g[1])})
    return gruplar


def topla(ayar: Ayar, simdi: float | None = None) -> dict[str, Any]:
    """Bütün kayıtlı projelerin dört grubu; sözleşme v1 biçimi."""
    from .eko import sirket
    from .sozlesme import isaretle

    t = time.time() if simdi is None else simdi
    sonuc: dict[str, Any] = {g: [] for g in GRUPLAR}
    projeler: list[str] = []
    hatalar: list[str] = []
    for ad, kok in sirket.kayitli_projeler(ayar):
        try:
            p_ayar = ayar if kok.resolve() == ayar.kok.resolve() else yukle(kok)
            gruplar = proje_gorevleri(ad, p_ayar, t)
        except Exception as e:  # noqa: BLE001 — okunamayan proje raporu düşürmez
            hatalar.append(_tek_satir(f"{ad}: {type(e).__name__}: {e}"))
            continue
        projeler.append(ad)
        for g in GRUPLAR:
            sonuc[g] += gruplar[g]
    for g in GRUPLAR:  # en yeni değişiklik önde
        sonuc[g].sort(key=lambda s: (_zaman(s["son_degisiklik"]) or 0.0), reverse=True)
    return isaretle({"uretildi": olay.simdi(), "projeler": projeler, "hatalar": hatalar, **sonuc})


def metin(veri: dict[str, Any]) -> str:
    st = [f"görevler · {len(veri['projeler'])} proje"]
    for g in GRUPLAR:
        satirlar = veri[g]
        st.append(f"{BASLIKLAR[g]} ({len(satirlar)})")
        for s in satirlar:
            zaman = s["son_degisiklik"][:16].replace("T", " ") or "-"
            st.append(f"  {s['proje']} · {s['kod']} · {s['baslik']} — {s['bekledigi']} ({zaman})")
    st += [f"okunamadı: {h}" for h in veri["hatalar"]]
    return "\n".join(st)
