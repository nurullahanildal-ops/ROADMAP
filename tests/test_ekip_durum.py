"""MOT-EKP-2a: `_durum/` makineye özel; deponun `.gitignore`'u onu bütünüyle dışarıda tutar."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi.kurulum import init

KOK = Path(__file__).resolve().parents[1]


class DurumIzlenmezTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._gecici.cleanup)
        self.kok = Path(self._gecici.name)
        subprocess.run(["git", "init", "--quiet", str(self.kok)], check=True, capture_output=True)
        shutil.copy(KOK / ".gitignore", self.kok / ".gitignore")

    def yok_sayilir(self, yol: str) -> bool:
        r = subprocess.run(["git", "-C", str(self.kok), "check-ignore", "--quiet", yol], capture_output=True)
        self.assertIn(r.returncode, (0, 1))
        return r.returncode == 0

    def test_durum_klasorunun_tamami_yok_sayilir(self) -> None:
        for ad in ("olaylar.jsonl", "limit.json", "Harita.html", "devir.md", "istekler/I-0001.json", "ara/x.md", "yeni.dosya"):
            with self.subTest(ad=ad):
                self.assertTrue(self.yok_sayilir(f"yol-haritasi/_durum/{ad}"))

    def test_harita_notlari_izlenir(self) -> None:
        for yol in ("yol-haritasi/alanlar/Motor/not.md", "yol-haritasi/hafiza/00_INDEX.md"):
            with self.subTest(yol=yol):
                self.assertFalse(self.yok_sayilir(yol))

    def test_yeni_kurulum_durumu_yok_sayar(self) -> None:
        (self.kok / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
        init(self.kok)
        init(self.kok)
        satirlar = (self.kok / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertEqual(satirlar, ["*.pyc", "yol-haritasi/_durum/"])
        self.assertTrue(self.yok_sayilir("yol-haritasi/_durum/olaylar.jsonl"))


if __name__ == "__main__":
    unittest.main()
