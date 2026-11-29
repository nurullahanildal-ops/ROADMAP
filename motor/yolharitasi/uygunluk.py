"""Araç uygunluğu (EKL-KUR-6b): ölçüm + proje amacı + proje yazısı ile her araç için kapat / koru kararı.

Kural: **kapat adayı** = ölçüm penceresinde çağrısı yok **ve** projenin amacında / yazısında anılmıyor (uzak).
Çağrı var, anılıyor, ölçüm yok (oturum 0) ya da proje yazısı yok = **koru** (belirsiz = koru). Salt okuma.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from . import arac
from .arac_uygula import Aday
from .ayar import Ayar

KAPAT, KORU = "kapat", "koru"


@dataclass(frozen=True)
class Karar:
    tur: str
    ad: str
    karar: str
    neden: str


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def _kok(ad: str) -> str:
    return _norm(re.split(r"[@:]", ad)[0])


def cagri(tur: str, ad: str, olcum: dict[str, Any]) -> int:
    """Aracın ölçümdeki çağrı sayısı. MCP: sunucu adı; eklenti: `eklenti:skill` çağrıları + `plugin_<ad>_…` sunucuları."""
    k = _kok(ad)
    if not k:
        return 0
    n = 0
    for sunucu, c in (olcum.get("mcp") or {}).items():
        s = _norm(str(sunucu))
        if (tur == "mcp" and s == k) or (tur == "eklenti" and (s == k or s.startswith(f"plugin_{k}_"))):
            n += int(c)
    if tur == "eklenti":
        for sk, c in (olcum.get("skill") or {}).items():
            if _norm(str(sk).split(":")[0]) == k and ":" in str(sk):
                n += int(c)
    return n


def degerlendir(ayar: Ayar, olcum: dict[str, Any]) -> list[Karar]:
    """Projedeki her açık eklenti / MCP sunucusu için karar. Yazı ve amaç boşsa karar verilemez: hepsi koru."""
    from .mimari import amac

    yazi = arac._yazi(ayar) + "\n" + amac(ayar)[0].lower()
    yazi_var = bool(yazi.strip())
    gun = olcum.get("gun", 30)
    olculdu = int(olcum.get("oturum", 0)) > 0
    sonuc: list[Karar] = []
    for tur, ad in arac._projedeki(ayar):
        n = cagri(tur, ad, olcum)
        if n > 0:
            sonuc.append(Karar(tur, ad, KORU, f"son {gun} günde {n} çağrı"))
        elif arac._anildi(ad, yazi):
            sonuc.append(Karar(tur, ad, KORU, "projenin amacında / yazısında anılıyor"))
        elif not yazi_var:
            sonuc.append(Karar(tur, ad, KORU, "proje yazısı yok, karar verilemez"))
        elif not olculdu:
            sonuc.append(Karar(tur, ad, KORU, "ölçüm yok, kullanım bilinmiyor"))
        else:
            sonuc.append(Karar(tur, ad, KAPAT, f"son {gun} günde çağrı yok ve projenin amacında / yazısında anılmıyor"))
    return sonuc


def kapat_adaylari(kararlar: list[Karar]) -> list[Aday]:
    return [Aday(k.tur, k.ad, k.neden) for k in kararlar if k.karar == KAPAT]
