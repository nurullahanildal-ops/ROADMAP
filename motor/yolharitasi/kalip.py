"""Hatadan derse (F-0013, MOT-BEY-6a): ret ve sorun nedenleri kalıba indirgenir, tekrar sayılır.

Kalıp: sayı, kimlik, SHA ve yol atılmış kısa metin. Aynı kalıp ESIK. kez görülünce `hafiza/` altında
`taslak` işaretli ders açılır (belirti, sayı, örnek maddeler; sebep ve çözüm boş) ve `kalip_taslak` olayı yazılır.
Sayaç olay günlüğünden türer (ayrı durum dosyası yok), bu yüzden geçmiş günlük de aynı işlevle sayılır.
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import not_yaz
from .metin import kisa_ad

ESIK = 3
TASLAK_OLAY = "kalip_taslak"
KALIP_UZUNLUK = 100
KAYNAK_OLAYLAR = ("bitti_reddi", "sorun")

_KIMLIK = re.compile(r"\b(?:[a-zçğıöşü]{2,4}-)+\d+[a-z]?\b|\b[sfk]-\d+\b", re.IGNORECASE)
_SHA = re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b", re.IGNORECASE)
_YOL = re.compile(r"(?:[\w.~-]{2,}[\\/])+[\w.{},*~-]*|\b[\w-]+\.(?:py|md|js|json|toml|html|jsonl|yaml|txt)\b", re.IGNORECASE)
_SAYI = re.compile(r"\d+(?:[/.:]\d+)*")
_BOSLUK = re.compile(r"\s+")


def indirge(metin: str) -> str:
    """Nedeni kalıba indirger: kimlik, SHA, yol ve sayı atılır; küçük harf, tek boşluk, en çok KALIP_UZUNLUK."""
    s = metin.strip().splitlines()[0] if metin.strip() else ""
    for re_ in (_KIMLIK, _SHA, _YOL, _SAYI):
        s = re_.sub(" ", s)
    s = _BOSLUK.sub(" ", s.lower()).strip(" :;,.-")
    return s[:KALIP_UZUNLUK].rstrip()


def anahtar(olay_ad: str, kayit: dict[str, Any]) -> str | None:
    """Kayıttan kalıp anahtarı: `ret|<kalıp>` ya da `sorun-<tür>|<kalıp>`. Nedeni olmayan kayıt None."""
    neden = str(kayit.get("neden") or "")
    if not neden.strip():
        return None
    kalip = indirge(neden)
    if not kalip:
        return None
    if olay_ad == "bitti_reddi":
        return f"ret|{kalip}"
    if olay_ad == "sorun":
        return f"sorun-{kayit.get('tur') or 'genel'}|{kalip}"
    return None


def say(kayitlar: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Günlükten kalıp sayacı: anahtar → {sayi, ilk, son, maddeler (en çok 5, sırayla benzersiz)}."""
    sonuc: dict[str, dict[str, Any]] = defaultdict(lambda: {"sayi": 0, "ilk": None, "son": None, "maddeler": []})
    for k in kayitlar:
        a = anahtar(str(k.get("olay")), k)
        if a is None:
            continue
        s = sonuc[a]
        s["sayi"] += 1
        zaman = str(k.get("zaman") or "")[:10]
        s["ilk"] = s["ilk"] or zaman
        s["son"] = zaman or s["son"]
        kimlik = k.get("id")
        if kimlik and kimlik not in s["maddeler"] and len(s["maddeler"]) < 5:
            s["maddeler"].append(str(kimlik))
    return dict(sonuc)


def _taslak_yaz(ayar: Ayar, a: str, bilgi: dict[str, Any]) -> str | None:
    """`taslak` ders dosyasını ve indeks satırını yazar; hafiza bağlayıcısı yoksa ya da dosya varsa None."""
    kok = ayar.baglayici("hafiza")
    if kok is None:
        return None
    tur, kalip = a.split("|", 1)
    baslik = f"Tekrar eden {'ret' if tur == 'ret' else 'sorun'}: {kalip[:50]}".rstrip()
    ad = kisa_ad(baslik, 60)
    if not ad:
        return None
    yol = kok / f"{ad}.md"
    if yol.exists():
        return ad
    maddeler = ", ".join(bilgi["maddeler"])
    belirti = f"{bilgi['sayi']} kez: {kalip} (ilk {bilgi['ilk']}, son {bilgi['son']}). Örnek maddeler: {maddeler}"
    st = [
        "---",
        "taslak: evet",
        "etiket: surec",
        f"kalip: {a}",
        "---",
        f"# {baslik}",
        "",
        f"- Tarih: {date.today().isoformat()}",
        "- Durum: TASLAK (otomatik açıldı; sebep ve çözüm yazılınca `taslak` işareti kalkar)",
        "",
        "## Belirti",
        belirti,
        "",
        "## Sebep",
        "",
        "",
        "## Çözüm",
        "",
    ]
    not_yaz(yol, st)
    indeks = kok / "00_INDEX.md"
    satir = f"- [[{ad}]] — TASLAK: {belirti[:80]}"
    onceki = indeks.read_text(encoding="utf-8").splitlines() if indeks.is_file() else ["# Hafıza dersleri", ""]
    not_yaz(indeks, onceki + [satir])
    return ad


def isle(ayar: Ayar, olay_ad: str, kayit: dict[str, Any]) -> str | None:
    """Yeni yazılan ret/sorun olayından sonra çağrılır: kalıp ESIK'e ulaştıysa taslak ders açar (bir kez).

    Hata verirse sessizce geçer: ders açma işi asıl işlemi (ret, sorun) bozmamalı.
    """
    try:
        a = anahtar(olay_ad, kayit)
        if a is None:
            return None
        kayitlar = olay.oku(ayar.durum_dizini)
        bilgi = say(kayitlar).get(a)
        if bilgi is None or bilgi["sayi"] < ESIK:
            return None
        if any(k.get("olay") == TASLAK_OLAY and k.get("kalip") == a for k in kayitlar):
            return None
        ders = _taslak_yaz(ayar, a, bilgi)
        if ders is None:
            return None
        olay.yaz(ayar.durum_dizini, TASLAK_OLAY, kalip=a, sayi=bilgi["sayi"], ders=ders, maddeler=bilgi["maddeler"])
        return ders
    except Exception:  # noqa: BLE001 — ders açma işlemi bozmaz
        return None
