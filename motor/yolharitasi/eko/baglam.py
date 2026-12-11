"""EKO-IDX-3a: katmanlı bağlam — bir soru için gerekli olanı azdan çoğa verir.

0 ekosistem (kayıtlı projeler) · 1 proje (dil, manifest, üst klasör) · 2 modül (klasör ve bağlı olduğu klasörler)
3 dosya / sembol (ad ve satır) · 4 tam içerik. İçerik yalnız katman 4'te okunur; gizli ve ikili dosya dökülmez,
toplam `ICERIK_SINIRI` ile sınırlıdır. Eşleştirme deterministiktir: soru kökleri dosya yolunda ve sembol adında aranır.
"""

from __future__ import annotations

import posixpath
import re
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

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
