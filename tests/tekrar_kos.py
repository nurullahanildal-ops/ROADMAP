"""Kararsız test avı: tam test takımını N kez koşar, her koşunun çıktısını dosyaya yazar.

Kullanım (depo kökünden):
    py -3.12 tests/tekrar_kos.py [N] [ÇIKTI_DİZİNİ]

Varsayılan N=23, dizin `<geçici>/yh-tekrar-kos`. Her koşu `kos-NN.log`; başarısız koşu `kos-NN.BASARISIZ.log`
adını alır. Sonda `ozet.txt` yazılır: koşu sayısı, başarısızlar, başarısız testlerin adları.
Çıkış kodu: 0 hepsi temiz, 1 en az bir koşu başarısız.
`test_` ile başlamadığı için unittest keşfine girmez.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
BASARISIZ_AD = re.compile(r"^(?:ERROR|FAIL): (\S+) \(([^)]+)\)", re.M)


def bir_kos(no: int, cikti: Path) -> tuple[bool, list[str], float]:
    """Bir tam koşu; (temiz_mi, başarısız_test_adları, süre)."""
    t0 = time.monotonic()
    komut = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]
    s = subprocess.run(komut, cwd=KOK, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sure = time.monotonic() - t0
    metin = f"$ {' '.join(komut)}\nçıkış kodu: {s.returncode}\n--- stdout ---\n{s.stdout}\n--- stderr ---\n{s.stderr}"
    temiz = s.returncode == 0
    adlar = [f"{m}.{t}" for t, m in BASARISIZ_AD.findall(s.stderr + s.stdout)]
    ad = f"kos-{no:02d}.log" if temiz else f"kos-{no:02d}.BASARISIZ.log"
    (cikti / ad).write_text(metin, encoding="utf-8", newline="\n")
    return temiz, adlar, sure


def main(argv: list[str]) -> int:
    for akis in (sys.stdout, sys.stderr):  # cp1252 konsolda Türkçe print UnicodeEncodeError vermesin
        reconfigure = getattr(akis, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    n = int(argv[1]) if len(argv) > 1 else 23
    cikti = Path(argv[2]) if len(argv) > 2 else Path(tempfile.mkdtemp(prefix="yh-tekrar-kos-"))
    cikti.mkdir(parents=True, exist_ok=True)
    basarisiz: dict[int, list[str]] = {}
    for no in range(1, n + 1):
        temiz, adlar, sure = bir_kos(no, cikti)
        print(f"kos {no:02d}/{n}: {'temiz' if temiz else 'BASARISIZ ' + ', '.join(adlar)} ({sure:.1f} sn)", flush=True)
        if not temiz:
            basarisiz[no] = adlar
    satirlar = [f"koşu: {n}", f"başarısız: {len(basarisiz)}"]
    for no, adlar in basarisiz.items():
        satirlar.append(f"  kos-{no:02d}: {', '.join(adlar) or '(ad ayrıştırılamadı, log’a bak)'}")
    (cikti / "ozet.txt").write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(satirlar))
    print(f"loglar: {cikti}")
    return 1 if basarisiz else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
