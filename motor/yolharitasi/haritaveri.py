"""Harita veri dosyası `_durum/harita.json` (F-0012, MOT-HRT-1). VS Code paneli ve tarayıcı sayfası yalnız bunu okur;
mantık burada, sayfa yalnız çizer.

Pano (MOT-HRT-1a): kaldığımız yer, son devir kartı, commit'lenmemiş iş, sıradaki 5 iş, kişiden beklenen kapı ve sorular,
ilerleme ve bitiş tahmini. `yh uret` (her durum değişikliğinde `ag` tüketicisi) yeniler. Hesap hiçbir şey yazmaz (imleç
almaz); okuma kipinde (`ayar.salt_okuma`) dosya da yazılmaz."""

from __future__ import annotations

import contextlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from . import arac_envanter, beyin, cizim, devir, git, kalip, komutlar, makine, olay, toplama
from .ayar import Ayar
from .bicim import BITMIS, Madde
from .bilgi import kararlar as bilgi_kararlar
from .gorunum import sayilar
from .harita import Harita
from .hata import YhHata
from .sira import acar, acilanlar, bekleme_nedeni, havuzda, imlec, kapi, sirala

VERI_BICIMI = 1
EKO_SEMA = 1  # `yh eko veri --json` şeması (EKO-KPT-8a); alan silinir ya da anlamı değişirse artar
EKO_DOSYA_EN_COK = 200
CPU_ORNEK_SN = 0.2
DOSYA = "harita.json"
SIRADAKI = 5
ATLANAN_EN_COK = 5  # her sorunun altında en çok kaç atlanan bağlı madde adı yazılır
ONDEN_EN_COK = 10  # sırası gelmemiş işlerden en çok kaç kişi kapısı panelde önceden sorulur
REDDEDILEN_EN_COK = 20
GUN_EN_COK = 30  # zaman çizelgesinde en son kaç gün
AYRINTI_METIN = 400  # kabul / kanıt metni en çok bu uzunlukta
KOD_DESEN = re.compile(r"\b[a-zçğıöşü]+-[a-zçğıöşü]+-\d+[a-z]*\b")
DEGISEN_EN_COK = 20  # dosya listesi kısılır; sayı tam kalır


def yol(ayar: Ayar) -> Path:
    return ayar.durum_dizini / DOSYA


def _madde(h: Harita, m: Madde) -> dict[str, Any]:
    return {
        "id": m.id,
        "kod": m.kod,
        "baslik": m.baslik,
        "yol": h.yol_adi(m),
        "durum": h.etkin(m),
        "sade": m.deger("sade") or "",
    }


def _olay_ozet(k: dict[str, Any] | None) -> dict[str, Any] | None:
    if not k:
        return None
    return {"olay": k.get("olay"), "zaman": k.get("zaman"), "id": k.get("id")}


def _kaldik(h: Harita, m: Madde | None, son: dict[str, Any] | None, otomatik: bool) -> dict[str, Any] | None:
    if m is None:
        return None
    kapandi = beyin.kapandi_mi(h, m)
    siradaki = m if not kapandi else imlec(h, otomatik)
    return {
        **_madde(h, m),
        "kapandi": kapandi,
        "kabul": m.deger("kabul") or "",
        "kalan": [c.kod for c in m.cocuklar if h.etkin(c) not in BITMIS][:3],
        "son_olay": _olay_ozet(son),
        "siradaki": siradaki.kod if siradaki else None,
    }


def _son_devir(
    ayar: Ayar, olaylar: list[dict[str, Any]], h: Harita | None = None, otomatik: bool = False
) -> dict[str, Any] | None:
    """Son devir kartı: `_durum/devir.md`'nin kod bloğu (çerçeve çizgileri hariç) + son `devir` olayı.

    `bayat` (MOT-HRT-5d): devirden sonra bir iş bitti, ya da Yaz satırındaki madde kapandı. Bayatsa `surdur` şimdiki
    ya da sıradaki maddenin kodudur; kokpit eski komutu göstermez."""
    kart: list[str] = []
    with contextlib.suppress(OSError):
        satirlar = (ayar.durum_dizini / "devir.md").read_text(encoding="utf-8").splitlines()
        if "```" in satirlar:
            bas = satirlar.index("```") + 1
            son = next((i for i in range(bas, len(satirlar)) if satirlar[i] == "```"), len(satirlar))
            kart = [s for s in satirlar[bas:son] if s.strip() and "───" not in s]  # çerçeve çizgileri hariç
    k = next((x for x in reversed(olaylar) if x.get("olay") == "devir"), None)
    if not kart and k is None:
        return None
    yaz = next((s.split(None, 1)[1] for s in kart if s.startswith("Yaz ") and len(s.split(None, 1)) > 1), "")
    zaman = k.get("zaman") if k else None
    bayat = False
    if h is not None:
        sira = max((i for i, x in enumerate(olaylar) if x.get("olay") == "devir"), default=-1)
        bayat = sira >= 0 and any(x.get("olay") == "bitti" for x in olaylar[sira + 1 :])  # günlük sırası = zaman sırası
        kimlik = re.search(r"/yh\s+(\S+)", yaz)
        if kimlik and not bayat:
            hedef = next((m for m in h.maddeler.values() if m.kod.lower() == kimlik.group(1).lower()), None)
            bayat = hedef is not None and beyin.kapandi_mi(h, hedef)
        if not bayat and kart:
            tz = devir.tazelik(ayar, h)  # oran / sıradaki canlıdan farklıysa kart bayat
            bayat = tz is not None and tz.bayat
    surdur = None
    if bayat and h is not None and (sm := imlec(h, otomatik)):
        surdur = sm.kod
    return {
        "zaman": zaman,
        "siradaki": k.get("siradaki") if k else None,
        "sohbet": k.get("sohbet") if k else None,
        "yaz": yaz,
        "kart": kart,
        "bayat": bayat,
        "surdur": surdur,
    }


def _commitlenmemis(ayar: Ayar, h: Harita, degisen: list[str], sahibi: dict[str, list[str]]) -> dict[str, Any]:
    return {
        "sayi": len(degisen),
        "dosyalar": degisen[:DEGISEN_EN_COK],
        "sahipsiz": beyin.sahipsiz_degisen(ayar, degisen, sahibi),
        "sahipli": {h.maddeler[i].kod: yollar for i, yollar in sahibi.items()},
        "son_commit": git.son_commit(ayar.kok),
    }


def _atlanan(h: Harita, m: Madde, ters: dict[str, list[str]]) -> dict[str, Any]:
    """Bu soru cevaplanmadan atlanan bağlı maddeler (MOT-KOS-35c): önü bu maddeye bağlı, bitmemiş olanlar."""
    liste = acilanlar(h, m, ters)
    return {
        "atlanan": [{"kod": x.kod, "baslik": x.baslik, "sade": x.deger("sade") or ""} for x in liste[:ATLANAN_EN_COK]],
        "atlanan_sayi": len(liste),
    }


def _son_cevaplar(ayar: Ayar) -> dict[str, Any]:
    """Madde başına kişinin en son kararı (dugum -> Karar). Karar klasörü okunamazsa boş."""
    son: dict[str, Any] = {}
    try:
        liste = bilgi_kararlar(ayar)
    except (OSError, ValueError):
        return son
    for k in liste:
        if k.kaynak == "kisi" and k.dugum and (k.dugum not in son or k.id > son[k.dugum].id):
            son[k.dugum] = k
    return son


def _kisiden(h: Harita, otomatik: bool, ayar: Ayar | None = None) -> dict[str, Any]:
    """Senden beklenen (MOT-HRT-28a): kişinin cevabını bekleyen kapı ve sorular. Aynı soruya kişi zaten cevap verdiyse
    ("Bekle", "Hayır" gibi maddeyi açmayan cevap; madde `[?]` kalır) soru `cevaplanan` listesine geçer, sayıya girmez:
    panelde tıklanan soru listeden düşer. Kişi cevabı değiştirmek isterse aynı soru orada açılır."""
    from . import ekip_cevap
    from .metin import sade

    ters = h.ters_bagimli()
    kapilar = []
    for m in h.maddeler.values():
        if m.yaprak and m.kutu in " /" and (n := bekleme_nedeni(h, m, otomatik)) and n.startswith("kapı"):
            kapilar.append({**_madde(h, m), "neden": n})
    son = _son_cevaplar(ayar) if ayar is not None else {}
    giden = ekip_cevap.giden(ayar) if ayar is not None else {}
    sorular, cevaplanan = [], []
    for m in sorted((x for x in h.maddeler.values() if x.kutu == "?"), key=lambda x: -acar(h, x, ters)):
        soru = m.deger("soru") or m.baslik
        q = {
            **_madde(h, m),
            "soru": soru,
            "secenek": list(m.alanlar.get("secenek", [])),
            "oneri": m.deger("oneri") or "",
            "acar": acar(h, m, ters),
            **_atlanan(h, m, ters),
        }
        k = son.get(m.id)
        if k is not None and sade(k.soru) == sade(soru):
            cevaplanan.append({**q, "cevap": k.cevap, "karar": k.id, "tarih": k.tarih})
        elif (g := giden.get(m.id)) and sade(str(g.get("soru"))) == sade(soru):  # sahibi makineye iletildi, kararı bekleniyor
            ad = "ana bilgisayara" if g.get("makine") == "ana" else f"{g.get('makine')} bilgisayarına"
            cevaplanan.append({**q, "cevap": f"{g.get('cevap')} · {ad} iletildi", "karar": "", "tarih": str(g.get("zaman"))[:10]})
        else:
            sorular.append(q)
    return {
        "sayi": len(kapilar) + len(sorular),
        "kapilar": kapilar,
        "sorular": sorular,
        "cevaplanan": cevaplanan,
        "onden": _onden(h, otomatik, ters),
    }


def _onden(h: Harita, otomatik: bool, ters: dict[str, list[str]]) -> list[dict[str, Any]]:
    """Sırası gelmemiş işlerin kişi kapıları (MOT-KOS-34a): madde bağımlılık ya da üst `[?]` yüzünden bekliyor ve ayrıca
    kişi / korunan yol kapısı var. Kişi sırası gelmeden görür, öneri cevapla yanıtlar. Yan etkisiz."""
    sonuc = []
    for m in h.maddeler.values():
        if not (m.yaprak and m.kutu in " /"):
            continue
        k = kapi(h, m, otomatik)
        bekleme = bekleme_nedeni(h, m, otomatik, kapilar=False)
        if not k or not k.startswith(("kapı: kişi", "kapı: korunan")) or not bekleme:
            continue  # kapı yok, ya da kapıdan başka engel yok (o zaman `kapilar` listesinde)
        if not bekleme.startswith(("bekliyor", "üstü")):
            continue
        secenek = list(m.alanlar.get("secenek", [])) or ["onay", "ret"]
        sonuc.append(
            {
                **_madde(h, m),
                "neden": k,
                "bekleme": bekleme,
                "soru": m.deger("soru") or f"{m.kod} sırası gelince {k.removeprefix('kapı: ')} gerekecek; şimdi onaylansın mı?",
                "secenek": secenek,
                "oneri": m.deger("oneri") or secenek[0],
                "acar": acar(h, m, ters),
                **_atlanan(h, m, ters),
            }
        )
    sonuc.sort(key=lambda x: (-x["acar"], x["kod"]))
    return sonuc[:ONDEN_EN_COK]


def _oneri(ayar: Ayar, h: Harita, gunluk: float) -> dict[str, Any] | None:
    """Kilometre taşı yoksa (MOT-HRT-1f): en çok işi olan 2–3 kategoriden durak önerir; fikir kartı varsa son durak
    "Fikirler" olur. Her durağın bitiş tahmini kendi oturum yükü / günlük hızdır. Yan etkisiz; kişiye bir kez sorulur
    (soru yalnız kilometre taşı yokken verilir)."""
    from .cizim import BOYUT_OTURUM
    from .fikir import kartlar

    if h.kilometre_bilgi():
        return None
    yuk: dict[str, list[int]] = {}
    for m in h.maddeler.values():
        if m.yaprak and m.kutu not in BITMIS and m.kutu != "-" and not havuzda(h, m):
            ad = h.kategori_adi(m.alan)
            y = yuk.setdefault(ad, [0, 0])
            y[0] += 1
            y[1] += BOYUT_OTURUM.get(m.deger("boyut") or "S", 1)
    fikirler = [k for k in kartlar(ayar) if k.durum in ("taslak", "arastiriliyor", "kanitli")]
    sirali = sorted(yuk.items(), key=lambda x: (-x[1][0], x[0]))[: 3 if not fikirler else 2]
    duraklar: list[dict[str, Any]] = [{"ad": ad, "madde": n, "oturum": o} for ad, (n, o) in sirali]
    if fikirler:
        duraklar.append({"ad": "Fikirler", "madde": len(fikirler), "oturum": len(fikirler) * BOYUT_OTURUM["M"]})
    if not duraklar:
        return None
    toplam = 0
    for d in duraklar:
        toplam += d["oturum"]
        d["bitis_gun"] = round(toplam / gunluk, 1) if gunluk else 0.0
    return {
        "duraklar": duraklar,
        "soru": "Bu duraklar kilometre taşı olsun mu? " + " → ".join(d["ad"] for d in duraklar),
        "secenek": ["evet", "hayır", "değiştir"],
    }


def _bitis(ayar: Ayar, h: Harita) -> dict[str, Any]:
    s = sayilar(h)
    t = cizim.tahmin(ayar, h)
    kms = cizim.kilometreler(ayar, h)
    acik = next(((a, b, n) for a, b, n in kms if n and b < n), None)
    return {
        "toplam": s["toplam"],
        "biten": s["biten"],
        "yuzde": (100 * s["biten"] // s["toplam"]) if s["toplam"] else 0,
        "acik_sorun": s["acik_sorun"],
        "engelli": s["engelli"],
        "tahmin": {
            "metin": f"~{cizim._hafta(t.olasi)}" if t.olasi else "bitti",
            "en_iyi_gun": round(t.en_iyi, 1),
            "olasi_gun": round(t.olasi, 1),
            "kotu_gun": round(t.kotu, 1),
            "gunluk": round(t.gunluk, 2),
            "guven": t.guven,
        },
        "kilometre": {"ad": acik[0], "biten": acik[1], "toplam": acik[2]} if acik else None,
        "kilometreler": [{"ad": a, "biten": b, "toplam": n} for a, b, n in kms],
        "kilometre_onerisi": _oneri(ayar, h, t.gunluk),
    }


def _kod(h: Harita, mid: str) -> dict[str, Any]:
    m = h.maddeler.get(mid.lower()) if mid else None
    if m is None:
        return {"id": mid or "", "kod": (mid or "").upper(), "baslik": "", "durum": None}
    return {"id": m.id, "kod": m.kod, "baslik": m.baslik, "durum": h.etkin(m)}


def _ders(yol: Path) -> dict[str, Any] | None:
    try:
        satirlar = yol.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    bolum: dict[str, list[str]] = {}
    tarih, anahtar = "", ""
    for s in satirlar:
        if s.startswith("## "):
            anahtar = s[3:].strip().lower()
            bolum[anahtar] = []
        elif s.startswith("- Tarih:"):
            tarih = s.split(":", 1)[1].strip()
        elif anahtar:
            bolum[anahtar].append(s)

    from .hafiza import sade

    turler = {t for x in satirlar if (t := sade(x)[1])}

    def al(k: str) -> str:  # P12: etiket ve kanıt eki gösterilmez; kaynak ayrı alanda
        return " ".join(sade(x)[0] for x in bolum.get(k, []) if x.strip())

    baslik = next((s[2:].strip() for s in satirlar if s.startswith("# ")), yol.stem)
    return {
        "ad": yol.stem,
        "baslik": baslik,
        "tarih": tarih,
        "kaynak": "tahmin" if "tahmin" in turler else "soylendi" if turler else "eski",
        "belirti": al("belirti"),
        "sebep": al("sebep"),
        "cozum": al("çözüm"),
    }


def sorunlar(ayar: Ayar, h: Harita, olaylar: list[dict[str, Any]]) -> dict[str, Any]:
    """Sorunlar ve yolda çıkan hatalar (MOT-HRT-1b): açık / kapanan sorunlar ve engelledikleri maddeler, dersler
    (belirti, sebep, çözüm), reddedilen kanıtlar. Yan etkisiz."""
    acik: list[dict[str, Any]] = []
    kapanan: list[dict[str, Any]] = []
    for sid, sn in sorted(h.sorunlar.items()):
        kayit = {
            "id": sid,
            "baslik": sn.baslik,
            "tur": sn.tur,
            "durum": sn.durum,
            "madde": _kod(h, sn.madde),
            "cozum": _kod(h, sn.cozum) if sn.cozum else None,
        }
        (acik if sn.durum == "acik" else kapanan).append(kayit)
    engellenen = {x["madde"]["kod"] for x in acik if x["madde"]["durum"] not in ("x", "-")}
    dersler: list[dict[str, Any]] = []
    kok = ayar.baglayici("hafiza")
    if kok is not None and kok.is_dir():
        for y in kok.glob("*.md"):
            if y.name != "00_INDEX.md" and (d := _ders(y)):
                dersler.append(d)
    dersler.sort(key=lambda d: (d["tarih"], d["ad"]), reverse=True)
    red = [x for x in olaylar if x.get("olay") == "bitti_reddi"]
    reddedilen = [
        {"zaman": x.get("zaman"), "madde": _kod(h, str(x.get("id") or "")), "neden": x.get("neden") or ""}
        for x in reversed(red[-REDDEDILEN_EN_COK:])
    ]
    return {
        "acik": acik,
        "kapanan": kapanan,
        "engellenen": sorted(engellenen),
        "dersler": dersler,
        "ders_sayi": len(dersler),
        "reddedilen": reddedilen,
        "reddedilen_sayi": len(red),
        "tekrarlar": kalip.tekrarlar(olaylar),
        "ozet": beyin.sorun_ozeti(h, olaylar),
    }


def istekler(ayar: Ayar) -> list[dict[str, str]]:
    """Panel satırı durumu (MOT-KOS-37e): `yh iste` kayıtları (tür, hedef, durum, madde). Yan etkisiz."""
    from . import istek

    return [{"id": i.id, "tur": i.tur, "hedef": i.hedef, "durum": i.durum, "madde": i.madde} for i in istek.liste(ayar)]


def karar_listesi(ayar: Ayar, h: Harita) -> list[dict[str, Any]]:
    """Kararlar (soru, cevap, bağlı madde), yeniden eskiye. Yan etkisiz."""
    sonuc = []
    for k in bilgi_kararlar(ayar):
        bagli = k.dugum.strip()
        sonuc.append(
            {
                "id": k.id,
                "soru": k.soru,
                "cevap": k.cevap,
                "kapsam": k.kapsam,
                "konu": k.konu,
                "kaynak": k.kaynak,
                "tarih": k.tarih,
                "madde": _kod(h, bagli) if bagli else None,
            }
        )
    sonuc.sort(key=lambda x: (x["tarih"], x["id"]), reverse=True)
    return sonuc


def zaman_cizelgesi(h: Harita, olaylar: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Olay günlüğünden günlere göre biten / açılan / reddedilen / iptal maddeler; en yeni gün başta. Yan etkisiz."""
    alan = {"bitti": "biten", "otomatik_bitti": "biten", "ekle": "acilan", "bitti_reddi": "reddedilen", "iptal": "iptal"}
    gunler: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for x in olaylar:
        a = alan.get(str(x.get("olay")))
        z = str(x.get("zaman") or "")[:10]
        if not a or not z or not x.get("id"):
            continue
        g = gunler.setdefault(z, {"biten": [], "acilan": [], "reddedilen": [], "iptal": []})
        kayit = _kod(h, str(x["id"]))
        if a in ("reddedilen", "iptal"):
            kayit = {**kayit, "neden": str(x.get("neden") or "")}
        if all(e["kod"] != kayit["kod"] for e in g[a]):
            g[a].append(kayit)
    return [{"gun": d, **gunler[d]} for d in sorted(gunler, reverse=True)[:GUN_EN_COK]]


def _saglik(olaylar: list[dict[str, Any]]) -> dict[str, Any]:
    """Son başarılı test / lint / tip: `yh bitti` doğrulama kaydından (Tarif ile aynı eşleme); yan etkisiz."""
    from .katman import EYLEM_ESLEME
    from .metin import sade

    sonuc: dict[str, Any] = {}
    for k in olaylar:
        if k.get("olay") != "bitti":
            continue
        for komut in k.get("komutlar") or []:
            ad = next((e for d, e in EYLEM_ESLEME if re.search(d, sade(komut))), "dogrulama")
            if ad not in ("test", "lint", "tip"):
                continue
            sayi = next((x.get("sayi") for x in k.get("sonuclar") or [] if x.get("komut") == komut), None)
            sonuc[ad] = {"komut": komut, "son": str(k.get("zaman", "")), "sayi": sayi}
    return sonuc


def kosu_dugmeleri(ayar: Ayar, c: dict[str, Any], canli: bool) -> list[dict[str, Any]]:
    """Koşu sonu dört düğme (MOT-HRT-34a, F-0026): her biri {ad, etiket, acik, neden}; kapalıysa neden düz Türkçe.
    Salt okur: git'e yazmaz, ağa çıkmaz. Basış işi MOT-HRT-34b'de (eklenti onay penceresi)."""
    from . import birlestir

    def g(*a: str) -> tuple[int, str]:
        rc, cikti, _ = birlestir._g(ayar, *a)
        return rc, cikti

    def d(ad: str, etiket: str, neden: str = "") -> dict[str, Any]:
        return {"ad": ad, "etiket": etiket, "acik": not neden, "neden": neden}

    if g("rev-parse", "--git-dir")[0] != 0:
        n = "Bu klasör git deposu değil."
        return [d("commit", "Commit et", n), d("birlestir", "Ana dala birleştir", n),
                d("push", "Push et", n), d("depo", "Özel depo aç", n)]
    kos_n = "Koşu sürüyor, bitince dene." if canli else ""
    sayi = int(c.get("sayi") or 0)
    commit = kos_n or ("" if sayi else "Commit'lenecek değişiklik yok.")
    bd = birlestir.sina(ayar)
    if bd.neden:
        bn = bd.neden[:1].upper() + bd.neden[1:] + ("" if bd.neden.endswith(".") else ".")
    elif bd.cakisma:
        bn = f"Çakışma var ({len(bd.cakisma)} dosya): birleştirilemez, önce çöz."
    else:
        bn = ""
    from . import push

    uzak = push.uzak_sec(ayar)
    if canli:
        pn = kos_n
    else:  # MOT-HRT-33d: aynı kapı `yh push` ile; neden tek yerde
        pd = push.sina(ayar)
        pn = pd.neden[:1].upper() + pd.neden[1:] + ("" if not pd.neden or pd.neden.endswith(".") else ".")
    depo = kos_n or (f"Uzak depo zaten var ({uzak})." if uzak else "")
    return [d("commit", "Commit et", commit), d("birlestir", "Ana dala birleştir", kos_n or bn), d("push", "Push et", pn),
            d("depo", "Özel depo aç", depo)]


def kosu_sonu(h: Harita, ozet: dict[str, Any], kisiden: dict[str, Any]) -> dict[str, Any]:
    """Koşu sonu paneli (MOT-KOS-49a, MOT-KOS-57): önce `kos.sonu_ozeti` satırları aynen (rapor ve durum çıktısıyla aynı
    satırlar), sonra yalnız panelin eklediği kalıcı satırlar: haritadaki açık sorunlar ve kişiyi bekleyen sorular. Her satır
    düz Türkçe tek cümle, `kod` doluysa tık o işin notunu açar. Yan etkisiz."""
    satirlar: list[dict[str, Any]] = [dict(s) for s in ozet.get("satirlar") or []]

    def ekle(tur: str, metin: str, ne: str, kod: str | None = None) -> None:
        satirlar.append({"tur": tur, "metin": metin, "ne_yapmali": ne, "kod": kod})

    for _sid, sn in sorted(h.sorunlar.items()):
        if sn.durum == "acik":
            m = h.maddeler.get(sn.madde.lower()) if sn.madde else None
            ekle("acik_sorun", f"Açık sorun: {sn.baslik}", "Sorunu çöz ya da kapat.", m.kod if m else None)
    for q in kisiden.get("sorular") or []:
        soru = str(q.get("soru") or q.get("baslik") or "")[:80]
        ekle("bekleyen_soru", f"Cevabını bekleyen soru: {soru}", "Panelde cevapla.", q.get("kod"))
    return {"sayi": len(satirlar), "satirlar": satirlar, "dugmeler": []}


def pano(ayar: Ayar, h: Harita, otomatik: bool = False) -> dict[str, Any]:
    """Panonun bütün verisi; dosyaya, imlece, olay günlüğüne dokunmaz."""
    olaylar = olay.oku(ayar.durum_dizini)
    degisen = git.commitlenmemis(ayar.kok)
    son_m, son, sahibi = beyin.son_is(h, olaylar, degisen)
    m = imlec(h, otomatik)
    cm = _commitlenmemis(ayar, h, degisen, sahibi)
    ki = _kisiden(h, otomatik, ayar)
    su = _surucu(ayar, olaylar)
    from . import kos  # döngüsel içe aktarmayı önler

    ks = kosu_sonu(h, kos.sonu_ozeti(ayar, h=h), ki)
    ks["dugmeler"] = kosu_dugmeleri(ayar, cm, bool(su.get("canli")))
    return {
        "kaldigimiz_yer": _kaldik(h, son_m, son, otomatik),
        "simdi": {**_madde(h, m), "yapiliyor": m.kutu == "/"} if m else None,
        "son_devir": _son_devir(ayar, olaylar, h, otomatik),
        "commitlenmemis": cm,
        "kosu_sonu": ks,
        "siradaki": [_madde(h, x) for x in sirala(h, otomatik) if x.kutu != "/"][:SIRADAKI],
        "kisiden": ki,
        "bitis": _bitis(ayar, h),
        "surucu": su,
    }


def _son_cikis(olaylar: list[dict[str, Any]] | None) -> dict[str, str] | None:
    """Son koşunun çıkışı (MOT-HRT-28c): kokpit canlı bandı koşu durunca neden durduğunu yazar."""
    for o in reversed(olaylar or []):
        if o.get("olay") == "kos_sur_bitti":
            return {"zaman": str(o.get("zaman", "")), "neden": str(o.get("neden", ""))}
    return None


def _surucu(ayar: Ayar, olaylar: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Gece sürücüsü (MOT-KOS-32d): canlı mı, hangi maddede, kuyrukta kaç yazı bekliyor / uygulanamadı. Yan etkisiz."""
    from . import kos, kuyruk  # geç içe aktarma: kos ağır

    v = kos.canli_oku(ayar)
    m = v.get("madde")
    canli = isinstance(v.get("surucu"), dict) and kos.canli_bayat(ayar) is None
    su = v.get("surucu")
    son = ""
    if canli and isinstance(su, dict) and su.get("arac"):
        son = str(su["arac"]) + (f" {su['ayrinti']}" if su.get("ayrinti") else "")
    return {
        "canli": canli,
        "kip": str(su.get("kip", "")) if canli and isinstance(su, dict) else "",
        "son_cikis": _son_cikis(olaylar),
        "madde": str(m.get("kod", "")) if canli and isinstance(m, dict) else "",
        "adim": int(m.get("adim") or 0) if canli and isinstance(m, dict) else 0,
        "son": son,
        **kuyruk.sayilar(ayar),
    }


def ayrinti(ayar: Ayar, h: Harita, kararlar: list[dict[str, Any]], dersler: list[dict[str, Any]]) -> dict[str, Any]:
    """Madde başına ayrıntı (MOT-HRT-1d): kabul, kanıt, bağımlılık, bağlı karar / sorun / ders. Boş alan yazılmaz
    (veri küçük kalır); hiçbir şey olmayan madde listede yer almaz. Yan etkisiz."""
    kar: dict[str, list[str]] = {}
    for k in kararlar:
        if k["madde"]:
            kar.setdefault(k["madde"]["id"], []).append(k["id"])
    sor: dict[str, list[str]] = {}
    for sid, sn in sorted(h.sorunlar.items()):
        sor.setdefault(sn.madde.lower(), []).append(sid)
    der: dict[str, list[str]] = {}
    for d in dersler:
        metin = " ".join(str(d.get(a) or "") for a in ("baslik", "belirti", "sebep", "cozum")).lower()
        for mid in set(KOD_DESEN.findall(metin)):
            if mid in h.maddeler:
                der.setdefault(mid, []).append(d["ad"])
    sonuc: dict[str, Any] = {}
    for mid, m in h.maddeler.items():
        a: dict[str, Any] = {}
        for ad in ("kabul", "kanit", "onay"):
            if v := m.deger(ad):
                a[ad] = v[:AYRINTI_METIN]
        if m.bagimli:
            a["bagimli"] = list(m.bagimli)
        for ad, kaynak in (("kararlar", kar), ("sorunlar", sor), ("dersler", der)):
            if kaynak.get(mid):
                a[ad] = kaynak[mid]
        if a:
            sonuc[m.kod] = a
    return sonuc


def veri(ayar: Ayar, h: Harita, otomatik: bool = False) -> dict[str, Any]:
    from . import ekip_gorunum

    # Ekip kipi: öteki makinede bitmiş (origin/<ana> ya da bekleyen ekip dalı) maddeler panelde de bitmiş görünür;
    # iki makinenin paneli aynı sayıyı gösterir. Kaplama yalnız bu veri üretilirken geçerli, notlara yazılmaz.
    kap = ekip_gorunum.kaplama(ayar, h)
    with ekip_gorunum.uygula(h, kap):
        # Harita bu çağrıda değişmez: kilometre bilgisi (her sıra / kapı sorgusunda baştan hesaplanır) bir kez hesaplanır.
        bilgi = h.kilometre_bilgi()
        h.kilometre_bilgi = lambda: bilgi  # type: ignore[method-assign]
        try:
            return _veri(ayar, h, otomatik, kap)
        finally:
            del h.kilometre_bilgi


def _canli_kod(ayar: Ayar | None) -> str:
    """Kos canlı dosyasında yürüyen maddenin kodu; dosya yok / bozuksa boş."""
    if ayar is None:
        return ""
    from . import kos  # geç içe aktarma: kos ağır, yalnız burada gerekir

    m = kos.canli_oku(ayar).get("madde")
    return str(m.get("kod", "")) if isinstance(m, dict) else ""


def yol_listesi(h: Harita, ayar: Ayar | None = None) -> list[dict[str, Any]]:
    """Yol çizimi (MOT-HRT-2b, 6): dosya sırasıyla düz madde listesi; `ust` üst maddenin kodu (yoksa boş),
    `alan` yan dal, `ana` ana dal, `sade` düz etiket. Ağaç tarafta kurulur; veri küçük kalır.
    `yarim` (MOT-HRT-12): `[/]` madde kos canlı maddesi değilse yarım kalmıştır (üzerinde çalışan yok)."""
    canli = _canli_kod(ayar)
    return [
        {
            "kod": m.kod,
            "baslik": m.baslik,
            "durum": h.etkin(m),
            "ust": m.ust.kod if m.ust else "",
            "alan": m.alan.baslik,
            "ana": h.kategori_adi(m.alan),  # metro: ana dal (MOT-HRT-6)
            "sade": (m.deger("sade") or "").strip(),  # düz Türkçe etiket; boşsa tarafta başlık temizlenir
            "yarim": m.kutu == "/" and m.kod != canli,
        }
        for m in h.maddeler.values()
    ]


RENK_ADLARI = (
    ("tamam", "Tamamlanan"),
    ("devam", "Devam eden"),
    ("yarim", "Yarım kalan"),
    ("sirada", "Sırada"),
    ("soru", "Soru bekleyen"),
    ("engelli", "Engelli"),
)
YEDI_GUN = 7
SON_KARAR = 5


def _renkler(h: Harita, canli: str) -> list[dict[str, Any]]:
    """Renk anahtarı (MOT-HRT-13a): altı durum, kelimesi ve yaprak madde sayısı. Havuzdaki / iptal maddeler sayılmaz."""
    sayi = dict.fromkeys((a for a, _ in RENK_ADLARI), 0)
    for m in h.maddeler.values():
        if not m.yaprak or havuzda(h, m) or m.kutu == "-":
            continue
        if m.kutu == "x":
            sayi["tamam"] += 1
        elif canli and m.kod == canli:  # yürüyen madde (eşte yürüyorsa bu ağaçta hâlâ `[ ]` olabilir)
            sayi["devam"] += 1
        elif m.kutu == "/":
            sayi["yarim"] += 1
        elif m.kutu == "?":
            sayi["soru"] += 1
        elif m.kutu == "!":
            sayi["engelli"] += 1
        else:
            sayi["sirada"] += 1
    return [{"kod": a, "ad": ad, "sayi": sayi[a]} for a, ad in RENK_ADLARI]


def _dallar(h: Harita) -> list[dict[str, Any]]:
    """Dal seçicisi: ana dal başına yaprak madde toplamı ve biteni (dosya sırasıyla)."""
    sonuc: dict[str, dict[str, int]] = {}
    for m in h.maddeler.values():
        if not m.yaprak or havuzda(h, m) or m.kutu == "-":
            continue
        d = sonuc.setdefault(h.kategori_adi(m.alan), {"toplam": 0, "biten": 0})
        d["toplam"] += 1
        d["biten"] += m.kutu == "x"
    evre = {k.ad: k.evre for k in h.ayar.kategoriler if k.evre}
    return [{"ad": ad, **d, **({"evre": evre[ad]} if ad in evre else {})} for ad, d in sonuc.items()]


def serit(ayar: Ayar, h: Harita, surucu: dict[str, Any], kap: dict[str, str] | None = None) -> dict[str, Any]:
    """Üst şerit: git dalı, dal seçicisi, renk anahtarı, gece sürücüsü hapı (canlı / durdu + yürüyen madde).
    Ekip kipinde bu makinede koşu yoksa koşusu süren eşin koşusu gösterilir (`makine` ile); iki panel aynı hapı görür."""
    from . import ekip_gorunum

    makineler = _is_makineleri(ayar)
    ekip_v = _ekip(ayar)
    su = {k: surucu.get(k) for k in ("canli", "kip", "madde", "adim", "son")}
    if not su["canli"] and (es := ekip_gorunum.es_kosu(ayar)):
        su = {"canli": True, "kip": es["kip"], "madde": es["madde"], "adim": es["adim"], "son": "", "makine": es["makine"]}
    if ekip_v and kap:
        ekip_v["ortak"] = ekip_gorunum.ozet(kap)
    return {
        "dal": git.dal(ayar.kok),
        "dallar": _dallar(h),
        "renkler": _renkler(h, su.get("madde") or ""),
        "surucu": su,
        **({"makineler": makineler} if makineler and not ekip_v else {}),
        **({"ekip": ekip_v} if ekip_v else {}),
    }


def _ekip(ayar: Ayar) -> dict[str, Any]:
    """Ekip kipi (K-0323): bu makine (anlık ölçüm, uzakla commit farkı) ve eşleri (nabız önbelleğinden, ağa çıkmaz).
    Kip kapalıysa boş."""
    from . import ekip, ekip_kos, ekip_uzak

    r = ekip_kos.rol(ayar.kok)
    if not r:
        return {}
    return {
        "rol": r, "makine": ekip.makine_adi(ayar.kok), "esler": list(ekip_uzak.esler(ayar.kok, ayar.harita).values()),
        "olcum": olcum_al(), **_uzak_fark(ayar),
    }


def _uzak_fark(ayar: Ayar) -> dict[str, int | None]:
    """Uzak dalla commit farkı (son `fetch`e göre; ağa çıkmaz, uzak dal yoksa None)."""
    fark = (git._git(ayar.kok, "rev-list", "--left-right", "--count", "@{upstream}...HEAD") or "").split()
    return {
        "geride": int(fark[0]) if len(fark) == 2 else None,
        "ileride": int(fark[1]) if len(fark) == 2 else None,
    }


def _is_makineleri(ayar: Ayar) -> list[str]:
    """"Ajan başlat" makine seçimi (MOT-KOS-105a): iş alabilen (`cikti` klasörlü) açık makine adları; ayar bozuksa boş."""
    try:
        return [ad for ad, m in makine.yukle(ayar.ham).items() if m.cikti]
    except (YhHata, OSError):
        return []


def yedi_gun(zaman: list[dict[str, Any]], bugun: date | None = None) -> list[dict[str, Any]]:
    """Son 7 gün (bugün dahil, eskiden yeniye): gün başına biten / açılan / reddedilen sayısı; olmayan gün 0."""
    bugun = bugun or date.today()
    gunluk = {g["gun"]: g for g in zaman}
    sonuc = []
    for i in range(YEDI_GUN - 1, -1, -1):
        gun = (bugun - timedelta(days=i)).isoformat()
        g = gunluk.get(gun, {})
        sonuc.append({"gun": gun, **{a: len(g.get(a, [])) for a in ("biten", "acilan", "reddedilen")}})
    return sonuc


def _gece_ozeti(satirlar: list[str], dal: str, commit: int | None) -> list[str]:
    """Ham rapor satırlarından iki düz satır: sayılar + dal / commit. Başlık (#) ve madde (- ) satırı sızmaz."""

    def say(ad: str) -> int:
        for x in satirlar:
            m = re.match(rf"^- {ad}(?: \((\d+)\))?:\s*(.*)$", x)
            if m:
                if m.group(1):
                    return int(m.group(1))
                return len([y for y in m.group(2).split(",") if y.strip() and y.strip() != "-"])
        return 0

    soru = next((int(m.group(1)) for x in satirlar if (m := re.match(r"^Bekleyen soru:\s*(\d+)", x))), 0)
    ilk = f"Bu gece: {say('Biten')} bitti · {say('Kapanmayan')} kapanmadı · {soru} soru"
    ikinci = f"Dal: {dal}" if dal else ""
    if commit:
        ikinci += (" · " if ikinci else "") + f"{commit} commit"
    return [ilk] + ([ikinci] if ikinci else [])


def _gece_raporu(ayar: Ayar) -> dict[str, Any]:
    from . import kos  # geç içe aktarma: kos ağır

    yol = kos.rapor_yolu(ayar)
    try:
        satirlar = [x.strip() for x in yol.read_text(encoding="utf-8").splitlines() if x.strip()]
        zaman = datetime.fromtimestamp(yol.stat().st_mtime).astimezone().isoformat(timespec="seconds")
    except OSError:
        return {"var": False, "zaman": "", "ozet": []}
    sayi = git._git(ayar.kok, "rev-list", "--count", "main..HEAD")
    commit = int(sayi.strip()) if sayi and sayi.strip().isdigit() else None
    return {"var": True, "zaman": zaman, "ozet": _gece_ozeti(satirlar, git.dal(ayar.kok), commit)}


def _limit_halkalari(ayar: Ayar, simdi: float) -> list[dict[str, Any]]:
    """Hesap başına 5 saat / hafta kullanım yüzdesi, sıfırlanma zamanı ve bayatlık (kos.limit_satirlari ile aynı kaynak)."""
    from . import kos  # geç içe aktarma: kos ağır

    tum, okundu = kos._limit_dosyasi(ayar), kos._limit_okundu(ayar)
    sonuc = []
    for hesap in sorted(tum):
        kayit: dict[str, Any] = {"hesap": hesap}
        for ad, anahtar in (("bes_saat", "five_hour"), ("hafta", "seven_day")):
            d = tum[hesap].get(anahtar)
            u = d.get("utilization") if isinstance(d, dict) else None
            if isinstance(d, dict) and isinstance(u, (int, float)):
                s = d.get("resetsAt")
                kayit[ad] = {
                    "yuzde": round(float(u)),
                    "sifirlanma": float(s) if isinstance(s, (int, float)) else None,
                }
        if len(kayit) == 1:
            continue
        o = okundu.get(hesap)
        kayit["bayat"] = o is None or simdi - o > kos.BAYAT_SURESI
        sonuc.append(kayit)
    return sonuc


def _kurulum_uyarilari(ayar: Ayar) -> list[str]:
    from . import kos

    try:
        return kos.kurulum_uyarilari(ayar)
    except Exception:  # kokpit kurulum denetimi yüzünden açılmaz olmasın
        return []


def _hesaplar(ayar: Ayar, limitler: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """MOT-HRT-36b: hesap başına etiket, 5 saat / hafta (yüzde + sıfırlanma), bayatlık, kurulu mu, şu anki mi.
    Kaynak: `[kos] hesaplar` dizinleri + limit kaydındaki hesaplar. Hata kokpiti düşürmez."""
    from . import kos

    try:
        uygun, _ = kos.hesap_dizinleri(ayar)
        simdiki = kos.hesap_etiketi()
        depo = Path(__file__).resolve().parents[2]
        kurulum = (depo / "kur_kullanici.py").is_file()
        dizin = {kos._etiket(d.name): d for d in uygun}
        sonuc: list[dict[str, Any]] = []
        for etiket in dict.fromkeys([*dizin, *(str(x["hesap"]) for x in limitler)]):
            lim = next((x for x in limitler if x["hesap"] == etiket), {})
            kayit: dict[str, Any] = {
                "etiket": etiket,
                "bes_saat": lim.get("bes_saat"),
                "hafta": lim.get("hafta"),
                "bayat": bool(lim.get("bayat", True)),
                "kurulu": None,
                "simdiki": etiket == simdiki,
            }
            if etiket in dizin and kurulum:
                sys.path.insert(0, str(depo))
                try:
                    import kur_kullanici

                    kayit["kurulu"] = not kur_kullanici.hesap_uyarilari(depo, [dizin[etiket]])
                finally:
                    sys.path.remove(str(depo))
            sonuc.append(kayit)
        return sonuc
    except Exception:
        return []


def alt_serit(ayar: Ayar, kararlar: list[dict[str, Any]], zaman: list[dict[str, Any]]) -> dict[str, Any]:
    """Alt şerit: 7 günlük özet, son kararlar, gece raporu özeti, iki hesabın limit halkaları."""
    limitler = _limit_halkalari(ayar, time.time())
    return {
        "yedi_gun": yedi_gun(zaman),
        "son_kararlar": [
            {**{k: x[k] for k in ("id", "soru", "cevap", "tarih")}, "durum": "Kabul" if str(x["cevap"]).strip() else "Beklemede",
             "madde": (x.get("madde") or {}).get("kod", "")}
            for x in kararlar[:SON_KARAR]
        ],
        "gece_raporu": _gece_raporu(ayar),
        "limitler": limitler,
        "hesaplar": _hesaplar(ayar, limitler),
        "kurulum_uyarilari": _kurulum_uyarilari(ayar),
    }


def durum_cubugu(p: dict[str, Any], su: dict[str, Any] | None = None) -> dict[str, Any]:
    """VS Code durum çubuğu satırı: yüzde, yürüyen madde (ekipte eşinki de), bekleyen soru sayısı (+ hazır metin)."""
    yuzde, madde, soru = p["bitis"]["yuzde"], (su or p["surucu"])["madde"], p["kisiden"]["sayi"]
    parca = [f"%{yuzde}"]
    if madde:
        parca.append(madde)
    if soru:
        parca.append(f"{soru} soru")
    return {"yuzde": yuzde, "madde": madde, "soru": soru, "metin": " · ".join(parca)}


def motorlar(ayar: Ayar) -> list[dict[str, Any]]:
    """Salt okunur MOTORLAR bölümü (F-0062, MOT-PRJ-3a): sürücü ayarındaki her motor için tek özet (%, yarım, sıradaki,
    soru) ve motorun Roadmap'ine yol. Motor haritası salt okunur yüklenir; kopya madde yok, hiçbir motora yazılmaz.
    Motor ayarı bozuksa liste boş değil, tek hata kaydı döner (sürücünün haritası yine üretilir)."""
    from . import proje
    from .ayar import yukle

    try:
        ozet = proje.liste(ayar)
    except YhHata as e:
        return [{"ad": "motor ayarı", "kurulu": False, "hata": str(e)}]
    for d in ozet:
        if d.get("kurulu"):
            try:
                d["harita"] = str(yukle(Path(d["kok"])).harita / "Roadmap.md")
            except (OSError, YhHata, ValueError):
                d["harita"] = ""
    return ozet


def araclar(ayar: Ayar, ev: Path | None = None) -> list[dict[str, str]]:
    """Skills / MCP / Hooks sekmesi (EKO-KPT-7a): kurulu kalemler. Kanca komutu yazılmaz (gizli değer taşıyabilir),
    yalnız olay adı; dosya yolu yalnız depo içindeyse verilir. `ev`: kullanıcı ev dizini (boşsa gerçek ev)."""
    sonuc = []
    for k in arac_envanter.envanter(ayar.kok, ev):
        yol = k.kaynak.relative_to(ayar.kok).as_posix() if k.kaynak.is_relative_to(ayar.kok) and k.kapsam == "proje" else ""
        olay_adi = k.ayrinti.split(":", 1)[0] if k.tur == "kanca" else ""
        sonuc.append({"tur": k.tur, "ad": k.ad, "kapsam": k.kapsam, "olay": olay_adi, "yol": yol})
    return sonuc


def modeller(ayar: Ayar) -> dict[str, Any]:
    """Modeller sekmesi: kademeler (ucuzdan pahalıya), görünen model adı, varsayılan ve büyük iş kademesi."""
    k = ayar.kademe
    return {
        "kademeler": [
            {"kademe": x, "model": k.ad(x.rsplit("-", 1)[0]), "efor": x.rsplit("-", 1)[1]} for x in k.sira
        ],
        "varsayilan": k.varsayilan,
        "buyuk": k.buyuk,
    }


def ayarlar(ayar: Ayar) -> list[dict[str, str]]:
    """Ayarlar sekmesi: seçilmiş alanlar. Ham ayar dosyası verilmez (adres, anahtar sızmasın)."""
    def yaz_(x: Any) -> str:
        return ", ".join(str(i) for i in x) if isinstance(x, list) else str(x or "")

    kos = ayar.ham.get("kos", {})
    genel = kos.get("yalniz")
    tablolar = kos.get("makine")
    ozel = {a: v for a, v in tablolar.items() if isinstance(v, dict)} if isinstance(tablolar, dict) else {}
    # Makine tablosundaki `yalniz` genelin yerine geçer (sira.kapsam); tabloda yoksa genel geçerli.
    dallar = [("Koşunun aldığı dallar" + (" (öteki makineler)" if ozel else ""), yaz_(genel) or "hepsi")]
    for ad, v in sorted(ozel.items()):
        deger = yaz_(v.get("yalniz", genel)) or "hepsi"
        if v.get("bosta_hepsi") is True and deger != "hepsi":
            deger += " (boş kalınca hepsi)"
        dallar.append((f"Koşunun aldığı dallar ({ad})", deger))

    satirlar = (
        ("Proje", ayar.ad),
        ("Otonomi profili", ayar.profil or "olağan"),
        ("Vekil", "açık" if ayar.vekil else "kapalı"),
        *dallar,
        ("Git sağlayıcı", yaz_(ayar.ham.get("git", {}).get("saglayici")) or "ayarlı değil"),
        ("Korunan yollar", yaz_(ayar.korunan) or "yok"),
        ("Her zaman sorulur", yaz_(ayar.her_zaman_sor) or "yok"),
        ("Kişi gereken dallar", yaz_(ayar.kisi_gereken) or "yok"),
        ("Bitti komutu zaman aşımı", f"{ayar.zaman_asimi} sn"),
    )
    return [{"ad": a, "deger": d} for a, d in satirlar]


def _veri(ayar: Ayar, h: Harita, otomatik: bool, kap: dict[str, str] | None = None) -> dict[str, Any]:
    olaylar = olay.oku(ayar.durum_dizini)
    sor = sorunlar(ayar, h, olaylar)
    kar = karar_listesi(ayar, h)
    p = pano(ayar, h, otomatik)
    zaman = zaman_cizelgesi(h, olaylar)
    s = serit(ayar, h, p["surucu"], kap or {})
    return {
        "bicim": VERI_BICIMI,
        "proje": ayar.ad,
        "uretildi": olay.simdi(),
        "pano": p,
        "serit": s,
        "alt_serit": alt_serit(ayar, kar, zaman),
        "durum_cubugu": durum_cubugu(p, s["surucu"]),
        "yol": yol_listesi(h, ayar),
        "saglik": _saglik(olaylar),
        "sorunlar": sor,
        "istekler": istekler(ayar),
        "toplama": toplama.panel(ayar),
        "kararlar": kar,
        "zaman": zaman,
        "ayrinti": ayrinti(ayar, h, kar, sor["dersler"]),
        "komutlar": komutlar.komutlar(bool(h.maddeler), int(p["kisiden"].get("sayi") or 0), bool(p["surucu"].get("canli"))),
        "motorlar": motorlar(ayar),
        "araclar": araclar(ayar),
        "modeller": modeller(ayar),
        "ayarlar": ayarlar(ayar),
    }


def yaz(ayar: Ayar, h: Harita, otomatik: bool = False) -> Path | None:
    """`_durum/harita.json`'u yeniler (geçici dosya + yer değiştirme: izleyen panel yarım dosya okumaz).
    Okuma kipinde yazmaz, None döner."""
    if ayar.salt_okuma:
        return None
    hedef = yol(ayar)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    gecici = hedef.with_name(hedef.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri(ayar, h, otomatik), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    try:
        os.replace(gecici, hedef)
    finally:
        with contextlib.suppress(OSError):
            gecici.unlink()
    return hedef


def _cpu_sayac() -> tuple[int, int] | None:
    """(boşta, toplam) işlemci sayacı; okunamazsa None."""
    if sys.platform == "win32":
        import ctypes

        bos, cekirdek, kullanici = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
        if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(bos), ctypes.byref(cekirdek), ctypes.byref(kullanici)):
            return None
        return bos.value, cekirdek.value + kullanici.value  # çekirdek süresi boşta süresini içerir
    try:
        d = [int(x) for x in Path("/proc/stat").read_text(encoding="ascii").splitlines()[0].split()[1:9]]
    except (OSError, ValueError, IndexError):
        return None
    return sum(d[3:5]), sum(d)


def _cpu_yuzde() -> int | None:
    once = _cpu_sayac()
    time.sleep(CPU_ORNEK_SN)
    sonra = _cpu_sayac()
    if once is None or sonra is None or sonra[1] <= once[1]:
        return None
    return max(0, min(100, round(100 * (1 - (sonra[0] - once[0]) / (sonra[1] - once[1])))))


def _ram() -> dict[str, int] | None:
    """Bellek (MB): toplam ve kullanılan; okunamazsa None."""
    if sys.platform == "win32":
        import ctypes

        class Durum(ctypes.Structure):
            _fields_ = [("boy", ctypes.c_ulong), ("yuk", ctypes.c_ulong)] + [
                (ad, ctypes.c_ulonglong) for ad in ("toplam", "bos", "t_takas", "b_takas", "t_sanal", "b_sanal", "ek")
            ]

        d = Durum()
        d.boy = ctypes.sizeof(d)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(d)):
            return None
        toplam, bos = int(d.toplam), int(d.bos)
    else:
        try:
            satirlar = Path("/proc/meminfo").read_text(encoding="ascii").splitlines()
            kb = {s.split(":")[0]: int(s.split()[1]) for s in satirlar}
            toplam, bos = kb["MemTotal"] * 1024, kb["MemAvailable"] * 1024
        except (OSError, ValueError, KeyError, IndexError):
            return None
    return {"toplam_mb": toplam >> 20, "kullanilan_mb": (toplam - bos) >> 20}


def _gpu() -> list[dict[str, Any]]:
    """Ekran kartları (`nvidia-smi`); araç yoksa ya da yanıt vermezse boş."""
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if r.returncode != 0:
        return []

    def say(x: str) -> int | None:
        return int(x) if x.isdigit() else None  # "[N/A]" olabilir

    sonuc = []
    for satir in r.stdout.splitlines():
        p = [x.strip() for x in satir.split(",")]
        if len(p) == 4:
            sonuc.append({"ad": p[0], "yuzde": say(p[1]), "kullanilan_mb": say(p[2]), "toplam_mb": say(p[3])})
    return sonuc


def olcum_al() -> dict[str, Any]:
    """Bu makinenin anlık CPU / GPU / RAM ölçümü; ölçülemeyen alan None (GPU: boş liste), sayı uydurulmaz."""
    return {"cpu_yuzde": _cpu_yuzde(), "ram": _ram(), "gpu": _gpu()}


def _eko_proje(ayar: Ayar, h: Harita) -> dict[str, Any]:
    return {"ad": ayar.ad, "kok": str(ayar.kok), "ilerleme": sayilar(h), "motorlar": motorlar(ayar)}


def _eko_makine(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """Bu makine (anlık ölçüm) ve eşleri (nabız önbelleğinden, ağa çıkmaz; nabızda ölçüm yoksa None)."""
    from . import ekip, ekip_uzak

    return {
        "bu": {"makine": ekip.makine_adi(ayar.kok), "olcum": olcum_al(), "surucu": _surucu(ayar)},
        "esler": [{**e, "olcum": e.get("olcum")} for e in ekip_uzak.esler(ayar.kok, ayar.harita).values()],
    }


def _eko_grafik(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """Madde ağı: düğümler, `ust` (parça) ve `bagimli` (önce o biter) kenarları."""
    dugumler, kenarlar = [], []
    for m in h.maddeler.values():
        dugumler.append({"id": m.id, "kod": m.kod, "baslik": m.baslik, "alan": m.alan.kod, "bitti": m.kutu in BITMIS})
        if m.ust is not None:
            kenarlar.append({"kaynak": m.ust.id, "hedef": m.id, "tur": "ust"})
        kenarlar += [{"kaynak": b, "hedef": m.id, "tur": "bagimli"} for b in m.bagimli if b in h.maddeler]
    return {"dugumler": dugumler, "kenarlar": kenarlar}


def _eko_dosya(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """Açık işlerin dosyaları ve commit'lenmemiş dosyalar; `tam` yol tek tıkla açmak içindir."""
    sahip: dict[str, list[str]] = {}
    for m in h.maddeler.values():
        if m.kutu not in BITMIS:
            for d in (x.strip() for v in m.alanlar.get("dosyalar", []) for x in v.split(",")):
                if d:
                    sahip.setdefault(d, []).append(m.kod)
    degisen = set(git.commitlenmemis(ayar.kok))
    hepsi = sorted(degisen) + sorted(set(sahip) - degisen)
    return {
        "sayi": len(hepsi),
        "liste": [
            {"yol": d, "tam": str(ayar.kok / d), "var": (ayar.kok / d).exists(), "degisti": d in degisen,
             "maddeler": sahip.get(d, [])}
            for d in hepsi[:EKO_DOSYA_EN_COK]
        ],
    }


def _katalog_ciktilari(ayar: Ayar) -> tuple[int, list[dict[str, Any]], str | None]:
    """`[baglayicilar] katalog` (VAREZ R-104 `katalog.db`) içindeki ajanlı dosyalar; salt okunur, geçici / çöp hariç.

    Yollar veri köküne (katalog klasörünün üstü) görelidir; kök dışına çıkan satır atlanır. Ayar yoksa durum None.
    """
    db = ayar.baglayici("katalog")
    if db is None:
        return 0, [], None
    if not db.is_file():
        return 0, [], "yok"
    kosul = "FROM dosya WHERE ajan <> '' AND katman NOT IN ('gecici', 'cop')"
    try:
        db = db.resolve()
        with contextlib.closing(sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)) as bag:
            sayi = bag.execute(f"SELECT count(*) {kosul}").fetchone()[0]
            satirlar = bag.execute(
                f"SELECT yol, boyut, proje, ajan, tur, tarih {kosul} ORDER BY tarih DESC LIMIT ?", (EKO_DOSYA_EN_COK,)
            ).fetchall()
    except (OSError, sqlite3.Error):
        return 0, [], "okunamadı"
    kok = db.parent.parent
    liste = []
    for yol, boy, proje, ajan, tur, tarih in satirlar:
        goreli = Path(str(yol))
        if goreli.anchor or ".." in goreli.parts:
            continue
        tam = kok / goreli
        liste.append({"ad": goreli.as_posix(), "tam": str(tam), "boy": boy, "degisim": str(tarih), "var": tam.is_file(),
                      "kaynak": "katalog", "ajan": str(ajan), "proje": str(proje), "tur": str(tur)})
    return sayi, liste, "okundu"


def _eko_cikti(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """Ajan çıktıları: katalog dosyaları ve koşu kayıtları (`_durum` altı); en yeni önce, içerik okunmaz."""
    kok = ayar.durum_dizini
    bulunan: list[tuple[float, int, Path]] = []
    for desen in ("*.md", "*.log", "Harita.html", "ara/*", "ekran/*"):
        for y in kok.glob(desen):
            with contextlib.suppress(OSError):
                st = y.stat()
                if y.is_file():
                    bulunan.append((st.st_mtime, st.st_size, y))
    bulunan.sort(key=lambda b: b[0], reverse=True)
    kosu = [
        {"ad": y.relative_to(kok).as_posix(), "tam": str(y), "boy": boy,
         "degisim": datetime.fromtimestamp(zaman).astimezone().isoformat(timespec="seconds"), "var": True,
         "kaynak": "kosu", "ajan": "", "proje": ayar.ad, "tur": ""}
        for zaman, boy, y in bulunan[:EKO_DOSYA_EN_COK]
    ]
    # İki kaynak ayrı sınırlanır: taze koşu kayıtları katalog dosyalarını listeden itmesin.
    sayi, katalog, durum = _katalog_ciktilari(ayar)
    return {"sayi": len(bulunan) + sayi, "katalog": durum, "liste": katalog + kosu}


def _eko_git(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """Dal, son commit, commit'lenmemişler, uzakla fark (son `fetch`e göre; ağa çıkmaz, uzak dal yoksa None)."""
    degisen = git.commitlenmemis(ayar.kok)
    return {
        "dal": git.dal(ayar.kok),
        "son_commit": git.son_commit(ayar.kok),
        "commitlenmemis": {"sayi": len(degisen), "liste": degisen[:EKO_DOSYA_EN_COK]},
        **_uzak_fark(ayar),
    }


EKO_BOLUMLER = {
    "proje": _eko_proje, "makine": _eko_makine, "grafik": _eko_grafik,
    "dosya": _eko_dosya, "cikti": _eko_cikti, "git": _eko_git,
}


def eko_veri(ayar: Ayar, h: Harita, bolum: str = "") -> dict[str, Any]:
    """Kokpit veri ucu (EKO-KPT-8a): tek sürümlü şema; `bolum` boşsa hepsi. Salt okunur."""
    if bolum and bolum not in EKO_BOLUMLER:
        raise YhHata(f"bilinmeyen bölüm: {bolum} (desteklenen: {', '.join(EKO_BOLUMLER)})")
    return {
        "sema": EKO_SEMA,
        "uretildi": olay.simdi(),
        **{ad: f(ayar, h) for ad, f in EKO_BOLUMLER.items() if not bolum or ad == bolum},
    }

