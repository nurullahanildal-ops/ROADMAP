"""EKO-KSF-26: alt süreçle geçici klasöre yazan test kendi TEMP'ini verir (yoksa gerçek TEMP'te artık kalır).

Python'daki `TemporaryDirectory` alt sürecin sabit adlı klasörünü (`os.tmpdir()/yh-uzak`) silmez."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
GECICI = re.compile(r"os\.tmpdir\(\)|\$env:TE?MP\b|%TE?MP%", re.IGNORECASE)
AYRI_TEMP = re.compile(r"""["']TEMP["']\s*:|\bTEMP\s*=""")
SILER = re.compile(r"\brmSync\(")

# Geçici klasöre yazan alt süreç kaynağı -> o yazmayı tetikleyen test izi (None: testler o yolu hiç koşmaz).
YAZANLAR: dict[str, str | None] = {
    "eklenti/yh-harita/src/dosya/agac.js": r"uzakKopya|yh\.dosya\.ac",
    "araclar/gitea/kur.ps1": None,  # yalnız `-Kur` indirir; testler `-Kur` vermez
}


def kaynaklar() -> set[str]:
    bulunan = set()
    for ust in ("eklenti", "araclar", "hooks", "harita", "baglayicilar"):
        for d in (KOK / ust).rglob("*"):
            betik = d.suffix in {".js", ".mjs", ".cjs", ".ps1", ".cmd"} and "node_modules" not in d.parts
            if betik and GECICI.search(d.read_text(encoding="utf-8", errors="replace")):
                bulunan.add(d.relative_to(KOK).as_posix())
    return bulunan


def testler() -> dict[str, str]:
    return {d.name: d.read_text(encoding="utf-8") for d in (KOK / "tests").glob("test_*.py") if d != Path(__file__).resolve()}


class AltSurecTempTest(unittest.TestCase):
    def test_gecici_yazan_kaynak_kayitli(self) -> None:
        self.assertEqual(kaynaklar(), set(YAZANLAR), "geçici klasöre yazan kaynak YAZANLAR'a test iziyle eklenir")

    def test_yazmayi_tetikleyen_test_ayri_temp_verir(self) -> None:
        for kaynak, iz in YAZANLAR.items():
            if iz is None:
                continue
            tetikleyen = {ad: m for ad, m in testler().items() if re.search(iz, m)}
            self.assertTrue(tetikleyen, f"{kaynak}: iz hiçbir testte yok, eskimiş: {iz}")
            for ad, metin in tetikleyen.items():
                self.assertTrue(AYRI_TEMP.search(metin), f"{ad}: alt sürece TEMP, TMP, TMPDIR = TemporaryDirectory ver")

    def test_gomulu_betik_yazdigini_siler_ya_da_ayri_temp_verir(self) -> None:
        for ad, metin in testler().items():
            if GECICI.search(metin) and not AYRI_TEMP.search(metin):
                self.assertTrue(SILER.search(metin), f"{ad}: gömülü betik geçici klasöre yazıyor, silmiyor")


if __name__ == "__main__":
    unittest.main()
