"""Test takımını çekirdek sayısı kadar süreçte koşar (yalnız standart kitaplık).

    python -m tests.paralel                    # bütün tests/test*.py, iş sayısı = çekirdek sayısı
    python -m tests.paralel -j 4               # 4 süreç
    python -m tests.paralel tests.test_kos tests.test_harita
    python -m tests.paralel --yeniden 1 --gh --ozet ozet.json   # CI

Sıralı `python -m unittest discover -s tests -t .` Windows CI'da 4381 testte 28-42 dk sürüyordu; testler çoğunlukla git ve
Python alt süreci bekler, çekirdekler boş kalır (2026-12-13). Her test modülü bir işçi süreçte bütün olarak koşar: modül içi
sıra ve setUpModule / setUpClass korunur. Büyük modüller önce dağıtılır, biten işçi sıradakini alır. Çıktı unittest
biçimindedir: hata dökümü, `Ran N tests`, `OK` ya da `FAILED (...)`; çıkış kodu 0 / 1.

`--yeniden N`: düşen modül koşu sonunda tek başına (başka modülle eşzamanlı değil) en çok N kez yeniden koşar. Geçerse
"Kararsız (yeniden koşunca geçti): <modül>" yazılır, koşu yeşil kalır; kararsızlık gizlenmez, ayrıca bildirilir.
`--gh`: GitHub Actions bildirimleri (düşen modüle `::error`, kararsıza `::warning`) ve `GITHUB_STEP_SUMMARY` tablosu.
`--ozet`: makinece okunur JSON özet.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import time
import unittest
from collections.abc import Callable, Iterable
from concurrent.futures import Executor, ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, TextIO

KOK = Path(__file__).resolve().parent.parent

Calistirici = Callable[[str], dict[str, Any]]


def moduller() -> list[str]:
    """tests/test*.py modülleri, büyükten küçüğe (uzun süren modül sona kalıp koşuyu uzatmasın)."""
    yollar = sorted((KOK / "tests").glob("test*.py"), key=lambda p: (-p.stat().st_size, p.name))
    return [f"tests.{p.stem}" for p in yollar]


def _utf8(*akislar: Any) -> None:
    """Windows konsolu / CI cp1252 olabilir: Türkçe çıktı UnicodeEncodeError vermesin."""
    for a in akislar:
        if hasattr(a, "reconfigure"):
            a.reconfigure(encoding="utf-8", errors="replace")


def _calistir(modul: str) -> dict[str, Any]:
    """İşçi süreçte bir modülü koşar; sonuç süreçler arası taşınabilir düz veridir."""
    if str(KOK) not in sys.path:
        sys.path.insert(0, str(KOK))
    akis = io.StringIO()
    t0 = time.perf_counter()
    takim = unittest.defaultTestLoader.loadTestsFromName(modul)
    r = unittest.TextTestRunner(stream=akis, verbosity=0).run(takim)
    return {
        "modul": modul,
        "sure": time.perf_counter() - t0,
        "kosan": r.testsRun,
        "hatalar": [(str(t), iz) for t, iz in r.errors],
        "basarisiz": [(str(t), iz) for t, iz in r.failures],
        "atlanan": len(r.skipped),
        "beklenen_hata": len(r.expectedFailures),
        "beklenmeyen_basari": [str(t) for t in r.unexpectedSuccesses],
    }


def _coktu(modul: str, e: BaseException) -> dict[str, Any]:
    return {"modul": modul, "sure": 0.0, "kosan": 0, "hatalar": [(modul, f"{type(e).__name__}: {e}")], "basarisiz": [],
            "atlanan": 0, "beklenen_hata": 0, "beklenmeyen_basari": []}


def _dustu(s: dict[str, Any]) -> bool:
    return bool(s["hatalar"] or s["basarisiz"] or s["beklenmeyen_basari"])


def _havuz(is_sayisi: int, calistirici: Calistirici | None) -> Executor:
    if calistirici is not None:  # testte enjekte edilen çalıştırıcı süreçler arası taşınmaz: iş parçacığında koşar
        return ThreadPoolExecutor(max_workers=is_sayisi)
    return ProcessPoolExecutor(max_workers=is_sayisi, initializer=_utf8_isci)


def _utf8_isci() -> None:
    _utf8(sys.stdout, sys.stderr)


def _hepsi(secilen: Iterable[str], is_sayisi: int, calistirici: Calistirici | None,
           isaret: Callable[[dict[str, Any]], None]) -> list[dict[str, Any]]:
    fn = calistirici or _calistir
    sonuclar: list[dict[str, Any]] = []
    with _havuz(is_sayisi, calistirici) as havuz:
        gelecek = {havuz.submit(fn, m): m for m in secilen}
        for f in as_completed(gelecek):
            try:
                s = f.result()
            except Exception as e:  # işçi süreç çöktü: modül hata sayılır, koşu sürer
                s = _coktu(gelecek[f], e)
            sonuclar.append(s)
            isaret(s)
    return sonuclar


ISTISNA_SATIRI = re.compile(r"^[A-Za-z_][\w.]*(?::\s|:?$)")


def istisna_satiri(iz: str) -> str:
    """İzdeki son istisna satırı (`AssertionError: …`, `yolharitasi.hata.YhHata: …`). assertEqual izinde istisnadan sonra
    gelen `- a` / `+ b` fark satırları ve girintili çerçeve satırları atlanır; bulunamazsa son dolu satır."""
    satirlar = [x for x in str(iz).splitlines() if x.strip()]
    adaylar = [x for x in satirlar if ISTISNA_SATIRI.match(x) and not x.startswith("Traceback (")]
    return (adaylar or satirlar or [""])[-1].strip()


def ilk_hata(s: dict[str, Any]) -> str:
    """Modülün ilk hatası: test adı ve istisna satırı (bildirim için kısa)."""
    for ad, iz in [*s["hatalar"], *s["basarisiz"]]:
        son = istisna_satiri(iz)
        return f"{ad}: {son}" if son else str(ad)
    if s["beklenmeyen_basari"]:
        return f"{s['beklenmeyen_basari'][0]}: beklenmeyen başarı"
    return "bilinmeyen hata"


def gh_veri(metin: str) -> str:
    """GitHub iş akışı komutu verisi kaçışı: % satır sonu ve satırbaşı."""
    return metin.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def gh_ozellik(metin: str) -> str:
    """Komut özelliği (file=, title=) kaçışı: veriye ek olarak `:` ve `,`."""
    return gh_veri(metin).replace(":", "%3A").replace(",", "%2C")


def modul_dosyasi(modul: str) -> str:
    return modul.replace(".", "/") + ".py"


def gh_bildirim(tur: str, modul: str, baslik: str, mesaj: str) -> str:
    return f"::{tur} file={gh_ozellik(modul_dosyasi(modul))},title={gh_ozellik(baslik)}::{gh_veri(mesaj)}"


def ozet_tablosu(ozet: dict[str, Any]) -> str:
    """GITHUB_STEP_SUMMARY için Markdown."""
    durum = "geçti" if ozet["basarili"] else "düştü"
    satirlar = [
        f"### Testler {durum} (Python {ozet['python']})", "",
        "| Koşan | Hata | Başarısız | Atlanan | Kararsız | Süre | Süreç |",
        "|---:|---:|---:|---:|---:|---:|---:|",
        f"| {ozet['kosan']} | {ozet['hata']} | {ozet['basarisiz']} | {ozet['atlanan']} | {len(ozet['kararsiz'])} "
        f"| {ozet['sure']:.0f} sn | {ozet['is_sayisi']} |",
    ]
    if ozet["dusen"] or ozet["kararsiz"]:
        satirlar += ["", "| Modül | Durum | İlk hata |", "|---|---|---|"]
        for durum_adi, kume in (("düştü", ozet["dusen"]), ("kararsız (yeniden koşunca geçti)", ozet["kararsiz"])):
            for m, iz in kume.items():
                hucre = iz.replace("|", r"\|").replace("\n", " ")
                satirlar.append(f"| `{m}` | {durum_adi} | {hucre} |")
    return "\n".join(satirlar) + "\n"


def kos(secilen: list[str], is_sayisi: int, akis: TextIO | None = None, *, yeniden: int = 0, gh: bool = False,
        ozet: Path | None = None, calistirici: Calistirici | None = None, cikti: TextIO | None = None) -> int:
    """Seçilen modülleri koşar; 0 = yeşil. `calistirici` testte sahte modül sonucu verir; `cikti` GitHub bildirimleri
    (öntanım stdout), `akis` unittest biçimli rapor (öntanım stderr)."""
    akis = akis or sys.stderr
    cikti = cikti or sys.stdout
    t0 = time.perf_counter()

    def isaret(s: dict[str, Any]) -> None:
        akis.write("E" if s["hatalar"] else "F" if _dustu(s) else ".")
        akis.flush()

    sonuc = {s["modul"]: s for s in _hepsi(secilen, is_sayisi, calistirici, isaret)}
    kararsiz: dict[str, str] = {}
    for m in sorted(x for x, s in sonuc.items() if _dustu(s)):
        ilk = ilk_hata(sonuc[m])
        for _ in range(yeniden):  # tek başına: başka modülle eşzamanlı koşmaz, yeni süreçte
            akis.write("R")
            akis.flush()
            tekrar = _hepsi([m], 1, calistirici, lambda s: None)[0]
            if not _dustu(tekrar):
                sonuc[m] = tekrar
                kararsiz[m] = ilk
                break
            sonuc[m] = tekrar
    sure = time.perf_counter() - t0
    akis.write("\n")
    sirali = sorted(sonuc.values(), key=lambda x: x["modul"])
    for s in sirali:
        for tur, liste in (("ERROR", s["hatalar"]), ("FAIL", s["basarisiz"])):
            for ad, iz in liste:
                akis.write("=" * 70 + f"\n{tur}: {ad}\n" + "-" * 70 + f"\n{iz}\n")
        for ad in s["beklenmeyen_basari"]:
            akis.write("=" * 70 + f"\nUNEXPECTED SUCCESS: {ad}\n")
    kosan = sum(s["kosan"] for s in sirali)
    hata = sum(len(s["hatalar"]) for s in sirali)
    basarisiz = sum(len(s["basarisiz"]) for s in sirali)
    atlanan = sum(s["atlanan"] for s in sirali)
    beklenmeyen = sum(len(s["beklenmeyen_basari"]) for s in sirali)
    dusen = {s["modul"]: ilk_hata(s) for s in sirali if _dustu(s)}
    akis.write("-" * 70 + f"\nRan {kosan} tests in {sure:.3f}s ({is_sayisi} süreç)\n\n")
    yavas = sorted(sirali, key=lambda x: -x["sure"])[:5]
    akis.write("En uzun modüller: " + ", ".join(f"{s['modul'].removeprefix('tests.')} {s['sure']:.0f}s" for s in yavas)
               + "\n\n")
    for m in kararsiz:
        akis.write(f"Kararsız (yeniden koşunca geçti): {m}\n")
    ekler = [f"failures={basarisiz}"] * bool(basarisiz) + [f"errors={hata}"] * bool(hata)
    ekler += [f"skipped={atlanan}"] * bool(atlanan) + [f"unexpected successes={beklenmeyen}"] * bool(beklenmeyen)
    basarili = not dusen
    akis.write(("OK" if basarili else "FAILED") + (f" ({', '.join(ekler)})" if ekler else "") + "\n")
    akis.flush()
    veri = {
        "basarili": basarili, "kosan": kosan, "hata": hata, "basarisiz": basarisiz, "atlanan": atlanan,
        "beklenmeyen_basari": beklenmeyen, "sure": round(sure, 3), "is_sayisi": is_sayisi,
        "python": f"{sys.version_info.major}.{sys.version_info.minor}", "dusen": dusen, "kararsiz": kararsiz,
        "moduller": {s["modul"]: {"kosan": s["kosan"], "sure": round(s["sure"], 3), "dustu": _dustu(s)} for s in sirali},
    }
    if gh:
        for m, iz in dusen.items():
            cikti.write(gh_bildirim("error", m, "Test düştü", iz) + "\n")
        for m, iz in kararsiz.items():
            cikti.write(gh_bildirim("warning", m, "Kararsız test", f"yeniden koşunca geçti; ilk koşu: {iz}") + "\n")
        cikti.flush()
        if yol := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(yol, "a", encoding="utf-8") as f:
                f.write(ozet_tablosu(veri))
    if ozet is not None:
        ozet.parent.mkdir(parents=True, exist_ok=True)
        ozet.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if basarili else 1


def main(argv: list[str] | None = None) -> int:
    _utf8(sys.stdout, sys.stderr)
    p = argparse.ArgumentParser(prog="python -m tests.paralel", description=(__doc__ or "").splitlines()[0])
    p.add_argument("-j", "--is", dest="is_sayisi", type=int, default=os.cpu_count() or 2, help="süreç sayısı")
    p.add_argument("--yeniden", type=int, default=0, metavar="N",
                   help="düşen modülü sonda tek başına en çok N kez yeniden koş; geçerse kararsız, yeşil")
    p.add_argument("--gh", action="store_true", help="GitHub Actions bildirimi ve adım özeti yaz")
    p.add_argument("--ozet", type=Path, metavar="JSON", help="özet JSON dosyası")
    p.add_argument("moduller", nargs="*", help="koşulacak modüller (öntanım: bütün tests/test*.py)")
    a = p.parse_args(argv)
    if a.yeniden < 0:
        p.error("--yeniden 0 ya da daha büyük olmalı")
    return kos(a.moduller or moduller(), max(1, a.is_sayisi), yeniden=a.yeniden, gh=a.gh, ozet=a.ozet)


if __name__ == "__main__":
    sys.exit(main())
