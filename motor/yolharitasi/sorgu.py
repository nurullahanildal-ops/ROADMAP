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
