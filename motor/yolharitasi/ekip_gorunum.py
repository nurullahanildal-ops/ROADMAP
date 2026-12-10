"""Ekip kipinde ortak görünüm: iki makinenin paneli aynı sayıları ve aynı koşuyu gösterir.

Panel (`_durum/harita.json`) yalnız bu klonun çalışma ağacını sayarsa makineler ayrışır: ana makine `main`'i, laptop
kendi `yh/<makine>/<id>` dalını görür; ötekinin bitirdiği ama henüz birleşmemiş iş, ötekinin yürüyen koşusu görünmez.
Ortak doğru = yerel ağaç ∪ `origin/<ana>` ∪ ana dala girmemiş `origin/yh/*/*` dalları ∪ eşlerin nabzı.

- `kaplama(ayar, h)`: yerelde açık olup bu kaynaklardan birinde `[x]` olan maddeler (kimlik → kaynak). Ağa çıkmaz:
  uzak ref'leri `yh ekip dinle` görevi dakikada bir getirir. Ekip kipi kapalıysa boş.
- `uygula(h, kap)`: kaplamayı yalnız panel verisi üretilirken uygular, sonra geri alır (notlara, Roadmap'e,
  canvas'a girmez: onlar commit'lenir ve bu klonun gerçeğini yazmalı).
- `es_kosu(ayar)`: eşlerden koşusu süren ilki (makine, kip, madde, adım); nabızdan, ağa çıkmaz.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from .ayar import Ayar
from .harita import Harita

SATIR_RE = re.compile(r"^\s*[-*] \[(?P<kutu>.)\] .*?(?:\[id:: *(?P<id>[^\]\s]+) *\]|\^(?P<blok>[a-z0-9-]+)\s*$)")


def _git(ayar: Ayar, *argv: str) -> str:
    try:
        r = subprocess.run(
            ["git", "-C", str(ayar.kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.DEVNULL, timeout=30, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout if r.returncode == 0 else ""


def kaynaklar(ayar: Ayar) -> list[str]:
    """Ortak görünümün uzak ref'leri: `origin/<ana>` + ana dala girmemiş ekip dalları (yerel izleme ref'lerinden)."""
    from . import ekip, ekip_kos

    ana = f"{ekip.uzak_adi(ayar.kok)}/{ekip_kos.ana_dal(ayar)}"
    if not _git(ayar, "rev-parse", "--verify", "--quiet", ana).strip():
        return []
    dallar = _git(ayar, "for-each-ref", f"--no-merged={ana}", "--format=%(refname:short)",
                  f"refs/remotes/{ekip.uzak_adi(ayar.kok)}/yh/*/*").split()
    return [ana, *dallar]


def biten(ayar: Ayar, ref: str) -> set[str]:
    """Ref'te `[x]` olan maddelerin kimlikleri (küçük harf)."""
    try:
        alt = ayar.harita.relative_to(ayar.kok).as_posix()
    except ValueError:
        return set()
    s: set[str] = set()
    for satir in _git(ayar, "grep", "-h", "-E", r"^\s*[-*] \[x\] ", ref, "--", alt).splitlines():
        if (g := SATIR_RE.match(satir)) and g["kutu"] == "x":
            s.add((g["id"] or g["blok"]).lower())
    return s


def kaplama(ayar: Ayar, h: Harita) -> dict[str, str]:
    """Yerelde bitmemiş, ortak kaynakta bitmiş maddeler: kimlik → kaynak ref'i. Ekip kipi kapalıysa boş."""
    from . import ekip_kos

    if not ekip_kos.rol(ayar.kok):
        return {}
    acik = {k.lower(): m for k, m in h.maddeler.items() if m.kutu not in ("x", "-")}
    kap: dict[str, str] = {}
    for ref in kaynaklar(ayar):
        for k in biten(ayar, ref) & acik.keys():
            kap.setdefault(k, ref)
    return kap


@contextmanager
def uygula(h: Harita, kap: dict[str, str]) -> Iterator[None]:
    eski: list[tuple[Any, str]] = []
    try:
        for k, m in h.maddeler.items():
            if k.lower() in kap:
                eski.append((m, m.kutu))
                m.kutu = "x"
        yield
    finally:
        for m, kutu in eski:
            m.kutu = kutu


def es_kosu(ayar: Ayar) -> dict[str, Any]:
    """Koşusu süren açık eş (nabızdan): `{makine, kip, madde, adim}`; yoksa boş."""
    from . import ekip_kos, ekip_uzak

    if not ekip_kos.rol(ayar.kok):
        return {}
    for e in ekip_uzak.esler(ayar.kok, ayar.harita).values():
        if e.get("acik") and e.get("kosu"):
            return {"makine": e.get("makine", ""), "kip": e.get("kip", ""), "madde": e.get("madde", ""),
                    "adim": int(e.get("adim") or 0)}
    return {}


def ozet(kap: dict[str, str]) -> dict[str, Any]:
    """Panel için: ortak kaynaktan gelen madde sayısı; birleşmeyi bekleyen (PR) dallardan gelenler ayrıca."""
    pr = [r.split("/", 1)[-1] for r in kap.values() if r.split("/", 1)[-1].startswith("yh/")]
    return {"sayi": len(kap), "pr": len(pr), "dallar": sorted(set(pr))}
