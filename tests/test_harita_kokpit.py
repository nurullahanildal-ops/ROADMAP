"""Kokpit (harita/kokpit.js) node sınaması: MOT-HRT-2a."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")

VERI = {
    "pano": {
        "kaldigimiz_yer": {"kod": "A-1", "baslik": "Bitti <b>", "kapandi": False, "kabul": "k", "kalan": ["A-1a"]},
        "simdi": {"kod": "A-2", "baslik": "Sıradaki", "yapiliyor": True},
        "son_devir": {"yaz": "/yh A-2"},
        "commitlenmemis": {"sayi": 3, "sahipsiz": ["x"]},
        "siradaki": [{"kod": "A-3", "baslik": "üç"}],
        "kisiden": {"sayi": 1, "kapilar": [], "sorular": [{"soru": "Olur mu?", "secenek": ["a", "b"], "oneri": "a"}]},
        "bitis": {
            "toplam": 10,
            "biten": 4,
            "yuzde": 40,
            "tahmin": {"metin": "~1 hafta"},
            "kilometreler": [{"ad": "K1", "biten": 2, "toplam": 2}],
        },
    },
    "sorunlar": {
        "acik": [{"id": "S-1", "baslik": "sorun"}],
        "engellenen": ["A-9"],
        "reddedilen": [{"madde": {"kod": "A-5", "baslik": "b"}, "neden": "kanıt yok"}],
        "reddedilen_sayi": 1,
        "dersler": [{"baslik": "D", "cozum": "çöz"}],
        "ders_sayi": 1,
    },
}


def yerlesim(veri: object) -> str:
    kod = (
        "const {yerlesimHtml}=require(process.argv[1]);"
        "process.stdout.write(yerlesimHtml(JSON.parse(require('fs').readFileSync(0,'utf8'))))"
    )
    r = subprocess.run(
        [NODE or "node", "-e", kod, str(JS)], input=json.dumps(veri), capture_output=True, encoding="utf-8"
    )
    assert r.returncode == 0, r.stderr
    return r.stdout


def calistir(veri: object) -> str:
    kod = (
        "const {kokpitHtml}=require(process.argv[1]);"
        "process.stdout.write(kokpitHtml(JSON.parse(require('fs').readFileSync(0,'utf8'))))"
    )
    r = subprocess.run(
        [NODE or "node", "-e", kod, str(JS)], input=json.dumps(veri), capture_output=True, encoding="utf-8"
    )
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class KokpitTest(unittest.TestCase):
    def test_alti_kutu_ve_icerik(self) -> None:
        h = calistir(VERI)
        self.assertEqual(h.count('<section class="kutu'), 7)
        for parca in ("Nerede kaldık", "KAPANMADI", "A-3", "Olur mu?", "S-1", "A-9", "Geri çevrilen iş", "Ders: ",
                      "%40", "●", "~1 hafta"):
            self.assertIn(parca, h)

    def test_baslik_simgeleri_satir_ici_svg(self) -> None:
        h = calistir(VERI)
        self.assertGreaterEqual(h.count('<svg class="bs bs-'), 6)
        self.assertNotIn("http", h.split("<svg", 1)[1].split("</svg>", 1)[0])
        self.assertNotIn("<img", h)

    def test_tema_degiskenleri_html(self) -> None:
        html = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        for parca in ("--yh-ok:var(--vscode-", "--yh-hata:var(--vscode-", "body[data-tema=acik]{--yh-ok", ".bs-hatalar"):
            self.assertIn(parca, html)

    def test_bitis_halkasi_ve_noktalar(self) -> None:
        v = json.loads(json.dumps(VERI))
        v["pano"]["bitis"]["kilometreler"] = [
            {"ad": "K1", "biten": 2, "toplam": 2},
            {"ad": "K2<", "biten": 1, "toplam": 3},
            {"ad": "K3", "biten": 0, "toplam": 4},
        ]
        h = calistir(v)
        self.assertIn('class="halka"', h)
        self.assertIn('aria-valuenow="40"', h)
        self.assertIn("stroke-dasharray=", h)
        for sinif in ("nokta tam", "nokta yolda", "nokta bos"):
            self.assertIn(sinif, h)
        self.assertIn("K2&lt; 1/3", h)
        v["pano"]["bitis"]["yuzde"] = 900
        self.assertIn('aria-valuenow="100"', calistir(v))

    def test_kartlar_1_surdur_onayla_reddet_incele(self) -> None:
        v = json.loads(json.dumps(VERI))
        v["pano"]["siradaki"] = [{"kod": f"A-{i}", "baslik": "b"} for i in range(8)]
        v["pano"]["kisiden"]["kapilar"] = [{"kod": "K-1", "baslik": "kapı", "neden": "n"}]
        v["serit"] = {"dal": "yh/gece-2026-11-27"}
        h = calistir(v)
        self.assertIn('data-eylem="surdur" data-komut="/yh A-2"', h)
        self.assertIn('data-eylem="incele" data-komut="yh/gece-2026-11-27"', h)
        self.assertIn(">Onayla<", h)
        self.assertIn(">Reddet<", h)
        self.assertIn("Sırada (5)", h)
        self.assertNotIn("A-5", h.split("Sırada")[1].split("</section>")[0])
        v["serit"] = {"dal": "main"}
        self.assertNotIn("İncele", calistir(v))

    def test_beklenen_madde_adi_degil_aciklama(self) -> None:
        v = json.loads(json.dumps(VERI))
        v["pano"]["kisiden"] = {
            "sayi": 3,
            "kapilar": [{"kod": "MOT-HRT-9", "baslik": "Uzun teknik başlık", "sade": "Paneli sen onayla", "neden": "n"}],
            "sorular": [
                {"kod": "MOT-SRG-4", "baslik": "MOT3a Başlık soru (K-0001)", "soru": "MOT3a Başlık soru (K-0001)"},
                {"kod": "MOT-SRG-5", "baslik": "b", "soru": "Hangisi olsun?", "sade": "x",
                 "atlanan": [{"kod": "A-7", "baslik": "Ad", "sade": "Bağlı iş açıklaması"}]},
            ],
        }
        b = calistir(v).split("Senden beklenen")[1].split("</section>")[0]
        self.assertIn(">Paneli sen onayla</a>", b)
        self.assertNotIn("Uzun teknik başlık", b)
        self.assertNotIn(">MOT-HRT-9<", b)
        self.assertIn('title="MOT-HRT-9 notunu aç"', b)
        self.assertIn("Başlık soru", b)
        self.assertNotIn("K-0001", b)
        self.assertIn("Hangisi olsun?", b)
        self.assertIn("Bağlı iş açıklaması", b)
        self.assertNotIn("A-7 Ad", b)

    def test_kart_icerikleri_temiz(self) -> None:
        v = json.loads(json.dumps(VERI))
        v["alt_serit"] = {
            "son_kararlar": [
                {"id": "K-1", "soru": "x" * 90, "cevap": "evet", "durum": "Kabul"},
                {"id": "K-2", "soru": "kısa soru", "cevap": "", "durum": "Beklemede"},
            ],
            "gece_raporu": {"var": True, "ozet": ["Bu gece: 9 bitti · 0 kapanmadı · 0 soru", "Dal: yh/gece · 9 commit"]},
        }
        v["sorunlar"]["reddedilen"] = [{"madde": {"kod": f"R-{i}"}, "neden": "n"} for i in range(5)]
        v["sorunlar"]["reddedilen_sayi"] = 38
        v["sorunlar"]["ders_sayi"] = 19
        h = yerlesim(v)
        self.assertIn("Bu gece: 9 bitti", h)
        self.assertNotIn("<li># ", h)
        self.assertNotIn("<li>- ", h)
        self.assertIn('rozet kabul">Kabul', h)
        self.assertIn('rozet beklemede">Beklemede', h)
        self.assertIn("> " + "x" * 59 + "…", h)
        hata = h.split("Yolda çıkan hatalar ve dersler</h4>")[1].split("</section>")[0]
        self.assertIn("geri çevrilen iş: <b>38</b> · hatadan çıkan ders: <b>19</b>", hata)
        self.assertIn("R-2", hata)
        self.assertNotIn("R-3", hata)

    def test_kacis(self) -> None:
        h = calistir(VERI)
        self.assertIn("Bitti &lt;b&gt;", h)
        self.assertNotIn("Bitti <b>", h)

    def test_bos_veri_cokmez(self) -> None:
        h = calistir({})
        self.assertEqual(h.count('<section class="kutu'), 7)
        self.assertIn("Senden beklenen yok", h)
        self.assertIn("Açık sorun yok", h)

    def test_buradan_basla_bos_ve_ilk_gunler(self) -> None:
        for veri in ({}, {"pano": {"bitis": {"biten": 2, "toplam": 9}, "siradaki": [{"kod": "A-1", "baslik": "ilk"}]}}):
            h = calistir(veri)
            for parca in ("Buradan başla", "/yh-kur", "yh ekle", "yh goster", "İlk adım"):
                self.assertIn(parca, h)
            self.assertEqual(h.count('<section class="kutu'), 7)
        self.assertIn("A-1", calistir({"pano": {"siradaki": [{"kod": "A-1", "baslik": "ilk"}]}}))

    def test_buradan_basla_olgun_haritada_yok(self) -> None:
        self.assertNotIn("Buradan başla", calistir(VERI))

    def test_gercek_harita_json(self) -> None:
        y = KOK / "yol-haritasi" / "_durum" / "harita.json"
        if not y.is_file():
            self.skipTest("harita.json yok")
        h = calistir(json.loads(y.read_text(encoding="utf-8")))
        self.assertEqual(h.count('<section class="kutu'), 7)

    def test_sorun_ozet_seridi(self) -> None:
        """MOT-KOS-55: sorunlar.ozet varsa şerit çizilir; yoksa ya da toplam 0 ise çizilmez."""
        o = {"toplam": 5, "acik": 2, "kapanan": 3, "tur": {"engel": 2, "hata": 3}, "sinif": {"X<": 1},
             "kapanma_saat": 3.5, "en_uzun_acik_saat": 72, "yanlis_alarm": 1, "yanlis_alarm_yuzde": 33,
             "dersli": 2, "dersli_yuzde": 67}
        v = json.loads(json.dumps(VERI))
        self.assertNotIn("ozet-serit", calistir(v))
        v["sorunlar"]["ozet"] = o
        h = calistir(v)
        for parca in ("Şimdiye dek 5 sorun: 2 açık, 3 kapandı", "engel 2, hata 3", "X&lt; 1", "ortalama 3.5 sa içinde",
                      "en uzun açık 3.0 gün", "yanlış alarm 1 (%33)", "dersli kapanış 2 (%67)"):
            self.assertIn(parca, h)
        v["sorunlar"]["ozet"] = {"toplam": 0}
        self.assertNotIn("ozet-serit", calistir(v))


if __name__ == "__main__":
    unittest.main()
