"""Biçim, kimlik, bağımlılık ve döngü denetimi (`yh dogrula`). Denetim bildirir, sessizce düzeltmez (§18)."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from . import BICIM, bolunme, git, olay, sadesatir
from .ayar import Ayar
from .bicim import ALAN_SATIRI_RE, BILINEN_ALANLAR, BITMIS, KUTULAR, Madde, ikinci_bag_coz, link_adi
from .harita import Harita

ALAN_KOD_RE = re.compile(r"^[A-Z0-9ÇĞİÖŞÜ]+(-[A-Z0-9ÇĞİÖŞÜ]+)+$")
NOT_SINIRI = 8 * 1024
EVRELER = ("temel", "cekirdek", "yuzey", "son", "ana")  # `ana` eski ad = çekirdek
EVRE_METNI = "temel | cekirdek | yuzey | son"


@dataclass(frozen=True)
class Bulgu:
    seviye: str  # hata | uyari
    yer: str
    mesaj: str

    def __str__(self) -> str:
        return f"{self.seviye.upper():5} {self.yer}: {self.mesaj}"


def _tasindi(m: Madde) -> bool:
    x: Madde | None = m
    while x is not None:
        if x.deger("tasindi"):
            return True
        x = x.ust
    return False


def _silinen_dosyalar(ayar: Ayar, h: Harita, uyari: Callable[[str, str], None]) -> None:
    """EKO-KSF-17: silme kararı sonrası dosyası kalmayan açık madde (ve açık sorunu) iptal adayıdır."""
    from . import sira  # modül başında değil: sira → evre → dogrula döngüsü taze süreçte ImportError verir

    acik ={m.id: (m, sira.dosyalar(m)) for m in h.maddeler.values() if m.yaprak and m.kutu not in BITMIS}
    silinen = git.silinmis(ayar.kok, {y for _, ds in acik.values() for y in ds})
    for m, ds in acik.values():
        if yok := [y for y in ds if y in silinen]:
            sorunlar = [s.id.upper() for s in h.sorunlar.values() if s.madde == m.id and s.durum == "acik"]
            ek = f" · açık sorun: {', '.join(sorunlar)}" if sorunlar else ""
            yer = str(m.alan.yol.relative_to(ayar.harita)).replace("\\", "/")
            uyari(yer, f"dosyası silinmiş açık madde: {m.kod} ({', '.join(yok)}){ek} (iptal adayı: yh iptal {m.kod} --neden …)")


def _cift_karar(ayar: Ayar, hata: Callable[[str, str], None]) -> None:
    """EKO-KSF-18: iki makine ayrı dalda aynı K numarasını verirse birleşme sonrası iki dosya kalır."""
    from . import bilgi

    d = bilgi.klasor(ayar, "karar")
    adlar: dict[str, list[str]] = {}
    for y in sorted(d.glob("K-*.md")) if d.is_dir() else []:
        if m := re.match(r"K-\d+", y.name):
            adlar.setdefault(m[0], []).append(y.name)
    for kid, dosyalar in adlar.items():
        if len(dosyalar) > 1:
            hata(d.name, f"karar numarası iki kez: {kid} ({' · '.join(dosyalar)})")


def dogrula(ayar: Ayar, h: Harita | None = None) -> list[Bulgu]:
    h = h or Harita.yukle(ayar)
    b: list[Bulgu] = []

    def hata(yer: str, mesaj: str) -> None:
        b.append(Bulgu("hata", yer, mesaj))

    def uyari(yer: str, mesaj: str) -> None:
        b.append(Bulgu("uyari", yer, mesaj))

    if ayar.bicim != BICIM:
        hata(".yolharitasi.toml", f"biçim sürümü {ayar.bicim}, motor {BICIM} bekliyor (yh goc)")
    if ayar.korunan_hata:
        hata(".yolharitasi.toml", ayar.korunan_hata)
    if not ayar.harita.is_dir():
        hata(str(ayar.harita), "harita klasörü yok (yh init)")
        return b

    for kt in ayar.kategoriler:
        if kt.evre and kt.evre not in EVRELER:
            uyari(".yolharitasi.toml", f"kategori {kt.kod}: geçersiz evre {kt.evre} ({EVRE_METNI})")
        if kt.surekli and kt.evre == "son":
            uyari(".yolharitasi.toml", f"kategori {kt.kod}: son evre sürekli olamaz (son zaten proje bitince girer)")

    for dal in ayar.ana_dallar:
        if dal.evre and dal.evre not in EVRELER:
            uyari(".yolharitasi.toml", f"ana dal {dal.kod}: geçersiz evre {dal.evre} ({EVRE_METNI})")
        if dal.surekli and dal.evre == "son":
            uyari(".yolharitasi.toml", f"ana dal {dal.kod}: son evre sürekli olamaz")

    sade_eksik = 0
    for n in h.notlar:
        yer = str(n.yol.relative_to(ayar.harita)).replace("\\", "/")
        if n.on_hata:
            hata(yer, n.on_hata)
        if n.on.get("tur") != "alan":
            uyari(yer, "ön bilgide `tur: alan` yok")
        if not n.kod:
            hata(yer, "ön bilgide `kod` yok")
        elif not ALAN_KOD_RE.match(n.kod):
            hata(yer, f"alan kodu `KAT-ALAN` biçiminde değil: {n.kod}")
        kat = link_adi(n.on_str("kategori"))
        if not kat:
            uyari(yer, "ön bilgide `kategori` yok")
        elif kat not in h.kategori_notlari:
            uyari(yer, f"kategori notu yok: {kat}")
        if n.on_str("evre") and n.on_str("evre") not in EVRELER:
            uyari(yer, f"ön bilgide geçersiz evre: {n.on_str('evre')} ({EVRE_METNI})")
        if n.bayt > NOT_SINIRI and not n.bolunemez:
            uyari(yer, f"alan notu {n.bayt // 1024} KB > 8 KB: bölünmeli")
        if n.crlf:
            uyari(yer, "CRLF satır sonu (LF olmalı)")
        for i in n.yetim_alanlar:
            uyari(f"{yer}:{i + 1}", "alan satırı hiçbir maddeye bağlı değil")

        for m in n.maddeler:
            my = f"{yer}:{m.satir + 1}"
            ev = (m.deger("evre") or "").strip()
            if ev and ev not in EVRELER:
                uyari(my, f"geçersiz evre:: {ev} ({EVRE_METNI})")
            if m.kutu not in KUTULAR:
                hata(my, f"bilinmeyen kutucuk [{m.kutu}]")
            if not m.id_satirda:
                hata(my, f"`[id:: …]` yok ({m.baslik[:40]})")
            elif n.kod and not m.id.startswith(n.kod.lower() + "-") and not _tasindi(m):
                hata(my, f"kimlik alan koduyla başlamıyor: {m.id} (alan {n.kod})")
            if m.blok != m.id:
                uyari(my, f"satır sonunda `^{m.id}` blok bağlantısı yok ya da farklı")
            if not m.numara:
                uyari(my, "satır başında **numara** yok")
            elif m.ust is not None and m.ust.numara and not m.numara.startswith(m.ust.numara):
                uyari(my, f"numara üstüyle uyumsuz: {m.numara} (üst {m.ust.numara})")
            if neden := h.devam_hatasi(m):
                uyari(my, f"devam bağı kurulmadı: {neden}")
            for d in m.bagimli:
                if d not in h.maddeler:
                    coz = ikinci_bag_coz(d)
                    if not coz:
                        hata(my, f"bilinmeyen bağımlılık: {d}")
                    else:
                        from . import proje as _prj
                        from .hata import YhHata

                        try:
                            _prj.hedef_motor(ayar, coz[0])
                        except YhHata:
                            uyari(my, f"ikinci bağ projesi çözülemiyor: {coz[0]} ({d})")
            for ad in m.alanlar:
                if ad not in BILINEN_ALANLAR:
                    uyari(my, f"bilinmeyen alan: {ad}")
            if (k := m.deger("kisi")) and k not in ("karar", "el", "onay", "§8"):
                uyari(my, f"kisi:: karar | el | onay | §8 olmalı ({k})")
            if (p := m.deger("oncelik")) and p not in ("P0", "P1", "P2", "P3"):
                uyari(my, f"oncelik:: P0–P3 olmalı ({p})")
            if (bo := m.deger("boyut")) and bo not in ("S", "M", "L"):
                uyari(my, f"boyut:: S | M | L olmalı ({bo})")
            if m.yaprak and m.kutu in " /" and not m.deger("efor") and not n.on_str("efor"):
                uyari(my, f"efor:: yok: {m.kod} (madde eklerken zorluğu değerlendirip yaz; tablo yalnız yedek)")
            if m.yaprak and m.kutu in " /" and not m.deger("sade") and not _tasindi(m):
                sade_eksik += 1
            if (sd := m.deger("sade")) and (neden := sadesatir.ihlal(sd)):
                uyari(my, f"sade:: kurala uymuyor ({neden}): {m.kod}")
            if m.yaprak and m.kutu == "x" and not m.deger("kanit"):
                hata(my, f"kanıtsız [x]: {m.kod}")
            if m.cocuklar:
                etkin = h.etkin(m)
                if m.kutu == "x" and etkin not in BITMIS:
                    hata(my, f"üst madde [x] ama açık çocuğu var: {m.kod}")
                elif m.kutu in " /" and etkin in BITMIS:
                    uyari(my, f"çocukları bitti, üst madde açık: {m.kod}")
                if m.kutu == "/":
                    uyari(my, f"üst madde [/] (yapraklar başlatılır): {m.kod}")
            if bol := bolunme.oneri(m, ayar):
                uyari(my, bol)
            if m.kutu == "?" and not m.deger("soru"):
                uyari(my, f"[?] ama soru:: yok: {m.kod}")
            if m.kutu == "!" and not (m.deger("sorun") or m.deger("bekle")):
                uyari(my, f"[!] ama sorun:: / bekle:: yok: {m.kod}")
        for i, s in enumerate(n.satirlar):
            a = ALAN_SATIRI_RE.match(s)
            if a and a["ad"].lower() == "dependson":
                uyari(f"{yer}:{i + 1}", "dependsOn satır içinde olmalı: [dependsOn:: …]")

    for kimlik, yol in h.kopyalar:
        hata(str(yol.relative_to(ayar.harita)).replace("\\", "/"), f"kimlik iki kez: {kimlik}")
    _cift_karar(ayar, hata)

    from . import sahiplik

    yapilan = sahiplik.yapilanlar(h)
    sahip = sahiplik.sahipler(olay.oku(ayar.durum_dizini)) if len(yapilan) > 1 else {}
    oturumlar: dict[str, list[str]] = {}
    for m in yapilan:
        oturumlar.setdefault(sahip.get(m.id, ""), []).append(m.kod)
    for sid, kodlar in oturumlar.items():
        if len(kodlar) > 1:
            hata("harita", f"aynı anda tek [/] olmalı (oturum {sid[:8] or 'yok'}): {', '.join(kodlar)}")
    for i, ya in enumerate(yapilan):  # EKL-KUR-3d: farklı oturumlar paralel, ama aynı alan / dosyada değil
        for yb in yapilan[i + 1 :]:
            ortak = sahiplik.cakisma(ya, yb)
            if ortak and sahip.get(ya.id, "") != sahip.get(yb.id, ""):
                hata("harita", f"çakışan [/]: {ya.kod} ve {yb.kod} ({ortak})")
    for grup in h.dongu_listesi():
        adlar = [h.maddeler[g].kod for g in grup]
        hata("harita", f"döngü: {' -> '.join(adlar)}")

    for sr in h.sorunlar.values():
        yer = str(sr.yol.relative_to(ayar.harita)).replace("\\", "/")
        if sr.madde not in h.maddeler:
            hata(yer, f"sorunun maddesi yok: {sr.madde}")
        if sr.durum not in ("acik", "kapali"):
            uyari(yer, f"durum acik | kapali olmalı ({sr.durum})")
        if sr.cozum and sr.cozum not in h.maddeler:
            hata(yer, f"çözüm maddesi yok: {sr.cozum}")
    if ayar.ana_dallar:  # eşleme kurulduysa yeni alan eşlemesiz kalmasın (MOT-GOR-5b)
        from . import anadal

        for k in anadal.eksik(ayar, h):
            uyari(".yolharitasi.toml", f"alan ana dala bağlı değil: {k} (yh anadal oner)")
        for dk, ak in anadal.fazla(ayar, h):
            uyari(".yolharitasi.toml", f"ana dal {dk}: haritada olmayan alan {ak}")
    _silinen_dosyalar(ayar, h, uyari)
    if sade_eksik:
        uyari("harita", f"sade:: eksik {sade_eksik} açık madde (yh sade eksik; yh sade yaz <ID> \"düz cümle\")")
    from . import geribag

    for tur, yer, mesaj in geribag.denetle(ayar, h):
        (hata if tur == "kopuk" else uyari)(yer, f"{tur} bağ: {mesaj}")
    from . import adlandir

    for yer, hedef in adlandir.kirik_baglantilar(ayar):
        uyari(yer, f"kırık bağlantı: [[{hedef}]] (not yok; yh adlandir ile taşınmış olabilir)")
    for klasor in ("alanlar", "kararlar", "fikirler"):
        for y in sorted((ayar.harita / klasor).rglob("*.md")) if (ayar.harita / klasor).is_dir() else []:
            if sorun := adlandir.ad_sorunu(y):
                uyari(y.stem, f"not adı: {sorun} (yh adlandir --toplu)")
    return b
