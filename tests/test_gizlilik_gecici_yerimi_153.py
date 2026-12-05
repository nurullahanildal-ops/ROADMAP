"""MOT-BAS-153 önlem: geçici deneme projesinin yer imi gerçek depoda gizlilik bulgusu üretmez.

Ders: uçtan uca deneme geçici klasörde 'Surucu' projesi açıp gerçek yerimleri.jsonl'e yazdı; proje_adlari geçici yer
imlerini varsayılan olarak öteki proje saydı, depo sözcüğü (surucu) kişisel bilgi oldu. Bu testler varsayılan yolu
(gecici_dahil boş) ve onu çağıran üç yüzeyi (proje_adlari, terimler, kanıt sızıntısı) gerçek tempfile ile kilitler.
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import gizlilik, islem
from yolharitasi.dosya import gecici_sil


class GeciciYerimiTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-153-")).resolve()
        self.addCleanup(gecici_sil, self.d)
        self.tmp = self.d / "sistemtmp"  # sistemin geçici dizini yerine
        self.deneme = self.tmp / "e2e" / "Surucu"  # uçtan uca denemenin geçici projesi
        self.gercek = self.d / "projeler" / "gercekdepo"  # geçici dizin dışında gerçek depo
        self.oteki = self.d / "projeler" / "obursuzcuk"  # gerçek öteki proje
        for p in (self.deneme, self.gercek, self.oteki):
            p.mkdir(parents=True)
        self.ev = self.d / "ev"
        self.ev.mkdir()
        satirlar = [
            {"proje": "Surucu", "kok": str(self.deneme)},
            {"proje": "obursuzcuk", "kok": str(self.oteki)},
        ]
        (self.ev / "yerimleri.jsonl").write_bytes("".join(json.dumps(s) + "\n" for s in satirlar).encode("utf-8"))
        for yama in (
            mock.patch.object(gizlilik, "_ev_dizinleri", return_value=[self.ev]),
            mock.patch("tempfile.gettempdir", return_value=str(self.tmp)),
        ):
            yama.start()
            self.addCleanup(yama.stop)

    def test_gecici_kok_tanima(self):
        # "Nasıl yakalanır": kok alanı geçici dizin altındaysa deneme kalıntısıdır
        self.assertTrue(gizlilik._gecici_kok(str(self.deneme)))
        self.assertFalse(gizlilik._gecici_kok(str(self.gercek)))
        self.assertFalse(gizlilik._gecici_kok(""))

    def test_varsayilan_gercek_depoda_deneme_adi_sayilmaz(self):
        adlar = gizlilik.proje_adlari(self.gercek)  # gecici_dahil boş: varsayılan yol
        self.assertNotIn("surucu", adlar)
        self.assertIn("obursuzcuk", adlar)  # gerçek öteki proje yine yakalanır

    def test_varsayilan_gecici_kasada_komsu_sayilir(self):
        kasa = self.tmp / "kasa" / "kasaprj"
        kasa.mkdir(parents=True)
        adlar = gizlilik.proje_adlari(kasa)  # test kasası geçici: geçici komşusunu görür
        self.assertIn("surucu", adlar)
        self.assertIn("obursuzcuk", adlar)

    def test_acik_gecici_dahil_varsayilani_ezer(self):
        self.assertIn("surucu", gizlilik.proje_adlari(self.gercek, gecici_dahil=True))
        kasa = self.tmp / "kasa2"
        kasa.mkdir()
        self.assertNotIn("surucu", gizlilik.proje_adlari(kasa, gecici_dahil=False))

    def test_terimler_gercek_depoda_deneme_adi_yok(self):
        terim = gizlilik.terimler(self.gercek)
        self.assertNotIn("surucu", terim)
        self.assertIn("obursuzcuk", terim)

    def test_kanit_sizintisi_depo_sozcugunu_bulgu_saymaz(self):
        # commit düğmesi / yh bitti yolu: depo sözcüğü geçen kanıt gizlilik bulgusu üretmez
        self.assertEqual(islem.kanit_sizintisi("surucu.py düzeltildi", self.gercek), [])
        self.assertNotEqual(islem.kanit_sizintisi("obursuzcuk deposu", self.gercek), [])  # öteki proje yine yakalanır


if __name__ == "__main__":
    unittest.main()
