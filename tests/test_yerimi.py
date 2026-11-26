from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import beyin, islem, kanca, yerimi
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita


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


if __name__ == "__main__":
    unittest.main()
