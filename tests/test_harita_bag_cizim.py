"""Okuyucuda [[bağ]] çizimi (MOT-HRT-19b-2): tıklanır öğe, bölüm bağı, çözülmeyen soluk, başlık kimliği."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")


def md_ciz(md: str, cozum: object = None) -> str:
    kod = (
        "const {mdCiz}=require(process.argv[1]);"
        "const g=JSON.parse(require('fs').readFileSync(0,'utf8'));"
        "process.stdout.write(mdCiz(g.md,g.cozum))"
    )
    r = subprocess.run(
        [NODE or "node", "-e", kod, str(JS)],
        input=json.dumps({"md": md, "cozum": cozum}),
        capture_output=True,
        encoding="utf-8",
    )
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class BagCizimTest(unittest.TestCase):
    def test_bag_tiklanir_oge(self) -> None:
        h = md_ciz("bak [[Notum]]")
        self.assertIn('<a class="nbag" href="#" role="link" tabindex="0" data-not="Notum">Notum</a>', h)

    def test_takma_ad_ve_bolum(self) -> None:
        h = md_ciz("[[Notum#Kurulum Adımı|buraya]]")
        self.assertIn('data-not="Notum"', h)
        self.assertIn('data-bolum="kurulum-adımı"', h)
        self.assertIn(">buraya</a>", h)

    def test_baslik_kimligi_bolume_kayar(self) -> None:
        h = md_ciz("## Kurulum Adımı\nmetin")
        self.assertIn('<span id="b-kurulum-adımı"></span><h2>', h)

    def test_cozulmeyen_bag_soluk(self) -> None:
        h = md_ciz("[[Var]] ve [[Yok]]", ["var"])
        self.assertIn('<a class="nbag" href="#" role="link" tabindex="0" data-not="Var">', h)
        self.assertIn('class="nbag yok"', h)
        self.assertEqual(h.count("nbag yok"), 1)

    def test_cozum_verilmezse_hepsi_cozulu(self) -> None:
        self.assertNotIn("nbag yok", md_ciz("[[A]] [[B]]"))

    def test_bag_html_kacisli(self) -> None:
        h = md_ciz("[[<b>x</b>]]")
        self.assertNotIn("<b>", h)


if __name__ == "__main__":
    unittest.main()
