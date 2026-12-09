"""Sorgulama beyni (`yh sor`, TASARIM §8). Cevabı kod bulur; model yalnız niyeti seçer."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from . import fikir as fikir_mod
from . import git, katman, kesif, olay, sorgu, soruyas, varsayim
from .ayar import Ayar
from .bicim import BITMIS, Madde
from .bilgi import kararlar
from .dosya import motor as dosya_motoru
from .harita import Harita
from .hata import YhHata
from .metin import benzerlik, kapsama, sade
from .sira import acar, bekleme_nedeni, havuzda, imlec, son_evre_aciklama

NIYETLER = (
    "nedir",
    "nasil",
    "etki",
    "kaldigimiz_yer",
    "siradaki",
    "neden_bekliyor",
    "ne_bitti",
    "sorunlar",
    "bekleyen_sorular",
    "dosya_nerede",
    "ilerleme",
    "ne_karar_verildi",
    "ne_degisti",
    "sahipsiz",
    "fikirler",
    "benzer",
    "sorgula",
    "varsayimlar",
)

# Serbest metin → niyet (sade köklerle; sıra önemli: özel olan önce)
ESLEME: list[tuple[str, str]] = [
    (r"varsayim", "varsayimlar"),
    (
        r"yanlis karar|yanlis yonlendir|yaniltici (belge|not|markdown)|celisen karar|sorgula"
        r"|kod yazmadan once (denetle|incele|bak)",
        "sorgula",
    ),
    (r"nerede kal|nereden devam|kaldigimiz", "kaldigimiz_yer"),
    (r"ne demek|nedir|neydi|anlami", "nedir"),
    (r"nasil", "nasil"),
    (r"neden bekl|niye bekl|neden durdu|neden baslam", "neden_bekliyor"),
    (r"benden ne|bekleyen soru|sorular|ne soracak", "bekleyen_sorular"),
    (r"sahipsiz|kayitsiz", "sahipsiz"),
    (r"ne degisti|onaydan beri|fark", "ne_degisti"),
    (r"daha once|benzer|yaptik mi", "benzer"),
    (r"etkilen|etkisi|degistirirsem", "etki"),
    (r"ne demistim|karar|ne dedik", "ne_karar_verildi"),
    (r"fikir", "fikirler"),
    (r"sorun", "sorunlar"),
    (r"ne yaptik|ne bitti|dun|bugun ne|bu hafta ne", "ne_bitti"),
    (r"siradaki|sonraki is|simdi ne|ne yapalim", "siradaki"),
    (r"ne durumda|ne zaman biter|ilerleme|yuzde|kac is", "ilerleme"),
    (r"nerede|hangi klasor|dosya", "dosya_nerede"),
]
KIMLIK_RE = re.compile(r"\b([A-Za-zÇĞİÖŞÜçğıöşü0-9]+-[A-Za-zÇĞİÖŞÜçğıöşü0-9]+-[0-9][0-9a-z-]*)\b")


IS_OLAYLARI = frozenset({"basla", "bitti", "iptal", "sorun", "sorun_kapandi", "cevap", "bitti_reddi"})


def niyet_bul(metin: str) -> str | None:
    s = sade(metin)
    for desen, niyet in ESLEME:
        if re.search(desen, s):
            return niyet
    return None


def _kimlik_cek(h: Harita, metin: str) -> Madde | None:
    for m in KIMLIK_RE.finditer(metin):
        if m.group(1).lower() in h.maddeler:
            return h.maddeler[m.group(1).lower()]
    en: tuple[float, Madde | None] = (0.0, None)
    for x in h.maddeler.values():
        p = kapsama(metin, x.baslik)
        if p > en[0]:
            en = (p, x)
    return en[1] if en[0] >= 0.5 else None


def _sinirla(metin: str, sinir: int = 1024) -> str:
    b = metin.encode("utf-8")
    return metin if len(b) <= sinir else b[: sinir - 4].decode("utf-8", errors="ignore") + " …"


# --- niyetler ---


def son_is(
    h: Harita, olaylar: list[dict[str, Any]], degisen: list[str]
) -> tuple[Madde | None, dict[str, Any] | None, dict[str, list[str]]]:
    """Kaldığımız yerin maddesi: yapılan yaprak `[/]`, yoksa son iş olayının maddesi, yoksa commit'lenmemiş dosyanın sahibi.
    Dönüş: (madde, son iş olayı, madde kimliği → sahiplendiği değişen yollar). `kaldigimiz_yer` ve pano (haritaveri) ortak."""
    isler = [k for k in olaylar if k.get("olay") in IS_OLAYLARI]
    son = next((k for k in reversed(isler) if k.get("id") in h.maddeler), None)
    yapilan: Madde | None = next((x for x in h.maddeler.values() if x.kutu == "/" and x.yaprak), None)
    sahibi: dict[str, list[str]] = {}
    for x2 in h.maddeler.values():
        for d in x2.alanlar.get("dosyalar", []):
            for p in d.split(","):
                p = p.strip().strip("`").replace("\\", "/")
                if p and any(x == p or x.startswith(p.rstrip("/") + "/") for x in degisen):
                    sahibi.setdefault(x2.id, []).append(p)
    m: Madde | None = yapilan or (h.maddeler[str(son["id"])] if son else None)
    if m is None and sahibi:
        m = h.maddeler[next(iter(sahibi))]
    return m, son, sahibi


def kapandi_mi(h: Harita, m: Madde) -> bool:
    """Madde kapandı sayılır: iptal `[-]`, ya da etkin `[x]` ve yaprakta kanıt var (üst madde kanıtsız kapanır)."""
    e = h.etkin(m)
    return e == "-" or (e == "x" and (bool(m.deger("kanit")) or not m.yaprak))


def sahipsiz_degisen(ayar: Ayar, degisen: list[str], sahibi: dict[str, list[str]]) -> int:
    """Hiçbir maddenin `dosyalar::` alanına düşmeyen commit'lenmemiş yol sayısı; harita klasörü değiştiyse 0 (not işi)."""
    if ayar.harita.name in " ".join(degisen):
        return 0
    return len([d for d in degisen if not any(d in v or any(d.startswith(p) for p in v) for v in sahibi.values())])


def kaldigimiz_yer(ayar: Ayar, h: Harita, arg: str, dogrula: bool = False, imlece_al: bool = True) -> str:
    c = git.son_commit(ayar.kok)
    degisen = git.commitlenmemis(ayar.kok)
    m, son, sahibi = son_is(h, olay.oku(ayar.durum_dizini), degisen)
    st: list[str] = []
    if m is None:
        i = imlec(h)
        return "\n".join(["Kayıt yok." + (f" Sıradaki: {i.kod} {i.baslik}" if i else ""), *_diger_projeler(ayar)])
    kapandi = kapandi_mi(h, m)
    if kapandi and h.etkin(m) == "x" and dogrula and m.alanlar.get("dogrulama"):
        from .kanit import komut_calistir

        for komut in m.alanlar["dogrulama"]:
            ok, _ = komut_calistir(komut.strip("`"), ayar.kod_kok, ayar.zaman_asimi)
            if not ok:
                kapandi = False
                st.append(f"! doğrulama artık geçmiyor: {komut} (yh sorun {m.kod} --tur hata)")
    durum = ("İPTAL" if h.etkin(m) == "-" else "KAPANDI") if kapandi else "KAPANMADI"
    st.insert(0, f'Son iş: {m.kod} "{m.baslik[:70]}" ({h.yol_adi(m)}) — {durum}')
    ayrinti = []
    if son:
        ayrinti.append(f"son olay {str(son.get('zaman', ''))[:16].replace('T', ' ')} {son.get('olay')}")
    if c:
        ayrinti.append(f"son commit {c['sha']} {c['konu'][:40]}")
    if degisen:
        ayrinti.append(f"commit'lenmemiş: {len(degisen)} dosya" + (f" ({degisen[0]})" if len(degisen) == 1 else ""))
    if ayrinti:
        st.append("- " + " · ".join(ayrinti))
    if not kapandi:
        kalan = [c2 for c2 in m.cocuklar if h.etkin(c2) not in BITMIS]
        if kalan:
            st.append("- kalan: " + ", ".join(f"{x.kod} {x.baslik[:40]}" for x in kalan[:3]))
        if kab := m.deger("kabul"):
            st.append(f"- kabul: {kab[:120]}")
        if src := m.deger("kaynak"):
            st.append(f"- plan: {src[:100]}")
        bos = not any(x.kutu == "/" and x.yaprak for x in h.maddeler.values())
        if m.yaprak and m.kutu == " " and imlece_al and not ayar.salt_okuma and bos and bekleme_nedeni(h, m) is None:
            from .islem import basla

            basla(ayar, m.id)
            st.append(f"- {m.kod} [/] yapıldı, imleçte")
        st.append(f"Sıradaki adım: {m.kod}.")
    else:
        i = imlec(Harita.yukle(ayar))
        st.append(f"Sıradaki: {i.kod} {i.baslik[:70]}" if i else "Sırada hazır madde yok.")
    if h.etkin(m) == "x" and m.yaprak and not m.deger("kanit"):
        st.append(f"! kanıtsız [x]: yh sorun {m.kod} --tur hata önerilir")
    sahipsiz_sayi = sahipsiz_degisen(ayar, degisen, sahibi)
    if sahipsiz_sayi:
        st.append(f"! {sahipsiz_sayi} sahipsiz değişiklik (yh sor sahipsiz)")
    st[1:1] = _diger_projeler(ayar)  # kesilmesin: ilk satırın hemen altı
    return _sinirla("\n".join(st))


def _diger_projeler(ayar: Ayar, en_cok: int = 1) -> list[str]:
    """Başka projedeki iş (yer imi, EKL-KUR-3a/3b): seçim kuralı başka projeyi seçtiyse tek 'Öneri:', kalanı 'Diğer:'."""
    from . import yerimi

    secim = yerimi.sec(ayar)
    digerleri = yerimi.digerleri(ayar)
    satirlar: list[str] = []
    if secim and Path(secim[0]["kok"]).resolve() != ayar.kok.resolve():
        k, kural = secim
        satirlar.append(f"Öneri: {yerimi.satir(k)} — {yerimi.NEDEN[kural]}")
        digerleri = [d for d in digerleri if d["kok"] != k["kok"]]
    satirlar += [f"Diğer: {yerimi.satir(k)}" for k in digerleri[:en_cok]]
    return [*satirlar, yerimi.IPUCU] if satirlar else []


def siradaki(ayar: Ayar, h: Harita, arg: str) -> str:
    from .devir import _neden

    m = imlec(h)
    if m is None:
        return "Sırada hazır madde yok."
    return f"{m.kod} {m.baslik}\n  {h.yol_adi(m)}\n  neden: {_neden(h, m, h.ters_bagimli())}"


def neden_bekliyor(ayar: Ayar, h: Harita, arg: str) -> str:
    m = _kimlik_cek(h, arg)
    if m is None:
        raise YhHata("hangi madde? (kimlik ya da başlıktan sözcükler)")
    st = [f"{m.kod} [{m.kutu}] {m.baslik}"]
    neden = bekleme_nedeni(h, m)
    if neden and neden.startswith("son evre:"):
        neden = son_evre_aciklama(neden)
    st.append(f"- {neden}" if neden else "- beklemiyor: hazır")
    zincir, x = [], m
    for _ in range(10):
        acik = [h.maddeler[d] for d in x.bagimli if d in h.maddeler and h.etkin(h.maddeler[d]) not in BITMIS]
        if not acik:
            break
        x = acik[0]
        zincir.append(f"{x.kod} [{h.etkin(x)}]")
    if zincir:
        st.append("- zincir: " + " → ".join(zincir))
    if s := m.deger("soru"):
        st.append(f"- soru: {s}")
    for s2 in h.sorunlar.values():
        if s2.madde == m.id and s2.durum == "acik":
            st.append(f"- sorun: {s2.id} ({s2.tur}) {s2.baslik}")
    return _sinirla("\n".join(st))


def _aralik(arg: str) -> tuple[date, date]:
    s = sade(arg)
    bugun = date.today()
    if m := re.search(r"(\d{4}-\d{2}-\d{2})", arg):
        d = date.fromisoformat(m.group(1))
        return d, d
    if "dun" in s:
        return bugun - timedelta(days=1), bugun - timedelta(days=1)
    if "hafta" in s:
        return bugun - timedelta(days=7), bugun
    if m := re.search(r"(\d+)\s*gun", s):
        return bugun - timedelta(days=int(m.group(1))), bugun
    return bugun, bugun


def ne_bitti(ayar: Ayar, h: Harita, arg: str) -> str:
    bas, son = _aralik(arg)
    st = []
    for k in olay.oku(ayar.durum_dizini):
        if k.get("olay") not in ("bitti", "iptal", "sorun_kapandi", "fikir_yerlesti"):
            continue
        try:
            g = datetime.fromisoformat(str(k["zaman"])).date()
        except (KeyError, ValueError):
            continue
        if bas <= g <= son:
            m = h.maddeler.get(str(k.get("id", "")))
            ad = f"{m.kod} {m.baslik[:50]}" if m else str(k.get("id") or k.get("fikir") or "")
            st.append(
                f"- {g.isoformat()} {k['olay']}: {ad} · {k.get('kanit') or k.get('neden') or k.get('sorun') or ''}".rstrip(" ·")
            )
    aralik = bas.isoformat() if bas == son else f"{bas.isoformat()} – {son.isoformat()}"
    return _sinirla(f"{aralik}: {len(st)} kayıt\n" + "\n".join(st[-15:]) if st else f"{aralik}: kayıt yok")


def sorun_ozeti(h: Harita, olaylar: list[dict[str, Any]], simdi: datetime | None = None) -> dict[str, Any]:
    """Sorun mekanizmasının sağlığı (MOT-KOS-47). Yan etkisiz.

    tur / sinif: tüm sorunların dağılımı. Açık kalma süresi: olay günlüğündeki `sorun` ve `sorun_kapandi` zamanından
    (kapananlar için ortalama, açıklar için en uzun, saat). Yanlış alarm: çözüm maddesi olmadan kapanan, karar olmayan
    sorun (kendiliğinden geçti ya da gereksiz açıldı). Dersli kapanış: kapanan sorunlardan dersi bağlı olanın oranı (%)."""
    simdi = simdi or datetime.now().astimezone()
    acildi: dict[str, datetime] = {}
    kapandi: dict[str, datetime] = {}
    dersli: set[str] = set()
    for k in olaylar:
        sid = str(k.get("sorun") or "")
        try:
            z = datetime.fromisoformat(str(k.get("zaman")))
        except ValueError:
            continue
        if z.tzinfo is None:
            z = z.astimezone()
        if k.get("olay") == "sorun" and sid:
            acildi.setdefault(sid, z)
        elif k.get("olay") == "sorun_kapandi" and sid:
            kapandi[sid] = z
            if k.get("ders"):
                dersli.add(sid)
    tur: dict[str, int] = {}
    sinif: dict[str, int] = {}
    kapanan = [s for s in h.sorunlar.values() if s.durum != "acik"]
    for s in h.sorunlar.values():
        tur[s.tur or "?"] = tur.get(s.tur or "?", 0) + 1
        if s.sinif:
            sinif[s.sinif] = sinif.get(s.sinif, 0) + 1
    sureler = [(kapandi[s.id] - acildi[s.id]).total_seconds() / 3600 for s in kapanan if s.id in kapandi and s.id in acildi]
    acik_sure = [
        (simdi - acildi[s.id]).total_seconds() / 3600 for s in h.sorunlar.values() if s.durum == "acik" and s.id in acildi
    ]
    adaylar = [s for s in kapanan if s.tur != "karar"]  # karar zaten çözüm maddesi taşımaz
    yanlis = [s for s in adaylar if not s.cozum]
    dersli_say = sum(1 for s in kapanan if s.id in dersli)
    return {
        "toplam": len(h.sorunlar),
        "acik": len(h.sorunlar) - len(kapanan),
        "kapanan": len(kapanan),
        "tur": dict(sorted(tur.items())),
        "sinif": dict(sorted(sinif.items())),
        "kapanma_saat": round(sum(sureler) / len(sureler), 1) if sureler else None,
        "en_uzun_acik_saat": round(max(acik_sure), 1) if acik_sure else None,
        "yanlis_alarm": len(yanlis),
        "yanlis_alarm_yuzde": round(100 * len(yanlis) / len(adaylar)) if adaylar else None,
        "dersli": dersli_say,
        "dersli_yuzde": round(100 * dersli_say / len(kapanan)) if kapanan else None,
    }


def ozet_metni(o: dict[str, Any]) -> str:
    """`yh sorunlar --ozet` düz metni (panel şeridiyle aynı sayılar)."""
    if not o["toplam"]:
        return "Sorun kaydı yok."

    def yuzde(x: int | None) -> str:
        return "-" if x is None else f"%{x}"

    def saat(x: float | None) -> str:
        return "-" if x is None else (f"{x:g} sa" if x < 48 else f"{x / 24:.1f} gün")

    return "\n".join(
        [
            f"{o['toplam']} sorun · {o['acik']} açık · {o['kapanan']} kapalı",
            "tür: " + (", ".join(f"{k} {v}" for k, v in o["tur"].items()) or "-"),
            "sınıf: " + (", ".join(f"{k} {v}" for k, v in o["sinif"].items()) or "-"),
            f"ortalama kapanma {saat(o['kapanma_saat'])} · en uzun açık {saat(o['en_uzun_acik_saat'])}",
            f"yanlış alarm {o['yanlis_alarm']} ({yuzde(o['yanlis_alarm_yuzde'])}, çözüm maddesiz kapanan engel/hata) · "
            f"dersli kapanış {o['dersli']} ({yuzde(o['dersli_yuzde'])})",
        ]
    )


def sorunlar(ayar: Ayar, h: Harita, arg: str) -> str:
    if "--ozet" in arg or arg.strip() == "ozet":
        return ozet_metni(sorun_ozeti(h, olay.oku(ayar.durum_dizini)))
    acik = [s for s in h.sorunlar.values() if s.durum == "acik"]
    if not acik:
        return "Açık sorun yok."
    return _sinirla(
        "\n".join(
            f"- {s.id} ({s.tur}) {s.baslik} · madde {h.maddeler[s.madde].kod if s.madde in h.maddeler else s.madde}"
            + (f" · çözüm {h.maddeler[s.cozum].kod}" if s.cozum in h.maddeler else "")
            for s in acik
        )
    )


def bekleyen_sorular(ayar: Ayar, h: Harita, arg: str) -> str:
    sorular = [m for m in h.maddeler.values() if m.kutu == "?"]
    if not sorular:
        return "Bekleyen soru yok."
    gruplar: dict[str, list[Madde]] = {}
    for m in sorular:
        gruplar.setdefault(m.alan.baslik, []).append(m)
    ters = h.ters_bagimli()
    ss = soruyas.hesapla(olay.oku(ayar.durum_dizini))
    simdi = datetime.now().astimezone()
    orta = ss.ortanca()
    st = [
        f"{len(sorular)} soru ({len(gruplar)} alan)"
        + (f" · ortanca cevap süresi {soruyas.sure_metni(orta)} ({len(ss.cevap)} cevap)" if orta else "")
    ]
    for alan, ms in gruplar.items():
        st.append(f"## {alan}")
        for m in sorted(ms, key=lambda x: -acar(h, x, ters)):
            sec = m.alanlar.get("secenek", [])
            oneri = m.deger("oneri")
            yas = ss.yas(m.id, simdi)
            st.append(f"- {m.kod}: {m.deger('soru') or m.baslik}" + (f" · bekliyor: {soruyas.sure_metni(yas)}" if yas else ""))
            if sec:
                st.append("  seçenek: " + " | ".join(f"{s}{' (öneri)' if s == oneri else ''}" for s in sec))
    return _sinirla("\n".join(st), 2048)


def dosya_nerede(ayar: Ayar, h: Harita, arg: str) -> str:
    st = []
    try:
        for r in dosya_motoru(ayar).ara(arg.strip())[:8]:
            st.append(f"- {r.get('yol')} · {r.get('gorev', '')}")
    except YhHata as e:
        st.append(f"! katalog: {e}")
    for m in h.maddeler.values():
        for d in m.alanlar.get("dosyalar", []):
            if kapsama(arg, d) >= 0.5 or sade(arg) in sade(d):
                st.append(f"- {d} · madde {m.kod}")
    for n in h.notlar:
        if kapsama(arg, n.baslik) >= 0.5:
            st.append(f"- not: {n.yol.relative_to(ayar.harita).as_posix()}")
    return _sinirla("\n".join(st) if st else f'"{arg}" bulunamadı.')


def ilerleme(ayar: Ayar, h: Harita, arg: str) -> str:
    from .devir import kilometre_yuzde, tahmin

    kat_filtre = arg.strip()
    satirlar = []
    toplam_b = toplam_t = 0
    for k in ayar.kategoriler:
        if kat_filtre and sade(kat_filtre) not in sade(k.ad) and sade(kat_filtre) != sade(k.kod):
            continue
        yap = [
            m
            for m in h.maddeler.values()
            if m.yaprak and m.kutu != "-" and not havuzda(h, m) and h.not_kategori_kodu(m.alan) == k.kod
        ]
        if not yap:
            continue
        b = sum(1 for m in yap if m.kutu == "x")
        toplam_b, toplam_t = toplam_b + b, toplam_t + len(yap)
        yap_ = sum(1 for m in yap if m.kutu == "/")
        satirlar.append(f"- {k.ad}: %{100 * b // len(yap)} ({b} / {len(yap)})" + (" · yapılıyor" if yap_ else ""))
    kms = list(h.kilometre_bilgi())
    for km in kms:
        b, t = kilometre_yuzde(h, km)
        satirlar.append(f"- {km}: %{100 * b // t if t else 0} ({b} / {t})")
    bas = f"{'%' + str(100 * toplam_b // toplam_t) if toplam_t else '%0'} ({toplam_b} / {toplam_t})"
    m = imlec(h)
    son = f"\nŞu an: {m.kod} {m.baslik[:60]}" if m else ""
    return _sinirla(
        f"{ayar.ad} {bas} · {tahmin(h, olay.oku(ayar.durum_dizini), toplam_t - toplam_b)}\n" + "\n".join(satirlar) + son
    )


def ne_karar_verildi(ayar: Ayar, h: Harita, arg: str) -> str:
    puanli = sorted(
        ((max(kapsama(arg, k.soru + " " + k.cevap), 1.0 if sade(arg) == sade(k.konu) else 0), k) for k in kararlar(ayar)),
        key=lambda x: -x[0],
    )
    bulunan = [k for p, k in puanli if p >= 0.4][:5]
    if not bulunan:
        return f'"{arg}" için karar yok.'
    # Sınır paylaşılır: her satıra eşit bütçe; soru kısalır, cevap her zaman görünür.
    pay = 1024 // len(bulunan) - 1
    satirlar = []
    for k in bulunan:
        bas = f"- {k.id} ({k.tarih}, {k.kaynak}, {k.kapsam}): "
        kalan = max(pay - len(bas.encode("utf-8")) - 5, 40)  # " → " + " …" payı
        soru = _sinirla(" ".join(k.soru.split()), min(80, kalan // 3 or 1))
        cevap = _sinirla(" ".join(k.cevap.split()), max(kalan - len(soru.encode("utf-8")), 40))
        satirlar.append(f"{bas}{soru} → {cevap}")
    return _sinirla("\n".join(satirlar))


def anlik_yaz(ayar: Ayar, ad: str) -> Path:
    h = Harita.yukle(ayar)
    yol = ayar.durum_dizini / "anlik" / f"{re.sub(r'[^0-9A-Za-zçğıöşüÇĞİÖŞÜ_-]+', '-', ad)}.json"
    if yol.exists():
        raise YhHata(f"anlık var: {yol.name}")
    yol.parent.mkdir(parents=True, exist_ok=True)
    veri = {"zaman": olay.simdi(), "maddeler": {m.id: [m.kutu, m.baslik] for m in h.maddeler.values()}}
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=0), encoding="utf-8", newline="\n")
    olay.yaz(ayar.durum_dizini, "anlik", ad=ad)
    return yol


def ne_degisti(ayar: Ayar, h: Harita, arg: str) -> str:
    d = ayar.durum_dizini / "anlik"
    adaylar = sorted(d.glob("*.json"), key=lambda p: p.stat().st_mtime) if d.is_dir() else []
    if arg.strip():
        adaylar = [p for p in adaylar if sade(arg.strip()) in sade(p.stem)]
    if not adaylar:
        return "Anlık görüntü yok (yh anlik <ad>)."
    veri = json.loads(adaylar[-1].read_text(encoding="utf-8"))
    eski: dict[str, list[str]] = veri["maddeler"]
    st = []
    for mid, m in h.maddeler.items():
        if mid not in eski:
            st.append(f"★ {m.kod} {m.baslik[:50]}")
        elif eski[mid][0] != m.kutu:
            st.append(f"~ {m.kod} [{eski[mid][0]}] → [{m.kutu}]")
    st += [f"- {mid} silindi" for mid in eski if mid not in h.maddeler]
    return _sinirla(f"{adaylar[-1].stem} ({veri['zaman'][:16]}) beri: {len(st)} değişiklik\n" + "\n".join(st[:20]))


def sahipsiz(ayar: Ayar, h: Harita, arg: str) -> str:
    degisen = git.commitlenmemis(ayar.kok)
    harita_on = ayar.harita.relative_to(ayar.kok).as_posix() + "/"
    yollar = [
        p.strip().strip("`").replace("\\", "/")
        for m in h.maddeler.values()
        for d in m.alanlar.get("dosyalar", [])
        for p in d.split(",")
    ]
    sahipsiz_l = [
        d
        for d in degisen
        if not d.startswith(harita_on) and not any(d == y or d.startswith(y.rstrip("/") + "/") for y in yollar if y)
    ]
    if not sahipsiz_l:
        return "Sahipsiz değişiklik yok."
    return _sinirla(
        f"{len(sahipsiz_l)} sahipsiz değişiklik (maddeye `dosyalar::` ya da yh ekle):\n"
        + "\n".join(f"- {d}" for d in sahipsiz_l[:20])
    )


def _yerlesim(h: Harita, k: Any) -> str:
    """Yerleşen fikir: kodlar + ilerleme (k / n bitti); yerleşmemişse boş."""
    from .kapanis import _oran

    ham = k.on.get("maddeler", "")
    ids = [x.strip().lower() for x in (ham if isinstance(ham, str) else ",".join(ham)).split(",") if x.strip()]
    if k.durum != "yerlesti" or not ids:
        return ""
    kodlar = [h.maddeler[i].kod for i in ids if i in h.maddeler]
    b, t = _oran(h, ids)
    return f" · yerleşti: {', '.join(kodlar)} · {b} / {t} bitti"


def fikirler(ayar: Ayar, h: Harita, arg: str) -> str:
    ks = fikir_mod.kartlar(ayar)
    if arg.strip():
        ks = [k for k in ks if kapsama(arg, k.yol.stem) >= 0.4 or k.id == arg.strip().upper()]
    if not ks:
        return "Fikir yok."
    st = []
    for k in ks:
        eksik = [b for b in fikir_mod.BOLUMLER[:3] if not k.dolu(b)]
        st.append(
            f"- {k.yol.stem} · {k.durum}"
            + (f" · eksik: {', '.join(eksik)}" if eksik and k.durum in ("taslak", "arastiriliyor") else "")
            + _yerlesim(h, k)
        )
    return _sinirla("\n".join(st))


def benzer(ayar: Ayar, h: Harita, arg: str) -> str:
    if not arg.strip():
        raise YhHata("benzer <metin>")
    adaylar: list[tuple[float, str]] = []
    for m in h.maddeler.values():
        adaylar.append((benzerlik(arg, m.baslik), f"madde {m.kod} [{h.etkin(m)}] {m.baslik[:60]}"))
    for k in kararlar(ayar):
        adaylar.append((benzerlik(arg, k.soru), f"karar {k.id}: {k.soru[:60]} → {k.cevap[:40]}"))
    for f in fikir_mod.kartlar(ayar):
        adaylar.append(
            (benzerlik(arg, f.yol.stem + " " + " ".join(f.bolumler.get("Amaç", []))), f"fikir {f.yol.stem} · {f.durum}")
        )
    desen = str(ayar.ham.get("kaynaklar", {}).get("planlar", ""))
    if desen:
        for p in sorted(ayar.kok.glob(desen))[:400]:
            adaylar.append((benzerlik(arg, p.stem.replace("-", " ")), f"plan {p.relative_to(ayar.kok).as_posix()}"))
    for ad, etiket in (("beyin", "BEYİN"), ("hafiza", "hafıza")):
        kok = ayar.baglayici(ad)
        if not kok or not kok.is_dir():
            continue
        indeks = kok / "00_INDEX.md"
        if indeks.is_file():
            for s in indeks.read_text(encoding="utf-8", errors="replace").splitlines():
                if s.startswith("- "):
                    adaylar.append((benzerlik(arg, s), f"{etiket} {s[2:80]}"))
        else:
            for p in sorted(kok.rglob("*.md"))[:400]:
                if p.name != "MEMORY.md":
                    adaylar.append((benzerlik(arg, p.stem.replace("-", " ")), f"{etiket} {p.relative_to(kok).as_posix()}"))
    iyi = [m for p, m in sorted(adaylar, key=lambda x: -x[0]) if p >= 0.25][:8]
    return _sinirla("\n".join(f"- {x}" for x in iyi) if iyi else "Benzer kayıt yok.")


ISLEYICI: dict[str, Callable[[Ayar, Harita, str], str]] = {
    "kaldigimiz_yer": kaldigimiz_yer,
    "siradaki": siradaki,
    "neden_bekliyor": neden_bekliyor,
    "ne_bitti": ne_bitti,
    "sorunlar": sorunlar,
    "bekleyen_sorular": bekleyen_sorular,
    "dosya_nerede": dosya_nerede,
    "ilerleme": ilerleme,
    "ne_karar_verildi": ne_karar_verildi,
    "ne_degisti": ne_degisti,
    "sahipsiz": sahipsiz,
    "fikirler": fikirler,
    "benzer": benzer,
    "sorgula": lambda ayar, h, arg: sorgu.durum(ayar) + "\nTara: yh sorgula tara",
    "varsayimlar": lambda ayar, h, arg: varsayim.ozet(ayar),
    "etki": lambda ayar, h, arg: kesif.etki(ayar, arg.strip()),
    "nedir": lambda ayar, h, arg: katman.nedir(ayar, arg),
    "nasil": lambda ayar, h, arg: katman.nasil(ayar, arg),
}


def sor(ayar: Ayar, metin: str, **secenek: Any) -> str:
    """`yh sor <niyet> [arg]` ya da serbest Türkçe metin."""
    parca = metin.strip().split(maxsplit=1)
    if not parca:
        raise YhHata(f"niyet: {', '.join(NIYETLER)}")
    niyet, arg = (parca[0], parca[1] if len(parca) > 1 else "")
    if niyet not in ISLEYICI:
        bulunan = niyet_bul(metin)
        if bulunan is None:
            raise YhHata(f'niyet bulunamadı: "{metin}" (niyetler: {", ".join(NIYETLER)})')
        niyet, arg = bulunan, metin
        if niyet in ("neden_bekliyor", "dosya_nerede", "ne_karar_verildi", "benzer"):
            arg = re.sub(r"(?i)\b(neden|niye|nerede|bekliyor|ne|demiştim|daha|önce|yaptık|mı|mi)\b\??", " ", metin).strip(" ?")
    h = Harita.yukle(ayar)
    if niyet == "kaldigimiz_yer":
        return kaldigimiz_yer(ayar, h, arg, **secenek)
    return ISLEYICI[niyet](ayar, h, arg)
