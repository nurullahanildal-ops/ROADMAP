"""Güvenlik açıkları: kayıtlı `guvenlik` sorunlarının durum listesi (MOT-BAS-37b, F-0030).

Durum sorun kaydından türetilir, ayrı dosya tutulmaz:
- `acik`: `durum: acik`.
- `duzeldi`: `durum: kapali`, genel denetim eşlemesi yok.
- `dogrulandi`: `durum: kapali` + `dogrulama: dogrulandi` (düzeltme genel denetimle doğrulandı).
- `curutuldu`: `durum: kapali` + `dogrulama: curutuldu` (denetim açığın gerçek olmadığını gösterdi).

`dogrulama:` alanını genel denetim eşlemesi yazar (`yh guvenlik al`, MOT-BAS-39d). Açık kayıtta eşleme varsa durum `acik`
kalır, satıra `denetim:` olarak eklenir.

Kurulum taraması (MOT-BAS-38a): başlangıç hattının `guvenlik` aşaması (şablonda `test`ten sonra) `yh guvenlik tara` ile
kapanır. Tarama `backend.denetle`nin gizli bilgi, git ve SQL birleştirme bulguları ile hedefteki talimat enjeksiyonu
izlerini (`guvenlik_talimat`, MOT-DVR-2b) ciddiyetle
`guvenlik` sorunu yapar; kritik açık aşamayı durdurur (`[!]` + P0 çözüm), ötekiler kayıt olarak kalır, iş sürer.

Yarım proje zinciri (MOT-BAS-38c): `yh guvenlik tara --tur` yarım hattın adımıdır (araç denetiminden sonra, boşluktan önce);
açıklar kurulumun güvenlik adımı maddesine bağlanır, kritik açık yokken zincir kaydı yazılır, varken `yh yarim --hepsi` durur.

Dış araçlar (MOT-BAS-38b): gitleaks (gizli bilgi, git geçmişi dahil) ve osv-scanner (bağımlılık açığı) kuruluysa aynı
taramada çalışır, JSON çıktısı `Acik`e döner (gizli değer okunmaz, `--redact`). Kurulu değilse çıktıda kurulum önerisi
çıkar: kurmak kişiye; yh araç kurmaz, indirmez. yh'nin zaten bulduğu dosya:satır yinelenmez.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar
from .backend import SINAMA_BASLIK, SINAMA_YOL, Bulgu
from .bicim import BITMIS
from .harita import Harita, Sorun
from .hata import YhHata
from .islem import CIDDIYETLER

DURUMLAR = ("acik", "duzeldi", "dogrulandi", "curutuldu")
DURUM_ADI = {"acik": "Açık", "duzeldi": "Düzeldi", "dogrulandi": "Doğrulandı", "curutuldu": "Çürütüldü"}
DOGRULAMALAR = ("dogrulandi", "curutuldu")


def durum(s: Sorun) -> str:
    if s.durum == "acik":
        return "acik"
    return s.dogrulama if s.dogrulama in DOGRULAMALAR else "duzeldi"


def _sira(s: Sorun) -> tuple[int, str]:
    c = CIDDIYETLER.index(s.ciddiyet) if s.ciddiyet in CIDDIYETLER else len(CIDDIYETLER)
    return c, s.id


def acikler(h: Harita) -> dict[str, list[Sorun]]:
    """Durum → ciddiyet sırasıyla (kritik önce) güvenlik sorunları; boş durum da anahtar olarak bulunur."""
    gruplar: dict[str, list[Sorun]] = {d: [] for d in DURUMLAR}
    for s in h.sorunlar.values():
        if s.tur == "guvenlik":
            gruplar[durum(s)].append(s)
    for liste_ in gruplar.values():
        liste_.sort(key=_sira)
    return gruplar


def _satir(h: Harita, s: Sorun) -> str:
    m = h.maddeler.get(s.madde)
    st = f"- {s.id} [{s.ciddiyet or '?'}] {s.baslik} · madde {m.kod if m else s.madde}"
    c = h.maddeler.get(s.cozum)
    if c is not None:
        st += f" · çözüm {c.kod}"
    if s.durum == "acik" and s.dogrulama:
        st += f" · denetim: {s.dogrulama}"
    return st


def liste(h: Harita, suzgec: str = "") -> str:
    """`yh guvenlik liste [--durum X]`: kayıtlı açıklar tek listede, durumlara göre gruplu (boş grup yazılmaz)."""
    if suzgec and suzgec not in DURUMLAR:
        raise YhHata(f"--durum {'|'.join(DURUMLAR)}")
    gruplar = acikler(h)
    toplam = sum(len(v) for v in gruplar.values())
    if not toplam:
        return "Kayıtlı güvenlik açığı yok."
    ozet = " · ".join(f"{DURUM_ADI[d].lower()} {len(v)}" for d, v in gruplar.items() if v)
    st = [f"Güvenlik açıkları: {toplam} ({ozet})"]
    for d in (suzgec,) if suzgec else DURUMLAR:
        if gruplar[d]:
            st.append(f"## {DURUM_ADI[d]} ({len(gruplar[d])})")
            st.extend(_satir(h, s) for s in gruplar[d])
    if suzgec and not gruplar[suzgec]:
        st.append(f"{DURUM_ADI[suzgec]} durumunda açık yok.")
    return "\n".join(st)


# --- kurulum taraması (MOT-BAS-38a): hat `guvenlik` aşaması, `yh guvenlik tara` ------------------------------------------

TARA_OLAY = "guvenlik_tara"
YER_SINIR = 3  # açık başına belirtiye yazılan yer


@dataclass
class Acik:
    """Taramanın bulduğu açık (henüz kayıt değil). Gizli değerin kendisi taşınmaz: yalnız tür ve dosya:satır."""

    ciddiyet: str
    baslik: str
    yerler: list[str]
    oneri: str
    kaynak: str = "yh"  # yh | gitleaks | osv-scanner (MOT-BAS-38b)


def _ciddiyet(b: Bulgu) -> str:
    """Backend bulgusunun güvenlik ciddiyeti; güvenlik dışı bulguda boş."""
    if b.konu == "gizli":
        if b.baslik.startswith("Gizli dosya git'te"):
            return "kritik"  # geçmişte kalır: anahtar döndürülmeli
        if b.baslik.startswith(SINAMA_BASLIK):
            return "dusuk"  # sınama verisi: çoğunlukla sahte değer, kişi gözden geçirir; hattı durdurmaz (MOT-BAS-127)
        if b.baslik.startswith("Kodda gizli bilgi"):
            return "yuksek" if "ataması" in b.baslik else "kritik"  # ad = değer ataması sezgisel; biçimli anahtar kesin
        return "orta"  # .gitignore'da değil: henüz sızmadı
    if b.konu == "veri" and b.tur == "sorun" and b.baslik.startswith("SQL sorgusu dize"):
        return "yuksek"
    return ""


def bulgular(ayar: Ayar) -> list[Acik]:
    """yh taraması: `backend.denetle` gizli bilgi + git + SQL birleştirme bulguları ile talimat enjeksiyonu kalıpları
    (`guvenlik_talimat.tara`, MOT-DVR-2b), ciddiyet sırasıyla."""
    from . import guvenlik_talimat
    from .backend import denetle

    sonuc = [Acik(c, b.baslik, b.kanit, b.oneri) for b in denetle(ayar).bulgular if (c := _ciddiyet(b))]
    return _sirala(sonuc + guvenlik_talimat.tara(ayar.kod_kok))


def _sirala(liste: list[Acik]) -> list[Acik]:
    return sorted(liste, key=lambda a: (CIDDIYETLER.index(a.ciddiyet), a.baslik))


# --- Dış araçlar (MOT-BAS-38b): kuruluysa çalışır, çıktı Acik'e döner; kurmak kişiye (yh kurmaz, indirmez) ---

DIS_SURE = 300  # sn; araç başına
KURULUM = {
    "gitleaks": "go install github.com/zricethezav/gitleaks/v8@latest ya da github.com/gitleaks/gitleaks/releases",
    "osv-scanner": "go install github.com/google/osv-scanner/v2/cmd/osv-scanner@latest ya da google.github.io/osv-scanner",
}
GENEL_KURAL = {"generic-api-key"}  # gitleaks sezgisel kuralı: kesin biçim değil, yuksek
OSV_ETIKET = {"CRITICAL": "kritik", "HIGH": "yuksek", "MODERATE": "orta", "MEDIUM": "orta", "LOW": "dusuk"}


def _bul(ad: str) -> str:
    """Aracın yolu; kurulu değilse boş. Testler bunu değiştirir."""
    return shutil.which(ad) or ""


def _kos(komut: list[str], kok: Path) -> tuple[int, str, str]:
    """Aracı çalıştırır: (çıkış kodu, stdout, stderr). Testler bunu değiştirir."""
    r = subprocess.run(komut, cwd=kok, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=DIS_SURE)
    return r.returncode, r.stdout, r.stderr


def _goreli(yol: str, kok: Path) -> str:
    y = yol.replace("\\", "/")
    k = str(kok).replace("\\", "/").rstrip("/") + "/"
    if y.casefold().startswith(k.casefold()):
        y = y[len(k) :]
    return y.removeprefix("./")


def gitleaks_coz(veri: Any, kok: Path) -> list[Acik]:
    """gitleaks JSON raporu (bulgu listesi) -> kural başına bir Acik. Secret / Match alanları hiç okunmaz."""
    kume: dict[str, tuple[str, list[str]]] = {}
    for b in veri if isinstance(veri, list) else []:
        if not isinstance(b, dict):
            continue
        kural = str(b.get("RuleID") or "bilinmeyen")
        ad = str(b.get("Description") or kural)
        yer = f"{_goreli(str(b.get('File', '')), kok)}:{b.get('StartLine', '?')}"
        if sha := str(b.get("Commit") or "")[:7]:
            yer += f"@{sha}"
        kume.setdefault(kural, (ad, []))[1].append(yer)
    sonuc = []
    for kural, (ad, yerler) in kume.items():
        tarihte = any("@" in y for y in yerler)
        sonuc.append(
            Acik(
                "yuksek" if kural in GENEL_KURAL else "kritik",
                f"gitleaks: {ad} ({len(yerler)} yer)",
                sorted(set(yerler)),
                "değeri koddan çıkar, ortam değişkenine taşı, anahtarı döndür"
                + ("; git geçmişinde: geçmişten temizle (git filter-repo)" if tarihte else ""),
                "gitleaks",
            )
        )
    return sonuc


def _osv_ciddiyet(grup: dict[str, Any], aciklar: list[dict[str, Any]]) -> str:
    try:
        puan = float(grup.get("max_severity") or "")
    except ValueError:
        puan = -1.0
    if puan >= 0:
        return "kritik" if puan >= 9 else "yuksek" if puan >= 7 else "orta" if puan >= 4 else "dusuk"
    etiket = [OSV_ETIKET.get(str((v.get("database_specific") or {}).get("severity", "")).upper(), "") for v in aciklar]
    return min((e for e in etiket if e), key=CIDDIYETLER.index, default="orta")


def osv_coz(veri: Any, kok: Path) -> list[Acik]:
    """osv-scanner JSON raporu -> paket başına bir Acik (ciddiyet = paketin en ağır açığı; yer = kilit dosyası)."""
    kume: dict[tuple[str, str], Acik] = {}
    for r in (veri or {}).get("results", []) if isinstance(veri, dict) else []:
        kaynak = _goreli(str((r.get("source") or {}).get("path", "")), kok)
        for p in r.get("packages") or []:
            pk = p.get("package") or {}
            aciklar = [v for v in p.get("vulnerabilities") or [] if isinstance(v, dict)]
            gruplar = [g for g in p.get("groups") or [] if isinstance(g, dict)] or [{"ids": [v.get("id") for v in aciklar]}]
            if not aciklar:
                continue
            c = min((_osv_ciddiyet(g, aciklar) for g in gruplar), key=CIDDIYETLER.index)
            ad, eko = str(pk.get("name", "?")), str(pk.get("ecosystem", "?"))
            kimlik = [str(g["ids"][0]) for g in gruplar if g.get("ids")]
            if (a := kume.get((eko, ad))) is not None:
                a.yerler.append(kaynak)
                continue
            kume[(eko, ad)] = Acik(
                c,
                f"Bağımlılık açığı: {ad} ({eko}) · {len(gruplar)} açık",
                [kaynak],
                f"{ad} {pk.get('version', '')} sürümünü yükselt (osv-scanner fix); kimlik: {', '.join(kimlik[:4])}",
                "osv-scanner",
            )
    return list(kume.values())


def _gitleaks(yol: str, kok: Path) -> tuple[list[Acik], str]:
    with tempfile.TemporaryDirectory() as td:
        rapor = Path(td) / "gitleaks.json"
        komut = [yol, "detect", "--source", ".", "--no-banner", "--redact", "--exit-code", "0"]
        komut += ["--report-format", "json", "--report-path", str(rapor)]
        if not (kok / ".git").exists():
            komut.append("--no-git")
        rc, _, hata = _kos(komut, kok)
        metin = rapor.read_text(encoding="utf-8") if rapor.exists() else ""
    if rc != 0 and not metin.strip():
        return [], f"gitleaks hata verdi (çıkış {rc}): {hata.strip()[:120]}"
    liste = gitleaks_coz(json.loads(metin or "[]"), kok)
    return liste, f"gitleaks çalıştı: {sum(len(a.yerler) for a in liste)} bulgu"


def _osv(yol: str, kok: Path) -> tuple[list[Acik], str]:
    rc, cikti, hata = _kos([yol, "--format", "json", "--recursive", "."], kok)
    if rc == 128 or (rc in (0, 1) and not cikti.strip()):
        return [], "osv-scanner çalıştı: paket / kilit dosyası yok"
    if rc not in (0, 1):
        return [], f"osv-scanner hata verdi (çıkış {rc}): {hata.strip()[:120]}"
    liste = osv_coz(json.loads(cikti), kok)
    return liste, f"osv-scanner çalıştı: {len(liste)} açıklı paket"


def dis_tara(ayar: Ayar) -> tuple[list[Acik], list[str]]:
    """Kurulu dış araçları çalıştırır. Döner: (açıklar, araç başına bir not). Kurulu değilse kurulum kişiye önerilir;
    yh araç kurmaz, indirmez. Bozuk çıktı / hata taramayı durdurmaz, nota yazılır."""
    acik: list[Acik] = []
    notlar: list[str] = []
    for ad, kos in (("gitleaks", _gitleaks), ("osv-scanner", _osv)):
        if not (yol := _bul(ad)):
            notlar.append(f"{ad} kurulu değil (kurmak kişiye: {KURULUM[ad]})")
            continue
        try:
            liste, notu = kos(yol, ayar.kod_kok)
        except (OSError, subprocess.SubprocessError, ValueError) as e:  # json.JSONDecodeError ValueError'dur
            liste, notu = [], f"{ad} çıktısı okunamadı: {type(e).__name__}"
        acik += liste
        notlar.append(notu)
    return acik, notlar


def _birlestir(yh: list[Acik], dis: list[Acik]) -> list[Acik]:
    """yh'nin zaten bulduğu dosya:satır dış araçta yinelenmez; tüm yerleri yinelenen dış açık düşer."""
    gorulen = {y for a in yh for y in a.yerler}
    sonuc = list(yh)
    for a in dis:
        a.yerler = [y for y in a.yerler if y.split("@")[0] not in gorulen]
        if a.yerler:
            sonuc.append(a)
    return _sirala(sonuc)


def _anahtar(baslik: str) -> str:
    """Aynı açığın anahtarı: sayılar (yer sayısı) değişse de aynı."""
    return re.sub(r"\s+", " ", re.sub(r"\d+", "", baslik)).strip().casefold()


def _yer(a: Acik) -> str:
    fazla = len(a.yerler) - YER_SINIR
    return ", ".join(a.yerler[:YER_SINIR]) + (f" (+{fazla})" if fazla > 0 else "")


# --- Sınama verisi ağı (MOT-BAS-139, ders: sınama verisindeki sahte anahtar kritik sayıldı) -----------------------------
# backend kendi taramasında sınama yolunu ayırır (MOT-BAS-127); dış araç (gitleaks …) ve gelecekteki kaynaklar ayırmaz. Son
# ağ: kritik / yüksek açığın test / fixture / değerlendirme yolundaki yerleri ayrı başlığa, düşük ciddiyete iner. Git
# geçmişindeki gizli dosya istisna: geçmişte kalan dosya sahte olsa da kişi bakar.
YER_SAYI = re.compile(r"\s*\(\d+ yer\)")


def _dosya(yer: str) -> str:
    return yer.split("@", 1)[0].rsplit(":", 1)[0].replace("\\", "/")


def sinama_yeri(yer: str) -> bool:
    """`dosya:satır[@sha]` sınama verisi yolunda mı (test, fixture, değerlendirme takımı)."""
    return bool(SINAMA_YOL.search(_dosya(yer)))


def sinama_ayir(liste: list[Acik]) -> list[Acik]:
    """Kritik / yüksek açığın sınama yolundaki yerlerini düşük ciddiyetli ayrı açığa ayırır; yalnız sınama yerli açık
    bütünüyle düşer. Gerçek koddaki yer ciddiyetini korur."""
    sonuc: list[Acik] = []
    for a in liste:
        if a.ciddiyet not in ("kritik", "yuksek") or a.baslik.startswith(("Gizli dosya git'te", SINAMA_BASLIK)):
            sonuc.append(a)
            continue
        snm = [y for y in a.yerler if sinama_yeri(y)]
        if not snm:
            sonuc.append(a)
            continue
        gercek = [y for y in a.yerler if not sinama_yeri(y)]
        ad = YER_SAYI.sub("", a.baslik)
        if gercek:
            baslik = YER_SAYI.sub(f" ({len(gercek)} yer)", a.baslik) if YER_SAYI.search(a.baslik) else a.baslik
            sonuc.append(Acik(a.ciddiyet, baslik, gercek, a.oneri, a.kaynak))
        sonuc.append(
            Acik(
                "dusuk",
                f"{SINAMA_BASLIK}: {ad} ({len(snm)} yer)",
                snm,
                "sahte değer mi bak; gerçekse döndür. Sahte değeri parça parça kur, taramaya takılmasın",
                a.kaynak,
            )
        )
    return _sirala(sonuc)


def klasor_sayim(yerler: list[str]) -> str:
    """Değer yazdırmadan yerlerin üst klasör başına sayımı: `tests 5 · app 1` (kritik açığı kapatmadan önce bakılır)."""
    say: dict[str, int] = {}
    for y in yerler:
        parca = _dosya(y).split("/")
        k = parca[0] if len(parca) > 1 else "."
        say[k] = say.get(k, 0) + 1
    return " · ".join(f"{k} {n}" for k, n in sorted(say.items(), key=lambda x: (-x[1], x[0])))


def _acik_kayitlar(h: Harita) -> dict[str, Sorun]:
    """Anahtar → açık sorun. `guvenlik` kaydı önceliklidir; yoksa aynı belirtiyi başka adımın (mimari / backend: `engel`)
    açtığı kayıt sayılır (MOT-BAS-130)."""
    sirali = sorted(
        (s for s in h.sorunlar.values() if s.durum == "acik" and s.tur in ("guvenlik", "engel", "hata", "borc")),
        key=lambda s: s.tur == "guvenlik",
    )
    return {_anahtar(s.baslik): s for s in sirali}


def _guncelle(ayar: Ayar, s: Sorun, a: Acik, yer: str) -> list[str]:
    """Var olan açık kaydı taramanın son haliyle günceller (MOT-BAS-130): tür `guvenlik` olur, ciddiyet yalnız yükselir,
    `Güncel:` satırı son yerleri tutar. Yeni sorun ve çözüm maddesi açılmaz. Dönüş: neyin değiştiği."""
    from . import islem
    from .bicim import not_ayristir, not_yaz

    degisen: list[str] = []
    with olay.Kilit(ayar.durum_dizini):
        if s.tur != "guvenlik":
            islem._on_ayarla(s.yol, "sorun_turu", "guvenlik")
            degisen.append(f"tür {s.tur} → guvenlik")
        if s.ciddiyet not in CIDDIYETLER or CIDDIYETLER.index(a.ciddiyet) < CIDDIYETLER.index(s.ciddiyet):
            islem._on_ayarla(s.yol, "ciddiyet", a.ciddiyet)
            degisen.append(f"ciddiyet {a.ciddiyet}")
        satir = f"- Güncel (güvenlik taraması, {a.kaynak}): {yer} · öneri: {a.oneri}"
        satirlar = not_ayristir(s.yol).satirlar
        if satir not in satirlar:
            i = next((i for i, x in enumerate(satirlar) if x.startswith("- Güncel (güvenlik taraması")), None)
            if i is None:
                satirlar.append(satir)
            else:
                satirlar[i] = satir
            not_yaz(s.yol, satirlar)
            degisen.append("yerler")
    return degisen


def tara(ayar: Ayar, dugum: str = "", kuru: bool = False) -> str:
    """`yh guvenlik tara [--dugum ID] [--kuru]`: projeyi tarar, her yeni açığı `guvenlik` sorunu olarak kaydeder (kritik =
    engel + P0 çözüm, öteki yalnız kayıt). Düğüm verilmezse açık hattın `guvenlik` aşaması. Aynı belirtili açık sorun
    varsa (başka adımın `engel` kaydı da) yenisi açılmaz, var olan güncellenir (MOT-BAS-130); kapanmış açık geri gelirse yeni
    kayıt olur (gerileme). `--kuru` yalnız gösterir."""
    from . import islem
    from .hat import _asama

    h = Harita.yukle(ayar)
    if dugum:
        dm = h.madde(dugum)
    elif (dm := _asama(h, "guvenlik")) is None and not kuru:
        raise YhHata("açık `guvenlik` aşaması yok: --dugum <ID> ver (bulgunun bağlanacağı madde) ya da --kuru")
    dis, notlar = dis_tara(ayar)
    liste = sinama_ayir(_birlestir(bulgular(ayar), dis))
    var = _acik_kayitlar(h)
    # MOT-BAS-139: kapanmış açık aynı anahtarla dönerse döngüdür; kapatmak yetmedi, kod ya da tarama kuralı düzelmeli
    kapali = {_anahtar(s.baslik): s for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum != "acik"}
    st: list[str] = []
    yeni = 0
    geri: list[str] = []
    for a in liste:
        yer = _yer(a)
        if a.ciddiyet == "kritik":
            yer += f" · klasör: {klasor_sayim(a.yerler)}"
        if (s := var.get(_anahtar(a.baslik))) is not None:
            degisen = [] if kuru else _guncelle(ayar, s, a, yer)
            ek = f" · güncellendi: {', '.join(degisen)}" if degisen else ""
            st.append(f"- {s.id} [{a.ciddiyet}] {a.baslik} · zaten kayıtlı{ek} · {yer}")
            continue
        if kuru or dm is None:
            st.append(f"- [{a.ciddiyet}] {a.baslik} · {yer}")
            continue
        r = islem.sorun(
            ayar,
            dm.id,
            a.baslik,
            "guvenlik",
            ciddiyet=a.ciddiyet,
            belirti=f"{yer}: {a.baslik} · öneri: {a.oneri}",
            kanit=f"yh guvenlik tara ({a.kaynak})",
        )
        yeni += 1
        cozum = f" · çözüm {r['cozum']}" if r.get("cozum") else ""
        if (eski := kapali.get(_anahtar(a.baslik))) is not None:
            geri.append(str(r["sorun"]))
            cozum += f" · geri geldi ({eski.id} kapanmıştı): kapatmak yetmedi, kodu ya da tarama kuralını düzelt"
        st.append(f"- {r['sorun']} [{a.ciddiyet}] {a.baslik}{cozum} · {yer}")
    sayim = " · ".join(f"{c} {n}" for c in CIDDIYETLER if (n := sum(a.ciddiyet == c for a in liste)))
    bas = f"Güvenlik taraması: {len(liste)} açık" + (f" ({sayim})" if sayim else "")
    bas += " · kuru: kayıt yok" if kuru else f" · yeni kayıt {yeni}, zaten kayıtlı {len(liste) - yeni}"
    araclar = "dış araç: " + " · ".join(notlar)
    if kuru:
        return "\n".join([bas, *st, araclar])
    h = Harita.yukle(ayar)
    kritik = [s.id for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik" and s.ciddiyet == "kritik"]
    calisan = [n.split(" ", 1)[0] for n in notlar if " çalıştı" in n]
    olay.yaz(
        ayar.durum_dizini, TARA_OLAY, dugum=dm.id if dm else "", acik=len(liste), yeni=yeni, kritik=len(kritik), dis=calisan,
        geri=geri,
    )
    return "\n".join([bas, *st, araclar, _sonraki(h, dm, len(liste), kritik)])


def _sonraki(h: Harita, dm: Any, acik: int, kritik: list[str]) -> str:
    if kritik:
        return (
            f"kritik açık {len(kritik)} ({', '.join(kritik[:5])}): düzelt, yh kapat <S-…>, sonra yh guvenlik tara; "
            "kritik açıkken aşama kapanmaz"
        )
    if dm is not None and dm.deger("asama") == "guvenlik" and h.etkin(dm) not in BITMIS:
        return f'aşama kapanabilir: yh bitti {dm.kod} --kanit "ölçüm: guvenlik tara {acik} açık, kritik açık 0"'
    return "kritik açık 0"


def acik_kritik(h: Harita) -> list[str]:
    """Açık kritik `guvenlik` sorunlarının kimlikleri."""
    return [s.id for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik" and s.ciddiyet == "kritik"]


# --- yarım proje zinciri (MOT-BAS-38c): `yh guvenlik tara --tur`, araç denetiminden sonra, boşluktan önce ---------------

YARIM_ADIM = "MOT-BAS-38c"


def yarim_hedef(h: Harita, dugum: str) -> Any:
    """Açıkların bağlanacağı madde: kurulumun `hat:: yarim` güvenlik adımı maddesi; yoksa düğümün kendisi."""
    ust = h.madde(dugum)
    anahtar = YARIM_ADIM.lower()
    return next((c for c in ust.cocuklar if c.deger("hat") == "yarim" and c.deger("asama") == anahtar), ust)


def yarim_tara(ayar: Ayar, dugum: str = "") -> tuple[str, list[str]]:
    """Yarım hat adımı: projeyi `tara` ile tarar, açıklar adımın maddesine bağlanır (kritik = madde `[!]` + P0 çözüm).
    Kritik açık yoksa zincir kaydı yazılır (çıktı: açık güvenlik kayıtlarının listesi; aynı durumda imza aynı, sonraki adımlar
    bayatlamaz). Kritik açık varsa kayıt yazılmaz: `yh yarim --hepsi` bu adımda durur, düzeltilip kapatılınca kalan yerden
    sürer. Döner: (çıktı, açık kritik kimlikleri)."""
    from . import yarim, zincir

    dugum = dugum or yarim.kurulum_dugumu(ayar)
    hedef = yarim_hedef(Harita.yukle(ayar), dugum)
    metin = tara(ayar, hedef.kod)
    h = Harita.yukle(ayar)
    kritik = acik_kritik(h)
    if kritik:
        return metin, kritik
    acik = sorted((s for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik"), key=_sira)
    kayit = "\n".join(
        [f"güvenlik taraması: açık kayıt {len(acik)}, kritik 0", *(f"- {s.id} [{s.ciddiyet}] {s.baslik}" for s in acik)]
    )
    for b in zincir.kaydet(ayar, YARIM_ADIM, f"guvenlik tara dugum={hedef.kod} tur", kayit, ozet=metin.splitlines()[0]):
        metin += f"\nzincir: {b} bayat, yeniden sıraya girdi"
    return metin, kritik


def son_tarama(ayar: Ayar) -> dict[str, Any] | None:
    """Son `yh guvenlik tara` kaydı (olay günlüğü); hiç taranmadıysa None."""
    return olay.oku_son(
        ayar.durum_dizini, lambda ks: next((o for o in reversed(ks) if o.get("olay") == TARA_OLAY), None)
    )


def asama_durumu(ayar: Ayar) -> str:
    """`yh hat guvenlik`: aşamanın durumu + sıradaki adım."""
    from .hat import _asama

    h = Harita.yukle(ayar)
    m = _asama(h, "guvenlik")
    if m is None:
        raise YhHata("açık `guvenlik` aşaması yok (yh hat durum)")
    son = son_tarama(ayar)
    if son is None:
        return f"{m.kod} guvenlik · taranmadı\nsıradaki: yh guvenlik tara (açıklar bu aşamaya kaydedilir)"
    kritik = [s.id for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik" and s.ciddiyet == "kritik"]
    bas = f"{m.kod} guvenlik · son tarama {str(son.get('zaman', ''))[:16]}: {son.get('acik', 0)} açık"
    return "\n".join([bas, _sonraki(h, m, int(son.get("acik", 0)), kritik)])
