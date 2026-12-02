"""MOT-KOS-69a: kuru dalga ön izleme. `yh kos plan --paralel N` hiçbir şey başlatmaz, madde durumu değiştirmez.

Hazır maddelerden sıra ile çakışmasız N'li dalga seçer; elenen başına neden, sıcak dosya raporu ve ortalama dalga
genişliği verir. Ortalama < 1,5 ise paralel koşunun kazancı yoktur: kişiye soru açılır, iş ağacı işleri (70-72) bekler.
Çakışma kuralı `sahiplik.cakisma` ile aynıdır (paralel kipi); dosya bilgisi yoksa `dosya_tahmin.json` tahmini kullanılır."""

from __future__ import annotations

import json
from collections import Counter

from . import sahiplik
from .ayar import Ayar
from .bicim import Madde
from .dosya_tahmin import CIKTI
from .harita import Harita
from .sira import bekleme_nedeni, dosyalar, kapi, sirala

ESIK = 1.5
KAPI_DUGUMU = "MOT-KOS-70"
TAVAN = 40  # genişlik ölçümünde bakılan en çok hazır madde


def _tahmin(ayar: Ayar) -> dict[str, list[str]]:
    try:
        v = json.loads((ayar.durum_dizini / CIKTI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): [str(y) for y in d] for k, d in v.items()} if isinstance(v, dict) else {}


def _temiz(yollar: list[str], ortak: list[str]) -> list[str]:
    skip = {p.strip().replace("\\", "/").strip("/").lstrip("./") for p in ortak}
    return [p for p in yollar if p.strip("/").lstrip("./") not in skip]


def _neden(a: Madde, b: Madde, df: dict[str, list[str]], ortak: list[str]) -> str | None:
    for y in (a, b):
        if sahiplik.paralel_hayir(y):
            return f"paralel:: hayir ({y.kod})"
        if not df[y.kod]:
            return f"dosya bilgisi yok ({y.kod})"
    o = sahiplik._ortak_yol(_temiz(df[a.kod], ortak), _temiz(df[b.kod], ortak))
    return f"aynı dosya ({o})" if o else None


def hesapla(ayar: Ayar, h: Harita, n: int) -> dict[str, object]:
    if n < 1:
        raise ValueError("--paralel en az 1")
    tahmin = _tahmin(ayar)
    ortak = sahiplik.ortak_dosyalar(ayar)
    kapali: list[tuple[str, str]] = []
    adaylar: list[Madde] = []
    for m in sirala(h, otomatik=True):
        if not m.yaprak or m.kutu != " ":
            continue
        k = kapi(h, m, otomatik=True) or bekleme_nedeni(h, m, otomatik=True)
        if k:
            kapali.append((m.kod, k))
            continue
        adaylar.append(m)
    adaylar = adaylar[:TAVAN]
    df: dict[str, list[str]] = {}
    tahminli: list[str] = []
    for m in adaylar:
        df[m.kod] = dosyalar(m)
        if not df[m.kod] and tahmin.get(m.kod):
            df[m.kod] = tahmin[m.kod]
            tahminli.append(m.kod)
    # dosya bilgisi olmayan / `paralel:: hayir` iş herkesle çakışır (67b): dalgaya girmez, tek başına bir dalga olur
    yalniz = [m for m in adaylar if not df[m.kod] or sahiplik.paralel_hayir(m)]
    kalan = [m for m in adaylar if m not in yalniz]
    dalgalar: list[list[Madde]] = []
    elenen: list[tuple[str, str]] = []
    while kalan:
        secili: list[Madde] = []
        sonra: list[Madde] = []
        for m in kalan:
            if len(secili) >= n:
                sonra.append(m)
                if not dalgalar:
                    elenen.append((m.kod, f"dalga dolu ({n})"))
                continue
            neden = next((f"{s.kod} ile {r}" for s in secili if (r := _neden(m, s, df, ortak))), None)
            if neden:
                sonra.append(m)
                if not dalgalar:
                    elenen.append((m.kod, neden))
            else:
                secili.append(m)
        dalgalar.append(secili)
        kalan = sonra
    dalgalar += [[m] for m in yalniz]
    for m in yalniz:
        if [m] != dalgalar[0]:
            ne = "paralel:: hayir" if sahiplik.paralel_hayir(m) else "dosya bilgisi yok"
            elenen.append((m.kod, ne + ", tek başına koşar"))
    sayac: Counter[str] = Counter()
    for m in adaylar:
        for y in set(_temiz(df[m.kod], ortak)):
            sayac[y] += 1
    ort = len(adaylar) / len(dalgalar) if dalgalar else 0.0
    return {
        "n": n,
        "aday": len(adaylar),
        "dalga": [m.kod for m in dalgalar[0]] if dalgalar else [],
        "dalga_sayisi": len(dalgalar),
        "elenen": elenen,
        "kapali": kapali,
        "sicak": [(y, c) for y, c in sayac.most_common(5) if c >= 2],
        "ortalama": ort,
        "tahminli": tahminli,
        "kapi_kapali": bool(adaylar) and ort < ESIK,
    }


def metin(r: dict[str, object]) -> str:
    dalga: list[str] = r["dalga"]  # type: ignore[assignment]
    elenen: list[tuple[str, str]] = r["elenen"]  # type: ignore[assignment]
    kapali: list[tuple[str, str]] = r["kapali"]  # type: ignore[assignment]
    sicak: list[tuple[str, int]] = r["sicak"]  # type: ignore[assignment]
    tahminli: list[str] = r["tahminli"]  # type: ignore[assignment]
    s = [f"kuru dalga (N={r['n']}, hiçbir şey başlatılmadı): {len(dalga)} iş birlikte koşabilir"]
    s += [f"- {k}" + (" (dosyalar tahmin)" if k in tahminli else "") for k in dalga]
    s.append(f"elenen {len(elenen)}:" if elenen else "elenen yok")
    s += [f"- {k}: {n}" for k, n in elenen[:10]]
    if len(elenen) > 10:
        s.append(f"- … +{len(elenen) - 10}")
    if kapali:
        s.append(f"kapı / bekleme ile aday olmayan: {len(kapali)}")
    s.append("sıcak dosyalar (en çok iş dokunan): " + (", ".join(f"{y} ×{c}" for y, c in sicak) if sicak else "yok"))
    s.append(f"ortalama dalga genişliği: {float(r['ortalama']):.2f} ({r['aday']} hazır iş, {r['dalga_sayisi']} dalga)")  # type: ignore[arg-type]
    return "\n".join(s)


def calistir(ayar: Ayar, n: int, soru_ac: bool = True) -> str:
    h = Harita.yukle(ayar)
    r = hesapla(ayar, h, n)
    t = metin(r)
    if not r["kapi_kapali"]:
        return t
    t += f"\nERKEN KAPI: ortalama < {ESIK}; paralel koşunun kazancı küçük"
    from . import yuva

    if not soru_ac or yuva.oto_mu(ayar):  # MOT-KOS-75a: oto kipte erken kapı soru açmaz
        return t + (" · oto kip: soru açılmadı" if soru_ac else "")
    try:
        k = h.madde(KAPI_DUGUMU)
    except Exception:
        k = None
    if k is not None and k.kutu == "?":
        return t + " · soru zaten açık, 70-72 bekliyor"
    from . import suzgec

    sec = ["Paralel koşuyu yine de kur", "Paralel koşuyu şimdilik bırak"]
    ort = float(r["ortalama"])  # type: ignore[arg-type]
    q = suzgec.suz(
        ayar,
        f"Hazır işlerde ortalama dalga genişliği {ort:.2f} (< {ESIK}): işler aynı dosyalara dokunuyor ya da dosya bilgisi yok."
        " İş ağacı, birleştirme ve doğrulama (70-72) yine de kurulsun mu?",
        KAPI_DUGUMU,
        sec,
        sec[1],
        "mimari",
    )
    return t + f"\nkişiye soru: {q.karar} · 70-72 cevaba kadar bekler"
