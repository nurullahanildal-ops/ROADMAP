"""Metro görünümü (harita/kokpit.js metroHtml, haritaveri.yol_listesi): MOT-HRT-6."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")


def m(kod: str, baslik: str, durum: str, ust: str, alan: str, sade: str = "", ana: str = "Motor") -> dict[str, str]:
    return {"kod": kod, "baslik": baslik, "durum": durum, "ust": ust, "alan": alan, "ana": ana, "sade": sade}


VERI = {
    "pano": {"simdi": {"kod": "B-1b"}},
    "yol": [
        m("A-1", "Bitmiş <i>", "x", "", "Dal A", "Bitti işi"),
        m("A-1a", "alt", "x", "A-1", "Dal A"),
        m("B-1", "MOT3a Sürüyor (F-0012 ek) (test 3/3)", "/", "", "Harita (2. parça)"),
        m("B-1a", "yaprak", "x", "B-1", "Harita (2. parça)", "Yaprak sade"),
        m("B-1b", "yaprak2", " ", "B-1", "Harita (2. parça)"),
        m("B-2", "ikinci parça işi", " ", "", "Harita (3. parça)"),
        m("C-1", "Yayın işi", "?", "", "Yayın", "Yayın sade", "Yayın"),
    ],
    "ayrinti": {"B-1": {"kabul": "çalışır"}},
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
class MetroTest(unittest.TestCase):
    def test_parcalar_tek_hat_istasyon_ust_madde(self) -> None:
        h = js("metroHtml", VERI)
        self.assertEqual(h.count('<details class="hat'), 3)  # Dal A, Harita (2+3 birleşik), Yayın
        self.assertEqual(h.count('class="ist"'), 4)  # A-1, B-1, B-2, C-1; alt maddeler istasyon değil
        self.assertIn("<h2>Motor</h2>", h)
        self.assertIn("<h2>Yayın</h2>", h)

    def test_durum_isaret_ve_burada(self) -> None:
        h = js("metroHtml", VERI)
        self.assertEqual(h.count("Buradasın"), 1)
        for i in ('dur x">✓', 'dur s">◐', 'dur b">○', 'dur q">?'):
            self.assertIn(i, h)

    def test_biten_hat_katli(self) -> None:
        h = js("metroHtml", VERI).split("<details")[1:]
        self.assertIn("biten", h[0])
        self.assertNotIn(" open", h[0].split("<summary>")[0])
        self.assertIn(" open", h[1].split("<summary>")[0])

    def test_etiket_sade_ya_temiz_baslik_italik(self) -> None:
        h = js("metroHtml", VERI)
        self.assertIn('<span class="etiket" title="Bitmiş &lt;i&gt;">Bitti işi</span>', h)
        self.assertIn('class="etiket tureme" title="MOT3a Sürüyor (F-0012 ek) (test 3/3)">Sürüyor</span>', h)

    def test_kod_gizli_anahtar_var(self) -> None:
        h = js("metroHtml", VERI)
        self.assertIn('<span class="k">B-1</span>', h)
        s = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        self.assertIn("Kodları göster", s)
        self.assertIn(".k{", s.replace(" ", ""))
        self.assertIn("display:none", s)

    def test_cekmece_alt_adimlar(self) -> None:
        c = js("metroCekmeceHtml", VERI, "B-1")
        for p in ("Yaprak sade", "yaprak2", "çalışır", "Harita"):
            self.assertIn(p, c)
        self.assertEqual(js("metroCekmeceHtml", VERI, "yok"), "")

    def test_suzgec_ve_bos(self) -> None:
        self.assertIn("Eşleşen madde yok", js("metroHtml", VERI, {"q": "zzz"}))
        self.assertNotIn("Yayın sade", js("metroHtml", VERI, {"dal": "Dal A"}))
        self.assertIn("Yol verisi yok", js("metroHtml", {}))

    def test_hat_tek_cizgi_istasyon_ad_yuzde_renk(self) -> None:
        veri = dict(VERI, yol=VERI["yol"] + [
            m("D-1", "engelli iş", "!", "", "Dal D"),
            m("E-1", "bekleyen", " ", "", "Dal E"),
        ])
        h = js("metroHatHtml", veri)
        self.assertEqual(h.count("<svg"), 1)
        self.assertEqual(h.count('class="hist '), 5)  # Dal A, Harita (birleşik), Yayın, Dal D, Dal E
        self.assertEqual(h.count('class="hat-kol"'), 4)  # istasyonlar arası bağ
        for sinif in ("durum-x", "durum-s", "durum-q", "durum-u", "durum-b"):
            self.assertIn(sinif, h)
        self.assertIn("#2bd576", h)  # biten yeşil
        self.assertIn("#ffb020", h)  # devam sarı
        self.assertIn("#3fa9ff", h)  # soru mavi
        self.assertIn("#ff5d73", h)  # engel kırmızı
        self.assertIn("%100", h)
        self.assertIn("%33", h)  # Harita: 3 yaprak (B-1a, B-1b, B-2), 1 bitti
        self.assertIn("Dal A", h)

    def test_hat_buradasin_yuruyen_ve_siradaki(self) -> None:
        h = js("metroHatHtml", VERI)
        self.assertEqual(h.count("Buradasın"), 1)
        # B-1b Harita alanında: rozet Harita istasyonunun üstünde (x = 75 + 1*150 = 225)
        self.assertIn('<rect x="185" y="0"', h)
        veri = dict(VERI, pano={})  # yürüyen yok: ilk bitmemiş alan (Harita)
        h2 = js("metroHatHtml", veri)
        self.assertEqual(h2.count("Buradasın"), 1)
        self.assertIn('<rect x="185" y="0"', h2)

    def test_hat_cekmece_alan_maddeleri(self) -> None:
        c = js("hatCekmeceHtml", VERI, "Motor", "Harita")
        for p in ("ikinci parça işi", "Devam ediyor", "Sürüyor"):
            self.assertIn(p, c)
        self.assertNotIn("Yayın sade", c)
        self.assertEqual(js("hatCekmeceHtml", VERI, "Motor", "yok"), "")

    def test_hat_bos_ve_suzgec(self) -> None:
        self.assertIn("Yol verisi yok", js("metroHatHtml", {}))
        self.assertIn("Eşleşen madde yok", js("metroHatHtml", VERI, {"q": "zzz"}))

    def test_klasik_dugmesi_ve_tiklama_baglantisi(self) -> None:
        s = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        self.assertIn("Klasik liste", s)
        self.assertIn("metroAgacHtml", s)  # MOT-HRT-29a: ana dal > alt dal > madde > açıklama
        self.assertIn(".mist", s)
        self.assertIn("maddeAciklamaHtml", s)

    def test_yol_listesi_sade_ve_ana(self) -> None:
        from yolharitasi.ayar import yukle
        from yolharitasi.harita import Harita
        from yolharitasi.haritaveri import yol_listesi

        liste = yol_listesi(Harita.yukle(yukle(KOK)))
        self.assertTrue(liste)
        self.assertTrue(all("sade" in x and x["ana"] for x in liste))
        self.assertTrue(any(x["sade"] for x in liste))


if __name__ == "__main__":
    unittest.main()
