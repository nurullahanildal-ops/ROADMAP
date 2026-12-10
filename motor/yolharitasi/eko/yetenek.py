"""EKO-BYN-2a: skill / MCP / kanca / ajan envanterini eko kaydına döker.

Envanteri `arac_envanter` çıkarır (proje + kullanıcı düzeyi, salt okur); burada yalnız `sema` biçimine çevrilir ve
`<harita>/eko/yetenekler.toml` dosyasına yazılır. Kayda dosya yolu ve kanca komutu girmez: yalnız ad, kapsam, olay.
Eklentinin şemada türü yok, kayda alınmaz. Aynı ad iki kapsamda varsa tek kayıt olur, kapsamlar birlikte yazılır.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .. import arac_envanter
from . import sema

DOSYA = "yetenekler.toml"
TUR_ESLEME = {"skill": "skill", "mcp": "mcp", "kanca": "hook", "ajan": "ajan"}  # envanter türü -> şema türü


@dataclass(frozen=True)
class Dokum:
    """`kayitlar`: (şema türü, kayıt) çiftleri; `atlanan`: şemaya uymadığı için dışarıda kalanlar."""

    kayitlar: tuple[tuple[str, dict[str, str]], ...] = ()
    atlanan: tuple[str, ...] = ()


def dok(kalemler: Iterable[arac_envanter.Kalem]) -> Dokum:
    """Envanter kalemlerinden şemaya uyan kayıtlar; sıra tür ve ada göre sabittir."""
    kapsamlar: dict[tuple[str, str, str], set[str]] = {}
    for k in kalemler:
        tur = TUR_ESLEME.get(k.tur)
        if tur is None:
            continue
        olay = k.ayrinti.split(":", 1)[0] if tur == "hook" else ""
        kapsamlar.setdefault((tur, k.ad.strip(), olay), set()).add(k.kapsam)
    kayitlar: list[tuple[str, dict[str, str]]] = []
    atlanan: list[str] = []
    for (tur, ad, olay), kume in sorted(kapsamlar.items()):
        kapsam = ", ".join(sorted(kume))
        kayit = {"ad": ad}
        if tur == "hook":
            kayit["olay"] = olay
        kayit["kapsam" if tur == "skill" else "aciklama"] = kapsam
        hatalar = sema.kayit_dogrula(tur, kayit)
        if hatalar:
            atlanan.append(f"{tur} ({kapsam}): {'; '.join(hatalar)}")
        else:
            kayitlar.append((tur, kayit))
    return Dokum(tuple(kayitlar), tuple(atlanan))


def metin(dokum: Dokum) -> str:
    """Kayıt dosyasının TOML metni."""
    satirlar = ["# `yolharitasi.eko.yetenek` üretir; elle düzenleme sonraki yazımda kaybolur.", f"bicim = {sema.BICIM}"]
    for tur, kayit in dokum.kayitlar:
        satirlar += ["", f"[[{tur}]]"]
        satirlar += [f"{alan} = {json.dumps(deger, ensure_ascii=False)}" for alan, deger in kayit.items()]
    return "\n".join(satirlar) + "\n"


def kaydet(kok: Path, dizin: Path, ev: Path | None = None) -> Dokum:
    """`kok` projesinin ve kullanıcının envanterini `dizin/yetenekler.toml` dosyasına yazar (LF)."""
    dokum = dok(arac_envanter.envanter(kok, ev))
    dizin.mkdir(parents=True, exist_ok=True)
    (dizin / DOSYA).write_bytes(metin(dokum).encode("utf-8"))
    return dokum
