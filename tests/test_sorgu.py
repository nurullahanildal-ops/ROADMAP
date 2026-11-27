"""yh sorgula komut yüzeyi (MOT-SRG-1a)."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from yolharitasi import sorgu


class SorguYuzeyi(unittest.TestCase):
    def test_komut_dosyalari_var(self) -> None:
        kok = Path(__file__).resolve().parent.parent
        self.assertTrue((kok / "commands" / "yh-sorgula.md").is_file())
        self.assertTrue((kok / "skills" / "yh" / "reference" / "sorgula.md").is_file())
        self.assertIn("## 27.", (kok / "docs" / "TASARIM.md").read_text(encoding="utf-8"))

    def test_eylemler(self) -> None:
        self.assertEqual(sorgu.EYLEMLER, ("tara", "paket", "bulgu", "uygula", "durum"))

    def test_kayit_gidis_donus(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            a: Any = SimpleNamespace(durum_dizini=Path(t) / "_durum")
            self.assertIn("yok", sorgu.durum(a))
            sorgu.yaz(a, {"bulgular": [{"onem": "KRİTİK"}, {"onem": "ORTA"}]})
            self.assertIn("2 bulgu", sorgu.durum(a))
            self.assertIn("KRİTİK 1", sorgu.durum(a))

    def test_engelli_eylem(self) -> None:
        self.assertIn("MOT-SRG-1b", sorgu.calistir(None, None, "tara"))  # type: ignore[arg-type]
        self.assertIn("MOT-SRG-1e", sorgu.calistir(None, None, "uygula"))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
