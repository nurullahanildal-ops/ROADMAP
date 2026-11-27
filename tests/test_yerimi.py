from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import beyin, cli, islem, kanca, yerimi
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata


class YerimiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = Path(tempfile.mkdtemp())
        self.eski = os.environ["YH_EV"]
        os.environ["YH_EV"] = str(self.ev)
        self.oteki = Path(tempfile.mkdtemp()) / "öteki proje"
        ornek.kur(self.oteki)
        self.oayar = yukle(self.oteki)

    def tearDown(self) -> None:
        os.environ["YH_EV"] = self.eski
        shutil.rmtree(self.ev, ignore_errors=True)
        shutil.rmtree(self.oteki.parent, ignore_errors=True)
        super().tearDown()

    def test_oteki_projedeki_yarim_is_gorunur(self) -> None:
        islem.basla(self.oayar, "be-ses-2")
        k = yerimi.guncelle(self.oayar)
        assert k is not None
        self.assertEqual((k["madde"], k["durum"]), ("BE-SES-2", "yarim"))
        d = yerimi.digerleri(self.ayar)
        self.assertEqual([x["madde"] for x in d], ["BE-SES-2"])
        self.assertEqual(yerimi.digerleri(self.oayar), [], "kendi projesi 'diğer' sayılmaz")
        yer = beyin.kaldigimiz_yer(self.ayar, Harita.yukle(self.ayar), "", imlece_al=False)
        self.assertIn("Öneri: Örnek › BE-SES-2", yer)
        cikti = kanca.baslangic({"cwd": str(self.kok)})
        assert cikti is not None
        baglam = cikti["hookSpecificOutput"]["additionalContext"]
        self.assertIn("diğer: Örnek › BE-SES-2", baglam)
        self.assertLessEqual(len(baglam.splitlines()), 4, "başlık + en çok 3 satır")

    def test_secim_kurali_tek_oneri(self) -> None:
        islem.basla(self.oayar, "be-ses-2")
        yerimi.guncelle(self.oayar)
        k, kural = yerimi.sec(self.ayar)
        self.assertEqual(k["madde"], "BE-SES-2")
        self.assertIn(kural, (1, 3), "açılan projede [/] yok: yarım iş ya da son devir")
        yer = beyin.kaldigimiz_yer(self.ayar, Harita.yukle(self.ayar), "", imlece_al=False)
        self.assertEqual(sum(x.startswith("Öneri: ") for x in yer.splitlines()), 1, "tek öneri")

    def test_acilan_projenin_yarim_isi_oteki_yarimdan_once(self) -> None:
        islem.basla(self.oayar, "be-ses-2")
        yerimi.guncelle(self.oayar)
        h = Harita.yukle(self.ayar)
        acik = next(m for m in h.maddeler.values() if m.yaprak and m.kutu == " " and beyin.bekleme_nedeni(h, m) is None)
        islem.basla(self.ayar, acik.id)
        k, kural = yerimi.sec(self.ayar)
        self.assertEqual((k["madde"], kural), (acik.kod, 2))
        yer = beyin.kaldigimiz_yer(self.ayar, Harita.yukle(self.ayar), "", imlece_al=False)
        self.assertNotIn("Öneri:", yer)
        self.assertIn("Diğer: Örnek › BE-SES-2", yer)

    def test_eski_yer_imi_yaniltmaz(self) -> None:
        islem.basla(self.oayar, "be-ses-2")
        yerimi.guncelle(self.oayar)
        islem.bitti(self.oayar, "be-ses-2", "test 1/1")
        self.assertEqual(yerimi.digerleri(self.ayar), [], "harita yeniden okunur: iş bitti, değişiklik yok")

    def test_bozuk_satir_ve_eksik_klasor(self) -> None:
        yerimi.dosya().parent.mkdir(parents=True, exist_ok=True)
        yerimi.dosya().write_text('bozuk\n{"kok": "C:/yok/boyle"}\n', encoding="utf-8")
        self.assertEqual(yerimi.digerleri(self.ayar), [])

    def test_devir_yaz_komutu_baska_projede_cozulur(self) -> None:
        """EKL-KUR-3e: öteki projenin kartı bu projede okununca Yaz /yh <proje>:<ID>; aynı girdi coz ile o maddeye gider."""
        from yolharitasi import devir, suzgec

        suzgec.cevap(self.oayar, "ui-ajn-2a", "yalnız çalışan işte")
        kart = devir.kart(self.oayar, baglam=70, model="sonnet", calisma=self.kok)
        yaz = next(s for s in kart.splitlines() if s.startswith("Yaz"))[3:].strip()
        self.assertEqual(yaz, "/yh öteki proje:BE-SES-2")
        yerimi.guncelle(self.oayar)
        k = yerimi.coz(self.ayar, yaz.removeprefix("/yh "))
        assert k is not None
        self.assertEqual((k["madde"], k["baska_proje"]), ("BE-SES-2", True))
        self.assertEqual(Path(k["kok"]), self.oteki.resolve())

    def test_yh_girdisi_secimi_dogrudan_yapar(self) -> None:
        """EKL-KUR-3c: /yh <ID> | <proje> | <proje>:<ID> | <alan ya da kategori adı>."""
        k = yerimi.coz(self.ayar, "BE-SES-2")
        assert k is not None
        self.assertEqual((k["madde"], k["tur"], k["komut"], k["baska_proje"]), ("BE-SES-2", "kimlik", "yh basla BE-SES-2", False))
        k = yerimi.coz(self.ayar, "ui-ajn-2")
        assert k is not None
        self.assertEqual(k["madde"], "UI-AJN-2b", "yaprak olmayan kimlik: içindeki hazır yaprak")
        k = yerimi.coz(self.ayar, "ajanlar ekranı")
        assert k is not None
        self.assertEqual((k["tur"], k["madde"][:6]), ("alan", "UI-AJN"))
        k = yerimi.coz(self.ayar, "Backend / Çekirdek")
        assert k is not None
        self.assertEqual((k["tur"], k["madde"][:6]), ("kategori", "BE-SES"))
        self.assertIsNone(yerimi.coz(self.ayar, "kartlara bir not daha"), "eşleşmeyen metin ek not sayılır")
        self.assertIsNone(yerimi.coz(self.ayar, "öteki proje"), "yer iminde olmayan proje bilinmez")
        yerimi.guncelle(self.oayar)
        k = yerimi.coz(self.ayar, "öteki proje")
        assert k is not None
        self.assertEqual((k["tur"], k["durum"], k["baska_proje"]), ("proje", "sirada", True))
        k = yerimi.coz(self.ayar, "Öteki Proje:be-ses-2")
        assert k is not None
        self.assertEqual(Path(k["kok"]), self.oteki.resolve())
        self.assertEqual(k["komut"], f'yh --kok "{self.oteki.resolve()}" basla BE-SES-2')
        with self.assertRaisesRegex(YhHata, "proje belirsiz"):
            yerimi.coz(self.ayar, "Örnek")  # iki projenin adı da Örnek: klasör adı istenir
        with self.assertRaisesRegex(YhHata, "içinde yok"):
            yerimi.coz(self.ayar, "öteki proje:yok-1")
        yer = beyin.kaldigimiz_yer(self.ayar, Harita.yukle(self.ayar), "", imlece_al=False)
        self.assertIn(yerimi.IPUCU, yer, "başka projede iş varken ipucu görünür")
        self.assertEqual(cli.main(["--kok", str(self.kok), "sec", "öteki", "proje:be-ses-2", "--basla"]), 0)
        self.assertEqual(Harita.yukle(self.oayar).madde("be-ses-2").kutu, "/", "başka projenin haritasında başlar")
        self.assertEqual(cli.main(["--kok", str(self.kok), "sec", "kartlara", "not"]), 3)


if __name__ == "__main__":
    unittest.main()
