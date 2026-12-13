"""EKO-CKR-3a: görev dağıtım kuralı; `sahiplik` ve `sira` üstünde ince katman, yerlerine geçmez.

Bir iş bu makineye verilirse dört koşul birden sağlanır:

1. Bağımlılık: `sira.bekleme_nedeni` (bağımlılar bitmiş, kapılar açık).
2. Makine uygunluğu: `gerek::` yetenekleri bu makinede ya da açık bir uzak makinede var. `makine::` rol sınırı
   `sahiplik.engel` içinde.
3. Ortak dosya ön denetimi: `sahiplik.engel` (yerel `[/]` işler ve uzak sahiplikler).
4. Faz: istenen fazda uygun iş varsa odur; yoksa öbür fazdan sıradaki uygun iş.

Entegrasyon (birleştirme, ana dala itme) yalnız `ana` rolündeki makinede; ekip kipi kapalıysa tek makine her işi yapar.
Makine adı, rolü ve yetenekleri ayardan okunur (K-0403): `[kos.makine.<ad>] yetenek = ["gpu"]`. Yetenek listesi
yazılmamış makinede yetenek bilinmiyor sayılır, iş elenmez.

EKO-CKR-3b: proje geçiş kartı (`yh eko gec <proje>`): son durum, açık işler, kararlar, bağlı dosyalar / projeler,
son test; en çok `KART_SINIR` satır, salt okunur. Projenin yolu yalnız ayardaki `[[motor]]` kaydından gelir (K-0403).

EKO-VRZ-4a: arbiter görüntüsü (boş VRAM, commit belleği; `kaynak.oku`) koordinatör girdisine (`Dagitim.kaynak`) ve nabza
(`nabiz_kaynagi`) katılır. İşi elemez, sırayı değiştirmez: dağıtım kuralı yukarıdaki dört koşuldur (K-0655).

EKO-VRZ-6a: çapraz proje sorun. Tek sorun kimliği `S`; etkilenen projedeki doğrulama görevi, başlığında `[S]` geçen fikrin
maddeleri (ya da başlığında `[S]` geçen madde). `dogrulama_verisi` öteki projeleri yalnız okur; `sorun_kapat` her projede
test + commit kanıtı varsa bu projedeki sorun kaydını kapatır, biri eksikse hiçbir şey yazmaz.
"""

from __future__ import annotations

import contextlib
import dataclasses
import os
import re
import time
import tomllib
from collections.abc import Iterable, Iterator
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import bilgi, ekip, fikir, git, kanit, makine, olay, sahiplik, sira, uzak
from ..ayar import AYAR_ADI, Ayar, motorlar, yukle
from ..bicim import Madde
from ..gorunum import sayilar
from ..harita import Harita
from ..hata import YhHata
from . import grafik, katalog, kaynak

KART_SINIR = 60
SATIR_SINIR = 140
IS_SINIR = 8
KARAR_SINIR = 5
DOSYA_SINIR = 8
PROJE_SINIR = 6
KAPALI = "kapandı"


@dataclass(frozen=True)
class Dagitim:
    madde: Madde | None
    faz_disi: bool = False  # istenen fazda uygun iş yoktu, öbür fazdan verildi
    elenen: tuple[tuple[str, str], ...] = ()  # (madde kodu, neden), sıra düzeninde
    kaynak: kaynak.Kaynak | None = None  # dağıtım anındaki arbiter görüntüsü; okunamadıysa `var=False` + neden


def yetenekler(ayar: Ayar) -> set[str] | None:
    """Bu makinenin ayarda yazılı yetenekleri; hiç yazılmamışsa None (bilinmiyor)."""
    kos = ayar.ham.get("kos", {})
    tablolar = kos.get("makine", {}) if isinstance(kos, dict) else {}
    if not isinstance(tablolar, dict) or not tablolar:
        return None  # tablo yoksa git'e makine adı sorulmaz
    t = tablolar.get(ekip.makine_adi(ayar.kok))
    v = t.get("yetenek") if isinstance(t, dict) else None
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, list):
        return None
    return {str(x).strip().lower() for x in v if str(x).strip()}


def makine_engeli(ayar: Ayar, m: Madde, uzaklar: dict[str, makine.Makine] | None = None) -> str | None:
    """`gerek::` yetenekleri ne bu makinede ne tek bir uzak makinede varsa neden metni. `uzaklar` verilmezse ayardan."""
    gerek = uzak.gerekler(m.alanlar)
    if not gerek:
        return None
    burada = yetenekler(ayar)
    if burada is None or gerek <= burada:
        return None
    diger = makine.yukle(ayar.ham) if uzaklar is None else uzaklar
    if any(gerek <= {y.lower() for y in x.yetenek} for x in diger.values()):
        return None  # test uzakta koşar (`uzak.test_makinesi`)
    return f"{m.kod} bu makineye uygun değil: gerek:: {', '.join(sorted(gerek - burada))} yok"


def engel(
    ayar: Ayar,
    h: Harita,
    m: Madde,
    oturum: str | None = None,
    sahiplikler: list[ekip.Sahiplik] | None = None,
    uzaklar: dict[str, makine.Makine] | None = None,
) -> str | None:
    """`m` bu makineye verilemiyorsa neden; verilebiliyorsa None."""
    return (
        sira.bekleme_nedeni(h, m, otomatik=True)
        or makine_engeli(ayar, m, uzaklar)
        or sahiplik.engel(ayar, h, m, oturum, uzak=sahiplikler)
    )


def dagit(
    ayar: Ayar,
    h: Harita,
    faz: str = "",
    oturum: str | None = None,
    sahiplikler: list[ekip.Sahiplik] | None = None,
    uzaklar: dict[str, makine.Makine] | None = None,
    goruntu: kaynak.Kaynak | None = None,
) -> Dagitim:
    """Sıradaki uygun yeni iş. `faz`: tercih edilen alan ya da kategori kodu (boş = fark etmez).
    Başlamış (`[/]`) iş dağıtılmaz. `[kos] yalniz` kapsamı aynen geçerli. `goruntu` verilmezse arbiter okunur."""
    goruntu = kaynak.oku(ayar) if goruntu is None else goruntu
    adaylar = [m for m in sira.sirala(h, otomatik=True) if m.yaprak and m.kutu == " "]
    if faz:  # sıralama kararlı: faz içi ve faz dışı kendi sırasını korur
        adaylar.sort(key=lambda m: not sira.dalda_mi(h, m, [faz.upper()]))
    elenen: list[tuple[str, str]] = []
    for m in adaylar:
        neden = engel(ayar, h, m, oturum, sahiplikler, uzaklar)
        if neden is None:
            return Dagitim(m, bool(faz) and not sira.dalda_mi(h, m, [faz.upper()]), tuple(elenen), goruntu)
        elenen.append((m.kod, neden))
    return Dagitim(None, False, tuple(elenen), goruntu)


def nabiz_kaynagi(ayar: Ayar) -> dict[str, Any]:
    """Nabza giden arbiter görüntüsü (boş VRAM / commit, MB); arbiter yoksa ya da okunamazsa boş."""
    k = kaynak.oku(ayar)
    return dict(k.durum) if k.var else {}


def entegrator_mu(ayar: Ayar) -> bool:
    """Bu makine entegrasyon yapabilir mi."""
    return ekip.entegrator_mu(ayar.kok)


def _hedef(ayar: Ayar, ad: str) -> tuple[str, Path]:
    """Proje adını (ya da takma adını) köke çevirir; boş ad = bu proje."""
    aranan = ad.strip().casefold()
    if not aranan or aranan == ayar.ad.casefold():
        return ayar.ad, ayar.kok
    liste = motorlar(ayar)
    for m in liste:
        if aranan in {x.casefold() for x in (m.ad, *m.takma)}:
            return m.ad, m.kok
    bilinen = ", ".join([ayar.ad, *(m.ad for m in liste)])
    raise YhHata(f'projenin yolu bilinmiyor: {ad.strip()} (bilinen: {bilinen}). Ayara [[motor]] ad = "…" kok = "…" ekle')


def _son_test(ayar: Ayar) -> dict[str, Any] | None:
    """Son biten tam takım koşusu (`kos_tam_takim` olayı)."""
    return olay.oku_son(
        ayar.durum_dizini,
        lambda olaylar: next((o for o in reversed(olaylar) if o.get("olay") == "kos_tam_takim"), None),
    )


def _bagli_projeler(ayar: Ayar, hedef: Ayar, ad: str) -> list[str]:
    """Hedefin `[[motor]]` kayıtları, onu kaydeden bu proje ve katalogda ortak etiketli projeler."""
    bagli: dict[str, str] = {}
    if hedef.kok != ayar.kok:
        bagli[ayar.ad] = "buradan kayıtlı"
    try:
        for m in motorlar(hedef):
            bagli.setdefault(m.ad, "motor")
    except YhHata:
        pass  # bozuk [[motor]] kartı düşürmez
    kat = katalog.projeler(ayar.harita / "eko")
    bu = next((p for p in kat.projeler if p.ad.casefold() == ad.casefold()), None)
    if bu:
        for p in kat.projeler:
            ortak = sorted(set(p.etiketler) & set(bu.etiketler))
            if p is not bu and ortak:
                bagli.setdefault(p.ad, "ortak etiket: " + ", ".join(ortak))
    return [f"{k} ({v})" for k, v in bagli.items() if k.casefold() != ad.casefold()]


def gecis_verisi(ayar: Ayar, ad: str = "") -> dict[str, Any]:
    """Geçiş kartının verisi. Hedef projeye hiçbir şey yazılmaz."""
    ad, kok = _hedef(ayar, ad)
    if not (kok / AYAR_ADI).is_file():
        raise YhHata(f"{ad}: yh kurulu değil ya da klasör yok ({kok})")
    try:
        hedef = dataclasses.replace(yukle(kok), salt_okuma=True)
        h = Harita.yukle(hedef)
    except (OSError, ValueError) as e:
        raise YhHata(f"{ad}: harita okunamadı: {e}") from e
    kayit = next(
        (p for p in katalog.projeler(ayar.harita / "eko").projeler if p.ad.casefold() == ad.casefold()), None
    )
    yarim = [m for m in h.maddeler.values() if m.kutu == "/" and m.yaprak]
    bekleyen = [m for m in h.maddeler.values() if m.kutu in ("?", "!")]
    hazir = [m for m in sira.sirala(h) if m.yaprak and m.kutu == " "]
    acik = (yarim + bekleyen + hazir)[:IS_SINIR]
    dosyalar = dict.fromkeys(
        d.strip() for m in acik for v in m.alanlar.get("dosyalar", []) for d in v.split(",") if d.strip()
    )
    kararlar = sorted(bilgi.kararlar(hedef), key=lambda k: k.id, reverse=True)
    return {
        "ad": ad,
        "kok": str(hedef.kok),
        "aciklama": kayit.aciklama if kayit else "",
        "sayilar": sayilar(h),
        "dal": git.dal(hedef.kod_kok),
        "son_commit": git.son_commit(hedef.kod_kok),
        "commitlenmemis": len(git.commitlenmemis(hedef.kod_kok)),
        "isler": [{"kod": m.kod, "kutu": m.kutu, "baslik": m.baslik} for m in acik],
        "is_toplam": len(yarim) + len(bekleyen) + len(hazir),
        "kararlar": [{"id": k.id, "soru": k.soru, "cevap": k.cevap} for k in kararlar[:KARAR_SINIR]],
        "dosyalar": list(dosyalar)[:DOSYA_SINIR],
        "dosya_toplam": len(dosyalar),
        "projeler": _bagli_projeler(ayar, hedef, ad)[:PROJE_SINIR],
        "son_test": _son_test(hedef),
    }


_KUTU_ADI = {"/": "yarım", "?": "soru", "!": "engelli", " ": "hazır"}


def _kisa(metin: str, sinir: int = SATIR_SINIR) -> str:
    tek = " ".join(metin.split())
    return tek if len(tek) <= sinir else tek[: sinir - 1] + "…"


def gecis_karti(v: dict[str, Any]) -> str:
    """`gecis_verisi` çıktısını en çok `KART_SINIR` satırlık düz karta çevirir."""
    s = v["sayilar"]
    yuzde = 100 * s["biten"] // s["toplam"] if s["toplam"] else 0
    satirlar = [f"Proje geçiş kartı: {v['ad']}", f"kök: {v['kok']}"]
    if v["aciklama"]:
        satirlar.append(v["aciklama"])

    satirlar += ["", "Son durum"]
    satirlar.append(
        f"- %{yuzde} ({s['biten']} / {s['toplam']}) · {s['soru']} soru · {s['engelli']} engelli · "
        f"{s['acik_sorun']} açık sorun"
    )
    satirlar.append(f"- dal: {v['dal'] or 'yok'} · commit'lenmemiş: {v['commitlenmemis']}")
    c = v["son_commit"]
    if c:
        satirlar.append(f"- son commit: {c['sha']} {c['konu']} ({c['zaman'][:10]})")

    satirlar += ["", "Açık işler"]
    satirlar += [f"- {i['kod']} [{_KUTU_ADI.get(i['kutu'], i['kutu'])}] {i['baslik']}" for i in v["isler"]]
    if not v["isler"]:
        satirlar.append("- yok")
    elif v["is_toplam"] > len(v["isler"]):
        satirlar.append(f"- … {v['is_toplam'] - len(v['isler'])} iş daha")

    satirlar += ["", "Son kararlar"]
    satirlar += [f"- {k['id']} {_kisa(k['soru'], 80)} → {k['cevap']}" for k in v["kararlar"]] or ["- yok"]

    satirlar += ["", "Bağlı dosyalar"]
    satirlar += [f"- {d}" for d in v["dosyalar"]] or ["- yok"]
    if v["dosya_toplam"] > len(v["dosyalar"]):
        satirlar.append(f"- … {v['dosya_toplam'] - len(v['dosyalar'])} dosya daha")

    satirlar += ["", "Bağlı projeler"]
    satirlar += [f"- {p}" for p in v["projeler"]] or ["- yok"]

    satirlar += ["", "Son test"]
    t = v["son_test"]
    if t:
        parca = [str(t.get("sonuc", "?"))]
        if "test" in t:
            parca.append(f"{t['test']} test, {t.get('basarisiz', 0)} başarısız")
        parca += [x for x in (str(t.get("sha", "")), str(t.get("zaman", ""))[:16].replace("T", " ")) if x]
        satirlar.append("- " + " · ".join(parca))
    else:
        satirlar.append("- kayıt yok")
    return "\n".join(_kisa(x) for x in satirlar[:KART_SINIR])


def _fikirler(hedef: Ayar, isaret: str) -> list[str]:
    """Başlığında sorun işareti geçen, reddedilmemiş fikirlerin kimlikleri."""
    sonuc = []
    for yol in sorted(bilgi.klasor(hedef, "fikir").glob("F-*.md")):
        satirlar = yol.read_text(encoding="utf-8").splitlines()
        baslik = next((s for s in satirlar if s.startswith("# ")), "")
        if isaret in baslik.casefold():
            kart = fikir.kart_oku(yol)
            if kart.durum != "reddedildi":
                sonuc.append(kart.id)
    return sonuc


def _kanit_eksigi(hedef: Ayar, m: Madde) -> str:
    """Maddenin kanıtı test + commit içeriyorsa boş, yoksa neden."""
    try:
        turler = kanit.denetle(m.deger("kanit") or "", hedef.kod_kok)
    except YhHata as e:
        return f"{m.kod}: {e}"
    eksik = [t for t in ("test", "commit") if t not in turler]
    return f"{m.kod}: kanıtta {' ve '.join(eksik)} yok" if eksik else ""


def _proje_dogrulamasi(ayar: Ayar, ad: str, sorun: str) -> dict[str, Any]:
    def sonuc(durum: str, ayrinti: str = "", maddeler: Iterable[str] = ()) -> dict[str, Any]:
        return {"proje": ad, "durum": durum, "ayrinti": ayrinti, "maddeler": list(maddeler)}

    isaret = f"[{sorun}]".casefold()
    try:
        _, kok = _hedef(ayar, ad)
        if not (kok / AYAR_ADI).is_file():
            return sonuc("yol yok", f"yh kurulu değil ya da klasör yok ({kok})")
        hedef = dataclasses.replace(yukle(kok), salt_okuma=True)
        h = Harita.yukle(hedef)
        fikirler = _fikirler(hedef, isaret)
    except (YhHata, OSError, ValueError) as e:
        return sonuc("yol yok", str(e))
    maddeler: dict[str, Madde] = {}
    bekleyen = []
    for f in fikirler:
        desen = re.compile(rf"\b{re.escape(f)}\b")
        bagli = [m for m in h.maddeler.values() if any(desen.search(v) for v in m.alanlar.get("kaynak", []))]
        if not bagli:
            bekleyen.append(f)
        maddeler.update((m.id, m) for m in bagli)
    maddeler.update((m.id, m) for m in h.maddeler.values() if isaret in m.baslik.casefold())
    isler = [m for m in maddeler.values() if m.yaprak and m.kutu != "-"]  # iptal edilen iş doğrulama sayılmaz
    kodlar = [m.kod for m in isler]
    acik = [m.kod for m in isler if m.kutu != "x"] + bekleyen
    if acik:
        return sonuc("açık", ", ".join(acik), kodlar)
    if not isler:
        return sonuc("görev yok")
    eksik = [x for x in (_kanit_eksigi(hedef, m) for m in isler) if x]
    if eksik:
        return sonuc("kanıtsız", "; ".join(eksik), kodlar)
    return sonuc("doğrulandı", maddeler=kodlar)


def _sorun_kaydi(dizin: Path, sorun: str) -> tuple[Path, int, dict[str, Any]]:
    """Sorunun (dosya, dosyadaki sırası, belge) bilgisi; yoksa YhHata."""
    for ad, belge in katalog._oku(dizin)[0]:
        liste = belge.get("sorun", [])
        for i, k in enumerate(liste if isinstance(liste, list) else []):
            if isinstance(k, dict) and str(k.get("id", "")).strip() == sorun:
                return dizin / ad, i, belge
    raise YhHata(f"sorun kaydı yok: {sorun}")


def dogrulama_verisi(ayar: Ayar, aranan: str) -> dict[str, Any]:
    """Sorunun etkilediği her projede doğrulama durumu. Hiçbir şey yazmaz."""
    dizin = ayar.harita / "eko"
    try:
        sorun, baslik, adlar = grafik.sorun_projeleri(grafik.yukle(dizin), aranan)
    except ValueError as e:
        raise YhHata(str(e)) from e
    projeler = [_proje_dogrulamasi(ayar, ad, sorun) for ad in adlar]
    gorev = f"[{sorun}] {baslik}".replace('"', "'")
    for p in projeler:
        if p["durum"] == "görev yok":
            motor = "" if p["proje"].casefold() == ayar.ad.casefold() else f' --motor "{p["proje"]}"'
            p["komut"] = f'yh fikir "{gorev}"{motor}'
    _, i, belge = _sorun_kaydi(dizin, sorun)
    return {
        "sorun": sorun,
        "baslik": baslik,
        "projeler": projeler,
        "kapanabilir": bool(projeler) and all(p["durum"] == "doğrulandı" for p in projeler),
        "kapali": belge["sorun"][i].get("durum") == KAPALI,
    }


def _durum_yaz(yol: Path, sira_no: int) -> None:
    """`sira_no` numaralı `[[sorun]]` bloğuna durum yazar; sonuç beklenen belge değilse dosyaya dokunmaz."""
    metin = yol.read_bytes().decode("utf-8")
    beklenen = tomllib.loads(metin)
    beklenen["sorun"][sira_no]["durum"] = KAPALI
    satirlar = metin.split("\n")
    baslar = [n for n, s in enumerate(satirlar) if re.match(r"\s*\[\[\s*sorun\s*\]\]", s)]
    if sira_no < len(baslar):
        bas = baslar[sira_no]
        son = next((n for n in range(bas + 1, len(satirlar)) if satirlar[n].lstrip().startswith("[")), len(satirlar))
        yeni = f'durum = "{KAPALI}"' + ("\r" if satirlar[bas].endswith("\r") else "")
        eski = next((n for n in range(bas + 1, son) if re.match(r"\s*durum\s*=", satirlar[n])), None)
        if eski is None:
            satirlar.insert(bas + 1, yeni)
        else:
            satirlar[eski] = yeni
        sonuc = "\n".join(satirlar)
        try:
            uydu = tomllib.loads(sonuc) == beklenen
        except tomllib.TOMLDecodeError:
            uydu = False
        if uydu:
            gecici = yol.with_name(yol.name + ".tmp")
            gecici.write_bytes(sonuc.encode("utf-8"))
            os.replace(gecici, yol)
            return
    raise YhHata(f'{yol.name}: sorun kaydı güvenle değiştirilemedi; elle durum = "{KAPALI}" yaz')


def sorun_kapat(ayar: Ayar, aranan: str) -> dict[str, Any]:
    """Birlikte kapanış: etkilenen her proje doğrulandıysa sorun kaydını kapatır, yoksa YhHata."""
    v = dogrulama_verisi(ayar, aranan)
    if v["kapali"]:
        return v
    if ayar.salt_okuma:
        raise YhHata(f"{ayar.ad}: salt okunur ayar, yazılmaz")
    if not v["kapanabilir"]:
        eksik = ", ".join(f"{p['proje']} ({p['durum']})" for p in v["projeler"] if p["durum"] != "doğrulandı")
        raise YhHata(f"{v['sorun']} kapanamaz: {eksik or 'etkilenen proje kaydı yok'}")
    yol, i, _ = _sorun_kaydi(ayar.harita / "eko", v["sorun"])
    _durum_yaz(yol, i)
    return {**v, "kapali": True}


# --- P21: yerleştirme puanı -----------------------------------------------------------------------------------------------
# Düğüm nabzı (`nabiz.olc`) ile maddenin gereksinimi karşılaştırılır. Puan yüksekse iş o düğüme yakışır; None: o düğüme
# verilmez (çevrim dışı, gereksinim karşılanmıyor, aynı GPU'da başka ağır iş var).

AGIR_EKSI = 100.0  # kullanıcı başındayken ağır iş
DEPO_ARTI = 15.0  # depo o makinede
IS_EKSI = 5.0  # yürüyen her iş için
_RAM_TAVAN_MB, _GPU_TAVAN_MB = 32 * 1024, 24 * 1024


def madde_gerek(ayar: Ayar, m: Madde) -> dict[str, Any]:
    """Maddenin yerleştirme gereksinimi: `gerek::` yetenekleri, GPU, ağır mı (GPU ya da boyut L / XL), deposu."""
    from .. import nabiz

    gerek = uzak.gerekler(m.alanlar)
    return {"yetenek": sorted(gerek), "gpu": "gpu" in gerek, "agir": nabiz.agir_mi(m), "depo": (ayar.ad or "").casefold()}


def _sayi(v: Any) -> float | None:
    return float(v) if isinstance(v, int | float) and not isinstance(v, bool) else None


def puan(madde_gerek: dict[str, Any] | None, nabiz: dict[str, Any], simdi: float | None = None) -> float | None:
    """Düğümün bu işe uygunluğu. None: gereksinim verilmedi, nabız `nabiz.CEVRIMDISI_SN`'den eski, `gerek::` yeteneği ya da
    GPU belleği yok, iş GPU istiyor ve o GPU'da başka ağır iş yürüyor. Yoksa: boş CPU / RAM (GPU işinde boş GPU) artı,
    yürüyen iş başına eksi, kullanıcı başındayken ağır işe büyük eksi, depo o makinedeyse artı."""
    from .. import nabiz as nabiz_mod

    if madde_gerek is None or not nabiz_mod.cevrimici(nabiz, simdi):
        return None
    yetenek = nabiz.get("yetenek")
    istenen = {str(x).lower() for x in madde_gerek.get("yetenek", [])} - {"gpu"}
    if isinstance(yetenek, list) and not istenen <= {str(x).lower() for x in yetenek}:
        return None  # yetenek listesi yazılmamış düğümde bilinmiyor sayılır, elenmez (`makine_engeli` ile aynı)
    gpu_bos = _sayi(nabiz.get("gpu_bos_mb"))
    if madde_gerek.get("gpu"):
        if gpu_bos is None or gpu_bos < float(madde_gerek.get("vram_mb") or 0):
            return None
        if nabiz.get("gpu_isler"):
            return None  # aynı GPU'da başka ağır iş
    p = 0.0
    if (cpu := _sayi(nabiz.get("cpu_yuzde"))) is not None:
        p += (100.0 - min(100.0, cpu)) / 10.0
    if (ram := _sayi(nabiz.get("bos_ram_mb"))) is not None:
        p += min(ram, _RAM_TAVAN_MB) / _RAM_TAVAN_MB * 10.0
    if madde_gerek.get("gpu") and gpu_bos is not None:
        p += min(gpu_bos, _GPU_TAVAN_MB) / _GPU_TAVAN_MB * 10.0
    p -= IS_EKSI * int(_sayi(nabiz.get("calisan_is")) or 0)
    if madde_gerek.get("agir") and nabiz.get("kullanici_aktif") is True:
        p -= AGIR_EKSI
    depo = str(madde_gerek.get("depo") or "").casefold()
    if depo and depo in {str(d).casefold() for d in nabiz.get("depolar") or []}:
        p += DEPO_ARTI
    return round(p, 2)


def en_uygun(
    madde_gerek: dict[str, Any] | None, dugumler: dict[str, dict[str, Any]], simdi: float | None = None
) -> tuple[str, float] | None:
    """En yüksek puanlı düğüm (eşitlikte ada göre ilk); hiçbiri uygun değilse None."""
    puanlar = [(p, ad) for ad, n in dugumler.items() if (p := puan(madde_gerek, n, simdi)) is not None]
    if not puanlar:
        return None
    p, ad = min(puanlar, key=lambda x: (-x[0], x[1]))
    return ad, p


# --- P22: koşu seçiminde yerleştirme ve kesik düğüm -------------------------------------------------------------------------
# `yerlestirme(ayar)` bağlamı açıkken `sahiplik.engel` yeni işi (`[ ]`) yalnız puanı en yüksek düğüm bu makineyse verir;
# öbür düğüme düşen iş atlanır (o düğüm kendi seçiminde alır). Sahiplik ve force-with-lease akışı değişmez. Bu makine
# dışında çevrim içi düğüm yoksa bağlam kapalıdır: bugünkü davranış.

KESIK_SN = 600  # nabzı bundan uzun gelmeyen düğümün işi için devral önerisi
TAZE_SN = 60  # bu makinenin nabzı bundan eskiyse seçimden önce yeniden ölçülür
DEVRAL, BEKLE = "Devral", "Bekle"
_YERLESTIRME: ContextVar[dict[str, Any] | None] = ContextVar("yh_yerlestirme", default=None)


def dugum_tablosu(ayar: Ayar, simdi: float | None = None) -> dict[str, Any] | None:
    """Çevrim içi düğümler ve bu makinenin adı; bu makine dışında çevrim içi düğüm yoksa None."""
    from .. import nabiz

    t = time.time() if simdi is None else simdi
    dugumler = {ad: n for ad, n in nabiz.oku(ayar).items() if nabiz.cevrimici(n, t)}
    biz = ekip.makine_adi(ayar.kok)
    if not any(ad != biz for ad in dugumler):
        return None
    if biz not in dugumler or (nabiz.yas(dugumler[biz], t) or 0) > TAZE_SN:
        with contextlib.suppress(Exception):  # ölçülemezse bu makine puanlanmaz; öbür düğümler işi alır
            dugumler[biz] = nabiz.yaz(ayar)
    return {"biz": biz, "dugumler": dugumler, "simdi": t}


@contextlib.contextmanager
def yerlestirme(ayar: Ayar, etkin: bool = True, simdi: float | None = None) -> Iterator[None]:
    tablo = dugum_tablosu(ayar, simdi) if etkin else None
    jeton = _YERLESTIRME.set(tablo)
    try:
        yield
    finally:
        _YERLESTIRME.reset(jeton)


def yerlestirme_engeli(ayar: Ayar, m: Madde) -> str | None:
    """Bağlam açıkken `m` başka düğüme daha uygunsa neden metni; hiçbir düğüm uygun değilse karar öbür kurallara kalır."""
    tablo = _YERLESTIRME.get()
    if not tablo:
        return None
    gerek = madde_gerek(ayar, m)
    en = en_uygun(gerek, tablo["dugumler"], tablo["simdi"])
    if en is None or en[0] == tablo["biz"]:
        return None
    biz = tablo["dugumler"].get(tablo["biz"])
    bizim = puan(gerek, biz, tablo["simdi"]) if biz else None
    return (f"{m.kod} {en[0]} düğümüne önerildi (puan {en[1]}; bu makine "
            f"{'uygun değil' if bizim is None else bizim}), o düğüm alır")


def kesik_dugumler(
    ayar: Ayar, sahiplikler: Iterable[ekip.Sahiplik], simdi: float | None = None
) -> list[tuple[ekip.Sahiplik, float | None]]:
    """Sahibi olan düğümün nabzı `KESIK_SN`'den eski ya da okunamıyor. Nabız dosyası hiç olmayan düğüm (eski motor)
    sayılmaz: kesildiği bilinmiyor."""
    from .. import nabiz

    t = time.time() if simdi is None else simdi
    dugumler = nabiz.oku(ayar)
    biz = ekip.makine_adi(ayar.kok)
    sonuc = []
    for s in sahiplikler:
        n = dugumler.get(s.makine)
        if s.makine == biz or n is None:
            continue
        yas = nabiz.yas(n, t)
        if yas is None or yas > KESIK_SN:
            sonuc.append((s, yas))
    return sonuc


def _hizli_devral(ayar: Ayar) -> bool:
    v = ayar.ham.get("ekip", {}).get("hizli_devral") if isinstance(ayar.ham.get("ekip"), dict) else None
    return v is True or str(v).strip().lower() in ("acik", "açık", "true", "evet")


def devral_sorusu(makine_adi_: str, kod: str, yas: float | None) -> str:
    sure = "hiç okunamadı" if yas is None else f"{int(yas // 60)} dakikadır gelmiyor"
    return f"{makine_adi_} düğümünün nabzı {sure}; {kod} işini bu makine devralsın mı?"


def devral_onerisi(
    ayar: Ayar, h: Harita, sahiplikler: Iterable[ekip.Sahiplik], simdi: float | None = None
) -> list[str]:
    """Kesik düğümün bitmemiş işi: `[ekip] hizli_devral = acik` ise devralır (`ekip.devral`, force-with-lease), değilse
    kutuya "devral" önerisi düşer (aynı soru bekliyorsa yenisi açılmaz). Kişi önceden "Devral" dediyse devralınır.
    Döner: yapılanların satırları."""
    from .. import kutu
    from ..bicim import BITMIS

    hizli = _hizli_devral(ayar)
    cevaplar = {k.get("soru"): k for k in kutu.oku() if k.get("durum") == kutu.DURUM_KAPANDI and k.get("cevap") == DEVRAL}
    satirlar: list[str] = []
    for s, yas in kesik_dugumler(ayar, sahiplikler, simdi):
        m = h.maddeler.get(s.id.lower())
        if m is None or h.etkin(m) in BITMIS:
            continue
        soru = devral_sorusu(s.makine, str(m.kod), yas)
        onceki = next((k for q, k in cevaplar.items() if q and str(q).startswith(f"{s.makine} düğümünün nabzı")
                       and str(q).endswith(f"; {m.kod} işini bu makine devralsın mı?")), None)
        if hizli or onceki is not None:
            try:
                ekip.devral(ayar.kok, s.id, zorla=True)
            except YhHata as e:
                satirlar.append(f"{m.kod} devralınamadı: {e}"[:200])
                continue
            olay.yaz(ayar.durum_dizini, "kesik_devral", id=m.id, makine=s.makine, neden="hizli_devral" if hizli else "kisi")
            satirlar.append(f"{m.kod} devralındı ({s.makine} düğümünün nabzı kesik)")
            continue
        k = kutu.ekle(ayar.ad, ayar.kok, soru, [DEVRAL, BEKLE], DEVRAL, ajan="yh kos", serbest=False)
        satirlar.append(f"{m.kod}: devral önerisi kutuda ({k['kimlik']})")
    return satirlar
