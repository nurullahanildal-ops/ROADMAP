"""Yarım hat bitiş kartı (MOT-BAS-26f): zincir bitince amaç, mimari bulgular, kararlar, yeni sıra, araç değişiklikleri ve
harcanan token tek kartta, `yh devir` kartıyla aynı biçimde (çizgi başlık, 8 karakter etiket, çizgi kapanış), ≤ 2 KB.

Zincir bitti = yeni sıra adımı kayıtlı, bayat adım yok, onay turunda bekleyen konu yok. Token ölçümden: zincir adımlarını
yazan oturumların Claude Code kayıtları (ana + alt ajanlar), zincirin ilk adımının başlangıcı ile son adımı arasında; asistan
iletileri kimlikle tekilleştirilir. Kayıt bulunamazsa sayı uydurulmaz, "ölçülemedi" yazılır.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from . import olay, zincir
from .ayar import Ayar
from .bicim import not_yaz
from .devir import CIZGI

SINIR = 2048  # bayt (UTF-8)
DOSYA = "bitis.md"
SON_ADIM = "MOT-BAS-2g"  # yeni sıra: zincirin içerik veren son adımı (sonrası onay turu ve kod kapısı)
MIMARI = ("MOT-BAS-10d", "MOT-BAS-10a")
ARAC = "MOT-BAS-26e"
AMAC = "MOT-BAS-2b"
OLCULEMEDI = "ölçülemedi"
SONRAKI = "yh hat durum"


def bitti_mi(v: dict[str, Any]) -> bool:
    adimlar = v.get("adimlar") or {}
    if SON_ADIM not in adimlar:
        return False
    if any(a.get("bayat") or a.get("onay") == "bekliyor" for a in adimlar.values()):
        return False
    return not any((k.get("durum") or "") != "cevaplandi" for k in (v.get("onaylar") or {}).values())


def engel(v: dict[str, Any]) -> str:
    """Zincir neden bitmedi: asıl engel (bekleyen onay, bayat adım, eksik son adım); keşif gibi kayıtsız adım engel sayılmaz."""
    adimlar = v.get("adimlar") or {}
    bayat = [k for k, a in adimlar.items() if a.get("bayat")]
    bekleyen = [k for k, a in adimlar.items() if a.get("onay") == "bekliyor"]
    sorular = [a for a, k in (v.get("onaylar") or {}).items() if (k.get("durum") or "") != "cevaplandi"]
    parca = []
    if bekleyen or sorular:
        parca.append(f"kişi onayı bekliyor ({', '.join(bekleyen or sorular)}): yh yarim tur")
    if bayat:
        parca.append(f"bayat adım ({', '.join(bayat)}): yeniden çalıştır")
    if SON_ADIM not in adimlar:
        parca.append(f"son adım yok ({SON_ADIM})")
    return "; ".join(parca) or "bilinmiyor"


def _ozet(adimlar: dict[str, Any], kodlar: tuple[str, ...]) -> str:
    """Adımın özeti; eski kayıtta özet yalnız başlıksa (`# Yeni sıra …`) çıktıdan ilk içerik satırı (MOT-BAS-53)."""
    for k in kodlar:
        if not (a := adimlar.get(k)):
            continue
        o = " ".join(str(a.get("ozet") or "").split())
        if o.startswith("#") or not o:
            cikti = str(a.get("cikti") or "")
            o = zincir.ozet_cikar(cikti, kirpik=len(cikti) >= zincir.OZET_SINIR * 4) or o.lstrip("#").strip()
        if o:
            return o
    return "kayıt yok"


def _kararlar(onaylar: dict[str, Any]) -> str:
    from .onaytur import KONU_ADI

    cevap = [k for k in onaylar.values() if k.get("durum") == "cevaplandi"]
    if not cevap:
        return "onay turunda kişi kararı yok"
    parca = [f"{KONU_ADI.get(str(k.get('konu')), k.get('konu'))}: {' '.join(str(k.get('cevap', '')).split())}" for k in cevap]
    kids = sorted({str(k["karar"]) for k in cevap if k.get("karar")})
    return f"{len(cevap)} onay" + (f" ({', '.join(kids)})" if kids else "") + " · " + "; ".join(parca)


# --- token ölçümü -------------------------------------------------------------------------------------------------------


def _zaman(s: object) -> float | None:
    try:
        return datetime.fromisoformat(str(s)).timestamp()
    except ValueError:
        return None


def _satirlar(yol: Path) -> Iterator[dict[str, Any]]:
    with contextlib.suppress(OSError), yol.open(encoding="utf-8", errors="replace") as f:
        for s in f:
            if '"usage"' not in s:
                continue
            with contextlib.suppress(ValueError):
                o = json.loads(s)
                if isinstance(o, dict):
                    yield o


def token_olc(ayar: Ayar, oturumlar: list[str], bas: float, son: float) -> dict[str, int] | None:
    """`bas`–`son` arasında bu oturumların (ana + alt ajan) asistan iletilerinin token toplamı; kayıt yoksa None."""
    from .devir import transcript_yolu

    girdi: dict[str, int] = {}
    cikti: dict[str, int] = {}
    bulunan = 0
    for sid in dict.fromkeys(oturumlar):
        kayit = transcript_yolu(ayar, sid)
        if kayit is None:
            continue
        bulunan += 1
        dosyalar = [kayit, *sorted((kayit.parent / kayit.stem / "subagents").glob("*.jsonl"))]
        for d in dosyalar:
            for o in _satirlar(d):
                ileti = o.get("message")
                if o.get("type") != "assistant" or not isinstance(ileti, dict) or not isinstance(ileti.get("usage"), dict):
                    continue
                z = _zaman(o.get("timestamp"))
                if z is None or not bas <= z <= son:
                    continue
                u = ileti["usage"]
                anahtar = f"{d.name}:{ileti.get('id') or len(girdi)}"
                girdi[anahtar] = sum(
                    int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
                )
                cikti[anahtar] = int(u.get("output_tokens") or 0)
    if not bulunan or not girdi:
        return None
    return {"girdi": sum(girdi.values()), "cikti": sum(cikti.values()), "oturum": bulunan, "ileti": len(girdi)}


def _sayi(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def token_metni(t: dict[str, int] | None) -> str:
    if t is None:
        return f"{OLCULEMEDI} (zincir oturumunun Claude Code kaydı yok)"
    return (
        f"{_sayi(t['girdi'] + t['cikti'])} (girdi {_sayi(t['girdi'])} · çıktı {_sayi(t['cikti'])}) · "
        f"{t['oturum']} oturum, {t['ileti']} ileti"
    )


# --- kart ---------------------------------------------------------------------------------------------------------------


def _sigdir(satirlar: list[str]) -> list[str]:
    """Kart ≤ SINIR bayt: en uzun değer satırı kırpılır (etiketler ve çizgiler korunur)."""
    satirlar = list(satirlar)
    while (fazla := len("\n".join(satirlar).encode("utf-8")) - SINIR) > 0:
        i = max(range(1, len(satirlar) - 1), key=lambda j: len(satirlar[j].encode("utf-8")))
        satirlar[i] = satirlar[i][: max(8, len(satirlar[i]) - fazla - 1)].rstrip() + "…"
    return satirlar


def imza(v: dict[str, Any]) -> str:
    adimlar = v.get("adimlar") or {}
    ham = "|".join(f"{k}={adimlar[k].get('imza')}" for k in sorted(adimlar))
    ham += "|" + "|".join(f"{a}={k.get('cevap')}" for a, k in sorted((v.get("onaylar") or {}).items()))
    return hashlib.sha1(ham.encode("utf-8")).hexdigest()[:12]


def kart(ayar: Ayar, yaz: bool = True) -> str | None:
    """Bitiş kartı metni; zincir bitmediyse None. `yaz`: `_durum/bitis.md` + `bitis_karti` olayı."""
    v = zincir.oku(ayar)
    if not bitti_mi(v):
        return None
    adimlar: dict[str, Any] = v["adimlar"]
    zamanlar = [int(a.get("zaman") or 0) for a in adimlar.values() if a.get("zaman")]
    baslar = [float(a.get("basla") or a.get("zaman") or 0) for a in adimlar.values() if a.get("basla") or a.get("zaman")]
    bas = min(baslar) if baslar else 0.0
    son = max(zamanlar) if zamanlar else 0.0
    oturumlar = [str(a["oturum"]) for a in adimlar.values() if a.get("oturum")]
    if sid := os.environ.get("CLAUDE_CODE_SESSION_ID", ""):
        oturumlar.append(sid)
    token = token_olc(ayar, oturumlar, bas, son) if oturumlar and bas else None
    kodlar = zincir._kodlar()
    kaydedilir = [k for k in kodlar if k not in ("MOT-BAS-2a", "MOT-BAS-26c", "MOT-BAS-2h")]
    eksik = [k for k in kaydedilir if k not in adimlar]
    satirlar = [
        CIZGI.replace("─" * 14, "BİTİŞ KARTI ", 1).ljust(62, "─"),
        f"Proje   {ayar.ad} · yarım hat zinciri bitti ({len(kaydedilir) - len(eksik)} / {len(kaydedilir)} adım)",
        f"Amaç    {_ozet(adimlar, (AMAC,))}",
        f"Mimari  {_ozet(adimlar, MIMARI)}",
        f"Karar   {_kararlar(v.get('onaylar') or {})}",
        f"Sıra    {_ozet(adimlar, (SON_ADIM,))}",
        f"Araç    {_ozet(adimlar, (ARAC,))}",
        f"Token   {token_metni(token)}",
    ]
    if eksik:
        satirlar.append(f"Eksik   {', '.join(eksik)} (kaydı yok, zincir onlarsız bitti)")
    satirlar += [f"Yaz     {SONRAKI}", CIZGI]
    satirlar = _sigdir(satirlar)
    metin = "\n".join(satirlar)
    if yaz:
        not_yaz(ayar.durum_dizini / DOSYA, ["# Bitiş kartı", "", "```", *satirlar, "```"])
        olay.yaz(
            ayar.durum_dizini,
            "bitis_karti",
            imza=imza(v),
            bayt=len(metin.encode("utf-8")),
            **({"token": token["girdi"] + token["cikti"]} if token else {"olcum": OLCULEMEDI}),
        )
    return metin


def kendiliginden(ayar: Ayar) -> str | None:
    """Zincir adımı yazıldıktan sonra: zincir yeni bittiyse (bu durum için kart yazılmadıysa) kart; yoksa None."""
    v = zincir.oku(ayar)
    if not bitti_mi(v):
        return None
    im = imza(v)
    if any(k.get("olay") == "bitis_karti" and k.get("imza") == im for k in olay.oku(ayar.durum_dizini)):
        return None
    return kart(ayar)
