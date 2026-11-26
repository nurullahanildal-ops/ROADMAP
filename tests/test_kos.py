from __future__ import annotations

import json
import shutil
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, kos


class KosTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.iki = islem.ekle(self.ayar, "BE-KOS", "İkinci iş", bagimli=[self.bir])
        self.kisi = islem.ekle(self.ayar, "BE-KOS", "Kişinin eli", alanlar={"kisi": "el"})

    def kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

    def test_sonraki_paket_baslatir_kapilar_durdurur(self) -> None:
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
        self.assertIn("model: sonnet · efor: medium", p)
        self.assertIn("kabul: çıktı doğru", p)
        self.assertLessEqual(len(p.encode("utf-8")), kos.PAKET_SINIRI)
        self.assertEqual(self.harita().madde(self.bir).kutu, "/", "paket maddeyi başlatır")
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.bir)}"), "aynı [/] sürer")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        self.assertTrue(kos.kaydet(self.ayar, self.bir, "durum: bitti").startswith("TAMAM"))
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.iki)}"))
        islem.bitti(self.ayar, self.iki, "test 1/1")
        dur = kos.sonraki(self.ayar)
        self.assertTrue(dur.startswith("DUR"), dur)
        self.assertNotIn("plan bitti", dur, "kişi kapısındaki iş açık kalır")

    def test_kaydet_deneme_tekrar_sonra_sorun(self) -> None:
        kos.sonraki(self.ayar)
        t = kos.kaydet(self.ayar, self.bir, "durum: kapanmadı, test kırık")
        self.assertTrue(t.startswith("TEKRAR"), t)
        self.assertIn("model: opus · efor: high", t, "tekrar efor +1")
        self.assertIn("deneme: 2.", kos.sonraki(self.ayar))
        d = kos.kaydet(self.ayar, self.bir, "durum: yine kapanmadı")
        self.assertTrue(d.startswith("DUR") and "sorun açıldı" in d, d)
        self.assertEqual(self.harita().madde(self.bir).kutu, "!")
        self.assertTrue(kos.sonraki(self.ayar).startswith("DUR"), "engelli madde ve bağımlısı yürümez")

    def test_soru_ve_baglam_durdurur(self) -> None:
        from yolharitasi.suzgec import suz

        kos.sonraki(self.ayar)
        suz(self.ayar, "Çıktı biçimi ne olsun?", self.kod(self.bir), ["json", "metin"], "json", geri_donussuz=True)
        self.assertIn("soru bekliyor", kos.kaydet(self.ayar, self.bir, "durum: soru"))
        self.assertIn("kişi: 1 soru bekliyor", kos.sonraki(self.ayar))
        from yolharitasi.suzgec import cevap

        cevap(self.ayar, self.bir, "json")
        devam = kos.sonraki(self.ayar)
        self.assertTrue(devam.startswith(f"PAKET {self.kod(self.bir)}"), "cevaptan sonra zincir kaldığı yerden sürer")
        (self.ayar.durum_dizini / "baglam.json").write_text(json.dumps({"yuzde": 75}), encoding="utf-8")
        self.assertIn("bağlam %75 ≥ %70", kos.sonraki(self.ayar))


if __name__ == "__main__":
    unittest.main()
