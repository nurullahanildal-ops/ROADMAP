"""`yh sorgula kayma` (MOT-SRG-10c, F-0038): belge ↔ kod kayma raporu, dönemsel.

MOT-VRM-5 taraması (geçiş J: TASARIM §3 ağacı / Durum satırı ↔ gerçek dizin) yürür; sonuç önceki raporla kıyaslanır
(yeni / süren / kapanan). Cevapsız her fark için tek soru: belge mi yanlış, kod mu eksik? Cevap `belge | kod | koru`;
cevaplı fark yeniden sorulmaz, fark kapanınca cevabı düşer. Kayıt `_durum/kayma.json`. Jeton harcamaz.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from . import bilgi, olay, sorgu_paket, sorgu_tara
from .ayar import Ayar
from .harita import Harita
from .hata import YhHata

DONEM_GUN = 7  # son rapordan bu kadar gün geçince yeniden rapor önerilir
CEVAPLAR = {
    "belge": "belge yanlış: TASARIM gerçeğe göre düzeltilir",
    "kod": "kod eksik: belgedeki yol / durum için iş açılır (`yh ekle`)",
    "koru": "bilerek böyle: bir daha sorulmaz",
}
EN_COK_SORU = 5


def _dosya(ayar: Ayar):  # type: ignore[no-untyped-def]
    return ayar.durum_dizini / "kayma.json"


def oku(ayar: Ayar) -> dict[str, Any]:
    try:
        veri = json.loads(_dosya(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return veri if isinstance(veri, dict) else {}


def _yaz(ayar: Ayar, veri: dict[str, Any]) -> None:
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    _dosya(ayar).write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def fark_no(ozet: str) -> str:
    """Kararlı no: satır numarası kaysa da aynı fark aynı no'yu alır (özetten)."""
    return "KY-" + hashlib.sha1(ozet.encode("utf-8")).hexdigest()[:6]


def farklar(ayar: Ayar, h: Harita) -> list[dict[str, Any]]:
    """Geçiş J bulguları (geçerli kanıtlı), no eklenmiş."""
    bul = sorgu_tara.gecis_j(ayar, h, bilgi.kararlar(ayar))
    return [
        {"no": fark_no(b["ozet"]), "ozet": b["ozet"], "kanit": b["kanit"]}
        for b in bul
        if sorgu_paket.kanit_gecerli(ayar, b["kanit"])
    ]


def _gun(zaman: str) -> int | None:
    try:
        once = datetime.fromisoformat(zaman)
    except (TypeError, ValueError):
        return None
    return (datetime.now().astimezone() - once).days


def _cevap_ayristir(cevaplar: list[str]) -> dict[str, str]:
    sonuc: dict[str, str] = {}
    for c in cevaplar:
        no, _, deger = c.partition("=")
        no, deger = no.strip(), deger.strip().lower()
        if not no or deger not in CEVAPLAR:
            raise YhHata(f'kayma --cevap biçimi "KY-xxxxxx=belge|kod|koru": {c}')
        sonuc[no] = deger
    return sonuc


def calistir(ayar: Ayar, h: Harita, cevaplar: list[str] | None = None) -> str:
    """Tara, önceki raporla kıyasla, cevapları işle, kaydet; rapor metni."""
    yeni_cevap = _cevap_ayristir(cevaplar or [])
    onceki = oku(ayar)
    eski_no = {f["no"] for f in onceki.get("farklar", [])}
    eski_cevap: dict[str, str] = dict(onceki.get("cevaplar", {}))
    simdiki = farklar(ayar, h)
    simdi_no = {f["no"] for f in simdiki}
    bilinmeyen = [n for n in yeni_cevap if n not in simdi_no]
    if bilinmeyen:
        raise YhHata(f"kayma: bu taramada böyle fark yok: {', '.join(bilinmeyen)}")
    cevap = {n: c for n, c in eski_cevap.items() if n in simdi_no}  # kapanan farkın cevabı düşer
    cevap.update(yeni_cevap)
    zaman = olay.simdi()
    _yaz(ayar, {"zaman": zaman, "farklar": simdiki, "cevaplar": cevap})
    olay.yaz(ayar.durum_dizini, "kayma", fark=len(simdiki), cevap=len(yeni_cevap))

    yeni = [f for f in simdiki if f["no"] not in eski_no]
    kapanan = len(eski_no - simdi_no)
    satirlar = []
    gun = _gun(str(onceki.get("zaman", ""))) if onceki else None
    onceki_metin = "ilk rapor" if gun is None else f"önceki rapor {gun} gün önce"
    satirlar.append(
        f"kayma: {len(simdiki)} fark · yeni {len(yeni)} · süren {len(simdiki) - len(yeni)} · kapanan {kapanan}"
        f" ({onceki_metin})"
    )
    for n, c in yeni_cevap.items():
        satirlar.append(f"  {n} = {c}: {CEVAPLAR[c]}")
    if not simdiki:
        satirlar.append("Belge ve kod uyumlu.")
        return "\n".join(satirlar)
    for f in simdiki:
        etiket = f"[{cevap[f['no']]}]" if f["no"] in cevap else ("[yeni]" if f in yeni else "")
        satirlar.append(f"- {f['no']} {etiket} {f['ozet']} ({f['kanit']})".replace("  ", " "))
    sorulacak = [f for f in simdiki if f["no"] not in cevap]
    if sorulacak:
        satirlar.append("")
        satirlar.append("Fark başına soru: belge mi yanlış, kod mu eksik?")
        for f in sorulacak[:EN_COK_SORU]:
            satirlar.append(
                f"? {f['no']}: {f['ozet']} — belge (TASARIM düzeltilir, önerilen) | kod (iş açılır) | koru (bilerek)"
            )
        if len(sorulacak) > EN_COK_SORU:
            satirlar.append(f"  … {len(sorulacak) - EN_COK_SORU} soru daha, sonraki raporda")
        satirlar.append('Cevap: `yh sorgula kayma --cevap "KY-xxxxxx=belge|kod|koru"`')
    return "\n".join(satirlar)


def donem_oneri(ayar: Ayar) -> str:
    """Daha önce rapor alınmış ve son rapordan `DONEM_GUN` gün geçmişse tek satır öneri; yoksa boş."""
    veri = oku(ayar)
    if not veri:
        return ""
    gun = _gun(str(veri.get("zaman", "")))
    if gun is None or gun < DONEM_GUN:
        return ""
    return f"son kayma raporu {gun} gün önce: `yh sorgula kayma` önerilir"
