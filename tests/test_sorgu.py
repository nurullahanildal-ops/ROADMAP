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
        self.assertEqual(sorgu.EYLEMLER, ("tara", "yarim", "paket", "bulgu", "uygula", "durum"))

    def test_kayit_gidis_donus(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            a: Any = SimpleNamespace(durum_dizini=Path(t) / "_durum")
            self.assertIn("yok", sorgu.durum(a))
            sorgu.yaz(a, {"bulgular": [{"onem": "KRİTİK"}, {"onem": "ORTA"}]})
            self.assertIn("2 bulgu", sorgu.durum(a))
            self.assertIn("KRİTİK 1", sorgu.durum(a))

    def test_durum_belirsiz_sayisi(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            a: Any = SimpleNamespace(durum_dizini=Path(t) / "_durum")
            sorgu.yaz(a, {"bulgular": [], "belirsiz": [{"ozet": "x"}]})
            self.assertEqual(sorgu.durum(a), "sorgu: kayıtlı bulgu yok · belirsiz 1 (güven < 80)")
            sorgu.yaz(a, {"bulgular": [{"onem": "ORTA"}], "belirsiz": [{"ozet": "x"}, {"ozet": "y"}]})
            self.assertEqual(sorgu.durum(a), "sorgu: 1 bulgu · ORTA 1 · belirsiz 2 (güven < 80)")
            sorgu.yaz(a, {"bulgular": [{"onem": "ORTA"}], "belirsiz": []})
            self.assertNotIn("belirsiz", sorgu.durum(a))

    def test_belgeler_guven_esigini_anlatir(self) -> None:
        kok = Path(__file__).resolve().parent.parent
        for yol in ("skills/yh/reference/sorgula.md", "docs/TASARIM.md"):
            metin = (kok / yol).read_text(encoding="utf-8")
            self.assertIn("güven eşiği 80", metin, yol)

    def test_engelli_eylem_kalmadi(self) -> None:
        self.assertEqual(sorgu.ENGELLI, {})


if __name__ == "__main__":
    unittest.main()
