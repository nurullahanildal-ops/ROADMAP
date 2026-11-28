"""Üretilen görünümler (TASARIM §11): Roadmap.md (içindekiler + pano), Bitiş.md (gantt), Harita.canvas (soy ağacı),
00 Proje Tanıtımı.md. Asıl kaynak alan notlarıdır; bunlar elle düzenlenmez."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import urllib.parse
import webbrowser
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import BITMIS, Madde, Not, not_yaz
from .harita import Harita
from .katman import blok_yaz
from .sira import havuzda, imlec, tam_sira

BOYUT_OTURUM = {"S": 1, "M": 2, "L": 4}
RENK = {"bitti": "4", "yarim": "3", "simdi": "5", "karar": "6", "engelli": "1"}
YENI_GUN = 7

ISARET_ACIKLAMA = [
    "| Görünüm | Anlamı |",
    "|---|---|",
    "| ~~1a Başlık~~ | bitti |",
    "| -- 1b Başlık · sıra 3 | yarım: başlandı, bitmedi |",
    "| ★ 4 Başlık · sıra 12 | yeni (son 7 gün), sıraya girdi |",
    "| ▶ 2 Başlık · sıra 1 | **şimdi**: kaldığımız yer |",
    "| ❓ 2a Başlık | kişi kararı bekliyor |",
    "| ⛔ 3 Başlık · sıra — | engelli (sorun notuna bağlı) |",
    "| 5 Başlık · sıra 18 | bekliyor |",
]


def _link(m: Madde, metin: str = "") -> str:
    return f"[[{m.alan.yol.stem}#^{m.blok or m.id}|{metin or (m.numara + ' ' + m.baslik).strip()}]]"


def anlasilir_ad(m: Madde) -> str:
    """Düğüm adı: kod değil Türkçe ad; başlığın iki nokta öncesi (`Gece sürücüsü: …` -> `Gece sürücüsü`), yoksa ilk 40 harf."""
    bas = m.baslik.strip()
    ad = bas.split(":", 1)[0].strip() if ":" in bas else bas[:40]
    return ad or m.kod


def _yeni_maddeler(ayar: Ayar) -> set[str]:
    sinir = datetime.now().astimezone() - timedelta(days=YENI_GUN)
    yeni = set()
    for k in olay.oku(ayar.durum_dizini):
        if k.get("olay") == "ekle":
            try:
                if datetime.fromisoformat(str(k["zaman"])) >= sinir:
                    yeni.add(str(k.get("id")))
            except (KeyError, ValueError):
                continue
    return yeni


def _yapraklar(m: Madde) -> list[Madde]:
    if not m.cocuklar:
        return [m]
    return [y for c in m.cocuklar for y in _yapraklar(c)]


def isaret(h: Harita, m: Madde, sira: dict[str, int], simdi: Madde | None, yeniler: set[str]) -> str:
    """Bir maddenin içindekiler satırı (TASARIM §11.1 işaretleri)."""
    etkin = h.etkin(m)
    yap = _yapraklar(m)
    numaralar = [sira[y.id] for y in yap if y.id in sira]
    sira_metni = f" · sıra {min(numaralar)}" if numaralar else " · sıra —"
    if etkin == "x":
        return f"~~{_link(m)}~~"
    if etkin == "-":
        return f"~~{_link(m)}~~ (iptal)"
    if simdi is not None and m is simdi:
        return f"▶ **{_link(m)}**{sira_metni}"
    if m.kutu == "?":
        return f"❓ {_link(m)}"
    if m.kutu == "!":
        sorun = m.deger("sorun") or m.deger("bekle") or ""
        return f"⛔ {_link(m)} · sıra —" + (f" · {sorun}" if sorun else "")
    basladi = any(y.kutu in "/x" for y in yap)
    if m.kutu == "/" or (m.cocuklar and basladi):
        return f"-- {_link(m)}{sira_metni}"
    if m.id in yeniler and not basladi:
        return f"★ {_link(m)}{sira_metni}"
    return f"{_link(m)}{sira_metni}"


@dataclass
class Tahmin:
    en_iyi: float
    olasi: float
    kotu: float
    guven: str
    gunluk: float


def tahmin(ayar: Ayar, h: Harita) -> Tahmin:
    """`boyut` S / M / L = 1 / 2 / 4 oturum; gerçek hızla (son 14 gün) düzeltilir (§11.3)."""
    kalan = sum(BOYUT_OTURUM.get(m.deger("boyut") or "S", 1) for m in h.maddeler.values() if m.yaprak and m.kutu not in BITMIS)
    simdi = datetime.now().astimezone()
    biten = []
    for k in olay.oku(ayar.durum_dizini):
        if k.get("olay") == "bitti":
            try:
                z = datetime.fromisoformat(str(k["zaman"]))
            except (KeyError, ValueError):
                continue
            if simdi - z <= timedelta(days=14):
                biten.append(z)
    varsayilan = float(ayar.ham.get("tahmin", {}).get("gunluk_oturum", 2))
    if len(biten) >= 3:
        gun = max(1.0, (simdi - min(biten)).total_seconds() / 86400)
        gunluk, guven = len(biten) / gun, f"orta ({len(biten)} bitti kaydı, 14 gün)"
    else:
        gunluk, guven = varsayilan, f"düşük (yalnız {len(biten)} bitti kaydı; varsayılan {varsayilan:g} oturum/gün)"
    olasi = kalan / gunluk if gunluk else 0.0
    return Tahmin(olasi * 0.7, olasi, olasi * 1.5, guven, gunluk)


def _hafta(gun: float) -> str:
    return f"{max(1, round(gun / 7))} hafta" if gun >= 7 else f"{max(1, math.ceil(gun))} gün"


def kilometreler(ayar: Ayar, h: Harita) -> list[tuple[str, int, int]]:
    adlar = list(h.kilometre_bilgi())
    sonuc = []
    for ad in adlar:
        yap = [m for m in h.maddeler.values() if m.yaprak and m.kutu != "-" and not havuzda(h, m) and h.kilometre(m) == ad]
        sonuc.append((ad, sum(1 for m in yap if m.kutu == "x"), len(yap)))
    return sonuc


def roadmap_md(ayar: Ayar, h: Harita) -> list[str]:
    sira = tam_sira(h)
    simdi = imlec(h)
    yeniler = _yeni_maddeler(ayar)
    yap = [m for m in h.maddeler.values() if m.yaprak and m.kutu != "-" and not havuzda(h, m)]
    biten = sum(1 for m in yap if m.kutu == "x")
    t = tahmin(ayar, h)
    kms = kilometreler(ayar, h)
    durum = f"**%{100 * biten // len(yap) if yap else 0} bitti** ({biten} / {len(yap)})"
    acik_km = next(((a, b, n) for a, b, n in kms if n and b < n), None)
    if acik_km:
        durum += f" · {acik_km[0].split(' ', 1)[0]} %{100 * acik_km[1] // acik_km[2]}"
    durum += f" · bitiş ~{_hafta(t.olasi)}" if t.olasi else " · bitti"
    st = [durum, ""]
    if kms:
        st.append(
            "**Kilometre taşları:** "
            + " · ".join(f"~~{a}~~" if n and b == n else f"{a} %{100 * b // n if n else 0}" for a, b, n in kms)
        )
        st.append("")
    if simdi is not None:
        st.append(f"▶ **Şimdi:** {_link(simdi, simdi.kod + ' ' + simdi.baslik)} · {h.yol_adi(simdi)}")
    sirali = sorted(((n, k) for k, n in sira.items() if simdi is None or k != simdi.id), key=lambda x: x[0])[:3]
    if sirali:
        st.append("**Sıradaki:** " + " · ".join(f"{n}. {_link(h.maddeler[k], h.maddeler[k].kod)}" for n, k in sirali))
    sorular = [m for m in h.maddeler.values() if m.kutu == "?"]
    if sorular:
        st.append(f"**Bekleyen sorular ({len(sorular)}):** " + " · ".join(_link(m, m.kod) for m in sorular[:8]))
    sorunlar = [s for s in h.sorunlar.values() if s.durum == "acik"]
    if sorunlar:
        st.append(f"**Açık sorunlar ({len(sorunlar)}):** " + " · ".join(f"[[{s.yol.stem}|{s.id}]]" for s in sorunlar[:8]))
    st.append(f"**Bitiş:** en iyi ~{_hafta(t.en_iyi)} · olası ~{_hafta(t.olasi)} · kötü ~{_hafta(t.kotu)} · güven {t.guven}")
    st += ["", "```mermaid", "flowchart TD", f'  P["{_temiz(ayar.ad)}"]']
    kat_kodlar: list[str] = []
    for k in ayar.kategoriler:
        kat_yap = [m for m in yap if h.not_kategori_kodu(m.alan) == k.kod]
        if not kat_yap:
            continue
        b = sum(1 for m in kat_yap if m.kutu == "x")
        st.append(f'  P --> K{len(kat_kodlar)}["{_temiz(k.ad)} %{100 * b // len(kat_yap)}"]')
        kat_kodlar.append(k.kod)
    for i, (a, b, n) in enumerate(kms):
        st.append(f'  M{i}(["{_temiz(a)}{" ✓" if n and b == n else ""}"])')
        if i:
            st.append(f"  M{i - 1} --> M{i}")
    st += ["```", "", "<details><summary>İşaretler</summary>", "", *ISARET_ACIKLAMA, "", "</details>", "", "## İçindekiler", ""]

    for k in ayar.kategoriler:
        notlar = [n for n in h.notlar if h.not_kategori_kodu(n) == k.kod]
        if not notlar:
            continue
        kat_yap = [y for n in notlar for m in n.maddeler if m.ust is None for y in _yapraklar(m)]
        kat_bitti = bool(kat_yap) and all(h.etkin(m) in BITMIS for m in kat_yap)
        st += [f"### {'~~' + k.ad + '~~' if kat_bitti else k.ad}", ""]
        for alan_not in notlar:
            ustler = [m for m in alan_not.maddeler if m.ust is None]
            alan_bitti = bool(ustler) and all(h.etkin(m) in BITMIS for m in ustler)
            ad = f"[[{alan_not.yol.stem}|{alan_not.baslik}]]"
            alan_yap = [y for m in ustler for y in _yapraklar(m)]
            ek = "-- " if not alan_bitti and any(y.kutu in "/x" for y in alan_yap) else ""
            st.append(f"- {'~~' + ad + '~~' if alan_bitti else ek + '**' + ad + '**'}")
            if alan_bitti and ayar.ham.get("gorunum", {}).get("biten_alan_tek_satir", True):
                continue
            for m in ustler:
                _agac(h, m, 1, st, sira, simdi, yeniler)
        st.append("")
    return st


def _agac(
    h: Harita, m: Madde, derinlik: int, st: list[str], sira: dict[str, int], simdi: Madde | None, yeniler: set[str]
) -> None:
    st.append(f"{'  ' * derinlik}- {isaret(h, m, sira, simdi, yeniler)}")
    if h.etkin(m) in BITMIS:
        return
    for c in m.cocuklar:
        _agac(h, c, derinlik + 1, st, sira, simdi, yeniler)


def _temiz(metin: str) -> str:
    return re.sub(r'["\[\]{}<>|#;:]', " ", metin).strip()


def bitis_md(ayar: Ayar, h: Harita) -> list[str]:
    """Bitiş görünümü (§4): kalan iş taşlara göre. Bir çubuk = (alan, kilometre taşı) parçası; taş maddeden okunur
    (`h.kilometre`: madde, üstü, yoksa alan), alanı iki taşa bölünen iş iki çubuk olur. Sıralı taşın çubukları daha
    küçük sıralı taşın çubuklarından sonra başlar (faz kapısı, K-0008)."""
    t = tahmin(ayar, h)
    bilgi = h.kilometre_bilgi()
    km_sira = {ad: i for i, ad in enumerate(bilgi)}
    # parça: (alan, taş, gün); taşı olan önce (taş sırasıyla), taşsız en sonda
    parcalar: list[tuple[Not, str, float]] = []
    for n in h.notlar:
        oturum: dict[str, int] = {}
        for m in n.maddeler:
            if m.yaprak and m.kutu not in BITMIS:
                km = h.kilometre(m)
                oturum[km] = oturum.get(km, 0) + BOYUT_OTURUM.get(m.deger("boyut") or "S", 1)
        for km, o in oturum.items():
            parcalar.append((n, km, o / t.gunluk if t.gunluk else 1.0))
    parcalar.sort(key=lambda p: km_sira.get(p[1], len(km_sira)) if p[1] else len(km_sira) + 1)
    yer = {(id(n), km): i for i, (n, km, _) in enumerate(parcalar)}
    bag: dict[int, set[int]] = {i: set() for i in range(len(parcalar))}
    for i, (n, km, _) in enumerate(parcalar):
        for m in n.maddeler:
            if h.kilometre(m) != km and (id(n), h.kilometre(m)) in yer:
                continue  # bu maddenin bağı kendi taşının çubuğuna
            for d in m.bagimli:
                dm = h.maddeler.get(d)
                if dm is None or dm.alan is n or h.etkin(dm) in BITMIS:
                    continue
                hedef = yer.get((id(dm.alan), h.kilometre(dm)))
                bag[i] |= {hedef} if hedef is not None else {j for (a, _), j in yer.items() if a == id(dm.alan)}
        s, kapi = bilgi.get(km, (None, "")) if km else (None, "")
        if s is not None and kapi == "sirali":
            bag[i] |= {j for j, (_, k2, _) in enumerate(parcalar) if k2 and (s2 := bilgi[k2][0]) is not None and s2 < s}
    # bağımlılık sırası (Kahn) taş sırası içinde; döngüde kalanlar liste sırasıyla eklenir, geriye bakan bağ çizilmez
    kalan = list(range(len(parcalar)))
    sirali: list[int] = []
    while kalan:
        hazir = [x for x in kalan if not (bag[x] & set(kalan))] or kalan[:1]
        hazir.sort(key=lambda x: (km_sira.get(parcalar[x][1], len(km_sira)) if parcalar[x][1] else len(km_sira) + 1, x))
        sirali.append(hazir[0])
        kalan.remove(hazir[0])
    sirali.sort(key=lambda x: km_sira.get(parcalar[x][1], len(km_sira)) if parcalar[x][1] else len(km_sira) + 1)
    sira_no = {x: i for i, x in enumerate(sirali)}
    st = [
        "# Bitiş",
        "",
        f"Bugünden son kilometre taşına kalan alanlar. Olası ~{_hafta(t.olasi)}"
        f" (en iyi ~{_hafta(t.en_iyi)}, kötü ~{_hafta(t.kotu)}).",
        f"Güven: {t.guven}. Varsayım: boyut S / M / L = 1 / 2 / 4 oturum.",
        "",
    ]
    kms = [k for k in kilometreler(ayar, h) if k[2]]
    if kms:
        st.append("**Kilometre taşları:**")
        for ad, biten, toplam in kms:
            gun = sum(g for _, k, g in parcalar if k == ad)
            ks, kk = bilgi.get(ad, (None, ""))
            ek = f"sıra {ks}" + (", sıralı" if kk == "sirali" else "") if ks is not None else ""
            durum = "bitti" if biten == toplam else f"kalan ~{_hafta(gun)}"
            ad_yaz = f"~~{ad}~~" if biten == toplam else ad
            st.append(f"- {ad_yaz}: {biten} / {toplam} madde · {durum}" + (f" ({ek})" if ek else ""))
        st.append("")
    st += [
        "```mermaid",
        "gantt",
        "  title Bitiş tahmini",
        "  dateFormat YYYY-MM-DD",
        "  axisFormat %d.%m",
    ]
    bolum_son = None
    for x in sirali:
        n, km, gun = parcalar[x]
        ad = km or "Kilometre taşı yok"
        if ad != bolum_son:
            st.append(f"  section {_temiz(ad)}")
            bolum_son = ad
        once = sorted(sira_no[b] for b in bag[x] if sira_no[b] < sira_no[x])
        bas = f"after {' '.join(f'a{o}' for o in once)}" if once else date.today().isoformat()
        st.append(f"  {_temiz(n.baslik)} :a{sira_no[x]}, {bas}, {max(1, math.ceil(gun))}d")
    st.append("```")
    return st


# --- soy ağacı (JSON Canvas) ---

GEN, YUK, YATAY, DIKEY = 260, 60, 40, 120


@dataclass
class Kutu:
    id: str
    tur: str  # file | text
    deger: str
    renk: str = ""
    cocuklar: list[Kutu] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0
    genislik_: float = 0.0
    duzey: int = 0
    kod: str = ""  # madde kodu: düğümde görünmez, üzerine gelince (agac.json)


def _genislik(k: Kutu) -> float:
    if not k.cocuklar:
        k.genislik_ = GEN
    else:
        k.genislik_ = max(GEN, sum(_genislik(c) for c in k.cocuklar) + YATAY * (len(k.cocuklar) - 1))
    return k.genislik_


def _yerlestir(k: Kutu, sol: float, y: float, duzey: int = 0) -> None:
    k.y = y
    k.duzey = duzey
    if not k.cocuklar:
        k.x = sol + (k.genislik_ - GEN) / 2
        return
    toplam = sum(c.genislik_ for c in k.cocuklar) + YATAY * (len(k.cocuklar) - 1)
    x = sol + (k.genislik_ - toplam) / 2
    for c in k.cocuklar:
        _yerlestir(c, x, y + YUK + DIKEY, duzey + 1)
        x += c.genislik_ + YATAY
    k.x = (k.cocuklar[0].x + k.cocuklar[-1].x) / 2


def yerlesim(kok: Kutu) -> list[Kutu]:
    """Yukarıdan aşağı soy ağacı: kardeşler yan yana, üst kutu çocuklarının ortasında (§11.3)."""
    _genislik(kok)
    _yerlestir(kok, 0.0, 0.0)
    sonuc, yigin = [], [kok]
    while yigin:
        k = yigin.pop()
        sonuc.append(k)
        yigin.extend(reversed(k.cocuklar))
    return sonuc


def _durum_rengi(h: Harita, yap: list[Madde], simdi: Madde | None) -> str:
    if yap and all(m.kutu in BITMIS for m in yap):
        return RENK["bitti"]
    if simdi is not None and simdi in yap:
        return RENK["simdi"]
    if any(m.kutu == "!" for m in yap):
        return RENK["engelli"]
    if any(m.kutu == "?" for m in yap):
        return RENK["karar"]
    if any(m.kutu in "/x" for m in yap):
        return RENK["yarim"]
    return ""


def agac_maddeli(h: Harita) -> bool:
    """Başlangıç hattının `maddeler` aşaması başladıysa (dal sırası açık ya da aşama bitti) canvas alt dalları gösterir."""
    return any(m.deger("asama") == "maddeler" and (m.cocuklar or m.kutu != " ") for m in h.maddeler.values())


def _kutular(ayar: Ayar, h: Harita, maddeler: bool) -> tuple[list[Kutu], dict[int, Kutu]]:
    """Soy ağacı kutuları (yerleşimli) + alan notu -> kutu; canvas ve `agac.json` aynı yerleşimi kullanır."""
    simdi = imlec(h)

    def goreli(p: Path) -> str:
        try:
            return p.relative_to(ayar.kasa).as_posix()
        except ValueError:
            return p.as_posix()

    kok = Kutu("roadmap", "file", goreli(ayar.harita / "Roadmap.md"))
    alan_kutusu: dict[int, Kutu] = {}
    for i, k in enumerate(ayar.kategoriler):
        notlar = [n for n in h.notlar if h.not_kategori_kodu(n) == k.kod]
        if not notlar:
            continue
        kat_yol = next((n.yol for ad, n in h.kategori_notlari.items() if n.kod == k.kod), None)
        kk = Kutu(f"k{i}", "file" if kat_yol else "text", goreli(kat_yol) if kat_yol else f"## {k.ad}")
        kat_yap: list[Madde] = []
        for j, n in enumerate(notlar):
            yap = [y for m in n.maddeler if m.ust is None for y in _yapraklar(m)]
            kat_yap += yap
            ak = Kutu(f"k{i}a{j}", "file", goreli(n.yol), _durum_rengi(h, yap, simdi))
            alan_kutusu[id(n)] = ak
            if maddeler:
                for m in n.maddeler:
                    if m.ust is None:
                        ak.cocuklar.append(
                            Kutu(
                                f"k{i}a{j}m{m.numara}",
                                "text",
                                _link(m, anlasilir_ad(m)),
                                _durum_rengi(h, _yapraklar(m), simdi),
                                kod=m.kod,
                            )
                        )
            kk.cocuklar.append(ak)
        kk.renk = _durum_rengi(h, kat_yap, simdi)
        kok.cocuklar.append(kk)
    return yerlesim(kok), alan_kutusu


def canvas(ayar: Ayar, h: Harita, maddeler: bool = False) -> dict[str, Any]:
    kutular, alan_kutusu = _kutular(ayar, h, maddeler)
    nodes = []
    for ku in kutular:
        d: dict[str, Any] = {"id": ku.id, "type": ku.tur, "x": round(ku.x), "y": round(ku.y), "width": GEN, "height": YUK}
        d["file" if ku.tur == "file" else "text"] = ku.deger
        if ku.renk:
            d["color"] = ku.renk
        nodes.append(d)
    edges = []
    for ku in kutular:
        for c in ku.cocuklar:
            edges.append({"id": f"e-{ku.id}-{c.id}", "fromNode": ku.id, "fromSide": "bottom", "toNode": c.id, "toSide": "top"})
    for n in h.notlar:
        hedefler = {id(h.maddeler[d].alan) for m in n.maddeler for d in m.bagimli if d in h.maddeler} - {id(n)}
        for hid in hedefler:
            if hid in alan_kutusu and id(n) in alan_kutusu:
                a, b = alan_kutusu[id(n)], alan_kutusu[hid]
                edges.append(
                    {
                        "id": f"b-{a.id}-{b.id}",
                        "fromNode": a.id,
                        "fromSide": "right",
                        "toNode": b.id,
                        "toSide": "left",
                        "label": "bekler",
                        "color": "#888888",
                    }
                )
    return {"nodes": nodes, "edges": edges}


# --- sade özet canvas (MOT-GOR-5e): Harita.canvas not kutusu değil, sade metin kutuları ---

SADE_SUTUN, SADE_BOSLUK, SADE_DAL_SATIR, SADE_KM_SATIR = 320, 40, 4, 6
SADE_DURUM_GLIF = {"bitti": "✔", "yapiliyor": "▶", "engelli": "⛔", "karar": "❓", "iptal": "–", "bekliyor": "○"}
SADE_ANAHTAR = "\n".join(
    [
        "**Renk anahtarı**",
        "yeşil: bitti",
        "turuncu: yarım",
        "mavi: şimdi",
        "mor: kişi kararı bekliyor",
        "kırmızı: engelli",
        "renksiz: bekliyor",
        "ok: önce / sonra, `bekler` oku: bağımlılık",
    ]
)


def _cubuk(yuzde: int, n: int = 10) -> str:
    dolu = max(0, min(n, round(n * yuzde / 100)))
    return "█" * dolu + "░" * (n - dolu)


def _kisa(metin: str, n: int = 90) -> str:
    metin = " ".join(metin.split())
    return metin if len(metin) <= n else metin[: n - 1].rstrip() + "…"


def sade_canvas(ayar: Ayar, h: Harita, maddeler: bool = False) -> dict[str, Any]:
    """Yol düzeni: üstte proje / Buradasın / renk anahtarı, kilometre durakları (soldan sağa), altta ana dal sütunları."""
    from .sunum import sunum

    s = sunum(ayar, h)
    simdi = imlec(h)
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    def kutu(kid: str, x: float, y: float, w: float, hh: float, metin: str, renk: str = "") -> None:
        d: dict[str, Any] = {
            "id": kid,
            "type": "text",
            "x": round(x),
            "y": round(y),
            "width": round(w),
            "height": round(hh),
            "text": metin,
        }
        if renk:
            d["color"] = renk
        nodes.append(d)

    def ok(a: str, b: str, ya: str = "right", yb: str = "left", etiket: str = "", renk: str = "") -> None:
        e: dict[str, Any] = {"id": f"e-{a}-{b}", "fromNode": a, "fromSide": ya, "toNode": b, "toSide": yb}
        if etiket:
            e["label"] = etiket
        if renk:
            e["color"] = renk
        edges.append(e)

    p = s["proje"]
    gen_ust = 400
    kutu(
        "proje",
        0,
        0,
        gen_ust,
        120,
        f"# {p['ad']}\n{_cubuk(p['yuzde'], 20)} %{p['yuzde']}\n{p['biten']} / {p['toplam']} iş bitti",
        RENK["bitti"] if p["toplam"] and p["biten"] == p["toplam"] else "",
    )
    x_anahtar = gen_ust + SADE_BOSLUK
    if s["simdi"]:
        sd = s["simdi"]
        satir = sd["sade"] or sd["baslik"]
        kutu("buradasin", x_anahtar, 0, gen_ust, 120, f"**Buradasın**\n{_kisa(satir)}", RENK["simdi"])
        x_anahtar += gen_ust + SADE_BOSLUK
    kutu("anahtar", x_anahtar, 0, gen_ust, 120 + 40, SADE_ANAHTAR)
    y = 200.0
    onceki = ""
    kms = s["kilometreler"]
    for i, km in enumerate(kms):
        satir_no, sutun = divmod(i, SADE_KM_SATIR)
        kid = f"km{i}"
        renk = RENK["bitti"] if km["durum"] == "gecildi" else RENK["simdi"] if km["durum"] == "simdi" else ""
        kutu(
            kid,
            sutun * (SADE_SUTUN + SADE_BOSLUK),
            y + satir_no * 130,
            SADE_SUTUN,
            100,
            f"**{km['ad']}**\n{_cubuk(km['yuzde'])} %{km['yuzde']}",
            renk,
        )
        if onceki:
            if sutun:
                ok(onceki, kid)
            else:
                ok(onceki, kid, "bottom", "top")
        onceki = kid
    if kms:
        y += ((len(kms) - 1) // SADE_KM_SATIR + 1) * 130 + 40
    alan_yeri: dict[str, str] = {}
    sat_y = y
    for bas in range(0, len(s["anadallar"]), SADE_DAL_SATIR):
        sat_yuk = 0.0
        for c, dal in enumerate(s["anadallar"][bas : bas + SADE_DAL_SATIR]):
            x = c * (SADE_SUTUN + SADE_BOSLUK)
            did = f"d{bas + c}"
            kutu(
                did,
                x,
                sat_y,
                SADE_SUTUN,
                90,
                f"## {dal['ad']}\n{_cubuk(dal['yuzde'])} %{dal['yuzde']} ({dal['biten']}/{dal['toplam']})",
                RENK["simdi"] if dal["simdi"] else RENK["bitti"] if dal["toplam"] and dal["biten"] == dal["toplam"] else "",
            )
            yy = sat_y + 90 + 30
            for j, al in enumerate(dal["alanlar"]):
                n = next((n for n in h.notlar if n.yol.name == al["not"]), None)
                yap = [q for m in n.maddeler if m.ust is None for q in _yapraklar(m)] if n else []
                renk = _durum_rengi(h, yap, simdi)
                satirlar = [f"**{al['ad']}**", f"{_cubuk(al['yuzde'])} %{al['yuzde']} ({al['biten']}/{al['toplam']})"]
                acik = next((m for m in al["maddeler"] if m["simdi"]), None) or next(
                    (m for m in al["maddeler"] if m["durum"] in ("yapiliyor", "bekliyor", "engelli", "karar")), None
                )
                if acik:
                    satirlar.append(_kisa(acik["sade"] or acik["baslik"], 60))
                if maddeler:
                    for m in al["maddeler"][:8]:
                        satirlar.append(f"{SADE_DURUM_GLIF.get(m['durum'], '○')} {_kisa(m['baslik'], 40)}")
                aid = f"d{bas + c}a{j}"
                yuk = 40 + 26 * len(satirlar)
                kutu(aid, x, yy, SADE_SUTUN, yuk, "\n".join(satirlar), renk)
                ok(did if j == 0 else f"d{bas + c}a{j - 1}", aid, "bottom", "top")
                if n is not None:
                    alan_yeri[al["not"]] = aid
                yy += yuk + 20
            sat_yuk = max(sat_yuk, yy - sat_y)
        sat_y += sat_yuk + 40
    if simdi is not None and "buradasin" in {n["id"] for n in nodes}:
        hedef = alan_yeri.get(simdi.alan.yol.name) if getattr(simdi, "alan", None) is not None else None
        if hedef:
            ok("buradasin", hedef, "bottom", "top", renk=RENK["simdi"])
    verilen: set[tuple[str, str]] = set()
    for n in h.notlar:
        for m in n.maddeler:
            for d in m.bagimli:
                hd = h.maddeler.get(d)
                if hd is None or hd.alan is n:
                    continue
                a, b = alan_yeri.get(n.yol.name), alan_yeri.get(hd.alan.yol.name)
                if a and b and (a, b) not in verilen:
                    verilen.add((a, b))
                    edges.append(
                        {
                            "id": f"b-{a}-{b}",
                            "fromNode": a,
                            "fromSide": "right",
                            "toNode": b,
                            "toSide": "left",
                            "label": "bekler",
                            "color": "#888888",
                        }
                    )
    return {"nodes": nodes, "edges": edges}


def agac_json(ayar: Ayar, h: Harita, maddeler: bool = False) -> dict[str, Any]:
    """`_durum/agac.json`: her düğümün soy ağacındaki yeri (canvas ile aynı yerleşim)."""
    kutular, _ = _kutular(ayar, h, maddeler)
    dugumler = [
        {
            "id": k.id,
            "ad": Path(k.deger).stem if k.tur == "file" else k.deger,
            "not": k.deger if k.tur == "file" else "",
            "x": round(k.x),
            "y": round(k.y),
            "duzey": k.duzey,
            "kod": k.kod,
            "renk": k.renk,
        }
        for k in kutular
    ]
    cizgiler = [{"ust": k.id, "alt": c.id} for k in kutular for c in k.cocuklar]
    from .sunum import sunum

    return {"dugumler": dugumler, "cizgiler": cizgiler, "sunum": sunum(ayar, h)}


# --- tanıtım ---


def tanitim_md(ayar: Ayar, h: Harita) -> list[str]:
    from .katman import profil, sozluk_oku, tarif

    p = profil(ayar)
    amac = str(ayar.ham.get("proje", {}).get("amac", "")) or "(amaç cümlesi yok: `.yolharitasi.toml` [proje] amac; kişi onaylar)"
    st = [f"# {ayar.ad}", "", f"**Amaç:** {amac}", ""]
    diller = ", ".join(list(p.get("diller", {}))[:4]) or "—"
    st += [f"**Profil:** {diller} · manifest {len(p.get('manifestler', []))} · lisans {p.get('lisans') or '—'}", ""]
    terimler = [t for t, _, _ in sozluk_oku(ayar)][:20]
    if terimler:
        st += ["**Sözlük:** " + ", ".join(terimler) + " ([[Sözlük]])", ""]
    tr = tarif(ayar)
    if tr:
        st += ["**Tarif:** " + " · ".join(f"{a}: `{d['komut']}`" for a, d in list(tr.items())[:6]) + " ([[Tarif]])", ""]
    kms = kilometreler(ayar, h)
    if kms:
        st += ["**Kilometre taşları:** " + " · ".join(f"{a} ({b}/{n})" for a, b, n in kms), ""]
    st += ["**Kod haritası:** keşif (Y4) kurunca ilk 10 modül burada.", "", "Ayrıntı: [[Roadmap]] · [[SIMDI]]"]
    metin = "\n".join(st)
    while len(metin.encode("utf-8")) > 3072 and len(st) > 4:
        st.pop(-3)
        metin = "\n".join(st)
    return st


# --- Obsidian ---


def obsidian_url(ayar: Ayar, not_yolu: Path | None = None) -> str:
    hedef = not_yolu or ayar.harita / "Roadmap.md"
    try:
        dosya = hedef.relative_to(ayar.kasa).as_posix()
    except ValueError:
        dosya = hedef.name
    dosya = dosya.removesuffix(".md")
    kasa = str(ayar.ham.get("proje", {}).get("kasa_adi", "")) or ayar.kasa.resolve().name
    return f"obsidian://open?vault={urllib.parse.quote(kasa)}&file={urllib.parse.quote(dosya)}"


def obsidian_ac(url: str) -> None:
    if sys.platform == "win32":
        getattr(os, "startfile")(url)  # noqa: B009 — obsidian:// şeması; yalnız Windows
    else:
        webbrowser.open(url)


def agac_url(ayar: Ayar, dal: str = "") -> str:
    """yh-agac eklentisinin obsidian://yh-agac adresi (K-0067); dal verilirse o ana dal seçili."""
    kasa = str(ayar.ham.get("proje", {}).get("kasa_adi", "")) or ayar.kasa.resolve().name
    url = f"obsidian://yh-agac?vault={urllib.parse.quote(kasa)}"
    return url + (f"&dal={urllib.parse.quote(dal)}" if dal else "")


def agac_ac(ayar: Ayar, acma: bool = False, dal: str = "") -> str:
    """yh-yapilanlar / yh-tumyapilanlar sonunda çağrılır: haritayı açar, bir satır döner. `acma` ise yalnız adres;
    açma hatası komutu düşürmez, adres yazılır (K-0067, MOT-GOR-4f)."""
    url = agac_url(ayar, dal)
    if acma:
        return f"harita: {url}"
    try:
        obsidian_ac(url)
    except Exception as e:  # noqa: BLE001 — açma hiçbir koşulda komutu düşürmez
        return f"harita açılamadı ({type(e).__name__}); elle aç: {url}"
    return f"harita açıldı: {url}"


# --- hepsi ---


def obsidian_istendi(ayar: Ayar) -> bool:
    """Obsidian parçaları (Harita.canvas) isteğe bağlıdır (K-0071): `[gorunum] obsidian = true` ya da canvas zaten var."""
    return bool(ayar.ham.get("gorunum", {}).get("obsidian")) or (ayar.harita / "Harita.canvas").is_file()


def uret(ayar: Ayar, h: Harita, maddeler: bool = False) -> list[Path]:
    yollar = []
    r = ayar.harita / "Roadmap.md"
    blok_yaz(
        r,
        "roadmap",
        roadmap_md(ayar, h),
        [f"# Roadmap · {ayar.ad}", "", "Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.", ""],
    )
    yollar.append(r)
    b = ayar.harita / "Bitiş.md"
    not_yaz(b, bitis_md(ayar, h))
    yollar.append(b)
    c = ayar.harita / "Harita.canvas"
    if obsidian_istendi(ayar):  # K-0071: Obsidian isteğe bağlı; Harita.canvas varsayılan üretimde yok
        c.write_text(json.dumps(sade_canvas(ayar, h, maddeler), ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        yollar.append(c)
    a = ayar.durum_dizini / "agac.json"
    a.parent.mkdir(parents=True, exist_ok=True)
    a.write_text(
        json.dumps(agac_json(ayar, h, maddeler), ensure_ascii=False, indent=1) + chr(10), encoding="utf-8", newline=chr(10)
    )
    yollar.append(a)
    t = ayar.harita / "00 Proje Tanıtımı.md"
    not_yaz(t, tanitim_md(ayar, h))
    yollar.append(t)
    return yollar
