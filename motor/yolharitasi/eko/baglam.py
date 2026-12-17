"""EKO-IDX-3a: katmanlı bağlam — bir soru için gerekli olanı azdan çoğa verir.

0 ekosistem (kayıtlı projeler) · 1 proje (dil, manifest, üst klasör) · 2 modül (klasör ve bağlı olduğu klasörler)
3 dosya / sembol (ad ve satır) · 4 tam içerik. İçerik yalnız katman 4'te okunur; gizli ve ikili dosya dökülmez,
toplam `ICERIK_SINIRI` ile sınırlıdır. Eşleştirme deterministiktir: soru kökleri dosya yolunda ve sembol adında aranır.
"""

from __future__ import annotations

import os
import posixpath
import re
import sqlite3
import tomllib
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

from ..ayar import AYAR_ADI
from ..hata import YhHata
from ..katman import DIL_UZANTI, GIZLI_DESEN, MANIFESTLER
from ..metin import kapsama, kokler
from . import indeks, katalog

KATMANLAR = ("ekosistem", "proje", "modül", "dosya / sembol", "tam içerik")
ICERIK_SINIRI = 100_000  # katman 4'te dökülen toplam bayt (yaklaşık 25 bin token)
_DOSYA_SINIRI = 20
_MODUL_SINIRI = 30
_SEMBOL_SINIRI = 12
_DEVE = re.compile(r"(?<=[a-zçğıöşü])(?=[A-ZÇĞİÖŞÜ])")
_BELGE_SINIRI = 10
_BELGE_BOYUTU = 1 << 20
_PAKET_DOSYA = 4
_PAKET_SEMBOL = 6
_PAKET_BAYT = 700  # iş paketi sınırlı: öteki satırları dışarı itmesin
_PY_IZ = re.compile(r'File "[^"\n]+", line \d+')
# Python çağrı satırı · `yol.uzantı[:satır]` · noktalı test adı (`tests.test_x.Sinif.test`)
_IZ = re.compile(
    r'File "(?P<py>[^"\n]+)", line (?P<pysatir>\d+)'
    r"|(?<![\w./\\-])(?P<nokta>[^\W\d]\w*(?:\.[^\W\d]\w*)+)(?![\w/\\:-])"
    r"|(?<![\w.\\/-])(?P<yol>(?:[A-Za-z]:)?[\w./\\-]*\w\.[A-Za-z]{1,5})(?::(?P<satir>\d+))?"
)


class Baglam(NamedTuple):
    katman: int
    satirlar: tuple[str, ...]
    dosyalar: tuple[str, ...] = ()  # katman 3 ve 4: gerekli dosyalar, en ilgili önde

    def metin(self) -> str:
        return "\n".join((f"katman {self.katman}: {KATMANLAR[self.katman]}", *self.satirlar))


class _Indeks(NamedTuple):
    dosyalar: list[str]
    semboller: dict[str, list[tuple[str, int]]]
    kenarlar: list[tuple[str, str]]


def _oku(kok: Path) -> _Indeks:
    db = indeks.indeksle(kok).db
    try:
        with closing(sqlite3.connect(db)) as bag:
            dosyalar = [y for (y,) in bag.execute("SELECT yol FROM dosya ORDER BY yol") if not y.startswith(".yolharitasi/")]
            semboller: dict[str, list[tuple[str, int]]] = {}
            for yol, ad, satir in bag.execute("SELECT yol, ad, satir FROM sembol ORDER BY yol, satir"):
                semboller.setdefault(yol, []).append((ad, satir))
            kenarlar = list(bag.execute("SELECT kaynak, hedef FROM kenar"))
    except sqlite3.Error as e:
        raise YhHata(f"indeks okunamadı: {db}: {e}") from e
    return _Indeks(dosyalar, semboller, kenarlar)


def _kokler(metin: str) -> set[str]:
    return kokler(_DEVE.sub(" ", metin))


def _puanla(soru: str, ix: _Indeks) -> list[tuple[int, str]]:
    """Yoldaki eşleşme sembol adındakinden ağır; puansız dosya listeye girmez."""
    aranan = _kokler(soru)
    sonuc = []
    for yol in ix.dosyalar:
        adlar = " ".join(ad for ad, _ in ix.semboller.get(yol, []))
        puan = 2 * len(aranan & _kokler(yol)) + len(aranan & _kokler(adlar))
        if puan:
            sonuc.append((puan, yol))
    return sorted(sonuc, key=lambda x: (-x[0], x[1]))


def _modul(yol: str) -> str:
    return posixpath.dirname(yol) or "."


def _ekosistem(eko_dizini: Path, soru: str) -> list[str]:
    kat = katalog.projeler(eko_dizini)
    sirali = sorted(kat.projeler, key=lambda p: (-kapsama(soru, f"{p.ad} {p.aciklama}"), p.ad))
    satirlar = [" · ".join(x for x in (p.ad, p.tur, p.aciklama) if x) for p in sirali]
    return satirlar or ["kayıtlı proje yok"]


def _proje(kok: Path, ix: _Indeks) -> list[str]:
    diller = Counter(d for y in ix.dosyalar if (d := DIL_UZANTI.get(posixpath.splitext(y)[1].lower())))
    manifestler = [y for y in ix.dosyalar if posixpath.basename(y) in MANIFESTLER]
    ust = Counter(y.partition("/")[0] + "/" for y in ix.dosyalar if "/" in y)
    return [
        f"proje: {kok.name} · {len(ix.dosyalar)} dosya",
        "diller: " + (", ".join(f"{d} {n}" for d, n in diller.most_common()) or "yok"),
        "manifest: " + (", ".join(manifestler[:10]) or "yok"),
        "klasörler: " + (", ".join(f"{k} ({n})" for k, n in sorted(ust.items())) or "yok"),
    ]


def _moduller(ix: _Indeks, puanli: list[tuple[int, str]]) -> list[str]:
    sayi = Counter(_modul(y) for y in ix.dosyalar)
    puan: Counter[str] = Counter()
    for p, yol in puanli:
        puan[_modul(yol)] += p
    bagli: dict[str, set[str]] = {}
    for kaynak, hedef in ix.kenarlar:
        if _modul(kaynak) != _modul(hedef):
            bagli.setdefault(_modul(kaynak), set()).add(_modul(hedef))
    secilen = sorted(puan or sayi, key=lambda m: (-puan[m], -sayi[m], m))[:_MODUL_SINIRI]
    return [f"{m} · {sayi[m]} dosya" + (f" · bağlı: {', '.join(sorted(bagli[m]))}" if m in bagli else "") for m in secilen]


def _dosya_satiri(yol: str, ix: _Indeks) -> str:
    semboller = ix.semboller.get(yol, [])
    adlar = ", ".join(f"{ad}:{satir}" for ad, satir in semboller[:_SEMBOL_SINIRI])
    fazla = f" (+{len(semboller) - _SEMBOL_SINIRI})" if len(semboller) > _SEMBOL_SINIRI else ""
    return f"{yol} · {adlar}{fazla}" if adlar else yol


def _icerik(kok: Path, dosyalar: tuple[str, ...]) -> list[str]:
    satirlar: list[str] = []
    kalan = ICERIK_SINIRI
    for yol in dosyalar:
        ad = posixpath.basename(yol)
        if GIZLI_DESEN.search(ad) or ad.lower().endswith(".env"):
            satirlar.append(f"== {yol}: gizli olabilir, içerik yazılmadı")
            continue
        try:
            with (kok / yol).open("rb") as f:
                veri = f.read(kalan + 1)
            if len(veri) > kalan:
                satirlar.append(f"== {yol}: boyut sınırını aşıyor, gereken bölümü ayrıca oku")
                continue
            if b"\0" in veri:
                raise ValueError
            metin = veri.decode("utf-8")
        except (OSError, ValueError):
            satirlar.append(f"== {yol}: okunamadı ya da metin değil")
            continue
        kalan -= len(veri)
        satirlar += [f"== {yol}", metin.rstrip("\n")]
    return satirlar


def paket_satirlari(ayar_kok: Path, kok: Path, dosyalar: list[str], soru: str) -> list[str]:
    """EKO-IDX-11: iş paketine okunacak satır aralıkları, ajan indeksi ayrıca çağırmadan.

    `dosyalar`: maddenin dosyaları; yoksa `soru` ile aranır. Her dosyada soruya uyan semboller önde.
    `[eko]` bölümü olmayan projede ve indeks hatasında boş döner (paket indeks yüzünden düşmez).
    """
    try:
        with (ayar_kok / AYAR_ADI).open("rb") as f:
            if "eko" not in tomllib.load(f):
                return []
        db = indeks.indeksle(kok).db
        with closing(sqlite3.connect(db)) as bag:
            tanimlar: dict[str, list[tuple[str, int, int]]] = {}
            for yol, ad, satir, bitis in bag.execute("SELECT yol, ad, satir, bitis FROM sembol ORDER BY yol, satir"):
                tanimlar.setdefault(yol, []).append((ad, satir, bitis))
    except (OSError, ValueError, sqlite3.Error, YhHata):
        return []
    secilen = [d for d in (x.replace("\\", "/") for x in dosyalar) if d in tanimlar]
    if not dosyalar:
        semboller = {y: [(ad, satir) for ad, satir, _ in t] for y, t in tanimlar.items()}
        secilen = [y for _, y in _puanla(soru, _Indeks(sorted(tanimlar), semboller, []))]
    aranan = _kokler(soru)
    satirlar: list[str] = []
    kalan = _PAKET_BAYT
    for yol in secilen[:_PAKET_DOSYA]:
        sirali = sorted(tanimlar[yol], key=lambda t: (-len(aranan & _kokler(t[0])), t[1]))[:_PAKET_SEMBOL]
        adlar = ", ".join(f"{ad} {s}-{b}" if b else f"{ad} {s}" for ad, s, b in sorted(sirali, key=lambda t: t[1]))
        fazla = len(tanimlar[yol]) - len(sirali)
        satir_metni = f"indeks: {yol} · {adlar}" + (f" (+{fazla})" if fazla else "")
        kalan -= len(satir_metni.encode("utf-8"))
        if kalan < 0:
            break
        satirlar.append(satir_metni)
    if satirlar:
        satirlar.append("okuma: dosyayı baştan okuma, yukarıdaki satır aralığını oku; başka ad için `yh eko ara <ad>`")
    return satirlar


def bagli_satirlari(kok: Path, dosyalar: list[str], *, sinir: int = 6) -> list[str]:
    """Verilen dosyaların bağlı olduğu ve onları kullanan komşu modül/dosya özeti (kod grafiği kısa bağlamı)."""
    try:
        from . import kod_grafik

        satirlar: list[str] = []
        for d in dosyalar[:4]:
            et = kod_grafik.kod_etkisi(kok, d, derinlik=2)
            etk = [x["dosya"] for x in et["etkilenen_dosyalar"][:sinir]]
            testler = et["ilgili_testler"][:sinir]
            parcalar = []
            if etk:
                parcalar.append("etkilenen: " + ", ".join(etk))
            if testler:
                parcalar.append("test: " + ", ".join(testler))
            if parcalar:
                satirlar.append(f"bagli: {d} · " + " · ".join(parcalar))
        return satirlar
    except Exception:  # noqa: BLE001 — ek bağlam hiçbir zaman akışı durdurmaz
        return []


class HataBaglami(NamedTuple):
    satirlar: tuple[str, ...]
    dosyalar: tuple[str, ...] = ()  # izdeki proje dosyaları, hataya en yakın önde
    etkilenen: tuple[str, ...] = ()  # bunları doğrudan içe aktaran / anan dosyalar
    belgeler: tuple[str, ...] = ()  # "yol:satır", karar notları önde

    def metin(self) -> str:
        return "\n".join(("hata bağlamı", *self.satirlar))


def _dosya_bul(kok: Path, ham: str, dosyalar: set[str]) -> str | None:
    """İzdeki yolu ağaçtaki tek dosyaya eşler; belirsiz ya da ağaç dışı yol alınmaz."""
    yol = posixpath.normpath(ham.replace("\\", "/"))
    mutlak = yol.startswith("/") or yol[1:3] == ":/"
    if mutlak:
        ust = kok.as_posix().rstrip("/") + "/"
        if os.path.normcase(yol).startswith(os.path.normcase(ust)):
            return yol[len(ust):] if yol[len(ust):] in dosyalar else None
        # başka makine / kopya: sondaki en az üç parça (kitaplık yolu iki parçayla karışmasın)
        parca = yol.split("/")
        adaylar = ["/".join(parca[i:]) for i in range(1, len(parca) - 2)]
        return next((a for a in adaylar if a in dosyalar), None)
    if yol in dosyalar:
        return yol
    uyan = [d for d in dosyalar if d.endswith("/" + yol)]
    return uyan[0] if len(uyan) == 1 else None


def _iz_dosyalari(kok: Path, iz: str, dosyalar: set[str]) -> dict[str, int]:
    """dosya -> satır (0: satır yok). Python izinde son çağrı, ötekilerde ilk satır hataya en yakındır."""
    bulunan: list[tuple[str, int]] = []
    for m in _IZ.finditer(iz):
        if m["nokta"]:
            parca = m["nokta"].split(".")
            adaylar = ("/".join(parca[:i]) + ".py" for i in range(len(parca), 1, -1))
            yol, satir = next((a for a in adaylar if a in dosyalar), None), 0
        else:
            yol = _dosya_bul(kok, m["py"] or m["yol"], dosyalar)
            satir = int(m["pysatir"] or m["satir"] or 0)
        if yol:
            bulunan.append((yol, satir))
    if _PY_IZ.search(iz):
        bulunan.reverse()
    sonuc: dict[str, int] = {}
    for yol, satir in bulunan:
        if not sonuc.get(yol):
            sonuc[yol] = satir
    return sonuc


def _anan_belgeler(kok: Path, hedefler: list[str], dosyalar: list[str]) -> list[str]:
    """Hedeflerden birini tam yolla (ya da tekse adıyla) anan ilk satır, belge başına bir."""
    adlar = Counter(posixpath.basename(d) for d in dosyalar)
    aranan = set(hedefler) | {a for h in hedefler if adlar[a := posixpath.basename(h)] == 1}
    desen = re.compile(r"(?<![\w-])(?:" + "|".join(map(re.escape, sorted(aranan, key=len, reverse=True))) + r")(?![\w-])")
    sonuc = []
    belge = (d for d in dosyalar if d.endswith(".md") and "_durum/" not in d)  # makine çıktısı belge değil
    for yol in sorted(belge, key=lambda d: ("kararlar/" not in d, d)):
        try:
            if (kok / yol).stat().st_size > _BELGE_BOYUTU:
                continue
            metin = (kok / yol).read_text(encoding="utf-8")
        except (OSError, ValueError):
            continue
        if m := desen.search(metin):
            sonuc.append(f"{yol}:{metin.count(chr(10), 0, m.start()) + 1}")
            if len(sonuc) == _BELGE_SINIRI:
                break
    return sonuc


def hata_baglami(kok: Path, iz: str) -> HataBaglami:
    """Hata izinden proje → modül → dosya → etkilenen → karar / belge; içerik dökülmez."""
    if not iz.strip():
        raise YhHata("hata izi boş")
    kok = kok.resolve()
    ix = _oku(kok)
    isabet = _iz_dosyalari(kok, iz, set(ix.dosyalar))
    proje = f"proje: {kok.name}"
    if not isabet:
        return HataBaglami((proje, "izde projeye ait dosya yok"))
    secilen = list(isabet)[:_DOSYA_SINIRI]
    dosya_satirlari = []
    for yol in secilen:
        satir = isabet[yol]
        # ponytail: sembolün bitiş satırı indekste yok; satırdan önce başlayan son sembol
        ad = next((a for a, s in reversed(ix.semboller.get(yol, [])) if s <= satir), "")
        dosya_satirlari.append("dosya: " + yol + (f":{satir}" if satir else "") + (f" · {ad}" if ad else ""))
    etkilenen = sorted({k for k, h in ix.kenarlar if h in secilen and k not in secilen and "_durum/" not in k})
    belgeler = _anan_belgeler(kok, secilen, ix.dosyalar)
    satirlar = [
        proje,
        "modül: " + ", ".join(dict.fromkeys(_modul(y) for y in secilen)),
        *dosya_satirlari,
        *(f"etkilenen: {y}" for y in etkilenen[:_DOSYA_SINIRI]),
        *(f"belge: {b}" for b in belgeler),
    ]
    if len(etkilenen) > _DOSYA_SINIRI:
        satirlar.append(f"… {len(etkilenen) - _DOSYA_SINIRI} etkilenen dosya daha")
    return HataBaglami(tuple(satirlar), tuple(secilen), tuple(etkilenen), tuple(belgeler))


def baglam(kok: Path, eko_dizini: Path, soru: str, katman: int = 3) -> Baglam:
    """`soru` için `katman` düzeyinde bağlam; katman 1–4 indeksi tazeler. `eko_dizini`: proje kayıtlarının klasörü."""
    if katman not in range(len(KATMANLAR)):
        raise YhHata(f"katman 0–{len(KATMANLAR) - 1} olmalı: {katman}")
    if katman == 0:
        return Baglam(0, tuple(_ekosistem(eko_dizini, soru)))
    kok = kok.resolve()
    ix = _oku(kok)
    if katman == 1:
        return Baglam(1, tuple(_proje(kok, ix)))
    puanli = _puanla(soru, ix)
    if katman == 2:
        return Baglam(2, tuple(_moduller(ix, puanli)))
    dosyalar = tuple(y for _, y in puanli[:_DOSYA_SINIRI])
    if not dosyalar:
        return Baglam(katman, ("eşleşen dosya yok",))
    satirlar = _icerik(kok, dosyalar) if katman == 4 else [_dosya_satiri(y, ix) for y in dosyalar]
    return Baglam(katman, tuple(satirlar), dosyalar)
