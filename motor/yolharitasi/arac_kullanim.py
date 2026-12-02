"""Araç kullanım sayımı (MOT-BAS-71c, F-0037): projenin kendi oturum kayıtlarından envanter kalemi başına kullanım.

Salt okuma; takvim sınırı yok, bütün kayıt sayılır. Kayıt: `olcum.kayit_dizinleri` (`~/.claude*/projects/<kök>/*.jsonl`).
Sayılan: kanca çalışması (`hook_*` eki, komutuyla eşlenir; aynı çalışmanın birden çok eki bir kez), MCP sunucusu çağrısı
(`mcp__<sunucu>__…`), skill çağrısı (`Skill`, `eklenti:skill` biçimi de), alt ajan (`Agent` / `Task` `subagent_type`),
eklenti (kendi skill'i, MCP aracı ya da kancası). Hiç oturum kaydı yoksa her kalem `None`: ölçülemedi, 0 değil. Kanca
olay + komutla eşlenir; o olayda komutsuz ek varken eşleşme yoksa da `None` (kayıt kancanın kim olduğunu yazmıyor).
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .arac_envanter import Kalem, kanca_adi
from .olcum import KANCA_EKLERI, skill_adi

AJAN_ARACLARI = ("Agent", "Task")


@dataclass
class Sayim:
    """Ham sayım: oturum sayısı ve tür başına sayaçlar. `kanca` anahtarı (olay, komut); komutu kayda yazılmamış kanca
    eki `kanca_komutsuz`da olay başına sayılır (hangi kancanın olduğu bilinmez)."""

    oturum: int = 0
    kanca: Counter[tuple[str, str]] = field(default_factory=Counter)
    kanca_komutsuz: Counter[str] = field(default_factory=Counter)
    kanca_eklenti: Counter[tuple[str, str]] = field(default_factory=Counter)
    mcp: Counter[str] = field(default_factory=Counter)
    skill: Counter[str] = field(default_factory=Counter)
    ajan: Counter[str] = field(default_factory=Counter)


def _eklenti_mcp(sunucu: str) -> str | None:
    """`plugin_<eklenti>_<sunucu>` biçimli MCP sunucusundan eklenti adı; değilse None."""
    if not sunucu.startswith("plugin_"):
        return None
    return sunucu[len("plugin_") :].split("_", 1)[0]


def _dosya(yol: Path, s: Sayim) -> bool:
    """Bir oturum dosyasını `s`'ye ekler; okunabilir en az bir kayıt varsa True. Bozuk satır atlanır."""
    try:
        with yol.open(encoding="utf-8", errors="replace") as f:
            satirlar = list(f)
    except OSError:
        return False
    var = False
    gorulen: set[tuple[str, str]] = set()
    for satir in satirlar:
        try:
            k = json.loads(satir)
        except ValueError:
            continue
        if not isinstance(k, dict):
            continue
        var = True
        ek = k.get("attachment")
        if k.get("type") == "attachment" and isinstance(ek, dict) and ek.get("type") in KANCA_EKLERI:
            komut = str(ek.get("command") or "")
            olay = str(ek.get("hookEvent") or str(ek.get("hookName") or "").split(":", 1)[0])
            if not komut:
                s.kanca_komutsuz[olay] += 1
                continue
            anahtar = (str(ek.get("toolUseID") or k.get("uuid") or id(k)), komut)
            if anahtar not in gorulen:
                gorulen.add(anahtar)
                s.kanca[(olay, komut)] += 1
                if "Plugin" in str(ek.get("hookKinds") or ""):
                    s.kanca_eklenti[(olay, komut)] += 1
            continue
        mesaj = k.get("message")
        if k.get("type") != "assistant" or not isinstance(mesaj, dict):
            continue
        icerik = mesaj.get("content")
        for b in icerik if isinstance(icerik, list) else []:
            if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                continue
            ad = str(b.get("name") or "")
            girdi = b.get("input")
            girdi = girdi if isinstance(girdi, dict) else {}
            if ad.startswith("mcp__"):
                s.mcp[ad.split("__")[1]] += 1
            elif (sk := skill_adi(b)) is not None:
                s.skill[sk] += 1
            elif ad in AJAN_ARACLARI:
                s.ajan[str(girdi.get("subagent_type") or "general-purpose")] += 1
    return var


def say(dizinler: Iterable[Path]) -> Sayim:
    """Dizinlerdeki bütün oturum kayıtları (takvim sınırı yok)."""
    s = Sayim()
    for d in dizinler:
        for y in sorted(d.glob("*.jsonl")):
            if _dosya(y, s):
                s.oturum += 1
    return s


def _kalem_olay_komut(kalem: Kalem) -> tuple[str, str]:
    """Envanterdeki kanca ayrıntısından (`olay: komut`) olay ve komut öneki."""
    olay, _, komut = kalem.ayrinti.partition(": ")
    return (olay, komut) if komut else ("", "")


def _kanca_sayisi(kalem: Kalem, s: Sayim) -> int | None:
    """Aynı olayda komutu eşleşen kanca çalışmaları. Eşleşme yok ama o olayda komutsuz ek varsa None: kanca çalışmış
    olabilir, kayıt kimin olduğunu söylemiyor (ölçülemedi)."""
    olay, onek = _kalem_olay_komut(kalem)
    n = sum(
        c
        for (o, k), c in s.kanca.items()
        if (not olay or o == olay) and ((onek and k.startswith(onek)) or kanca_adi(k) == kalem.ad)
    )
    komutsuz = s.kanca_komutsuz.get(olay, 0) if olay else s.kanca_komutsuz.total()
    if n == 0 and komutsuz:
        return None
    return n


def _skill_eslesir(cagri: str, ad: str) -> bool:
    return cagri == ad or cagri.endswith(":" + ad)


def sayi(kalem: Kalem, s: Sayim) -> int | None:
    """Kalemin kullanım sayısı; kayıt yoksa None (ölçülemedi)."""
    if s.oturum == 0:
        return None
    if kalem.tur == "kanca":
        return _kanca_sayisi(kalem, s)
    if kalem.tur == "mcp":
        return s.mcp.get(kalem.ad, 0)
    if kalem.tur == "skill":
        return sum(n for c, n in s.skill.items() if _skill_eslesir(c, kalem.ad))
    if kalem.tur == "ajan":
        return s.ajan.get(kalem.ad, 0)
    if kalem.tur == "eklenti":
        ad = kalem.ad.split("@", 1)[0]
        return (
            sum(n for c, n in s.skill.items() if c.startswith(ad + ":"))
            + sum(n for sv, n in s.mcp.items() if _eklenti_mcp(sv) == ad)
            + sum(n for (_, k), n in s.kanca_eklenti.items() if ad in k)
        )
    return None


def kullanim(kalemler: Iterable[Kalem], dizinler: Iterable[Path]) -> list[tuple[Kalem, int | None]]:
    """Her kalem için kullanım sayısı (`None`: ölçülemedi)."""
    s = say(dizinler)
    return [(k, sayi(k, s)) for k in kalemler]


def metin(sonuc: Iterable[tuple[Kalem, int | None]]) -> list[str]:
    """Kişiye satırlar: `tür ad: N kullanım` ya da `ölçülemedi (kayıt yok ya da kime ait belli değil)`."""
    return [
        f"{k.tur} {k.ad}: " + ("ölçülemedi (kayıt yok ya da kime ait belli değil)" if n is None else f"{n} kullanım")
        for k, n in sonuc
    ]


def ozet(s: Sayim) -> dict[str, Any]:
    """Ham sayımın düz sözlüğü (kanıt / hata ayıklama)."""
    return {
        "oturum": s.oturum,
        "kanca": {f"{o}: {k}": n for (o, k), n in s.kanca.most_common()},
        "kanca_komutsuz": dict(s.kanca_komutsuz.most_common()),
        "mcp": dict(s.mcp.most_common()),
        "skill": dict(s.skill.most_common()),
        "ajan": dict(s.ajan.most_common()),
    }
