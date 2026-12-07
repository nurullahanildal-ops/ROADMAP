"""Fikir hattı (TASARIM §21): taslak → arastiriliyor → kanitli → yerlesti (ya da havuz / reddedildi).

Motor kartın alanlarını ve durumunu tutar, kanıtı denetler, haritada yer önerir ve maddeleri ekler. Araştırmayı Claude yapar.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any

from . import adlandir, olay
from .ayar import Ayar
from .bicim import BITMIS, Madde, Not, not_ayristir, not_yaz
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
    def geldigi(self) -> str:
        """Kartı başka projeden (sürücüden) açıldıysa o projenin adı (MOT-PRJ-2b)."""
        v = self.on.get("geldigi", "")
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


def ac(
    ayar: Ayar, baslik: str, amac: str = "", boyut: str = "", kaynak: str = "kisi", oncelik: str = "", geldigi: str = ""
) -> Kart:
    """Yakala: ucuz; araştırma sonra (§21.1). `geldigi`: kartı açan sürücü projenin adı (MOT-PRJ-2b)."""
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
    if geldigi.strip():
        st.append(f"geldigi: {geldigi.strip()}")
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
            st += [
                "<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/`"
                " `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->",
                "",
            ]
    not_yaz(yol, st)
    ek = {"geldigi": geldigi.strip()} if geldigi.strip() else {}
    olay.yaz(ayar.durum_dizini, "fikir", fikir=fid, kaynak=kaynak, **ek)
    return kart_oku(yol)


def motor_fikir_ac(surucu: Ayar, hedef: Ayar, baslik: str, **ek: str) -> Kart:
    """Sürücü oturumundan hedef motorun haritasına fikir aç; iz iki yanda kalır (F-0062, MOT-PRJ-2b).

    Hedef kartta `geldigi: <sürücü>`; sürücünün olay günlüğünde `motor_fikir` (devir kartı "Motorlara açılan" satırı).
    Sürücünün haritasına fikir ya da madde yazılmaz.
    """
    if hedef.salt_okuma:
        raise YhHata(f"{hedef.ad}: salt okunur ayar, yazılmaz")
    if hedef.kok.resolve() == surucu.kok.resolve():
        raise YhHata("hedef sürücünün kendisi; düz `yh fikir ac` kullan")
    k = ac(hedef, baslik, geldigi=surucu.ad, **ek)
    olay.yaz(surucu.durum_dizini, "motor_fikir", motor=hedef.ad, kok=str(hedef.kok), fikir=k.id, baslik=baslik.strip()[:80])
    return k


def arastir(ayar: Ayar, fid: str) -> Kart:
    k = kart_bul(ayar, fid)
    if k.durum not in ("taslak", "arastiriliyor"):
        raise YhHata(f"{k.id} durumu {k.durum}")
    _durum_yaz(k, "arastiriliyor")
    olay.yaz(ayar.durum_dizini, "fikir_arastir", fikir=k.id)
    return kart_bul(ayar, fid)


def arastirma_yaz(ayar: Ayar, fid: str, bolumler: dict[str, str], merdiven: str = "") -> Kart:
    """Verilen bölümlerin gövdesini kartta değiştirir; `merdiven` ön bilgiye girer. Öteki bölümlere dokunmaz."""
    k = kart_bul(ayar, fid)
    n = not_ayristir(k.yol)
    satirlar = list(n.satirlar[: n.govde_basi])
    atla = False
    for s in n.satirlar[n.govde_basi :]:
        if s.startswith("## "):
            ad = s[3:].strip()
            atla = ad in bolumler
            satirlar.append(s)
            if atla:
                satirlar += ["", *bolumler[ad].strip().splitlines(), ""]
        elif not atla:
            satirlar.append(s)
    not_yaz(k.yol, satirlar)
    if merdiven:
        _durum_yaz(kart_oku(k.yol), k.durum, merdiven=merdiven)
    return kart_oku(k.yol)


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
        eksik += taslak_sirasi(taslak_maddeler)[1]  # MOT-BAS-110c: olmayan / soyuna başvuru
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
    dosyalar: str = ""  # MOT-BAS-110a: `| dosyalar: a.py, b/` → yerleşen maddenin `dosyalar::`
    sonra: list[str] = field(default_factory=list)  # MOT-BAS-110c: `| sonra: 1a, 2` → dependsOn
    paralel: bool = False  # MOT-BAS-110c: `| paralel` → kardeş sırası yok


TASLAK_ANAHTARLARI = ("sade:", "dosyalar:", "sonra:")


def taslak_satiri(metin: str) -> tuple[str, dict[str, str]]:
    """`başlık | sade: … | dosyalar: a, b | sonra: 1a | paralel` → (başlık, {sade, dosyalar, sonra, paralel}).
    Bilinen işaretle başlamayan ` | ` parçası bir öncekine geri eklenir (başlıkta ya da sade'de ` | ` olabilir)."""
    parcalar = metin.split(" | ")
    baslik, alanlar, son = parcalar[0], {}, ""
    for p in parcalar[1:]:
        s = p.strip()
        ad = next((a for a in TASLAK_ANAHTARLARI if s.lower().startswith(a)), "")
        if ad:
            son = ad[:-1]
            alanlar[son] = s[len(ad) :].strip()
        elif s.lower() == "paralel":
            alanlar["paralel"], son = "evet", ""
        elif son:
            alanlar[son] += " | " + p
        else:
            baslik += " | " + p
    return baslik.strip(), alanlar


def taslak_oku(k: Kart) -> tuple[str, list[TaslakMadde]]:
    """`Yapı taslağı`: `alan: KAT-ALAN` satırı + `- 1 başlık` / `  - 1a başlık` (+ `| sade:` `| dosyalar:` `| sonra:`
    `| paralel`)."""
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
            baslik, al = taslak_satiri(m.group(3))
            t = TaslakMadde(
                m.group(2),
                baslik,
                sade=al.get("sade", ""),
                dosyalar=al.get("dosyalar", ""),
                sonra=[x for x in re.split(r"[,\s]+", al.get("sonra", "")) if x],
                paralel="paralel" in al,
            )
            if m.group(1) and ustler:
                ustler[-1].alt.append(t)
            else:
                ustler.append(t)
    return alan, ustler


def taslak_sirasi(maddeler: list[TaslakMadde]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """MOT-BAS-110c: (bağlar, sorunlar). Bağ = (madde numarası, beklediği numara, tür: `kardeş` | `açık`).

    Dosyaları ayrı iki iş bağımsız demek değildir: paralel koşuda örtük sıra yoktur. Bu yüzden alt maddeler varsayılan
    olarak bir önceki kardeşi bekler; `| paralel` bunu kaldırır, `| sonra: …` onun yerine açık sırayı koyar (ileri
    başvuru da olur). Üst maddeler yalnız açık `sonra:` ile bağlanır (dallar şerittir). Sorun: taslakta olmayan, kendine
    ya da kendi soyuna başvuru."""
    numaralar = {t.numara for t in maddeler} | {a.numara for t in maddeler for a in t.alt}
    baglar: list[tuple[str, str, str]] = []
    sorunlar: list[str] = []

    def acik(t: TaslakMadde, soy: set[str]) -> None:
        for d in t.sonra:
            if d not in numaralar:
                sorunlar.append(f"Yapı taslağı: `{t.numara}` sonra: `{d}` taslakta yok")
            elif d in soy:
                sorunlar.append(f"Yapı taslağı: `{t.numara}` sonra: `{d}` kendisi ya da soyu")
            else:
                baglar.append((t.numara, d, "açık"))

    for u in maddeler:
        acik(u, {u.numara} | {a.numara for a in u.alt})
        for i, a in enumerate(u.alt):
            acik(a, {a.numara, u.numara})
            if i and not a.sonra and not a.paralel:
                baglar.append((a.numara, u.alt[i - 1].numara, "kardeş"))
    kenar: dict[str, list[str]] = {}
    for n, d, _ in baglar:
        kenar.setdefault(n, []).append(d)
    durum: dict[str, int] = {}  # 1 yolda, 2 bitti

    def dongu(n: str) -> bool:
        durum[n] = 1
        for d in kenar.get(n, []):
            if durum.get(d) == 1 or (d not in durum and dongu(d)):
                return True
        durum[n] = 2
        return False

    if any(n not in durum and dongu(n) for n in list(kenar)):
        sorunlar.append("Yapı taslağı: sonra: başvuruları döngü kuruyor")
    return baglar, sorunlar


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


def _yer_alanlari(k: Kart, t: TaslakMadde, ust_dosyalar: str = "") -> dict[str, str]:
    """Yerleşen maddenin alanları: kaynak + kartın taslak satırındaki `| sade:` (kurala uymuyorsa yazılmaz).
    Kendi `| dosyalar:` listesi olmayan alt madde üst satırınkini alır: koşu ve dal genişliği yaprağın alanını okur."""
    from . import sadesatir

    alanlar = {"kaynak": f"[[{k.yol.stem}]]"}
    if t.sade and not sadesatir.ihlal(sadesatir.temizle(t.sade)):
        alanlar["sade"] = t.sade
    dosyalar = t.dosyalar or ust_dosyalar
    if dosyalar:  # MOT-BAS-110a: plan anında kesin liste (paralel seçim ve yazma sınırı)
        alanlar["dosyalar"] = ", ".join(p.strip().strip("`") for p in dosyalar.split(",") if p.strip())
    return alanlar


def _sira_bagla(ayar: Ayar, k: Kart, maddeler: list[TaslakMadde], numara: dict[str, str]) -> dict[str, int]:
    """MOT-BAS-110c: taslağın sırasını dependsOn olarak yazar (kardeş sırası + açık `sonra:`). Dönüş: tür başına sayı."""
    from .yeniden import bagla

    sayi = {"kardeş": 0, "açık": 0, "atlanan": 0}
    for n, d, tur in taslak_sirasi(maddeler)[0]:
        if n in numara and d in numara:
            try:
                bagla(ayar, numara[n], numara[d], f"{k.id} taslak sırası ({tur})")
            except YhHata:  # döngü / soy: doğrulama yakalar; yerleştirme yarıda kalmaz
                sayi["atlanan"] += 1
                continue
            sayi[tur] += 1
    return sayi


def _alan_hazirla(ayar: Ayar, k: Kart, secilen: str) -> str:
    """Seçilen alan haritada yoksa: kod `KAT-ALAN` biçiminde ve `KAT` bilinen kategoriyse alan kartın adıyla açılır
    (dönüş: açılan alan kodu); değilse tam `yh alan` komutunu öneren hata. Alan varsa boş döner."""
    from .islem import alan_ac

    try:
        Harita.yukle(ayar).alan_bul(secilen)
        return ""
    except YhHata:
        pass
    kod = secilen.strip().upper()
    baslik = " ".join(k.yol.stem.split(" ", 1)[-1].split()) or kod
    kat_kodu = kod.split("-", 1)[0]
    kat = next((x for x in ayar.kategoriler if x.kod.upper() == kat_kodu), None)
    kilometre = str(k.on.get("kilometre", "")).strip().removeprefix("[[").removesuffix("]]").strip()
    if kat is None or "-" not in kod:
        var = ", ".join(x.kod for x in ayar.kategoriler) or "hiç"
        km = f' --kilometre "{kilometre}"' if kilometre else ""
        raise YhHata(
            f"alan yok: {secilen}. Önce aç: yh alan {kod if '-' in kod else '<KAT-ALAN>'} \"{baslik}\" "
            f"--kategori <{var}>{km} ; sonra yeniden: yh fikir yerlestir {k.id}"
        )
    alan_ac(ayar, kod, baslik, kat.kod, kilometre=kilometre)
    olay.yaz(ayar.durum_dizini, "fikir_alan_acti", fikir=k.id, alan=kod)
    return kod


def _kapi_gorunumu(h: Harita, gizle: set[str], disari: str = "") -> Harita:
    """Haritanın denetim görünümü: `gizle` maddeleri alan profiline katılmaz (yeni maddeler birbirini doğrulamasın);
    `disari` kodlu alanın profili boşaltılır. Dosyalara dokunmaz."""
    from .tasi import _kendi_satirlari

    def sade(n: Not) -> Not:
        if disari and n.kod == disari:
            return replace(n, satirlar=[], maddeler=[])
        satirlar = list(n.satirlar)
        for m in n.maddeler:
            if m.id in gizle:
                for j in _kendi_satirlari(m):
                    satirlar[j] = ""
        return replace(n, satirlar=satirlar, maddeler=[m for m in n.maddeler if m.id not in gizle])

    g = Harita(h.ayar)
    g.__dict__.update(h.__dict__)
    g.notlar = [sade(n) for n in h.notlar]
    return g


def _kapi_yer(ayar: Ayar, h: Harita, m: Madde, yeni: set[str]) -> tuple[str, str]:
    """Yeni yaprağın L bulgusu: (özet, tek güçlü aday alan). Aday motorsa ya da aday alan çıkınca bir başkası da güçlü
    kalıyorsa aday boş döner."""
    from . import sorgu_tara
    from .sorgu_uygula import _ADAY_ALAN

    def bak(disari: str) -> str:
        g = _kapi_gorunumu(h, yeni - {m.id}, disari)
        bulgular = sorgu_tara.gecis_l(ayar, g, [])
        return next((b["ozet"] for b in bulgular if b["ozet"].split(" ", 1)[0] == m.kod), "")

    ozet = bak("")
    aday = _ADAY_ALAN.search(ozet)
    if aday is None or _ADAY_ALAN.search(bak(aday[1])):
        return ozet, ""
    return ozet, aday[1]


def kapi(ayar: Ayar, kimlikler: list[str], kendi_tasi: bool) -> dict[str, Any]:
    """Oluşturma kapısı (MOT-DZN-4a, K-0290): yalnız yeni maddeler L (yer) ve M (sıra) denetiminden geçer.

    `kendi_tasi` (kişinin fikri, alanı kişi seçmedi): yeni dalın bütün açık yaprakları aynı tek güçlü adayı gösteriyorsa
    dal kendisi taşınır (`tasi` olayı günlüğe yazar). Kalan bulgular tek soruda toplanır.
    Dönüş: `eslesme` (eski -> yeni kimlik), `bulgular` (soruya giden özetler), `soru` (süzgeç kararı; bulgu yoksa boş).
    """
    from . import sorgu_tara, suzgec, tasi

    h = Harita.yukle(ayar)
    maddeler = [h.madde(k) for k in kimlikler]
    yeni = {m.id for m in maddeler}
    eslesme: dict[str, str] = {}
    bulgular: list[tuple[str, str]] = []  # (madde kimliği, özet)
    for kok in (m for m in maddeler if m.ust is None or m.ust.id not in yeni):
        h = Harita.yukle(ayar)
        yapraklar = [
            m for m in (h.madde(i) for i in kimlikler if i not in eslesme)
            if m.yaprak and h.etkin(m) not in (*BITMIS, "-") and (m.id == kok.id or kok.id in {a.id for a in h.atalar(m)})
        ]
        yerler = [(m, *_kapi_yer(ayar, h, m, yeni)) for m in yapraklar]
        hedefler = {aday for _, _, aday in yerler}
        if kendi_tasi and len(hedefler) == 1 and "" not in hedefler:
            try:
                eslesme.update(tasi.tasi(ayar, kok.id, next(iter(hedefler))).eslesme)
                continue
            except YhHata as e:  # taşınamadı: soruya düşer, yerleştirme yarıda kalmaz
                bulgular.append((kok.id, f"{h.madde(kok.id).kod} taşınamadı: {e}"))
        bulgular.extend((m.id, ozet) for m, ozet, _ in yerler if ozet)

    h = Harita.yukle(ayar)
    simdiki = {eslesme.get(i, i) for i in yeni}
    kodlar = {h.madde(i).kod: i for i in simdiki}
    for b in sorgu_tara.gecis_m(ayar, h, []):
        anilan = [k for k in re.findall(r"[\w-]+", b["ozet"]) if k in kodlar]
        if anilan:
            bulgular.append((kodlar[anilan[0]], b["ozet"]))

    soru = ""
    if bulgular:
        metin = f"Yeni maddelerde yer / sıra: {'; '.join(o for _, o in bulgular)}. Ne yapılsın?"
        secenekler = ["Bulgudaki taşıma / sıra düzeltmesi yapılsın", "Maddeler böyle kalsın"]
        # taşıma kimlik değiştirir: otonom profil de kendisi karar vermez, tek soru kişiye gider
        # vekil taşımayı uygulamaz: "yapılsın" yazıp yapmamak yanlış kayıt olur
        oneri = secenekler[1] if ayar.vekil else secenekler[0]
        soru = suzgec.suz(ayar, metin, bulgular[0][0], secenekler, oneri, tur="yer", geri_donussuz=True).karar
    if eslesme or bulgular:
        olay.yaz(ayar.durum_dizini, "yer_kapisi", tasinan=eslesme, bulgu=len(bulgular))
    return {"eslesme": eslesme, "bulgular": [o for _, o in bulgular], "soru": soru}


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
    acilan = _alan_hazirla(ayar, k, secilen)
    eklenen: list[str] = []
    ustler: list[str] = []
    numara: dict[str, str] = {}
    for t in maddeler:
        ust = ekle(ayar, secilen, t.baslik, alanlar=_yer_alanlari(k, t))
        eklenen.append(ust)
        ustler.append(ust)
        numara[t.numara] = ust
        for a in t.alt:
            numara[a.numara] = ekle(ayar, None, a.baslik, ust=ust, alanlar=_yer_alanlari(k, a, t.dosyalar))
            eklenen.append(numara[a.numara])
    sira = _sira_bagla(ayar, k, maddeler, numara)
    denetim = kapi(ayar, eklenen, kendi_tasi=kisi_fikri and not alan)
    eklenen = [denetim["eslesme"].get(e, e) for e in eklenen]
    ustler = [denetim["eslesme"].get(u, u) for u in ustler]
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
    from .hat import dal_genisligi

    h = Harita.yukle(ayar)  # MOT-BAS-112a: yerleşen dalların ajan sayısı; eşik altında yeniden bölme önerisi
    genislik = dal_genisligi(ayar, h, [h.madde(u) for u in ustler])
    return {
        "genislik": genislik,
        "fikir": k.id,
        "sira": sira,
        "dosya_ipucu": ipuclari,
        "karar": "OTONOM" if not alan else "KISI",
        "alan": secilen,
        "alan_acildi": acilan,
        "maddeler": kodlar,
        "siralanan": len(duzen["yazilan"]),
        "denetim": denetim,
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
