"""Bağlantılı kod ve çağrı grafiği testleri (`eko/kod_grafik.py` + `yh eko iz|mimari|kod-etki`)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from yolharitasi import cli
from yolharitasi.eko import baglam, kod_grafik


class KodGrafikTest(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        ust = Path(gecici.name).resolve()
        self.kok = ust / "proje"
        self.indeks = ust / "indeks"
        self.kok.mkdir()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--kok", str(self.kok), "init", "--ad", "demo", "--kod", "DM"]), 0)
        ayar = self.kok / ".yolharitasi.toml"
        ayar.write_text(
            ayar.read_text(encoding="utf-8") + f"\n[eko]\nindeks_koku = '{self.indeks}'\n",
            encoding="utf-8",
        )
        self._yaz("src/cekirdek/hesap.py", "def vergi(x):\n    return x * 0.2\n")
        self._yaz(
            "src/odeme/fatura.py",
            "from src.cekirdek.hesap import vergi\n\ndef toplam(t):\n    return t + vergi(t)\n",
        )
        self._yaz(
            "src/uygulama/giris.py",
            "from src.odeme.fatura import toplam\n\ndef calistir():\n    return toplam(100)\n",
        )
        self._yaz(
            "tests/test_fatura.py",
            "from src.odeme.fatura import toplam\n\ndef test_toplam():\n    assert toplam(10) == 12\n",
        )

    def _yaz(self, ad: str, metin: str) -> Path:
        yol = self.kok / ad
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(metin, encoding="utf-8")
        return yol

    def _cli(self, *argv: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(io.StringIO()):
            kod = cli.main(["--kok", str(self.kok), "eko", *argv])
        return kod, cikti.getvalue()

    def test_cagri_izi_ileri_ve_geri(self) -> None:
        iz = kod_grafik.cagri_izi(self.kok, "toplam", yon="iki", derinlik=3)
        self.assertEqual(iz["kokler"], ["src/odeme/fatura.py::toplam"])
        self.assertTrue(any(x["hedef"] == "src/cekirdek/hesap.py::vergi" for x in iz["ileri"]))
        geri_hedefler = {x["hedef"] for x in iz["geri"]}
        self.assertIn("src/uygulama/giris.py::calistir", geri_hedefler)
        self.assertIn("tests/test_fatura.py::test_toplam", geri_hedefler)

    def test_kod_etkisi_gecisli_dosya_ve_test_secimi(self) -> None:
        etki = kod_grafik.kod_etkisi(self.kok, "src/cekirdek/hesap.py", derinlik=3)
        etkilenen = {x["dosya"] for x in etki["etkilenen_dosyalar"]}
        self.assertIn("src/odeme/fatura.py", etkilenen)
        self.assertIn("src/uygulama/giris.py", etkilenen)
        self.assertIn("tests/test_fatura.py", etki["ilgili_testler"])
        self.assertTrue(baglam.bagli_satirlari(self.kok, ["src/cekirdek/hesap.py"]))

    def test_mimari_harita_merkez_ve_giris_noktalari(self) -> None:
        harita = kod_grafik.mimari_harita(self.kok)
        self.assertGreaterEqual(harita["ozet"]["cagri_kenari"], 3)
        self.assertIn("src/uygulama/giris.py", harita["giris_noktalari"])
        self.assertTrue(any(x["dosya"] == "src/odeme/fatura.py" for x in harita["sicak_merkezler"]))
        self.assertTrue(harita["modul_kumeleri"])
        self.assertEqual(harita["mcp_koprusu"]["yedek_motor"], "yh-yerel-sqlite-kod-grafik")

    def test_cli_iz_mimari_kod_etki_json(self) -> None:
        kod1, out1 = self._cli("iz", "toplam", "--json")
        self.assertEqual(kod1, 0)
        self.assertIn("src/cekirdek/hesap.py::vergi", json.dumps(json.loads(out1)))
        kod2, out2 = self._cli("mimari", "--json")
        self.assertEqual(kod2, 0)
        self.assertGreaterEqual(json.loads(out2)["ozet"]["kod_dosyasi"], 4)
        kod3, out3 = self._cli("kod-etki", "vergi", "--json")
        self.assertEqual(kod3, 0)
        self.assertIn("tests/test_fatura.py", json.loads(out3)["ilgili_testler"])


if __name__ == "__main__":
    unittest.main()
