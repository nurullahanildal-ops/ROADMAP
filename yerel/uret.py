"""P38: yerel sınıfların örnek (10) ve sınav (50) verisini deponun gerçek metninden üretir.

Kaynaklar: `yh` komut yardımları (cli), yol haritası madde satırları, git commit konuları ve gövdeleri. Kişisel veri
taşıyan satır (e-posta, ev yolu, kişi adı) alınmaz. Seçim belirlenimcidir: aynı depo durumu aynı veriyi verir.
Kullanım (depo kökünde): `PYTHONPATH=motor py -3.12 yerel/uret.py`. Var olan dosyaların üstüne yazar.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
SINIFLAR = KOK / "yerel" / "siniflar"
ORNEK, SINAV = 10, 50
KISISEL = re.compile(r"@|[A-Za-z]:[\\/]Users|/home/|\bUSER\b|nurullah|varez\.3d|Co-Authored-By", re.IGNORECASE)
MADDE = re.compile(r"^\s*- \[(.)\] \*\*([^*]+)\*\* (.*)$")
ALAN_KOD = re.compile(r"\b[A-Z]{3}-[A-Z]{3}-\d+[a-z]?\b|\bP\d{2}\b")
ONEK = re.compile(r"^(yh elle|yh gece|yh kos|yh): ")


def _temiz(s: str) -> bool:
    return not KISISEL.search(s)


def _esit_aralik(liste: list, n: int) -> list:  # type: ignore[type-arg]
    if len(liste) < n:
        raise SystemExit(f"yetersiz kaynak: {len(liste)} < {n}")
    adim = len(liste) / n
    return [liste[int(i * adim)] for i in range(n)]


def _git(*a: str) -> str:
    r = subprocess.run(["git", "-C", str(KOK), *a], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", check=True)
    return r.stdout


def _baslik(govde: str) -> str:
    govde = re.sub(r"\[[a-zA-Z]+:: [^\]]*\]", "", govde)
    govde = re.sub(r"\^[\w-]+\s*$", "", govde)
    return re.sub(r"\s+", " ", govde).strip()


def _maddeler() -> list[tuple[str, str, str]]:
    """(alan, not adı, madde satırı) — alan klasör adı."""
    sonuc = []
    for yol in sorted((KOK / "yol-haritasi" / "alanlar").rglob("*.md")):
        alan = yol.relative_to(KOK / "yol-haritasi" / "alanlar").parts[0]
        for satir in yol.read_text(encoding="utf-8").splitlines():
            if MADDE.match(satir) and _temiz(satir):
                sonuc.append((alan, yol.stem, satir.strip()))
    return sonuc


def komut_coz() -> list[dict]:  # type: ignore[type-arg]
    from yolharitasi import cli

    p = cli._ayristirici()
    alt = next(a for a in p._actions if isinstance(a, argparse._SubParsersAction))
    ciftler = sorted(
        (c.dest, (c.help or "").strip()) for c in alt._choices_actions if c.help and _temiz(c.help) and len(c.help) > 12
    )
    return [{"girdi": h, "cikti": {"komut": f"yh {ad}"}} for ad, h in _esit_aralik(ciftler, ORNEK + SINAV)]


def sinifla() -> list[dict]:  # type: ignore[type-arg]
    pay = {"Eklenti": 8, "Yayın": 12, "Ekosistem": 20, "Motor": 20}
    gruplar: dict[str, list[dict]] = {}  # type: ignore[type-arg]
    for alan, _, satir in _maddeler():
        baslik = _baslik(MADDE.match(satir).group(3))  # type: ignore[union-attr]
        if len(baslik) > 15:
            gruplar.setdefault(alan, []).append({"girdi": baslik, "cikti": {"alan": alan}})
    secili = {a: _esit_aralik(gruplar[a], n) for a, n in pay.items()}
    sirali = []
    while any(secili.values()):  # etiketler karışık sırada
        for a in pay:
            if secili[a]:
                sirali.append(secili[a].pop(0))
    return sirali


def bilgi_cikar() -> list[dict]:  # type: ignore[type-arg]
    adaylar = []
    for _, _, satir in _maddeler():
        m = MADDE.match(satir)
        kimlik = re.search(r"\[id:: ([^\]]+)\]", satir)
        if not m or not kimlik:
            continue
        bag = re.search(r"\[dependsOn:: ([^\]]+)\]", satir)
        bagimli = [b.strip() for b in bag.group(1).split(",")] if bag else []
        adaylar.append({"girdi": satir, "cikti": {"kutu": m.group(1), "no": m.group(2).strip(),
                                                  "id": kimlik.group(1).strip(), "bagimlilar": bagimli}})
    bagli = [a for a in adaylar if a["cikti"]["bagimlilar"]]
    bagsiz = [a for a in adaylar if not a["cikti"]["bagimlilar"]]
    secili = _esit_aralik(bagli, 30) + _esit_aralik(bagsiz, 30)
    return [secili[i // 2 + (30 if i % 2 else 0)] for i in range(60)]


def _ilk_buyuk(s: str) -> str:
    return ("İ" if s[0] == "i" else s[0].upper()) + s[1:] if s else s


def metin_donustur() -> list[dict]:  # type: ignore[type-arg]
    konular = sorted({s for s in _git("log", "--format=%s", "-n", "3000").splitlines() if ONEK.match(s) and _temiz(s)})
    konular = [k for k in konular if 20 < len(k) < 160]
    return [{"girdi": k, "cikti": {"metin": _ilk_buyuk(ONEK.sub("", k).strip())}}
            for k in _esit_aralik(konular, ORNEK + SINAV)]


def ozetle() -> list[dict]:  # type: ignore[type-arg]
    ham = _git("log", "--format=%x1e%s%x1f%b", "-n", "3000")
    adaylar = []
    for kayit in ham.split("\x1e"):
        if "\x1f" not in kayit:
            continue
        konu, govde = kayit.split("\x1f", 1)
        govde = "\n".join(s for s in govde.splitlines() if _temiz(s)).strip()
        kodlar = ALAN_KOD.findall(konu)
        if len(govde) >= 300 and kodlar and _temiz(konu):
            metin = f"{konu.strip()}\n\n{govde[:1500]}"
            adaylar.append({"girdi": metin, "cikti": {"ozet": ""},
                            "beklenen": {"gerekli": sorted(set(kodlar)), "en_cok": 300}})
    adaylar.sort(key=lambda a: a["girdi"])
    secili = _esit_aralik(adaylar, ORNEK + SINAV)
    for s in secili[:ORNEK]:  # örnek özeti: konu satırı + gövdenin ilk cümlesi (insan okur, düzeltir)
        konu, govde = s["girdi"].split("\n\n", 1)
        ilk = re.split(r"(?<=[.!?])\s", govde.replace("\n", " "), maxsplit=1)[0]
        s["cikti"] = {"ozet": (ONEK.sub("", konu) + ". " + ilk)[:300]}
    return secili


def durum_anlat() -> list[dict]:  # type: ignore[type-arg]
    sayim: dict[tuple[str, str], dict[str, int]] = {}
    for alan, ad, satir in _maddeler():
        kutu = MADDE.match(satir).group(1)  # type: ignore[union-attr]
        s = sayim.setdefault((alan, ad.split(" — ")[0].strip()), {"toplam": 0, "biten": 0, "yarim": 0, "soru": 0})
        s["toplam"] += 1
        s["biten"] += kutu in "x-"
        s["yarim"] += kutu == "/"
        s["soru"] += kutu == "?"
    adaylar = []
    for (alan, ad), s in sorted(sayim.items()):
        if s["toplam"] < 2:
            continue
        girdi = {"alan": alan, "bolum": ad, **s, "acik": s["toplam"] - s["biten"]}
        adaylar.append({"girdi": json.dumps(girdi, ensure_ascii=False), "cikti": {"metin": ""},
                        "beklenen": {"gerekli": [str(s["toplam"]), str(s["biten"])]}})
    secili = _esit_aralik(adaylar, ORNEK + SINAV)
    for x in secili[:ORNEK]:
        g = json.loads(x["girdi"])
        x["cikti"] = {"metin": f"{g['bolum']} bölümünde {g['toplam']} maddenin {g['biten']} tanesi bitti, "
                               f"{g['acik']} madde açık."}
    return secili


URETICI = {
    "komut_coz": komut_coz, "ozetle": ozetle, "sinifla": sinifla,
    "bilgi_cikar": bilgi_cikar, "durum_anlat": durum_anlat, "metin_donustur": metin_donustur,
}


def _jsonl(yol: Path, kayitlar: list[dict]) -> None:  # type: ignore[type-arg]
    yol.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kayitlar), encoding="utf-8", newline="\n")


def main() -> int:
    for ad, f in URETICI.items():
        kayit = f()
        ornek = [{"girdi": k["girdi"], "cikti": k["cikti"]} for k in kayit[:ORNEK]]
        sinav = [{"girdi": k["girdi"], "beklenen": k.get("beklenen", k["cikti"])} for k in kayit[ORNEK:ORNEK + SINAV]]
        _jsonl(SINIFLAR / ad / "ornekler.jsonl", ornek)
        _jsonl(SINIFLAR / ad / "sinav.jsonl", sinav)
        print(f"{ad}: {len(ornek)} örnek, {len(sinav)} sınav")
    return 0


if __name__ == "__main__":
    sys.exit(main())
