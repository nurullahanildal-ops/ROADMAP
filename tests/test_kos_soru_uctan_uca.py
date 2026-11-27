from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, suzgec
from yolharitasi.sira import sirala, tam_sira


class KosSoruUctanUcaTesti(KasaTesti):
    """MOT-KOS-35f: soru, atla, başka madde biter, cevap, öne girer, bağlı açılır (tek döngü)."""

    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.iki = islem.ekle(self.ayar, "BE-KOS", "İkinci iş", bagimli=[self.bir])
        self.diger = islem.ekle(self.ayar, "BE-KOS", "Bağımsız iş", alanlar={"kabul": "çıktı doğru"})
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        self.ev = Path(ev.name)

    def kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

    def test_soru_atla_cevap_one_gir_bagli_acilir(self) -> None:
        bir, iki, diger = self.kod(self.bir), self.kod(self.iki), self.kod(self.diger)

        # 1) birinci iş başlar, soruya takılır
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {bir}"))
        suzgec.suz(self.ayar, "Çıktı biçimi ne olsun?", bir, ["json", "metin"], "json", geri_donussuz=True)
        self.assertIn("soru bekliyor", kos.kaydet(self.ayar, self.bir, "durum: soru"))
        self.assertEqual(self.harita().madde(self.bir).kutu, "?")

        # 2) koşu durmaz: soruya bağlı ikinci iş atlanır, bağımsız iş gelir
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {diger}"), p)

        # 3) bağımsız iş biter; hazır iş kalmadı: DUR bekleyen soruyu ve atlananı söyler
        islem.bitti(self.ayar, self.diger, "test 1/1")
        dur = kos.sonraki(self.ayar)
        self.assertTrue(dur.startswith("DUR"), dur)
        self.assertIn("soru bekliyor", dur)
        self.assertIn("1 madde atlandı", dur)

        # 4) cevap gelir: birinci iş sıranın önüne girer
        suzgec.cevap(self.ayar, self.bir, "json")
        self.assertEqual(sirala(self.harita())[0].id, self.bir)
        self.assertEqual(tam_sira(self.harita())[self.bir], 1)

        # 5) birinci iş kaldığı yerden sürer ve biter; bağlı ikinci iş açılır
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {bir}"))
        islem.bitti(self.ayar, self.bir, "test 1/1")
        self.assertEqual(self.harita().madde(self.bir).kutu, "x")
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {iki}"))


if __name__ == "__main__":
    unittest.main()
