"""MOT-BAS-72b: `yh hat kararlar iz` tarayıcısı: dosya:satır bulguları, ağır / hafif / temiz derecesi, atlanan klasörler."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import arayuz_iz as ai
from yolharitasi.dosya import gecici_sil

AGIR_CSS = """.hero {
  background: linear-gradient(135deg, #7c3aed, #3b82f6);
}
h1 { font-weight: 900; }
.card { transition: all 0.2s; }
"""
HAFIF_CSS = """.btn {
  transition: all 0.2s;
}
"""
TEMIZ_CSS = """.btn {
  padding: 8px 16px;
  font-weight: 600;
  transition: background-color 0.2s;
}
"""


class TaraTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp(prefix="yh-iz-"))
        self.addCleanup(gecici_sil, self.kok)

    def _yaz(self, goreli: str, metin: str) -> Path:
        p = self.kok / goreli
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(metin, encoding="utf-8")
        return p

    def test_agir_dosya_satir(self) -> None:
        self._yaz("src/stil.css", AGIR_CSS)
        bulgular = ai.tara(self.kok)
        yerler = {(b.dosya, b.satir, b.iz.kod) for b in bulgular}
        self.assertIn(("src/stil.css", 2, "mor-mavi-degrade"), yerler)
        self.assertIn(("src/stil.css", 4, "kalin-baslik"), yerler)
        self.assertIn(("src/stil.css", 5, "transition-all"), yerler)
        self.assertEqual(ai.derece(bulgular), "agir")
        cikti = ai.rapor(self.kok, bulgular)
        self.assertTrue(cikti.startswith("yapay görünüm derecesi: ağır (3 iz, 1 ağır)"))
        self.assertIn("src/stil.css:2  [ağır] mor-mavi-degrade", cikti)
        self.assertIn("kişi onayıyla", cikti)
        self.assertIn("heydamir/unslop, CC BY 4.0", cikti)

    def test_hafif(self) -> None:
        self._yaz("a.css", HAFIF_CSS)
        bulgular = ai.tara(self.kok)
        self.assertEqual([(b.dosya, b.satir, b.iz.kod) for b in bulgular], [("a.css", 2, "transition-all")])
        self.assertEqual(ai.derece(bulgular), "hafif")
        self.assertIn("derecesi: hafif (1 iz, 0 ağır)", ai.rapor(self.kok, bulgular))

    def test_temiz_en_cok_uc_oneri(self) -> None:
        self._yaz("a.css", TEMIZ_CSS)
        cikti = ai.rapor(self.kok)
        self.assertIn("derecesi: temiz (0 iz, 0 ağır)", cikti)
        oneriler = [s for s in cikti.splitlines() if s.startswith("  - ")]
        self.assertTrue(1 <= len(oneriler) <= 3, oneriler)

    def test_atlanan_klasor_ve_min_dosya(self) -> None:
        self._yaz("node_modules/paket/x.css", AGIR_CSS)
        self._yaz("dist/y.css", AGIR_CSS)
        self._yaz("z.min.css", AGIR_CSS)
        self._yaz("notlar.txt", "lorem ipsum")
        self.assertEqual(ai.tara(self.kok), [])

    def test_gorsel_iz_yalniz_arayuz_dosyasinda(self) -> None:
        self._yaz("veri.json", '{"stil": "transition: all 1s", "metin": "lorem ipsum"}')
        kodlar = [b.iz.kod for b in ai.tara(self.kok)]
        self.assertEqual(kodlar, ["yer-tutucu"])

    def test_tek_dosya_yolu(self) -> None:
        p = self._yaz("ui/kart.jsx", '<div className="hover:scale-105 transition-all">🚀</div>\n')
        kodlar = {b.iz.kod for b in ai.tara(p)}
        self.assertEqual(kodlar, {"kart-buyume", "transition-all", "emoji-ikon"})
        self.assertEqual({b.dosya for b in ai.tara(p)}, {"kart.jsx"})

    def test_salt_okunur(self) -> None:
        p = self._yaz("a.css", AGIR_CSS)
        once = p.stat().st_mtime_ns
        ai.rapor(self.kok)
        self.assertEqual(p.stat().st_mtime_ns, once)
        self.assertEqual(sorted(x.name for x in self.kok.iterdir()), ["a.css"])


class CliTesti(KasaTesti):
    def test_cli_iz_yol(self) -> None:
        from yolharitasi.cli import main

        (self.kok / "web").mkdir()
        (self.kok / "web" / "stil.css").write_text(AGIR_CSS, encoding="utf-8")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kodu = main(["--kok", str(self.kok), "hat", "kararlar", "iz", "--yol", "web"])
        self.assertEqual(kodu, 0, cikti.getvalue())
        self.assertIn("derecesi: ağır", cikti.getvalue())
        self.assertIn("stil.css:2", cikti.getvalue())

    def test_cli_yol_yok(self) -> None:
        from yolharitasi.cli import main

        hata = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(hata):
            kodu = main(["--kok", str(self.kok), "hat", "kararlar", "iz", "--yol", "olmayan"])
        self.assertNotEqual(kodu, 0)


if __name__ == "__main__":
    unittest.main()
