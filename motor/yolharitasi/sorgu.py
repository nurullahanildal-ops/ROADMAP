"""`yh sorgula` komut yüzeyi (MOT-SRG-1a, F-0009, TASARIM §27).

Eylemler: tara (motor taraması, MOT-SRG-1b), yarim (yarım proje modu, MOT-SRG-1d),
paket (≤ 4 KB anlam paketi + ajan istemi), bulgu (ajan çıktısını süz ve kaydet),
uygula (düzeltme, MOT-SRG-1e), durum (kayıt özeti). Kayıt: `_durum/sorgu.json`.
"""

from __future__ import annotations

import json
from typing import Any

from . import sorgu_paket
from .ayar import Ayar
from .harita import Harita

EYLEMLER = ("tara", "yarim", "paket", "bulgu", "uygula", "durum")
ENGELLI: dict[str, str] = {}  # henüz yazılmamış eylemler → hangi madde


def _dosya(ayar: Ayar):  # type: ignore[no-untyped-def]
    return ayar.durum_dizini / "sorgu.json"


def oku(ayar: Ayar) -> dict[str, Any]:
    try:
        veri = json.loads(_dosya(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"bulgular": []}
    return veri if isinstance(veri, dict) else {"bulgular": []}


def yaz(ayar: Ayar, veri: dict[str, Any]) -> None:
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    _dosya(ayar).write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


ESIK = 25  # son taramadan beri bu kadar yaprak bitince yeniden tarama önerilir (MOT-SRG-1f)


def kritik_acik(ayar: Ayar) -> list[dict[str, Any]]:
    """Cevaplanmamış (durum yok) KRİTİK bulgular: kos DUR, plan kapanışı engeli."""
    return [b for b in oku(ayar).get("bulgular", []) if b.get("onem") == "KRİTİK" and b.get("durum") is None]


def kritik_metni(ayar: Ayar) -> str:
    k = kritik_acik(ayar)
    if not k:
        return ""
    from .sorgu_uygula import bulgu_no

    no = ", ".join(bulgu_no(b) for b in k[:3])
    return f"{len(k)} KRİTİK sorgu bulgusu açık ({no}): yh sorgula uygula"


def _bitmis_yaprak(h: Harita) -> int:
    return sum(1 for m in h.maddeler.values() if m.yaprak and m.kutu == "x")


def _tam_kilometreler(ayar: Ayar, h: Harita) -> list[str]:
    from .cizim import kilometreler

    return [ad for ad, b, t in kilometreler(ayar, h) if t and b == t]


def taban_yaz(ayar: Ayar, h: Harita, veri: dict[str, Any]) -> None:
    """Tarama anındaki ilerleme: eşik / kilometre önerisi bundan sonrasını sayar."""
    veri["taban"] = {"bitmis": _bitmis_yaprak(h), "kilometre": _tam_kilometreler(ayar, h)}


def oneri(ayar: Ayar, h: Harita) -> str:
    """Yeni tarama gerekiyorsa tek satır öneri (kanca), yoksa boş. Eşik: `ESIK` yaprak ya da yeni tamamlanan kilometre taşı."""
    taban = oku(ayar).get("taban") or {}
    yeni_km = [k for k in _tam_kilometreler(ayar, h) if k not in taban.get("kilometre", [])]
    fark = _bitmis_yaprak(h) - int(taban.get("bitmis", 0))
    if yeni_km:
        return f"kilometre taşı tamam ({', '.join(yeni_km[:2])}): `yh sorgula tara` önerilir"
    if fark >= ESIK:
        return f"son taramadan beri {fark} madde bitti (eşik {ESIK}): `yh sorgula tara` önerilir"
    return ""


def durum(ayar: Ayar) -> str:
    bul = oku(ayar).get("bulgular", [])
    if not bul:
        return "sorgu: kayıtlı bulgu yok"
    sayi = {o: sum(1 for b in bul if b.get("onem") == o) for o in sorgu_paket.ONEMLER}
    ozet = " · ".join(f"{o} {n}" for o, n in sayi.items() if n)
    return f"sorgu: {len(bul)} bulgu · {ozet}"


def paket_metni(ayar: Ayar, h: Harita, ajan: bool = False) -> str:
    metin = sorgu_paket.paket(ayar, h, oku(ayar).get("bulgular") or None)
    return sorgu_paket.ajan_istemi(metin) if ajan else metin


def bulgu_kaydet(ayar: Ayar, ajan_ciktisi: str, ikinci_tur: str | None = None) -> str:
    """Ajan çıktısını süz; kabul edilenleri kayda ekle. Sıfır bulguda `yeniden bak` uyarısı (bir kez)."""
    ham = sorgu_paket.bulgulari_oku(ajan_ciktisi)
    ikinci = sorgu_paket.bulgulari_oku(ikinci_tur) if ikinci_tur is not None else None
    s = sorgu_paket.incele(ayar, ham, ikinci)
    veri = oku(ayar)
    veri.setdefault("bulgular", []).extend(s["bulgular"])
    if s["bulgular"]:
        yaz(ayar, veri)
    satir = [f"kabul {len(s['bulgular'])} · düşen {len(s['dusen'])}"]
    satir += [f"- düştü: {d['ozet'][:60]} ({d['neden']})" for d in s["dusen"]]
    if s["yeniden_bak"]:
        satir.append("YENİDEN BAK: sıfır bulgu; bir kez daha incele, çıktıyı `--ikinci` ile ver")
    return "\n".join(satir)


def calistir(
    ayar: Ayar,
    h: Harita,
    eylem: str,
    *,
    ajan: bool = False,
    girdi: str = "",
    ikinci: str | None = None,
    cevaplar: list[str] | None = None,
) -> str:
    if eylem in ENGELLI:
        return f"sorgula {eylem}: henüz yok ({ENGELLI[eylem]})"
    if eylem == "tara":
        from . import sorgu_tara

        return sorgu_tara.calistir(ayar, h)[1]
    if eylem == "yarim":
        from . import sorgu_yarim

        return sorgu_yarim.calistir(ayar)
    if eylem == "uygula":
        from . import sorgu_uygula

        return sorgu_uygula.calistir(ayar, h, cevaplar)
    if eylem == "paket":
        return paket_metni(ayar, h, ajan)
    if eylem == "bulgu":
        return bulgu_kaydet(ayar, girdi, ikinci)
    return durum(ayar)
