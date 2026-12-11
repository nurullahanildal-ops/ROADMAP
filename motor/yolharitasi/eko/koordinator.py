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
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import bilgi, ekip, git, makine, olay, sahiplik, sira, uzak
from ..ayar import AYAR_ADI, Ayar, motorlar, yukle
from ..bicim import Madde
from ..gorunum import sayilar
from ..harita import Harita
from ..hata import YhHata
from . import katalog, kaynak

KART_SINIR = 60
SATIR_SINIR = 140
IS_SINIR = 8
KARAR_SINIR = 5
DOSYA_SINIR = 8
PROJE_SINIR = 6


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
