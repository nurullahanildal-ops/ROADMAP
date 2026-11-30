"""Kokpit bütün bölümler ve boş durumlar (MOT-HRT-13i): üst şerit, altı kart, sağ ayrıntı, alt şerit, çekmeceler."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from typing import Any

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")

BOS_ALAN = ("kutu", "ust", "pano", "ayrinti", "panel")


def js(fonk: str, veri: object, *args: str) -> str:
    kod = (
        f"const k=require(process.argv[1]);const v=JSON.parse(require('fs').readFileSync(0,'utf8'));"
        f"process.stdout.write(String(k.{fonk}(v{''.join(',' + a for a in args)})))"
    )
    r = subprocess.run([NODE or "node", "-e", kod, str(JS)], input=json.dumps(veri), capture_output=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


DOLU: dict[str, Any] = {
    "serit": {
        "dal": "yh/gece",
        "dallar": [{"ad": "Motor", "toplam": 4, "biten": 1}],
        "renkler": [{"kod": "tamam", "ad": "Tamamlanan", "sayi": 3}],
        "surucu": {"canli": False},
    },
    "alt_serit": {
        "yedi_gun": [{"gun": "2026-11-27", "biten": 2, "acilan": 1, "reddedilen": 1}],
        "son_kararlar": [{"id": "K-1", "soru": "s", "cevap": "c"}],
        "gece_raporu": {"var": True, "ozet": ["bitti 3"]},
        "limitler": [
            {"hesap": "ana", "bes_saat": {"yuzde": 95}, "hafta": {"yuzde": 75}, "bayat": True},
            {"hesap": "ikinci", "bes_saat": {"yuzde": 10, "sifirlanma": 1795900000}},
        ],
    },
    "pano": {"bitis": {"biten": 9, "toplam": 10, "yuzde": 90}},
    "yol": [
        {"kod": "A-1", "alan": "Motor › Harita (5. parça)", "durum": "x", "baslik": "üst", "ana": "Motor"},
        {"kod": "A-1a", "alan": "Motor › Harita (5. parça)", "durum": "/", "yarim": True, "baslik": "alt", "ust": "A-1"},
    ],
    "ayrinti": {"A-1": {"kabul": "bir; iki", "kanit": "test <geçti>", "bagimli": ["A-0"], "kararlar": ["K-1"]}},
}


@unittest.skipUnless(NODE, "node yok")
class TamBos(unittest.TestCase):
    """Boş durum: hiçbir alan yokken de bütün bölgeler çizilir, metin 'yok' der, çökmez."""

    def test_bos_yerlesim_dort_bolge_ve_alti_kart(self) -> None:
        for veri in ({}, {"pano": {}, "serit": {}, "alt_serit": {}}):
            h = js("yerlesimHtml", veri)
            for sinif in ('class="ust"', 'id="pano"', 'id="ayrinti"', 'id="yol"', 'id="canlibant"'):
                self.assertIn(sinif, h)
            self.assertEqual(h.count('<section class="kutu panel'), 10)  # 13 bölüm, birleşenlerle 10 panel
            self.assertIn("Bir maddeye tıkla", h)
            self.assertIn("Gece raporu yok", h)
            self.assertIn("Koşu: Durdu", h)
            self.assertNotIn("undefined", h)
            self.assertNotIn("NaN", h)
            self.assertNotIn("[object", h)

    def test_bos_alt_serit_yok_yazar(self) -> None:
        h = js("yerlesimHtml", {}).split('data-panel="ilerleme" style')[1]
        self.assertEqual(h.count("Yok."), 3)  # son 7 gün (İlerleme), son kararlar, limitler
        self.assertNotIn("7 günde", h)

    def test_bos_cekmeceler_ve_yol(self) -> None:
        self.assertEqual(js("cekmeceHtml", {}, '"A-1"'), "")
        self.assertEqual(js("metroCekmeceHtml", {}, '"A-1"'), "")
        for fonk in ("yolHtml", "metroHtml", "suzgecHtml", "sonBakisHtml"):
            h = js(fonk, {})
            self.assertNotIn("undefined", h, fonk)
            self.assertNotIn("NaN", h, fonk)

    def test_bos_ayrinti_ek_ayrinti_yok(self) -> None:
        v = {"yol": [{"kod": "A-1", "alan": "Motor", "durum": " ", "baslik": "x"}]}
        h = js("cekmeceHtml", v, '"A-1"')
        self.assertIn("Ek ayrıntı yok", h)
        self.assertNotIn('class="kabul"', h)
        self.assertIn("VS Code'da aç", h)
        self.assertIn("Alt adımı yok", js("metroCekmeceHtml", v, '"A-1"'))

    def test_bilinmeyen_madde_bos(self) -> None:
        self.assertEqual(js("cekmeceHtml", DOLU, '"Z-9"'), "")


@unittest.skipUnless(NODE, "node yok")
class TamDolu(unittest.TestCase):
    def test_dolu_yerlesim_her_bolum(self) -> None:
        h = js("yerlesimHtml", DOLU)
        for parca in (
            "yh/gece", "Motor (1/4)", "Koşu: Durdu",
            "%90", '7 günde 2 biten, 1 açılan, 1 reddedilen', "<b>K-1</b> s", "bitti 3", "rozet kabul",
            'class="lh kirmizi"', 'class="lh sari"', 'class="lh yesil"', "(bayat)", "sıfırlanma", "<b>ikinci</b>",
        ):
            self.assertIn(parca, h)
        self.assertNotIn("Gece raporu yok", h)
        self.assertNotIn("undefined", h)
        self.assertNotIn("NaN", h)

    def test_limit_halka_sinirlari(self) -> None:
        v = {"alt_serit": {"limitler": [{"hesap": "h", "bes_saat": {"yuzde": 500}, "hafta": {"yuzde": -5}}]}}
        h = js("yerlesimHtml", v)
        self.assertIn('aria-valuenow="100"', h)
        self.assertIn('aria-valuenow="0"', h)

    def test_cekmece_dolu(self) -> None:
        h = js("cekmeceHtml", DOLU, '"A-1"')
        for parca in ("Kabul:", "<li><input", "checked", "Kanıt:", "test &lt;geçti&gt;", "Bağımlı:", "A-0", "K-1"):
            self.assertIn(parca, h)
        self.assertIn("VS Code'da aç", h)
        self.assertEqual(h.count("<input type=\"checkbox\" disabled checked>"), 2)  # biten madde: hepsi tikli
        yarim = js("cekmeceHtml", DOLU, '"A-1a"')
        self.assertIn("Yarım kalan", yarim)
        self.assertIn("üst A-1", yarim)

    def test_metro_cekmece_alt_adim(self) -> None:
        h = js("metroCekmeceHtml", DOLU, '"A-1"')
        self.assertIn("A-1a", h)
        self.assertNotIn("Alt adımı yok", h)

    def test_gercek_harita_json_her_gorunum(self) -> None:
        y = KOK / "yol-haritasi" / "_durum" / "harita.json"
        if not y.is_file():
            self.skipTest("harita.json yok")
        veri = json.loads(y.read_text(encoding="utf-8"))
        h = js("yerlesimHtml", veri)
        for sinif in ('class="ust"', 'id="pano"', 'id="ayrinti"', 'id="yol"'):
            self.assertIn(sinif, h)
        for fonk in ("metroAgacHtml",):
            self.assertIn("m-ana", js(fonk, veri))
        for kotu in ("undefined", "NaN", "[object"):
            self.assertNotIn(kotu, h)
        for fonk in ("yolHtml", "metroHtml", "suzgecHtml"):
            self.assertTrue(js(fonk, veri), fonk)
        kod = (veri.get("yol") or [{}])[0].get("kod")
        if kod:
            self.assertIn("<aside", js("cekmeceHtml", veri, json.dumps(kod)))


class BuradaKaynakTest(unittest.TestCase):
    """MOT-HRT-30a: Buradasın kodu tek yardımcıdan; canlıysa canlı madde, değilse pano.simdi (yol, metro, hat, ağaç)."""

    VERI: dict[str, Any] = {
        "pano": {"simdi": {"kod": "A-1"}},
        "yol": [
            {"kod": "A-1", "baslik": "birinci", "alan": "Motor", "ana": "Motor", "durum": "yapiliyor", "ust": ""},
            {"kod": "A-2", "baslik": "ikinci", "alan": "Arayüz", "ana": "Arayüz", "durum": "hazir", "ust": ""},
        ],
    }

    def test_yardimci(self) -> None:
        self.assertEqual(js("buradaKod", self.VERI, "null"), "A-1")
        self.assertEqual(js("buradaKod", self.VERI, json.dumps({"canli": False, "kod": "A-2"})), "A-1")
        self.assertEqual(js("buradaKod", self.VERI, json.dumps({"canli": True, "kod": "A-2"})), "A-2")
        self.assertEqual(js("buradaKod", self.VERI, json.dumps({"canli": True, "kod": ""})), "A-1")

    def test_dort_gorunum_ayni_kaynak(self) -> None:
        for fonk in ("yolHtml", "metroHtml", "metroHatHtml", "metroAgacHtml"):
            ara = ["null"] if fonk != "metroAgacHtml" else ["null", "null", "null"]
            pano = js(fonk, self.VERI, *ara, "null")
            canli = js(fonk, self.VERI, *ara, json.dumps({"canli": True, "kod": "A-2"}))
            self.assertIn("Buradasın", pano, fonk)
            self.assertIn("Buradasın", canli, fonk)
            self.assertNotEqual(pano, canli, fonk)

    def test_metro_varsayilan_canli_dala_iner(self) -> None:
        """MOT-HRT-30b: seçim yokken açılış canlı maddenin dalı; seçim varsa korunur; harita.html canlidurumda yeniden çizer."""
        canli = json.dumps({"canli": True, "kod": "A-2"})
        pano = js("metroAgacHtml", self.VERI, "null", "null", "null", "null")
        acik = js("metroAgacHtml", self.VERI, "null", "null", "null", canli)
        self.assertIn("Motor › alt dallar", pano)
        self.assertIn("Arayüz › alt dallar", acik)
        sec = json.dumps({"ana": "Motor", "alan": "", "madde": ""})
        korunan = js("metroAgacHtml", self.VERI, "null", sec, "null", canli)
        self.assertIn("Motor › alt dallar", korunan)
        html = (Path(__file__).resolve().parent.parent / "harita" / "harita.html").read_text(encoding="utf-8")
        self.assertRegex(html, r"canlidurum !== undefined\) \{[\s\S]{0,500}buradaKod[\s\S]{0,300}yolCiz\(\)")


if __name__ == "__main__":
    unittest.main()
