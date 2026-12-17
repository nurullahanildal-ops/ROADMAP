"""Bağlantılı kod ve modül grafiği (`DeusData/codebase-memory-mcp` mimarisinin `yh` yerel uyarlaması).

`indeks.py` içindeki artımlı SQLite3 veritabanından (dosya, import/referans kenarı, sembol, çağrı `CALLS`) sıfır dış
bağımlılıkla şunları üretir:
- `cagri_izi` (`trace_call_path`): bir sembol veya dosya için ileri (ne çağırır) ve geri (kimler çağırır) çağrı zinciri.
- `mimari_harita` (`get_architecture`): giriş noktaları, fan-in / fan-out sıcak noktaları, bağlı modül kümeleri ve döngüler.
- `kod_etkisi` (etki & test seçimi): bir dosya ya da sembol değişince etkilenen dosyalar, çağıran semboller ve ilgili testler.
- `mcp_koprusu`: makinede kurulu `codebase-memory-mcp` yerel ikilisi varsa algılar ve MCP bağlantı şemasını döner.
"""

from __future__ import annotations

import posixpath
import shutil
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from typing import Any

from ..hata import YhHata
from . import indeks


def _modul(yol: str) -> str:
    return posixpath.dirname(yol) or "."


def _kisa_ad(ad: str) -> str:
    return ad.rpartition(".")[2]


def _test_dosyasi_mi(yol: str) -> bool:
    ad = posixpath.basename(yol).lower()
    parcalar = yol.lower().split("/")
    return (
        "tests" in parcalar
        or "__tests__" in parcalar
        or ad.startswith("test_")
        or ad.endswith(("_test.py", ".test.js", ".test.ts", ".test.tsx", ".spec.js", ".spec.ts", ".spec.tsx"))
    )


class _KodVerisi:
    def __init__(self, kok: Path) -> None:
        db = indeks.indeksle(kok).db
        try:
            with closing(sqlite3.connect(db)) as bag:
                self.dosyalar: list[str] = [y for (y,) in bag.execute("SELECT yol FROM dosya ORDER BY yol")]
                self.semboller: list[tuple[str, str, str, int, int]] = list(
                    bag.execute("SELECT yol, ad, tur, satir, bitis FROM sembol ORDER BY yol, satir")
                )
                self.kenarlar: list[tuple[str, str, str]] = list(
                    bag.execute("SELECT kaynak, tur, hedef FROM kenar ORDER BY kaynak, hedef")
                )
                self.cagrilar: list[tuple[str, str, str, int]] = list(
                    bag.execute("SELECT yol, cagiran, cagrilan, satir FROM cagri ORDER BY yol, satir")
                )
        except sqlite3.Error as e:
            raise YhHata(f"kod grafiği okunamadı: {db}: {e}") from e

        self.dosya_set = set(self.dosyalar)
        self.import_ileri: dict[str, set[str]] = defaultdict(set)
        self.import_geri: dict[str, set[str]] = defaultdict(set)
        for kaynak, _tur, hedef in self.kenarlar:
            self.import_ileri[kaynak].add(hedef)
            self.import_geri[hedef].add(kaynak)

        # (yol, ad) -> tanım bilgisi; kisa_ad -> [(yol, ad)]
        self.sembol_harita: dict[tuple[str, str], tuple[str, int, int]] = {}
        self.kisa_sembol: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for yol, ad, tur, satir, bitis in self.semboller:
            self.sembol_harita[(yol, ad)] = (tur, satir, bitis)
            self.kisa_sembol[_kisa_ad(ad).casefold()].append((yol, ad))

        # Çözülmüş çağrı grafiği: (kaynak_yol, cagiran) <-> (hedef_yol, hedef_ad)
        self.cagri_ileri: dict[tuple[str, str], list[tuple[str, str, int]]] = defaultdict(list)
        self.cagri_geri: dict[tuple[str, str], list[tuple[str, str, int]]] = defaultdict(list)
        self._cagri_grafi_kur()

    def _cagri_coz(self, kaynak_yol: str, cagrilan: str) -> list[tuple[str, str]]:
        """Çağrılan adı aynı dosyada, import edilen dosyalarda ya da tekil eşleşmede çözer."""
        adaylar = self.kisa_sembol.get(cagrilan.casefold(), [])
        if not adaylar:
            return []
        ayni = [a for a in adaylar if a[0] == kaynak_yol]
        if ayni:
            return ayni
        bagli_dosyalar = self.import_ileri.get(kaynak_yol, set())
        imported = [a for a in adaylar if a[0] in bagli_dosyalar]
        if imported:
            return imported
        if len(adaylar) == 1:
            return adaylar
        return []

    def _cagri_grafi_kur(self) -> None:
        gorulen: set[tuple[str, str, str, str, int]] = set()
        for yol, cagiran, cagrilan, satir in self.cagrilar:
            for hedef_yol, hedef_ad in self._cagri_coz(yol, cagrilan):
                if hedef_yol == yol and hedef_ad == cagiran:
                    continue
                anahtar = (yol, cagiran, hedef_yol, hedef_ad, satir)
                if anahtar in gorulen:
                    continue
                gorulen.add(anahtar)
                self.cagri_ileri[(yol, cagiran)].append((hedef_yol, hedef_ad, satir))
                self.cagri_geri[(hedef_yol, hedef_ad)].append((yol, cagiran, satir))

    def hedef_bul(self, aranan: str) -> tuple[str, list[tuple[str, str]]]:
        """`dosya::sembol`, dosya yolu ya da sembol adından kök düğümleri çözer."""
        s = aranan.strip().replace("\\", "/")
        if "::" in s:
            yol, _, ad = s.partition("::")
            if (yol, ad) in self.sembol_harita:
                return "sembol", [(yol, ad)]
            uyan = [(y, a) for y, a in self.sembol_harita if y == yol and a.casefold().endswith(ad.casefold())]
            if uyan:
                return "sembol", sorted(uyan)
            raise YhHata(f"sembol bulunamadı: {aranan}")
        if s in self.dosya_set:
            return "dosya", [(s, a) for y, a, *_ in self.semboller if y == s]
        tam = sorted((y, a) for y, a in self.sembol_harita if a.casefold() == s.casefold())
        if tam:
            return "sembol", tam
        kisa = sorted(self.kisa_sembol.get(s.casefold(), []))
        if kisa:
            return "sembol", kisa
        kismi = sorted((y, a) for y, a in self.sembol_harita if s.casefold() in a.casefold())
        if kismi:
            return "sembol", kismi[:10]
        dosya_kismi = [y for y in self.dosyalar if s.casefold() in y.casefold()]
        if len(dosya_kismi) == 1:
            d = dosya_kismi[0]
            return "dosya", [(d, a) for y, a, *_ in self.semboller if y == d]
        raise YhHata(f"kod grafiğinde bulunamadı: {aranan}")


def cagri_izi(kok: Path, hedef: str, *, yon: str = "iki", derinlik: int = 3) -> dict[str, Any]:
    """`trace_call_path`: bir sembol veya dosyanın ileri (çağırdığı) ve geri (onu çağıran) çağrı zinciri."""
    if yon not in ("ileri", "geri", "iki"):
        raise YhHata("yön yalnız ileri | geri | iki olabilir")
    derinlik = max(1, min(int(derinlik), 6))
    v = _KodVerisi(kok)
    tur, kokler = v.hedef_bul(hedef)

    def gez(graf: dict[tuple[str, str], list[tuple[str, str, int]]]) -> list[dict[str, Any]]:
        gorulen: set[tuple[str, str]] = set(kokler)
        sira: list[tuple[str, str]] = list(kokler)
        sonuc: list[dict[str, Any]] = []
        for adim in range(1, derinlik + 1):
            sonraki: list[tuple[str, str]] = []
            for kaynak in sira:
                for h_yol, h_ad, satir in sorted(graf.get(kaynak, [])):
                    dugum = (h_yol, h_ad)
                    sonuc.append({
                        "uzaklik": adim,
                        "kaynak": f"{kaynak[0]}::{kaynak[1]}",
                        "hedef": f"{h_yol}::{h_ad}",
                        "satir": satir,
                    })
                    if dugum not in gorulen:
                        gorulen.add(dugum)
                        sonraki.append(dugum)
            sira = sonraki
            if not sira:
                break
        return sonuc

    dosya_baglari: dict[str, list[str]] = {}
    if tur == "dosya":
        d = hedef.strip().replace("\\", "/")
        if d not in v.dosya_set:
            d = next(y for y in v.dosyalar if d.casefold() in y.casefold())
        dosya_baglari = {
            "import_eder": sorted(v.import_ileri.get(d, set())),
            "import_edilir": sorted(v.import_geri.get(d, set())),
        }

    return {
        "hedef": hedef,
        "tur": tur,
        "kokler": [f"{y}::{a}" for y, a in kokler],
        "ileri": gez(v.cagri_ileri) if yon in ("ileri", "iki") else [],
        "geri": gez(v.cagri_geri) if yon in ("geri", "iki") else [],
        "dosya_baglari": dosya_baglari,
    }


def kod_etkisi(kok: Path, hedef: str, *, derinlik: int = 3) -> dict[str, Any]:
    """Bir dosya veya sembol değiştiğinde etkilenecek dosya, sembol ve ilgili test listesi."""
    derinlik = max(1, min(int(derinlik), 6))
    v = _KodVerisi(kok)
    tur, kokler = v.hedef_bul(hedef)
    if tur == "dosya":
        bas_dosyalar = {kokler[0][0]} if kokler else {hedef.strip().replace("\\", "/")}
        if not (bas_dosyalar & v.dosya_set):
            d = next(y for y in v.dosyalar if hedef.strip().replace("\\", "/").casefold() in y.casefold())
            bas_dosyalar = {d}
    else:
        bas_dosyalar = {y for y, _ in kokler}

    # Geçişli import etkisi (kim bu dosyaya bağımlı?)
    etkilenen_dosyalar: dict[str, int] = {}
    sira = sorted(bas_dosyalar)
    gorulen = set(bas_dosyalar)
    for adim in range(1, derinlik + 1):
        sonraki: list[str] = []
        for d in sira:
            for bagimli in sorted(v.import_geri.get(d, set())):
                if bagimli not in gorulen:
                    gorulen.add(bagimli)
                    etkilenen_dosyalar[bagimli] = adim
                    sonraki.append(bagimli)
        sira = sonraki
        if not sira:
            break

    # Çağrı grafiği geri izi
    iz = cagri_izi(kok, hedef, yon="geri", derinlik=derinlik)
    etkilenen_semboller = sorted({x["hedef"] for x in iz["geri"]})
    for sym in etkilenen_semboller:
        d = sym.partition("::")[0]
        if d not in bas_dosyalar and d not in etkilenen_dosyalar:
            etkilenen_dosyalar[d] = 1

    tum_adaylar = sorted(set(etkilenen_dosyalar) | bas_dosyalar)
    ilgili_testler = [d for d in tum_adaylar if _test_dosyasi_mi(d)]

    return {
        "hedef": hedef,
        "tur": tur,
        "baslangic_dosyalar": sorted(bas_dosyalar),
        "etkilenen_dosyalar": [
            {"dosya": d, "uzaklik": u} for d, u in sorted(etkilenen_dosyalar.items(), key=lambda x: (x[1], x[0]))
        ],
        "etkilenen_semboller": etkilenen_semboller,
        "ilgili_testler": ilgili_testler,
    }


def _kumele(moduller: list[str], kenarlar: list[tuple[str, str]]) -> list[list[str]]:
    """Bağlı modül kümeleri (yönsüz bağlı bileşenler; deterministik, sıfır bağımlılık)."""
    komsu: dict[str, set[str]] = {m: set() for m in moduller}
    for a, b in kenarlar:
        if a in komsu and b in komsu and a != b:
            komsu[a].add(b)
            komsu[b].add(a)
    gorulen: set[str] = set()
    kumeler: list[list[str]] = []
    for m in sorted(moduller):
        if m in gorulen:
            continue
        bilesen: list[str] = []
        yigin = [m]
        gorulen.add(m)
        while yigin:
            cur = yigin.pop()
            bilesen.append(cur)
            for k in sorted(komsu[cur]):
                if k not in gorulen:
                    gorulen.add(k)
                    yigin.append(k)
        if len(bilesen) > 1:
            kumeler.append(sorted(bilesen))
    return sorted(kumeler, key=lambda c: (-len(c), c[0]))


def _donguler(modul_ileri: dict[str, set[str]]) -> list[list[str]]:
    """Modüller arası karşılıklı bağımlılık döngülerini (2-3 adımlık) bulur."""
    bulunan: set[tuple[str, ...]] = set()
    for a, hedefler in sorted(modul_ileri.items()):
        for b in sorted(hedefler):
            if b <= a:
                continue
            if a in modul_ileri.get(b, set()):
                bulunan.add((a, b))
    return [list(c) for c in sorted(bulunan)]


def mimari_harita(kok: Path, *, sinir: int = 12) -> dict[str, Any]:
    """`get_architecture`: proje mimari özeti, sıcak noktalar, giriş noktaları ve bağlı modül kümeleri."""
    v = _KodVerisi(kok)
    kod_dosyalari = [d for d in v.dosyalar if posixpath.splitext(d)[1].lower() in (".py", *indeks._JS)]
    fan_in = Counter({d: len(v.import_geri.get(d, set())) for d in kod_dosyalari})
    fan_out = Counter({d: len(v.import_ileri.get(d, set())) for d in kod_dosyalari})

    giris = sorted(
        d for d in kod_dosyalari
        if fan_in[d] == 0 and fan_out[d] > 0 and not _test_dosyasi_mi(d)
    )[:sinir]
    sicak_merkezler = [
        {"dosya": d, "bagimli_sayisi": n, "bagimlilik_sayisi": fan_out[d]}
        for d, n in fan_in.most_common(sinir) if n > 0
    ]
    orkestratorler = [
        {"dosya": d, "bagimlilik_sayisi": n, "bagimli_sayisi": fan_in[d]}
        for d, n in fan_out.most_common(sinir) if n > 0
    ]

    modul_ileri: dict[str, set[str]] = defaultdict(set)
    modul_sayisi: Counter[str] = Counter(_modul(d) for d in kod_dosyalari)
    for kaynak, _tur, hedef in v.kenarlar:
        mk, mh = _modul(kaynak), _modul(hedef)
        if mk != mh:
            modul_ileri[mk].add(mh)
    modul_kenarlari = [(k, h) for k, hs in sorted(modul_ileri.items()) for h in sorted(hs)]

    return {
        "proje": kok.resolve().name,
        "ozet": {
            "dosya": len(v.dosyalar),
            "kod_dosyasi": len(kod_dosyalari),
            "sembol": len(v.semboller),
            "import_kenari": len(v.kenarlar),
            "cagri_kenari": len(v.cagrilar),
            "modul": len(modul_sayisi),
        },
        "giris_noktalari": giris,
        "sicak_merkezler": sicak_merkezler,
        "orkestratorler": orkestratorler,
        "modul_kumeleri": _kumele(list(modul_sayisi), modul_kenarlari)[:sinir],
        "donguler": _donguler(modul_ileri)[:sinir],
        "mcp_koprusu": mcp_koprusu(),
    }


def mcp_koprusu() -> dict[str, Any]:
    """Harici `codebase-memory-mcp` yerel ikilisinin kurulu olup olmadığını bildirir."""
    yol = shutil.which("codebase-memory-mcp")
    if yol is None:
        for aday in (
            Path.home() / ".local" / "bin" / "codebase-memory-mcp.exe",
            Path.home() / ".local" / "bin" / "codebase-memory-mcp",
        ):
            if aday.is_file():
                yol = str(aday)
                break
    return {
        "kurulu": yol is not None,
        "yol": yol or "",
        "yedek_motor": "yh-yerel-sqlite-kod-grafik",
        "mcp_yapilandirma": {"command": yol or "codebase-memory-mcp", "args": []},
    }


def iz_metni(veri: dict[str, Any]) -> str:
    satirlar = [f"kod izi: {veri['hedef']} ({veri['tur']}) · kök: {', '.join(veri['kokler'][:6]) or 'yok'}"]
    if veri["dosya_baglari"]:
        imp = veri["dosya_baglari"]
        if imp["import_eder"]:
            satirlar.append("  import eder: " + ", ".join(imp["import_eder"][:12]))
        if imp["import_edilir"]:
            satirlar.append("  import edilir: " + ", ".join(imp["import_edilir"][:12]))
    if veri["ileri"]:
        satirlar.append(f"  çağırdıkları ({len(veri['ileri'])}):")
        satirlar += [f"    {x['uzaklik']}. {x['kaynak']} → {x['hedef']} (:{x['satir']})" for x in veri["ileri"][:20]]
    if veri["geri"]:
        satirlar.append(f"  çağıranlar ({len(veri['geri'])}):")
        satirlar += [f"    {x['uzaklik']}. {x['hedef']} → {x['kaynak']} (:{x['satir']})" for x in veri["geri"][:20]]
    if not veri["ileri"] and not veri["geri"] and not veri["dosya_baglari"]:
        satirlar.append("  bağlı çağrı bulunamadı")
    return "\n".join(satirlar)


def kod_etki_metni(veri: dict[str, Any]) -> str:
    satirlar = [
        f"kod etkisi: {veri['hedef']} ({veri['tur']})",
        f"  başlangıç: {', '.join(veri['baslangic_dosyalar'])}",
        (
            f"  etkilenen dosya: {len(veri['etkilenen_dosyalar'])} · "
            f"sembol: {len(veri['etkilenen_semboller'])} · test: {len(veri['ilgili_testler'])}"
        ),
    ]
    satirlar += [f"  {e['uzaklik']}. {e['dosya']}" for e in veri["etkilenen_dosyalar"][:20]]
    if veri["ilgili_testler"]:
        satirlar.append("  çalıştırılacak ilgili testler: " + ", ".join(veri["ilgili_testler"][:15]))
    return "\n".join(satirlar)


def mimari_metni(veri: dict[str, Any]) -> str:
    o = veri["ozet"]
    satirlar = [
        f"mimari harita: {veri['proje']} · {o['kod_dosyasi']} kod dosyası · {o['sembol']} sembol · "
        f"{o['import_kenari']} import · {o['cagri_kenari']} çağrı",
    ]
    if veri["sicak_merkezler"]:
        satirlar.append("  merkez dosyalar (en çok bağımlı olunan):")
        satirlar += [
            f"    {x['dosya']} (bağımlı={x['bagimli_sayisi']}, bağımlılık={x['bagimlilik_sayisi']})"
            for x in veri["sicak_merkezler"][:8]
        ]
    if veri["giris_noktalari"]:
        satirlar.append("  giriş noktaları: " + ", ".join(veri["giris_noktalari"][:8]))
    if veri["modul_kumeleri"]:
        satirlar.append(f"  bağlı modül kümeleri ({len(veri['modul_kumeleri'])}):")
        satirlar += [f"    küme {i}: {', '.join(k[:8])}" for i, k in enumerate(veri["modul_kumeleri"][:5], 1)]
    if veri["donguler"]:
        satirlar.append("  karşılıklı modül döngüleri: " + "; ".join(f"{a} ↔ {b}" for a, b in veri["donguler"][:8]))
    mcp = veri["mcp_koprusu"]
    mcp_durum = f"kurulu ({mcp['yol']})" if mcp["kurulu"] else "kurulu değil (yh yerleşik kod grafiği aktif)"
    satirlar.append(f"  codebase-memory-mcp: {mcp_durum}")
    return "\n".join(satirlar)
