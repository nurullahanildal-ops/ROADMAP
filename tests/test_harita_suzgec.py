"""Arama, süzgeç, renk anahtarı, tema (harita/kokpit.js, harita.html): MOT-HRT-2c."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
HTML = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
NODE = shutil.which("node")

VERI = {
    "pano": {"simdi": {"kod": "B-1"}},
    "yol": [
        {"kod": "A-1", "baslik": "Bitmiş", "durum": "x", "ust": "", "alan": "Dal A"},
        {"kod": "B-1", "baslik": "Sürüyor", "durum": "/", "ust": "", "alan": "Dal B"},
        {"kod": "B-1a", "baslik": "Yaprak Arama", "durum": " ", "ust": "B-1", "alan": "Dal B"},
    ],
}


def js(islev: str, *argler: object) -> str:
    kod = (
        "const m=require(process.argv[1]);const a=JSON.parse(require('fs').readFileSync(0,'utf8'));"
        f"process.stdout.write(m.{islev}(...a))"
    )
    r = subprocess.run(
        [NODE or "node", "-e", kod, str(JS)], input=json.dumps(list(argler)), capture_output=True, encoding="utf-8"
    )
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class SuzgecTest(unittest.TestCase):
    def test_arama_baslik_ve_ust_korunur(self) -> None:
        h = js("yolHtml", VERI, {"q": "arama"})
        self.assertIn('data-kod="B-1a"', h)
        self.assertIn('data-kod="B-1"', h)  # üst dal görünür kalır
        self.assertNotIn('data-kod="A-1"', h)

    def test_kimlik_durum_dal(self) -> None:
        self.assertNotIn('data-kod="B-1"', js("yolHtml", VERI, {"q": "a-1"}))
        h = js("yolHtml", VERI, {"durum": "x"})
        self.assertIn('data-kod="A-1"', h)
        self.assertNotIn("Dal B", h)
        self.assertNotIn("Dal A", js("yolHtml", VERI, {"dal": "Dal B"}))

    def test_eslesme_yok_ve_bos_suzgec(self) -> None:
        self.assertIn("Eşleşen madde yok", js("yolHtml", VERI, {"q": "zzz"}))
        self.assertEqual(js("yolHtml", VERI, {}), js("yolHtml", VERI))

    def test_suzgec_kutusu_ve_anahtar(self) -> None:
        h = js("suzgecHtml", VERI, {"q": "a<b", "dal": "Dal B"})
        for p in ("f-q", "f-durum", "f-dal", "Renk anahtarı", "tema", "Buradasın", "a&lt;b"):
            self.assertIn(p, h)
        self.assertIn('value="Dal B" selected', h)

    def test_durum_adlari_yazi(self) -> None:
        h = js("suzgecHtml", VERI, {})
        adlar = ("Tamamlanan", "Devam eden", "Yarım kalan", "Sırada", "Soru bekleyen", "Engelli", "İptal edilen")
        for ad in (*adlar, "Tüm durumlar"):
            self.assertIn(ad, h)
        self.assertNotIn("☑ x", h)
        self.assertNotIn("◐ /", h)
        self.assertEqual(h.count('<option value="y">Yarım kalan</option>'), 1)

    def test_yarim_ayri_secenek(self) -> None:
        veri = {"pano": {}, "yol": [
            {"kod": "A-1", "baslik": "Canlı", "durum": "/", "ust": "", "alan": "D", "yarim": False},
            {"kod": "A-2", "baslik": "Terk", "durum": "/", "ust": "", "alan": "D", "yarim": True}]}
        y = js("yolHtml", veri, {"durum": "y"})
        self.assertIn('data-kod="A-2"', y)
        self.assertNotIn('data-kod="A-1"', y)
        d = js("yolHtml", veri, {"durum": "/"})
        self.assertIn('data-kod="A-1"', d)
        self.assertNotIn('data-kod="A-2"', d)

    def test_cekmeceler_ayni_ad(self) -> None:
        veri = {"yol": [
            {"kod": "A-2", "baslik": "Terk", "durum": "/", "ust": "", "alan": "D", "ana": "Ana", "yarim": True},
            {"kod": "A-3", "baslik": "Bit", "durum": "x", "ust": "A-2", "alan": "D", "ana": "Ana"}]}
        self.assertIn("Yarım kalan", js("cekmeceHtml", veri, "A-2"))
        m = js("metroCekmeceHtml", veri, "A-2")
        self.assertIn("Yarım kalan", m)
        self.assertIn("Tamamlanan", m)
        self.assertNotIn("bitti", m)

    def test_tema_css_ve_kablolama(self) -> None:
        for p in ("data-tema", "prefers-color-scheme:dark", "suzgecHtml", 'id="suzgec"'):
            self.assertIn(p, HTML)


if __name__ == "__main__":
    unittest.main()
