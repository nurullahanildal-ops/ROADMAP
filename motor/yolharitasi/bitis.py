"""Yarım hat bitiş kartı (MOT-BAS-26f): zincir bitince amaç, mimari bulgular, kararlar, yeni sıra, araç değişiklikleri ve
harcanan token tek kartta, `yh devir` kartıyla aynı biçimde (çizgi başlık, 8 karakter etiket, çizgi kapanış), ≤ 2 KB.

Devralma raporu (MOT-DVR-10a, F-0069): kartta tek bölüm: yığın, giriş noktaları, özellik sınıfları, işletim riski,
bilinmeyenler. Kart yazılırken salt okuma yeniden ölçülür (proje kodu çalışmaz); bulunamayan şey uydurulmaz.

Zincir bitti = yeni sıra adımı kayıtlı, bayat adım yok, onay turunda bekleyen konu yok. Token ölçümden: zincir adımlarını
yazan oturumların Claude Code kayıtları (ana + alt ajanlar), zincirin ilk adımının başlangıcı ile son adımı arasında; asistan
iletileri kimlikle tekilleştirilir. Kayıt bulunamazsa sayı uydurulmaz, "ölçülemedi" yazılır.

Yeniden denetim (MOT-VRM-8a, R-09): ilk taban alınmışsa kart, taban bitişte kişi onayıyla yeniden alınınca yazılır; kartta
önce / sonra kıyası (bulgular kapanan / açık / yeni, test sonucu, değişen dosyalar, gerekçeli / reddedilen wont-fix).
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
KAYITSIZ = ("MOT-BAS-2a", "MOT-BAS-26c", "MOT-BAS-2h")  # zincire yazılmayan adımlar
MIMARI = ("MOT-BAS-10d", "MOT-BAS-10a")
ARAC = "MOT-BAS-26e"
AMAC = "MOT-BAS-2b"
OLCULEMEDI = "ölçülemedi"
RAPOR_SATIR = 160  # karakter; devralma raporunda satır başına değer sınırı
SONRAKI = "yh hat durum"
TABAN_ADIM = "MOT-BAS-2c"
YENIDEN = "yh taban --onay --yeniden"  # zincire adım yazmaz: yeniden alınan taban sonraki adımları bayatlatmaz


def son_adim(v: dict[str, Any]) -> str:
    """Zinciri bitiren kayıtlı adım: yeni sıra; derinlik profili onu koşmuyorsa profilin son kayıtlı adımı (MOT-DVR-13a)."""
    kodlar = zincir.profil_kodlari(v)
    return SON_ADIM if SON_ADIM in kodlar else [k for k in kodlar if k not in KAYITSIZ][-1]


def bitti_mi(v: dict[str, Any]) -> bool:
    adimlar = v.get("adimlar") or {}
    if son_adim(v) not in adimlar:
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
    if son_adim(v) not in adimlar:
        parca.append(f"son adım yok ({son_adim(v)})")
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


# --- devralma raporu ----------------------------------------------------------------------------------------------------


def _liste(ogeler: list[str], yok: str = "bulunamadı") -> str:
    """` · ` ile birleşik liste; RAPOR_SATIR'a sığmayan öğeler `(+n)` olur."""
    secilen: list[str] = []
    for x in ogeler:
        if secilen and len(" · ".join([*secilen, x])) > RAPOR_SATIR:
            break
        secilen.append(x[:RAPOR_SATIR])
    kalan = len(ogeler) - len(secilen)
    return (" · ".join(secilen) or yok) + (f" (+{kalan})" if kalan else "")


def rapor(ayar: Ayar) -> list[str]:
    """Devralma raporu satırları (MOT-DVR-10a): envanter, özellik sınıfları, işletim riski, bilinmeyenler. Salt okuma."""
    from . import amac, backend, katman
    from .yarim import _kod_ayari

    d = backend.denetle(ayar)
    s = amac.cikar(ayar.kod_kok, ayar)
    diller = list(katman.profil(_kod_ayari(ayar))["diller"])[:3]
    sinif = amac.sinif_sayilari(s)
    risk = [x.baslik.removeprefix("İşletim riski: ") for x in d.bulgular if x.konu == "isletim"]
    if not risk:
        risk = [backend.cevap(d, "isletim")]
    if d.vt:
        adlar = (("sema", "şema"), ("gocler", "migration"), ("yedek", "yedek"), ("geri", "geri yükleme"))
        if eksik := [ad for k, ad in adlar if not d.vt.get(k)]:
            risk.append(f"veritabanı eksik: {', '.join(eksik)}")
    bilinmeyen = []
    if n := sinif.get("belirsiz"):
        bilinmeyen.append(f"{n} özellik belirsiz")
    if not d.envanter.get("giris"):
        bilinmeyen.append("giriş noktası")
    if not d.envanter.get("surumler"):
        bilinmeyen.append("sürümler")
    if kilitsiz := d.envanter.get("kilitsiz"):
        bilinmeyen.append(f"kilitli sürüm ({', '.join(kilitsiz)})")
    if not sinif:
        bilinmeyen.append("özellik listesi (istek kaynağı yok)")
    bilinmeyen += s.notlar
    satirlar = (
        ("Rapor", "devralma raporu (salt okuma; kanıtsız = belirsiz)"),
        ("Yığın", _liste([*diller, *d.cati, *d.orm, *d.envanter.get("surumler", [])])),
        ("Giriş", _liste(d.envanter.get("giris", []))),
        ("Özellik", _liste([f"{a} {n}" for a, n in sinif.items()], "istek bulunamadı")),
        ("İşletim", _liste(risk)),
        ("Meçhul", _liste(bilinmeyen, "kayıtlı bilinmeyen yok")),
    )
    return [f"{e:<8}{v}" for e, v in satirlar]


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


def taban_durumu(ayar: Ayar, v: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Bitiş kartı öncesi taban (MOT-VRM-8a, R-09): `yok` (taban hiç alınmadı, kıyas yok); `bekliyor` (ilk taban var ama
    zincirin son adımından sonra yeniden alınmadı: kart yazılmaz, yeniden almak proje kodu çalıştırır, kişi onaylar);
    `tamam` (yeniden alındı: kartta önce / sonra kıyası)."""
    from . import taban

    t = taban.oku(ayar)
    if not t.get("sonuc"):
        return "yok", t
    adimlar = v.get("adimlar") or {}
    son = max((int(a.get("zaman") or 0) for k, a in adimlar.items() if k != TABAN_ADIM), default=0)
    if not t.get("ilk") or (_zaman(t.get("zaman")) or 0.0) < son:
        return "bekliyor", t
    return "tamam", t


def _taban_imi(durum: str, t: dict[str, Any]) -> str:
    return str(t.get("zaman") or "") if durum == "tamam" else ""


def _bekleme(ayar: Ayar, t: dict[str, Any]) -> str:
    """Zincir bitti, taban bitişte yeniden alınmadı: kart yerine ne yapılacağı (yazılmaz)."""
    once = str((t.get("ilk") or t).get("zaman") or "")[:16]
    return "\n".join(
        [
            CIZGI.replace("─" * 14, "BİTİŞ KARTI ", 1).ljust(62, "─"),
            f"Proje   {ayar.ad} · yarım hat zinciri bitti; kart, taban bitişte yeniden alınınca yazılır",
            f"Taban   önce {once}; bitişte yeniden alınmadı (önce / sonra kıyası yok). Proje komutları çalışır: kişi onayıyla",
            f"Yaz     {YENIDEN}, sonra yh yarim bitis",
            CIZGI,
        ]
    )


def kart(ayar: Ayar, yaz: bool = True) -> str | None:
    """Bitiş kartı metni; zincir bitmediyse None. İlk taban varsa kart, taban bitişte yeniden alınınca yazılır (önce / sonra
    kıyası: bulgular kapanan / açık / yeni, test sonucu, değişen dosyalar, wont-fix); alınmadıysa bekleme metni döner.
    `yaz`: `_durum/bitis.md` + `bitis_karti` olayı."""
    from . import taban

    v = zincir.oku(ayar)
    if not bitti_mi(v):
        return None
    durum, t = taban_durumu(ayar, v)
    if durum == "bekliyor":
        return _bekleme(ayar, t)
    adimlar: dict[str, Any] = v["adimlar"]
    zamanlar = [int(a.get("zaman") or 0) for a in adimlar.values() if a.get("zaman")]
    baslar = [float(a.get("basla") or a.get("zaman") or 0) for a in adimlar.values() if a.get("basla") or a.get("zaman")]
    bas = min(baslar) if baslar else 0.0
    son = max(zamanlar) if zamanlar else 0.0
    oturumlar = [str(a["oturum"]) for a in adimlar.values() if a.get("oturum")]
    if sid := os.environ.get("CLAUDE_CODE_SESSION_ID", ""):
        oturumlar.append(sid)
    token = token_olc(ayar, oturumlar, bas, son) if oturumlar and bas else None
    kodlar = zincir.profil_kodlari(v)
    kaydedilir = [k for k in kodlar if k not in KAYITSIZ]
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
        *rapor(ayar),
    ]
    if durum == "tamam":
        satirlar += [f"{e:<8}{d}" for e, d in taban.kiyas_satirlari(ayar, t)]
    else:
        satirlar.append("Taban   hiç alınmadı: önce / sonra kıyası yok")
    if eksik:
        satirlar.append(f"Eksik   {', '.join(eksik)} (kaydı yok, zincir onlarsız bitti)")
    satirlar += [f"Yaz     {SONRAKI}", CIZGI]
    satirlar = _sigdir(satirlar)
    metin = "\n".join(satirlar)
    if yaz:
        not_yaz(ayar.durum_dizini / DOSYA, ["# Bitiş kartı", "", "```", *satirlar, "```"])
        tb = _taban_imi(durum, t)
        olay.yaz(
            ayar.durum_dizini,
            "bitis_karti",
            imza=imza(v),
            bayt=len(metin.encode("utf-8")),
            **({"token": token["girdi"] + token["cikti"]} if token else {"olcum": OLCULEMEDI}),
            **({"taban": tb} if tb else {}),
        )
    return metin


def kendiliginden(ayar: Ayar) -> str | None:
    """Zincir adımı yazıldıktan sonra: zincir yeni bittiyse (bu durum için kart yazılmadıysa) kart; yoksa None. Taban
    bitişte yeniden alınmadıysa bekleme metni bir kez; yeniden alınınca kart kıyasla bir kez daha çıkar (MOT-VRM-8a)."""
    v = zincir.oku(ayar)
    if not bitti_mi(v):
        return None
    im = imza(v)
    durum, t = taban_durumu(ayar, v)
    olaylar = olay.oku(ayar.durum_dizini)
    if durum == "bekliyor":
        if any(k.get("olay") == "bitis_bekliyor" and k.get("imza") == im for k in olaylar):
            return None
        olay.yaz(ayar.durum_dizini, "bitis_bekliyor", imza=im)
        return _bekleme(ayar, t)
    tb = _taban_imi(durum, t)
    if any(k.get("olay") == "bitis_karti" and k.get("imza") == im and str(k.get("taban") or "") == tb for k in olaylar):
        return None
    return kart(ayar)
