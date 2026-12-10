"""Sessiz koruma izi (kişi isteği 2026-12-11: "sessiz korumaları tara ve sebep yazdır").

Olay: `ekip_kos.oto_al` ağaçta commit'lenmemiş `projeler/` klasörü yüzünden hiçbir şey yazmadan `[]` döndü; laptop dalları
saatlerce main'e alınmadı, masaüstü "hazır iş yok" diye bekledi, sebep hiçbir yerde görünmedi.

Koşuyu durdurabilen her koruma geri çekilirken `yaz(ad, neden)` çağırır, geçince `sil(ad)`. Etkin sebepler
`_durum/koruma_engel.json`'da durur (`kos durum`, bekleme nedeni okur); olay günlüğüne yalnız sebep değişince satır düşer
(bekleyiş 15 sn'de bir döner, günlük şişmez).
"""

from __future__ import annotations

import contextlib
import json
import os
import time
from pathlib import Path
from typing import Any

from .ayar import Ayar

DOSYA = "koruma_engel.json"

# Bilinen korumalar: kısa ad -> kişinin göreceği başlık
ADLAR = {
    "ekip_al": "laptop dalı alınamıyor",
    "esitle": "eşitleme yapılmıyor",
    "bosta_esitle": "boşta eşitleme yapılmıyor",
    "ana_it": "ana dal itilmiyor",
}


def _yol(ayar: Ayar) -> Path:
    return ayar.durum_dizini / DOSYA


def oku(ayar: Ayar) -> dict[str, dict[str, Any]]:
    try:
        v = json.loads(_yol(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: x for k, x in v.items() if isinstance(x, dict)} if isinstance(v, dict) else {}


def _kaydet(ayar: Ayar, v: dict[str, dict[str, Any]]) -> None:
    yol = _yol(ayar)
    with contextlib.suppress(OSError):
        yol.parent.mkdir(parents=True, exist_ok=True)
        gecici = yol.with_name(f"{yol.name}.{os.getpid()}.tmp")
        gecici.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        os.replace(gecici, yol)


def yaz(ayar: Ayar, ad: str, neden: str, saat: float | None = None) -> None:
    """Koruma `ad` işi yapmadan döndü; sebep kayda. Sebep değiştiyse olay günlüğüne de (`koruma_engel`)."""
    from . import olay

    neden = neden[:300]
    v = oku(ayar)
    onceki = v.get(ad, {})
    if onceki.get("neden") == neden:
        return
    v[ad] = {"neden": neden, "zaman": saat if saat is not None else time.time()}
    _kaydet(ayar, v)
    olay.yaz(ayar.durum_dizini, "koruma_engel", ad=ad, neden=neden)


def sil(ayar: Ayar, ad: str) -> None:
    """Koruma geçti: kayıt kalkar (vardıysa olay `koruma_engel_kalkti`)."""
    from . import olay

    v = oku(ayar)
    if ad not in v:
        return
    v.pop(ad)
    _kaydet(ayar, v)
    olay.yaz(ayar.durum_dizini, "koruma_engel_kalkti", ad=ad)


def kirli_neden(yollar: list[str], ek: str = "") -> str:
    """Kirli ağaç sebebi: ilk üç yol ve ne yapılacağı."""
    ilk = ", ".join(yollar[:3]) + (f" (+{len(yollar) - 3})" if len(yollar) > 3 else "")
    return (
        f"ağaçta harita notu dışında commit'lenmemiş {len(yollar)} dosya: {ilk}{ek} · ne yapmalı: commit'le, "
        "geri al ya da işle ilgisizse .git/info/exclude'a ekle"
    )


def metin(ayar: Ayar, sinir: int = 3) -> str:
    """Etkin korumalar tek satır: "laptop dalı alınamıyor: ağaçta …" (yoksa "")."""
    v = oku(ayar)
    parca = [f"{ADLAR.get(ad, ad)}: {x.get('neden', '?')}" for ad, x in list(v.items())[:sinir]]
    return " · ".join(parca)
