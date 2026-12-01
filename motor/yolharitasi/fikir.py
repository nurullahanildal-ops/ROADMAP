"""Fikir hattı (TASARIM §21): taslak → arastiriliyor → kanitli → yerlesti (ya da havuz / reddedildi).

Motor kartın alanlarını ve durumunu tutar, kanıtı denetler, haritada yer önerir ve maddeleri ekler. Araştırmayı Claude yapar.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from . import adlandir, olay
from .ayar import Ayar
from .bicim import not_ayristir, not_yaz
from .bilgi import karar_yaz, klasor
from .harita import Harita
from .hata import YhHata
from .metin import kapsama

DURUMLAR = ("taslak", "arastiriliyor", "kanitli", "yerlesti", "havuz", "reddedildi")
BOLUMLER = (
    "Amaç",
    "Kabul",
    "Boyut gerekçesi",
    "İç tarama",
    "Dış tarama",
    "Sorgular",
    "Seçilen yol",
    "Neden hazırı değil",
    "Lisans",
    "Yapı taslağı",
    "Etki",
)
EN_AZ_DEPO = {"S": 2, "M": 3, "L": 5, "XL": 5}
ONCELIKLER = ("hemen", "normal")
KARARLAR = ("kullan", "uyarla", "ilham", "reddet")
DEPO_RE = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$")

# (sahip/ad) -> {"var": bool, "yildiz": int, "lisans": str, "guncelleme": str} ya da ağ hatasında None
Getirici = Callable[[str], dict[str, Any] | None]


@dataclass
class Depo:
    ad: str
    yildiz: str
    guncelleme: str
    lisans: str
    dil: str
    uyum: str
    karar: str
    not_: str


@dataclass
class Kart:
    id: str
    yol: Path
    on: dict[str, str | list[str]]
    bolumler: dict[str, list[str]] = field(default_factory=dict)

    @property
    def durum(self) -> str:
        v = self.on.get("durum", "")
        return v if isinstance(v, str) else ""

    @property
    def boyut(self) -> str:
        v = self.on.get("boyut", "")
        return v if isinstance(v, str) else ""

    def dolu(self, bolum: str) -> bool:
        return any(s.strip() and not s.strip().startswith(("<!--", "_doldur_")) for s in self.bolumler.get(bolum, []))

    def depolar(self) -> list[Depo]:
        sonuc = []
        for s in self.bolumler.get("Dış tarama", []):
            if not s.startswith("|") or set(s.replace("|", "").strip()) <= set("-: "):
                continue
            h = [x.strip() for x in s.strip().strip("|").split("|")]
            if len(h) < 8 or h[0].lower() in ("depo", ""):
                continue
            sonuc.append(Depo(h[0].strip("`"), *h[1:8]))
        return sonuc

    def secilen_yol(self) -> str:
        return " ".join(s.strip() for s in self.bolumler.get("Seçilen yol", []) if s.strip())


def kart_oku(yol: Path) -> Kart:
    n = not_ayristir(yol)
    bolumler: dict[str, list[str]] = {}
    simdiki: str | None = None
    for s in n.satirlar[n.govde_basi :]:
        if s.startswith("## "):
            simdiki = s[3:].strip()
            bolumler[simdiki] = []
        elif simdiki is not None:
            bolumler[simdiki].append(s)
    return Kart(n.on_str("id") or yol.stem.split(" ", 1)[0], yol, n.on, bolumler)


def kartlar(ayar: Ayar) -> list[Kart]:
    d = klasor(ayar, "fikir")
    return [kart_oku(y) for y in sorted(d.glob("F-*.md")) if not y.stem.endswith("-re")] if d.is_dir() else []


def kart_bul(ayar: Ayar, fid: str) -> Kart:
    for k in kartlar(ayar):
        if k.id == fid.upper():
            return k
    raise YhHata(f"fikir yok: {fid}")


def _durum_yaz(k: Kart, durum: str, **ek: str) -> None:
    n = not_ayristir(k.yol)
    degisen = {"durum": durum, **ek}
    for i in range(1, n.govde_basi - 1):
        anahtar = n.satirlar[i].split(":", 1)[0].strip()
        if anahtar in degisen:
            n.satirlar[i] = f"{anahtar}: {degisen.pop(anahtar)}"
    for anahtar, deger in degisen.items():
        n.satirlar.insert(n.govde_basi - 1, f"{anahtar}: {deger}")
    not_yaz(k.yol, n.satirlar)


def oncelik_yaz(ayar: Ayar, fid: str, oncelik: str) -> Kart:
    """Fikir önceliği (`hemen` | `normal`): kartın ön yüzüne `oncelik:` yazar; önem sırası "hemen"i okur (MOT-KOS-61b)."""
    if oncelik not in ONCELIKLER:
        raise YhHata("--oncelik hemen | normal")
    k = kart_bul(ayar, fid)
    _durum_yaz(k, k.durum, oncelik=oncelik)
    olay.yaz(ayar.durum_dizini, "fikir", fikir=k.id, oncelik=oncelik)
    return kart_oku(k.yol)


def ac(ayar: Ayar, baslik: str, amac: str = "", boyut: str = "", kaynak: str = "kisi", oncelik: str = "") -> Kart:
    """Yakala: ucuz; araştırma sonra (§21.1)."""
    if kaynak not in ("kisi", "ajan"):
        raise YhHata("--kaynak kisi | ajan")
    if boyut and boyut not in EN_AZ_DEPO:
        raise YhHata("boyut S | M | L | XL")
    if oncelik and oncelik not in ONCELIKLER:
        raise YhHata("--oncelik hemen | normal")
    d = klasor(ayar, "fikir")
    en = max((int(m.group(1)) for y in d.glob("F-*.md") if (m := re.match(r"F-(\d+)", y.name))), default=0) if d.is_dir() else 0
    fid = f"F-{en + 1:04d}"
    yol = d / f"{adlandir.fikir_adi(fid, baslik)}.md"
    st = ["---", "tur: fikir", f"id: {fid}", "durum: taslak", f"kaynak: {kaynak}", f"tarih: {date.today().isoformat()}"]
    if boyut:
        st.append(f"boyut: {boyut}")
    if oncelik:
        st.append(f"oncelik: {oncelik}")
    st += ["---", f"# {fid} {baslik.strip()}", ""]
    for b in BOLUMLER:
        st += [f"## {b}", ""]
        if b == "Amaç" and amac:
            st += [amac.strip(), ""]
        elif b == "Dış tarama":
            st += [
                "| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |",
                "|---|---|---|---|---|---|---|---|",
                "",
            ]
        elif b == "Yapı taslağı":
            st += ["<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · dependsOn / kilometre / efor -->", ""]
    not_yaz(yol, st)
    olay.yaz(ayar.durum_dizini, "fikir", fikir=fid, kaynak=kaynak)
    return kart_oku(yol)


def arastir(ayar: Ayar, fid: str) -> Kart:
    k = kart_bul(ayar, fid)
    if k.durum not in ("taslak", "arastiriliyor"):
        raise YhHata(f"{k.id} durumu {k.durum}")
    _durum_yaz(k, "arastiriliyor")
    olay.yaz(ayar.durum_dizini, "fikir_arastir", fikir=k.id)
    return kart_bul(ayar, fid)


def github_getir(depo: str) -> dict[str, Any] | None:
    """GitHub API'den yalnız depo adı gider (gizli bilgi yok, §21.4). Ağ hatasında None."""
    istek = urllib.request.Request(
        f"https://api.github.com/repos/{depo}", headers={"User-Agent": "yolharitasi", "Accept": "application/vnd.github+json"}
    )
    try:
        with urllib.request.urlopen(istek, timeout=10) as r:
            v = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"var": False} if e.code == 404 else None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None
    return {
        "var": True,
        "yildiz": v.get("stargazers_count"),
        "guncelleme": str(v.get("pushed_at", ""))[:10],
        "lisans": ((v.get("license") or {}).get("spdx_id") or ""),
        "arsiv": bool(v.get("archived")),
    }


def dogrula(ayar: Ayar, fid: str, getir: Getirici | None = None, ag: str | None = None) -> dict[str, Any]:
    """Kanıt kartı tamam mı (§21.3). Tamamsa `kanitli`; değilse `arastiriliyor`da kalır."""
    k = kart_bul(ayar, fid)
    eksik: list[str] = []
    uyari: list[str] = []
    if not k.boyut:
        eksik.append("boyut (ön bilgi)")
    for b in BOLUMLER:
        if b == "Neden hazırı değil":
            continue
        if b == "Lisans" and not any(d.karar in ("kullan", "uyarla") for d in k.depolar()):
            continue
        if not k.dolu(b):
            eksik.append(f"bölüm: {b}")
    depolar = k.depolar()
    gerekli = EN_AZ_DEPO.get(k.boyut, 2)
    # Merdiven 0-2. basamakta durduysa (gereksiz / projede var / platform yapıyor) dış tarama gerekmez (reference/fikir.md).
    basamak = str(k.on.get("merdiven", "")).strip()
    if basamak in ("0", "1", "2"):
        gerekli = 0
    ag = ag or str(ayar.ham.get("arastirma", {}).get("ag", "sor"))
    # MOT-BAS-20: ağ kapalıyken dış tarama yapılamaz; depo şartı aranmaz, kart iç taramayla kanıtlanır ama doğrulanmamış
    # sayılır (yerleştirme kişi onayına düşer). Depo hafızadan uydurulmaz.
    ag_kapali_atla = ag == "kapali" and gerekli > 0
    if ag_kapali_atla:
        uyari.append(f"dış tarama yapılmadı (ag = kapali): {gerekli} depo şartı aranmadı; ağ açılınca yeniden doğrula")
        gerekli = 0
    if len(depolar) < gerekli:
        eksik.append(f"depo sayısı {len(depolar)} < {gerekli} (boyut {k.boyut or '?'})")
    for d in depolar:
        if not DEPO_RE.match(d.ad):
            eksik.append(f"depo adı `sahip/ad` değil: {d.ad}")
        if d.karar not in KARARLAR:
            eksik.append(f"{d.ad}: karar {' | '.join(KARARLAR)} olmalı ({d.karar})")
        if d.karar in ("kullan", "uyarla") and (not d.lisans or d.lisans in ("?", "-")):
            eksik.append(f"{d.ad}: lisans satırı yok")
    _, taslak_maddeler = taslak_oku(k)
    if k.dolu("Yapı taslağı"):
        for t in taslak_maddeler:
            if not t.alt:
                eksik.append(f"Yapı taslağı: `{t.numara} {t.baslik}` alt maddesiz (alan › madde › alt madde)")
        if not taslak_maddeler:
            eksik.append("Yapı taslağı: madde yok (alan › madde › alt madde)")
    yol = k.secilen_yol().lower()
    if ("yaz" in yol or "yeni yapı" in yol) and not k.dolu("Neden hazırı değil"):
        eksik.append("yazılacak: `Neden hazırı değil` gerekçesi yok")

    dogrulanmadi = False
    if ag == "izinli":
        getir = getir or github_getir
        for d in depolar:
            if not DEPO_RE.match(d.ad):
                continue
            r = getir(d.ad)
            if r is None:
                dogrulanmadi = True
            elif not r.get("var"):
                eksik.append(f"depo yok (uydurma?): {d.ad}")
            else:
                if r.get("lisans") and d.lisans and d.lisans.upper() != str(r["lisans"]).upper():
                    uyari.append(f"{d.ad}: lisans kartta {d.lisans}, GitHub {r['lisans']}")
                if r.get("arsiv"):
                    uyari.append(f"{d.ad}: arşivlenmiş")
    else:
        dogrulanmadi = bool(depolar) or ag_kapali_atla
    sonuc: dict[str, Any] = {"fikir": k.id, "eksik": eksik, "uyari": uyari, "dogrulanmadi": dogrulanmadi}
    if eksik:
        if k.durum == "taslak":
            _durum_yaz(k, "arastiriliyor")
        sonuc["durum"] = "arastiriliyor"
    else:
        _durum_yaz(k, "kanitli", dogrulandi="hayir" if dogrulanmadi else "evet")
        sonuc["durum"] = "kanitli"
    olay.yaz(ayar.durum_dizini, "fikir_dogrula", fikir=k.id, durum=sonuc["durum"], eksik=len(eksik), dogrulanmadi=dogrulanmadi)
    return sonuc


@dataclass
class TaslakMadde:
    numara: str
    baslik: str
    alt: list[TaslakMadde] = field(default_factory=list)
    sade: str = ""


def taslak_oku(k: Kart) -> tuple[str, list[TaslakMadde]]:
    """`Yapı taslağı`: `alan: KAT-ALAN` satırı + `- 1 başlık` / `  - 1a başlık`."""
    alan = ""
    ustler: list[TaslakMadde] = []
    for s in k.bolumler.get("Yapı taslağı", []):
        if s.strip().startswith("<!--"):
            continue
        m = re.match(r"^\s*alan:\s*([A-ZÇĞİÖŞÜ0-9-]+)", s)
        if m:
            alan = m.group(1)
            continue
        m = re.match(r"^(\s*)- (\S+)\s+(.+)$", s)
        if m:
            baslik, _, sade_ = m.group(3).partition(" | sade:")
            t = TaslakMadde(m.group(2), baslik.strip(), sade=sade_.strip())
            if m.group(1) and ustler:
                ustler[-1].alt.append(t)
            else:
                ustler.append(t)
    return alan, ustler


def adaylar(ayar: Ayar, k: Kart) -> list[tuple[float, str]]:
    """Beyin fikri haritayla eşler: alan / kategori adı ve amaç sözcükleri (§21.6). En çok 3 aday."""
    h = Harita.yukle(ayar)
    metin = " ".join([k.yol.stem, *k.bolumler.get("Amaç", []), *k.bolumler.get("Kabul", [])])
    puanlar = []
    for n in h.notlar:
        hedef = " ".join([n.baslik, h.kategori_adi(n), *(s for s in n.satirlar[n.govde_basi :] if s.startswith("Amaç"))])
        puanlar.append((round(kapsama(metin, hedef), 2), n.kod))
    taslak_alan, _ = taslak_oku(k)
    if taslak_alan:
        puanlar = [(p + (1.0 if kod == taslak_alan else 0.0), kod) for p, kod in puanlar]
    return sorted((p for p in puanlar if p[0] > 0), key=lambda x: -x[0])[:3]


def _yer_alanlari(k: Kart, t: TaslakMadde) -> dict[str, str]:
    """Yerleşen maddenin alanları: kaynak + kartın taslak satırındaki `| sade:` (kurala uymuyorsa yazılmaz)."""
    from . import sadesatir

    alanlar = {"kaynak": f"[[{k.yol.stem}]]"}
    if t.sade and not sadesatir.ihlal(sadesatir.temizle(t.sade)):
        alanlar["sade"] = t.sade
    return alanlar


def yerlestir(ayar: Ayar, fid: str, alan: str = "", yapisal: bool = False) -> dict[str, Any]:
    """Kişinin fikri ve yapısal değilse en iyi aday otomatik; değilse öneri (fikir `[?]` olur)."""
    from .islem import ekle

    k = kart_bul(ayar, fid)
    if k.durum != "kanitli":
        raise YhHata(f"{k.id} durumu {k.durum}: önce `yh fikir dogrula`")
    if str(k.on.get("dogrulandi", "")) == "hayir" and not alan:
        raise YhHata(f"{k.id} depoları ağdan doğrulanmadı: yerleştirme kişi onayına düşer (--alan ile kişi seçer)")
    taslak_alan, maddeler = taslak_oku(k)
    if not maddeler:
        raise YhHata(f"{k.id} `Yapı taslağı` boş")
    aday = adaylar(ayar, k)
    secilen = alan or taslak_alan or (aday[0][1] if aday else "")
    kisi_fikri = k.on.get("kaynak") == "kisi"
    if not alan and (not kisi_fikri or yapisal or not secilen):
        _durum_yaz(k, "kanitli", yerlesim="oneri")
        olay.yaz(ayar.durum_dizini, "fikir_oneri", fikir=k.id, adaylar=[a[1] for a in aday])
        return {"fikir": k.id, "karar": "SOR", "adaylar": aday}
    eklenen: list[str] = []
    for t in maddeler:
        ust = ekle(ayar, secilen, t.baslik, alanlar=_yer_alanlari(k, t))
        eklenen.append(ust)
        for a in t.alt:
            eklenen.append(ekle(ayar, None, a.baslik, ust=ust, alanlar=_yer_alanlari(k, a)))
    h = Harita.yukle(ayar)
    kodlar = [h.madde(e).kod for e in eklenen]
    _durum_yaz(k, "yerlesti", maddeler=", ".join(eklenen))
    olay.yaz(ayar.durum_dizini, "fikir_yerlesti", fikir=k.id, alan=secilen, maddeler=kodlar)
    from . import onemsira

    duzen = onemsira.duzenle(ayar, True)
    from . import dosya_tahmin

    ipuclari = {
        m.kod: ip for m in (h.madde(e) for e in eklenen) if m.yaprak and (ip := dosya_tahmin.ipucu(ayar, h, m))
    }  # MOT-KOS-68b: dosya listesi olmayan yeni madde tahminle gelir
    return {
        "fikir": k.id,
        "dosya_ipucu": ipuclari,
        "karar": "OTONOM" if not alan else "KISI",
        "alan": secilen,
        "maddeler": kodlar,
        "siralanan": len(duzen["yazilan"]),
    }


def reddet(ayar: Ayar, fid: str, neden: str) -> str:
    if not neden.strip():
        raise YhHata("--neden gerekli (karar notu olur)")
    k = kart_bul(ayar, fid)
    kk = karar_yaz(
        ayar,
        f"{k.id} fikri: {k.yol.stem.split(' ', 1)[-1]}",
        f"reddedildi: {neden.strip()}",
        "proje",
        konu=f"fikir-{k.id}",
        kaynak="kisi",
    )
    _durum_yaz(k, "reddedildi", karar=kk.id)
    olay.yaz(ayar.durum_dizini, "fikir_red", fikir=k.id, karar=kk.id)
    return kk.id


def havuza(ayar: Ayar, fid: str) -> None:
    k = kart_bul(ayar, fid)
    _durum_yaz(k, "havuz")
    olay.yaz(ayar.durum_dizini, "fikir_havuz", fikir=k.id)
