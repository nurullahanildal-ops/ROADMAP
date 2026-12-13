"""Test takımını çekirdek sayısı kadar süreçte koşar (yalnız standart kitaplık).

    python -m tests.paralel            # bütün tests/test*.py, iş sayısı = çekirdek sayısı
    python -m tests.paralel -j 4       # 4 süreç
    python -m tests.paralel tests.test_kos tests.test_harita

Sıralı `python -m unittest discover -s tests -t .` Windows CI'da 4381 testte 28-42 dk sürüyordu; testler çoğunlukla git ve
Python alt süreci bekler, çekirdekler boş kalır (2026-12-13). Her test modülü bir işçi sürecinde bütün olarak koşar: modül içi
sıra ve setUpModule / setUpClass korunur. Büyük modüller önce dağıtılır, biten işçi sıradakini alır. Çıktı unittest
biçimindedir: hata dökümü, `Ran N tests`, `OK` ya da `FAILED (...)`; çıkış kodu 0 / 1.
"""

from __future__ import annotations

import argparse
import io
import os
import sys
import time
import unittest
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

KOK = Path(__file__).resolve().parent.parent


def moduller() -> list[str]:
    """tests/test*.py modülleri, büyükten küçüğe (uzun süren modül sona kalıp koşuyu uzatmasın)."""
    yollar = sorted((KOK / "tests").glob("test*.py"), key=lambda p: (-p.stat().st_size, p.name))
    return [f"tests.{p.stem}" for p in yollar]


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


def kos(secilen: list[str], is_sayisi: int, akis: Any = sys.stderr) -> int:
    t0 = time.perf_counter()
    sonuclar: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=is_sayisi) as havuz:
        gelecek = {havuz.submit(_calistir, m): m for m in secilen}
        for f in as_completed(gelecek):
            try:
                s = f.result()
            except Exception as e:  # işçi süreç çöktü: modül hata sayılır, koşu sürer
                m = gelecek[f]
                s = {"modul": m, "sure": 0.0, "kosan": 0, "hatalar": [(m, f"{type(e).__name__}: {e}")], "basarisiz": [],
                     "atlanan": 0, "beklenen_hata": 0, "beklenmeyen_basari": []}
            sonuclar.append(s)
            isaret = "E" if s["hatalar"] else "F" if s["basarisiz"] else "."
            akis.write(isaret)
            akis.flush()
    sure = time.perf_counter() - t0
    akis.write("\n")
    for s in sorted(sonuclar, key=lambda x: x["modul"]):
        for tur, liste in (("ERROR", s["hatalar"]), ("FAIL", s["basarisiz"])):
            for ad, iz in liste:
                akis.write("=" * 70 + f"\n{tur}: {ad}\n" + "-" * 70 + f"\n{iz}\n")
    kosan = sum(s["kosan"] for s in sonuclar)
    hata = sum(len(s["hatalar"]) for s in sonuclar)
    basarisiz = sum(len(s["basarisiz"]) for s in sonuclar)
    atlanan = sum(s["atlanan"] for s in sonuclar)
    beklenmeyen = sum(len(s["beklenmeyen_basari"]) for s in sonuclar)
    akis.write("-" * 70 + f"\nRan {kosan} tests in {sure:.3f}s ({is_sayisi} süreç)\n\n")
    yavas = sorted(sonuclar, key=lambda x: -x["sure"])[:5]
    akis.write("En uzun modüller: " + ", ".join(f"{s['modul'][6:]} {s['sure']:.0f}s" for s in yavas) + "\n\n")
    ekler = [f"failures={basarisiz}"] * bool(basarisiz) + [f"errors={hata}"] * bool(hata)
    ekler += [f"skipped={atlanan}"] * bool(atlanan) + [f"unexpected successes={beklenmeyen}"] * bool(beklenmeyen)
    basarili = not (hata or basarisiz or beklenmeyen)
    akis.write(("OK" if basarili else "FAILED") + (f" ({', '.join(ekler)})" if ekler else "") + "\n")
    return 0 if basarili else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m tests.paralel", description=__doc__.splitlines()[0])
    p.add_argument("-j", "--is", dest="is_sayisi", type=int, default=os.cpu_count() or 2, help="süreç sayısı")
    p.add_argument("moduller", nargs="*", help="koşulacak modüller (öntanım: bütün tests/test*.py)")
    a = p.parse_args(argv)
    return kos(a.moduller or moduller(), max(1, a.is_sayisi))


if __name__ == "__main__":
    sys.exit(main())
