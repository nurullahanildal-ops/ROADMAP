"""`yh ozet sabah [--json]` (P11): kişiye kısa sabah özeti.

Kaynak: `gorevler.topla` (bütün kayıtlı projeler), son 24 saatin olay günlüğü (bu proje), soru kutusu (bütün projeler).
İlk satır "N şey seni bekliyor" ya da "Seni bekleyen bir şey yok"; sonra en çok `EN_COK` madde, en acil önce:
kutudaki / maddedeki sorular (en eski önce), onay ve el işleri, duran işler, son olarak son 24 saatin kısa sayısı. Bütün
metin en çok `KELIME_SINIRI` kelimedir: sığmayan madde düşer, uzun madde kısalır. `yh ozet kur` bunu her gün 08:30 rutini
olarak ekler (P10). JSON biçimi `docs/sozlesme.v1.md`'dedir.
"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar

EN_COK = 5
KELIME_SINIRI = 80
MADDE_KELIME = 14
RUTIN_ADI = "sabah-ozeti"
RUTIN_ZAMANI = "her gun 08:30"
GUN_SN = 24 * 3600


def _kisalt(metin: str, sinir: int = MADDE_KELIME) -> str:
    k = " ".join(metin.split()).split(" ")
    return " ".join(k) if len(k) <= sinir else " ".join(k[:sinir]) + "…"


def _zaman(z: Any) -> float:
    try:
        return datetime.fromisoformat(str(z)).timestamp()
    except ValueError:
        return 0.0


def _kutu_disi(veri: dict[str, Any], kutu_kayitlari: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Kutudaki ama `gorevler`de görünmeyen sorular (fikir sürücüsü, kayıtsız proje). Aynı proje + madde kodu bir kez sayılır."""
    bilinen = {(s["proje"].casefold(), s["kod"].casefold()) for s in veri["seni_bekliyor"]}
    sonuc = []
    for k in kutu_kayitlari:
        madde = str(k.get("madde", ""))
        adlar = {str(k.get("proje", "")).casefold(), Path(str(k.get("kok", ""))).name.casefold()}
        if madde and any((ad, madde.casefold()) in bilinen for ad in adlar):
            continue
        sonuc.append({"proje": str(k.get("proje", "")) or Path(str(k.get("kok", ""))).name,
                      "kod": madde or str(k.get("kimlik", "")), "metin": f"Cevabın bekleniyor: {k.get('soru', '')}",
                      "zaman": str(k.get("zaman", "")), "tur": "soru"})
    return sonuc


def _son_24(ayar: Ayar, veri: dict[str, Any], simdi: float) -> str:
    from . import olay

    biten = len(veri["bitti_son_24s"])
    kalan = [o for o in olay.oku(ayar.durum_dizini) if 0 <= simdi - _zaman(o.get("zaman")) <= GUN_SN]
    takim = [o for o in kalan if o.get("olay") == "kos_tam_takim" and o.get("sonuc") not in (None, "geçti")]
    parca = [f"Son 24 saatte {biten} iş bitti" if biten else "Son 24 saatte biten iş yok"]
    if takim:
        parca.append(f"tam test {len(takim)} kez kaldı")
    return ", ".join(parca) + "."


def topla(ayar: Ayar, simdi: float | None = None) -> dict[str, Any]:
    from . import gorevler, kutu
    from .sozlesme import isaretle

    t = time.time() if simdi is None else simdi
    veri = gorevler.topla(ayar, t)
    bekleyen = [
        {"proje": s["proje"], "kod": s["kod"], "metin": s["bekledigi"], "zaman": s["son_degisiklik"],
         "tur": "soru" if s["bekledigi"].startswith("Cevabın") else "onay"}
        for s in veri["seni_bekliyor"]
    ] + _kutu_disi(veri, kutu.bekleyenler())
    # en acil önce: sorular (en eski önce), sonra onay / el işleri
    bekleyen.sort(key=lambda b: (b["tur"] != "soru", _zaman(b["zaman"]) or float("inf")))
    duran = [{"proje": s["proje"], "kod": s["kod"], "metin": s["bekledigi"], "zaman": s["son_degisiklik"], "tur": "durdu"}
             for s in veri["durdu"]]
    n = len(bekleyen)
    ilk = f"{n} şey seni bekliyor" if n else "Seni bekleyen bir şey yok"
    adaylar = [*bekleyen, *duran]
    maddeler: list[dict[str, Any]] = []
    satirlar = [ilk]
    son = _son_24(ayar, veri, t)
    for a in adaylar:
        if len(maddeler) >= EN_COK - 1 and len(adaylar) > EN_COK - 1:  # son yer 24 saat satırına
            break
        satir = f"{len(maddeler) + 1}. {a['proje']} {a['kod']}: {_kisalt(a['metin'])}"
        if len(" ".join([*satirlar, satir, son]).split()) > KELIME_SINIRI:
            break
        maddeler.append({"sira": len(maddeler) + 1, "proje": a["proje"], "kod": a["kod"], "tur": a["tur"],
                         "metin": _kisalt(a["metin"])})
        satirlar.append(satir)
    if len(maddeler) < EN_COK and len(" ".join([*satirlar, son]).split()) <= KELIME_SINIRI:
        satirlar.append(son)
    metin = "\n".join(satirlar)
    return isaretle({"uretildi": datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds"),
                     "bekleyen_sayi": n, "ilk_satir": ilk, "maddeler": maddeler, "son_24_saat": son,
                     "metin": metin, "kelime": len(metin.split())})


def rutin_kur(ayar: Ayar, kanal: str = "ntfy") -> str:
    """P10 rutini: her gün 08:30 `yh ozet sabah` kanala gider. Zaten varsa dokunmaz."""
    from . import rutin

    if any(r.ad == RUTIN_ADI for r in rutin.listele(ayar)):
        return f"rutin zaten var: {RUTIN_ADI} (değiştirmek için: yh rutin sil {RUTIN_ADI})"
    r = rutin.ekle(ayar, RUTIN_ADI, RUTIN_ZAMANI, komut="yh ozet sabah", kanal=kanal)
    return f"rutin eklendi: {r.ad} · {r.zaman} · {r.is_} · kanal {r.kanal} (koşması için: yh rutin gorev --onay)"
