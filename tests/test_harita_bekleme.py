# ruff: noqa: E501
"""Panel: test / uzun komut beklemesi canlı görünür; birleşik paneller; sorun ve hata satırları düz dille."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")


def js(fonk: str, *arg: object) -> str:
    kod = f"const k=require(process.argv[1]);const a=JSON.parse(process.argv[2]);process.stdout.write(String(k.{fonk}(...a)))"
    r = subprocess.run([NODE or "node", "-e", kod, str(JS), json.dumps(list(arg))], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class Bekleme(unittest.TestCase):
    def test_test_suruyorsa_sure_ve_ne_beklendigi_gorunur(self) -> None:
        c = {"canli": True, "kod": "A-1", "arac": "Bash", "aracAyrinti": "py -3.12 -m unittest discover -s tests", "aracZaman": 1000, "aracBitti": 0}
        h = js("beklemeHtml", c, 1000 + 252)
        self.assertIn("Test çalışıyor", h)
        self.assertIn('data-bas="1000"', h)
        self.assertIn("4 dk 12 sn", h)
        self.assertIn("koşu durmadı", h)

    def test_arac_bitti_ya_da_kisa_ise_bildirim_yok(self) -> None:
        c = {"arac": "Bash", "aracAyrinti": "unittest", "aracZaman": 1000, "aracBitti": 1005}
        self.assertEqual(js("beklemeHtml", c, 1300), "")
        c["aracBitti"] = 0
        self.assertEqual(js("beklemeHtml", c, 1003), "", "eşik altı")

    def test_test_olmayan_komut(self) -> None:
        h = js("beklemeHtml", {"arac": "Bash", "aracAyrinti": "git log", "aracZaman": 1000}, 1060)
        self.assertIn("Komut çalışıyor", h)
        self.assertNotIn("Test çalışıyor", h)

    def test_bant_bekleme_ve_kapanmis_is(self) -> None:
        c = {"canli": True, "surucu": True, "kapandi": True, "kod": "A-1", "arac": "Bash", "aracAyrinti": "ruff check", "aracZaman": 1000, "adimlar": []}
        h = js("canliBantHtml", c, {}, 1100, {})
        self.assertIn("çalışıyor:", h)
        self.assertIn("iş kapandı, ajan son denetimi yapıyor", h)
        self.assertIn("Test çalışıyor", h)
        self.assertNotIn('class="duraklat"', h, "kapanmış iş duraklatılmaz")

    def test_eklenti_madde_kapansa_da_surucu_yasiyorsa_canli(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            durum = Path(d) / "yol-haritasi" / "_durum"
            durum.mkdir(parents=True)
            (durum / "kos_canli.json").write_text(json.dumps({
                "surucu": {"pid": 5, "arac": "Bash", "arac_zaman": 990, "ayrinti": "unittest"},
                "guncelleme": 990, "madde": {"kod": "A-1", "kapandi": True}}), encoding="utf-8")
            k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.canliDurum(process.argv[2],1000,()=>true)))"
            r = subprocess.run([NODE or "node", "-e", k, str(EXT), d], capture_output=True, encoding="utf-8", timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            c = json.loads(r.stdout)
            self.assertTrue(c["canli"])
            self.assertTrue(c["kapandi"])
            self.assertEqual((c["arac"], c["aracZaman"], c["aracBitti"]), ("Bash", 990, 0))


@unittest.skipUnless(NODE, "node yok")
class SadeDil(unittest.TestCase):
    def test_sorun_basligi_motor_ekleri_duser(self) -> None:
        self.assertEqual(js("sorunBaslik", "S-0042 yh kos teşhis (dış): git-town bu makinede hâlâ kurulu değil, o yüzden deney başlayamıyor. Devamı"),
                         "Git-town bu makinede hâlâ kurulu değil, o yüzden deney başlayamıyor")

    def test_sorun_satiri_tur_bekleyen_is_ve_biten_cozum(self) -> None:
        v = {"sorunlar": {"acik": [{"id": "S-1", "baslik": "Dosyada commit'siz değişiklik var", "tur": "engel",
                                    "madde": {"kod": "A-2", "baslik": "İş"}, "cozum": {"kod": "A-3", "durum": "x"}}]}}
        h = js("yerlesimHtml", v, {}, None)
        self.assertIn("Engel: iş bekletiliyor", h)
        self.assertIn("bekleyen iş:", h)
        self.assertIn("çözüm işi A-3 bitti, kapanış bekliyor", h)

    def test_kosu_sonu_sorun_ve_soruyu_tekrarlamaz(self) -> None:
        p = {"kosu_sonu": {"sayi": 3, "satirlar": [
            {"tur": "commit", "metin": "X: 1 dosya commit'lenmemiş", "ne_yapmali": "Bakıp commit'le"},
            {"tur": "acik_sorun", "metin": "Açık sorun: S-1", "ne_yapmali": "Sorunu çöz"},
            {"tur": "bekleyen_soru", "metin": "Cevabını bekleyen soru: Q", "ne_yapmali": "Panelde cevapla"}]}}
        h = js("yerlesimHtml", {"pano": p}, {}, None).split('data-panel="kosusonu" style')[1].split("</section>")[0]
        self.assertIn("Koşu sonu (1)", h)
        self.assertNotIn("Açık sorun: S-1", h)
        self.assertIn("kendi panellerinde (2)", h)

    def test_birlesik_paneller_tek_kez(self) -> None:
        h = js("yerlesimHtml", {}, {}, None)
        for eski in ('data-panel="kaldik"', 'data-panel="sirada"', 'data-panel="hatalar"', 'data-panel="gun"', 'data-panel="bitis"'):
            self.assertNotIn(eski, h)
        for ad in ("Nerede kaldık, sırada ne var", "Sorunlar ve dersler", "İlerleme"):
            self.assertIn("</svg>" + ad, h, ad + ": panel başlığı")
            self.assertIn("checked> " + ad + "</label>", h, ad + ": panel menüsü")


if __name__ == "__main__":
    unittest.main()
