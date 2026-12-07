"""EKO-KPT-4a: kokpitte proje kartları ve seçici."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOKPIT = Path(__file__).resolve().parents[1] / "harita" / "kokpit.js"
VERI = {
    "proje": "ana",
    "serit": {"dallar": [{"ad": "A", "biten": 3, "toplam": 4}]},
    "pano": {"siradaki": [{"kod": "A-4", "baslik": "dördüncü"}], "kisiden": {"sayi": 2}},
    "motorlar": [
        {"ad": "Yan", "kok": "C:\\P\\ana\\..\\Yan #1", "kurulu": True, "yuzde": 44, "biten": 52, "toplam": 116,
         "imlec": "ALT-1", "imlec_baslik": "<b>x</b>", "yarim": ["ALT-2"], "soru": 1, "harita": "C:\\P\\Yan\\Roadmap.md"},
        {"ad": "Yok", "kok": "C:\\P\\Yok", "kurulu": False, "hata": "klasör yok"},
    ],
}


@unittest.skipUnless(shutil.which("node"), "node yok")
class ProjeKartlari(unittest.TestCase):
    def js(self, ifade: str, veri: dict = VERI) -> str:
        kod = f"const k=require({json.dumps(str(KOKPIT))});const v={json.dumps(veri)};process.stdout.write(String({ifade}))"
        return subprocess.run(["node", "-e", kod], capture_output=True, encoding="utf-8", check=True).stdout

    def test_kart_alanlari(self) -> None:
        h = self.js("k.projelerPanel(v)")
        self.assertEqual(h.count('class="projekart"'), 3)
        for parca in ("%75", "3 / 4 iş", "A-4", "2 soru", "%44", "52 / 116 iş", "ALT-1", "1 yarım", "klasör yok"):
            self.assertIn(parca, h)
        self.assertNotIn("<b>x</b>", h)

    def test_ac_dosyalar_harita(self) -> None:
        h = self.js("k.projelerPanel(v)")
        self.assertIn('href="vscode://file/C:/P/Yan%20%231/?windowId=_blank"', h)
        self.assertIn('href="vscode://file/C:/P/Yan/Roadmap.md"', h)
        self.assertIn('class="kopyala"', h)
        self.assertEqual(h.count('class="projeac"'), 1)  # klasörü olmayan projede düğme yok

    def test_secim_yalniz_o_projeyi_birakir(self) -> None:
        h = self.js("(k.projeSecYap('Yan'),k.projelerPanel(v))")
        self.assertIn('data-proje="Yan">', h)
        self.assertIn('data-proje="ana" hidden', h)
        self.assertIn('value="Yan" selected', h)
        self.assertNotIn(" hidden>", self.js("(k.projeSecYap('silinmiş'),k.projelerPanel(v))"))

    def test_motor_yoksa_panel_yok(self) -> None:
        tek = {**VERI, "motorlar": []}
        self.assertEqual(self.js("k.projelerPanel(v)", tek), "")
        self.assertNotIn('data-panel="projeler" style', self.js("k.yerlesimHtml(v,{},null)", tek))
        self.assertIn('data-panel="projeler" style', self.js("k.yerlesimHtml(v,{},null)"))


if __name__ == "__main__":
    unittest.main()
