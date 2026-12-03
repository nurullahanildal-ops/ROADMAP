"""Fazlı plan promptunu ayırma (MOT-BAS-3, K-0008): faz = kilometre taşı, işler dallara, faz kapısı, kayıpsız kapsam.

İki adım:
1. `yh faz ayir <dosya>`: kod promptu fazlara ve `{cN}` kimlikli cümlelere böler, taslak yazar (dal `ALAN?` boş).
2. Claude her satıra dal (`KAT-ALAN`) yazar, cümleleri birleştirir ya da `dışarıda: {cN} neden` der;
   `yh faz uygula <taslak> [--kuru]` her fazı kilometre notu (sıra + kapı) ve dallardaki maddeler olarak açar.
   Taslakta karşılığı olmayan cümle varsa hiçbir şey yazılmaz.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from .ayar import Ayar
from .bicim import Madde
from .fikir import taslak_satiri
from .harita import Harita
from .hata import YhHata
from .islem import GECERSIZ_AD, ekle, kilometre_ac

ISARET = re.compile(
    r"^\s*(?:#{1,4}\s+|(?:faz|phase|aşama|asama|adım|adim|step|sprint)\s*\d+|[FYMP]\d+[a-z]?(?=[\s:.)–-])|\d+[.)]\s)",
    re.IGNORECASE,
)
AYIRICILAR = (" > ", " → ", " -> ", " · ")
KIMLIK = re.compile(r"\{([c0-9,\s]+)\}")
YOK = "ALAN?"


@dataclass
class Faz:
    baslik: str
    cumleler: list[str] = field(default_factory=list)


def cumlelere(metin: str) -> list[str]:
    parcalar = re.split(r"(?<=[.!?])\s+|(?<=[.!?]\))\s+|\n+|;\s+", metin)
    sonuc = []
    for p in parcalar:
        p = re.sub(r"^[\s\-*•()]+|[\s()]+$", "", p)
        if len(p) >= 3:
            sonuc.append(" ".join(p.split()))
    return sonuc


def _baslik(metin: str) -> str:
    t = re.sub(r"^\s*#{1,4}\s+", "", metin).strip().rstrip(":")
    t = " ".join(t.split())
    if len(t) > 70:
        t = t[:70].rsplit(" ", 1)[0]
    return t.rstrip(" ,.;")


def ayir(metin: str) -> tuple[list[str], list[Faz]]:
    """Önsöz cümleleri (fazsız) + fazlar. Önce satır başı işaretleri, yoksa satır içi ayırıcı, yoksa tek faz."""
    satirlar = [s for s in metin.replace("\r", "").split("\n")]
    isaretli = [i for i, s in enumerate(satirlar) if s.strip() and ISARET.match(s)]
    onsoz: list[str] = []
    if len(isaretli) >= 2:
        onsoz = cumlelere("\n".join(satirlar[: isaretli[0]]))
        fazlar = []
        for j, i in enumerate(isaretli):
            son = isaretli[j + 1] if j + 1 < len(isaretli) else len(satirlar)
            govde = cumlelere("\n".join(satirlar[i + 1 : son]))
            fazlar.append(Faz(_baslik(satirlar[i]), govde or cumlelere(satirlar[i])))
        return onsoz, fazlar
    duz = " ".join(s.strip() for s in satirlar if s.strip())
    say = {a: duz.count(a) for a in AYIRICILAR}
    ayirici = max(say, key=lambda a: say[a])
    if say[ayirici] >= 2:
        parcalar = [p for p in duz.split(ayirici) if p.strip()]
        ilk = parcalar[0]
        if ilk.count("(") > ilk.count(")"):  # "Önsöz. ( a > b > c )": açık parantezin önü önsöz
            kes = ilk.rfind("(")
            onsoz, parcalar[0] = cumlelere(ilk[:kes]), ilk[kes + 1 :]
        elif not ISARET.match(ilk) and any(ISARET.match(p) for p in parcalar[1:]):
            ic = re.search(r"\b[FYMP]\d+[a-z]?\b", ilk)  # "Faz listesi: F0 Envanter": işaretin önü önsöz
            if ic and ic.start() > 0:
                onsoz, parcalar[0] = cumlelere(ilk[: ic.start()]), ilk[ic.start() :]
            else:
                onsoz = cumlelere(parcalar.pop(0))
        fazlar = [Faz(_baslik(cumlelere(p)[0] if cumlelere(p) else p), cumlelere(p)) for p in parcalar]
        return onsoz, [f for f in fazlar if f.cumleler]
    return [], [Faz(_baslik(cumlelere(duz)[0]) if cumlelere(duz) else "Faz 1", cumlelere(duz))]


def taslak(metin: str, kaynak: str = "") -> str:
    onsoz, fazlar = ayir(metin)
    no = 0
    govde: list[str] = []

    def satir(c: str) -> str:
        nonlocal no
        no += 1
        return f"- {YOK}: {c} {{c{no}}}"

    if onsoz:
        govde += ["## (fazsız)", *(satir(c) for c in onsoz), ""]
    for i, f in enumerate(fazlar, 1):
        ad = f.baslik if ISARET.match(f.baslik) else f"F{i} {f.baslik}"
        govde += [f"## {ad}", "kapi: sirali", f"hedef: {f.baslik}", "bitti: ", *(satir(c) for c in f.cumleler), ""]
    kimlikler = " ".join(f"c{i}" for i in range(1, no + 1))
    ust = [
        f"<!-- yh faz taslağı{' · kaynak: ' + kaynak if kaynak else ''} · cümleler: {kimlikler} -->",
        "<!-- Her `ALAN?` yerine KAT-ALAN; birleştir {c1,c2}; alt madde iki boşluk girintili; yersiz: dışarıda: {cN} neden -->",
        "",
    ]
    return "\n".join(ust + govde)


@dataclass
class Plan:
    ad: str  # kilometre adı; "" = fazsız
    kapi: str = "sirali"
    hedef: str = ""
    bitti: str = ""
    maddeler: list[tuple[str, str, list[str]]] = field(default_factory=list)  # (alan, başlık, alt başlıklar)


def oku(metin: str) -> tuple[list[Plan], set[str], set[str]]:
    """Taslak → planlar, karşılanan kimlikler, tüm kimlikler."""
    m = re.search(r"cümleler:\s*([c0-9\s]+)-->", metin)
    hepsi = set(m.group(1).split()) if m else set()
    planlar: list[Plan] = []
    karsilanan: set[str] = set()
    for s in metin.replace("\r", "").split("\n"):
        if s.startswith("<!--") or not s.strip():
            continue
        kim = {k.strip() for g in KIMLIK.findall(s) for k in g.split(",") if k.strip()}
        temiz = KIMLIK.sub("", s).rstrip()
        if s.startswith("## "):
            ad = s[3:].strip()
            planlar.append(Plan("" if ad == "(fazsız)" else ad))
            continue
        if not planlar:
            raise YhHata(f"faz başlığından (##) önce satır: {s[:60]}")
        p = planlar[-1]
        if re.match(r"^(kapi|hedef|bitti):", s):
            ad, deger = s.split(":", 1)
            setattr(p, ad, deger.strip())
        elif s.startswith("dışarıda:"):
            karsilanan |= kim
        elif re.match(r"^- ", s):
            alan, _, baslik = temiz[2:].partition(":")
            if alan.strip() == YOK or not baslik.strip():
                raise YhHata(f"dal seçilmemiş: {s[:70]}")
            p.maddeler.append((alan.strip(), baslik.strip(), []))
            karsilanan |= kim
        elif re.match(r"^\s{2,}- ", s):
            if not p.maddeler:
                raise YhHata(f"üst maddesiz alt madde: {s[:60]}")
            p.maddeler[-1][2].append(temiz.strip()[2:].strip())
            karsilanan |= kim
        else:
            raise YhHata(f"tanınmayan satır: {s[:60]}")
    return planlar, karsilanan, hepsi


SONRA = re.compile(r" \|\s*sonra\s*(?= \||$)", re.IGNORECASE)


def _satir(ham: str) -> tuple[str, dict[str, str]]:
    """Taslak satırı: `başlık | dosyalar: a, b | sonra | paralel` (yalın `| sonra` = önceki kardeşi bekler)."""
    return taslak_satiri(SONRA.sub(" | sonra: önceki", ham))


def _dosya_alani(al: dict[str, str]) -> dict[str, str]:
    yollar = [y.strip().strip("`") for y in al.get("dosyalar", "").split(",") if y.strip()]
    return {"dosyalar": ", ".join(yollar)} if yollar else {}


def _tahmin(ayar: Ayar, h: Harita, baslik: str) -> str:
    """Henüz yazılmamış madde için metin ve komut sinyaliyle dosya tahmini (kardeş geçmişi yok)."""
    from types import SimpleNamespace

    from . import dosya_tahmin

    sahte = SimpleNamespace(baslik=baslik, alanlar={}, ust=None, kod="", girinti="", alan=SimpleNamespace(maddeler=[]))
    t = dosya_tahmin.tahmin_et(cast(Madde, sahte), h, dosya_tahmin.izlenen(ayar), dosya_tahmin.Gecmis())
    y = dosya_tahmin._en_iyi(t)
    return f"tahmin: {', '.join(y)}" if y else "tahmin çıkmadı"


def dosya_kapisi(ayar: Ayar, h: Harita, planlar: list[Plan]) -> tuple[list[str], list[str]]:
    """MOT-BAS-110b: (eksikler, uyarılar). Yaprak = alt maddesi olmayan madde ya da alt madde; `| dosyalar:` yoksa
    eksik (tahminiyle). Uyarı: ikinci ve sonraki alt maddede sıra işareti (`| sonra` ya da `| paralel`) yoksa."""
    eksik: list[str] = []
    uyari: list[str] = []

    def yaprak(ham: str) -> None:
        b, al = _satir(ham)
        if not _dosya_alani(al):
            eksik.append(f"{b[:60]}: dosya listesi yok, {_tahmin(ayar, h, b)}")

    for p in planlar:
        for _, baslik, altlar in p.maddeler:
            if not altlar:
                yaprak(baslik)
            for i, a in enumerate(altlar):
                yaprak(a)
                b, al = _satir(a)
                if i and "sonra" not in al and "paralel" not in al:
                    uyari.append(f"{b[:60]}: kardeş sırası yok (`| sonra` ya da `| paralel`)")
    return eksik, uyari


def uygula(ayar: Ayar, yol: Path, kuru: bool = False) -> dict[str, Any]:
    planlar, karsilanan, hepsi = oku(yol.read_text(encoding="utf-8"))
    eksik = sorted(hepsi - karsilanan, key=lambda k: int(k[1:]))
    if eksik:
        raise YhHata(f"karşılıksız cümle (kayıp olmaz): {' '.join(eksik)}")
    if karsilanan - hepsi:
        raise YhHata(f"bilinmeyen kimlik: {' '.join(sorted(karsilanan - hepsi))}")
    h = Harita.yukle(ayar)
    for p in planlar:
        for alan, _, _ in p.maddeler:
            h.alan_bul(alan)
        if p.kapi not in ("sirali", "serbest"):
            raise YhHata(f"{p.ad}: kapi sirali | serbest")
    ozet: dict[str, Any] = {
        "kilometre": [p.ad for p in planlar if p.ad],
        "madde": sum(1 + len(a) for p in planlar for _, _, a in p.maddeler),
    }
    eksik, uyari = dosya_kapisi(ayar, h, planlar)
    if eksik:  # MOT-BAS-110b: dosya listesi olmayan yaprak varken hiçbir şey yazılmaz
        raise YhHata(
            f"{len(eksik)} yaprakta dosya listesi yok, uygulanmadı (satır sonuna `| dosyalar: a.py, b/`):\n  "
            + "\n  ".join(eksik)
        )
    ozet["uyari"] = uyari
    for u in uyari:
        print(f"uyarı: {u}", file=sys.stderr)
    if kuru:
        return ozet
    var = Harita.yukle(ayar).kilometre_bilgi()
    sira = 0
    eklenen: list[str] = []
    for p in planlar:
        alanlar: dict[str, str] = {"kaynak": f"faz: {yol.name}"}
        if p.ad:
            sira += 1
            ad = GECERSIZ_AD.sub("", " ".join(p.ad.split())).strip()
            if ad not in var:
                kilometre_ac(ayar, ad, p.hedef or ad, p.bitti, sira, p.kapi)
            alanlar["kilometre"] = f"[[{ad}]]"
        for alan, baslik, altlar in p.maddeler:
            b, al = _satir(baslik)
            ust = ekle(ayar, alan, b, alanlar=alanlar | _dosya_alani(al) if not altlar else alanlar)
            eklenen.append(ust)
            onceki = ""
            for a in altlar:
                b, al = _satir(a)
                bag = [onceki] if onceki and "sonra" in al else None
                onceki = ekle(ayar, None, b, ust=ust, bagimli=bag, alanlar=_dosya_alani(al))
                eklenen.append(onceki)
    ozet["eklenen"] = eklenen
    return ozet
