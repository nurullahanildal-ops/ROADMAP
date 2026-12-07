"""EKO-KPT-3b: kokpitte Genel Bakış paneli."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOKPIT = Path(__file__).resolve().parents[1] / "harita" / "kokpit.js"
VERI = {
    "proje": "ana",
    "pano": {
        "bitis": {"yuzde": 75, "biten": 30, "toplam": 40, "engelli": 2},
        "kisiden": {"sayi": 3},
        "commitlenmemis": {"son_commit": {"sha": "abc1234", "konu": "<i>konu</i>", "zaman": "2026-12-08T10:20:00+03:00"}},
    },
    "sorunlar": {"acik": [{"id": "S-1", "baslik": "disk dolu"}]},
    "motorlar": [
        {"ad": "Yan", "kurulu": True, "yuzde": 44, "imlec": "ALT-1"},
        {"ad": "Bitmis", "kurulu": True, "yuzde": 100, "imlec": "", "yarim": []},
    ],
    "zaman": [
        {"gun": "2026-12-08", "biten": [{"kod": "A-1", "baslik": "bir"}], "acilan": [{"kod": "A-2", "baslik": "iki"}]},
        {"gun": "2026-12-07", "biten": [{"kod": f"B-{i}", "baslik": "b"} for i in range(10)]},
    ],
}


@unittest.skipUnless(shutil.which("node"), "node yok")
class GenelBakis(unittest.TestCase):
    def js(self, ifade: str, veri: dict = VERI) -> str:
        kod = f"const k=require({json.dumps(str(KOKPIT))});const v={json.dumps(veri)};process.stdout.write(String({ifade}))"
        return subprocess.run(["node", "-e", kod], capture_output=True, encoding="utf-8", check=True).stdout

    def test_alanlar(self) -> None:
        h = self.js("k.genelPanel(v)")
        for parca in ("%75", "30 biten", "10 bekleyen", "3 soru", "Aktif projeler (2)", "Yan %44", "2 engelli iş",
                      "1 açık sorun", "Disk dolu", "abc1234", "08.12 Bitti:", "08.12 Açıldı:", "A-2"):
            self.assertIn(parca, h)
        self.assertNotIn("Bitmis", h)
        self.assertNotIn("<i>konu</i>", h)

    def test_olay_siniri(self) -> None:
        h = self.js("k.genelPanel(v)")
        self.assertEqual(h.count(" Bitti:</span>") + h.count(" Açıldı:</span>"), 8)

    def test_bos_alanlar(self) -> None:
        h = self.js("k.genelPanel(v)", {"pano": {"bitis": {}}})
        self.assertIn("Commit yok.", h)
        self.assertIn("Olay yok.", h)
        self.assertNotIn("undefined", h)
        self.assertNotIn("NaN", h)

    def test_yerlesimde_ayrintidan_sonra_veri_yoksa_yok(self) -> None:
        h = self.js("k.yerlesimHtml(v)")
        self.assertLess(h.index('data-panel="ayrinti" style'), h.index('data-panel="genel" style'))
        self.assertEqual(self.js("k.genelPanel(v)", {}), "")


if __name__ == "__main__":
    unittest.main()
