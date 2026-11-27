"""Sorgula tetikleme: hat sorgu aşaması, kapanış engeli, eşik / kilometre önerisi, KRİTİK'te kos DUR (MOT-SRG-1f)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import hat, islem, kanca, kos, sorgu, sorgu_tara
from yolharitasi.hata import YhHata


def kritik() -> dict[str, object]:
    return {"gecis": "A", "onem": "KRİTİK", "ozet": "yanlış karar", "kanit": "a:1", "mercek": "amac"}


class SorguTetikTesti(KasaTesti):
    def hat_kur(self) -> list[str]:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        return hat.kur(self.ayar, "BE-HAT")

    def test_sablonda_sorgu_asamasi_kapanistan_once(self) -> None:
        kodlar = [k for k, _ in hat.asamalar(self.ayar)]
        self.assertEqual(kodlar[-2:], ["sorgu", "kapanis"])
        self.assertNotIn("sorgu", [k for k, _ in hat.asamalar(self.ayar, sonradan=True)])

    def test_hat_sorgu_once_tara_der_sonra_kapanis_komutu(self) -> None:
        self.hat_kur()
        self.assertIn("yh sorgula tara", hat.sorgu_listesi(self.ayar))
        sorgu_tara.calistir(self.ayar, self.harita())
        self.assertIn("aşama kapanabilir: yh bitti", hat.sorgu_listesi(self.ayar))

    def test_kritik_acikken_kapanis_engeli_ve_kos_dur(self) -> None:
        self.hat_kur()
        sorgu.yaz(self.ayar, {"bulgular": [kritik()], "motor": {}})
        self.assertIn("sorgu:", " ".join(hat.kapanis_ozeti(self.ayar).engeller))
        self.assertIn("kapanmaz", hat.sorgu_listesi(self.ayar))
        self.assertTrue(kos.sonraki(self.ayar).startswith("DUR sorgu: 1 KRİTİK"))

    def test_kritik_cevaplaninca_engel_kalkar(self) -> None:
        self.hat_kur()
        b = kritik()
        b["durum"] = "karar"
        sorgu.yaz(self.ayar, {"bulgular": [b]})
        self.assertEqual(sorgu.kritik_metni(self.ayar), "")
        self.assertFalse(kos.sonraki(self.ayar).startswith("DUR sorgu"))
        with self.assertRaises(YhHata):
            hat.kapanis_uygula(self.ayar)

    def test_esik_ve_taban(self) -> None:
        h = self.harita()
        sorgu.yaz(self.ayar, {"bulgular": [], "taban": {"bitmis": 0, "kilometre": []}})
        self.assertEqual(sorgu.oneri(self.ayar, h), "")  # eşik altı
        yaz = sorgu.oku(self.ayar)
        yaz["taban"]["bitmis"] = -sorgu.ESIK
        sorgu.yaz(self.ayar, yaz)
        self.assertIn("eşik", sorgu.oneri(self.ayar, h))
        sorgu.taban_yaz(self.ayar, h, yaz)
        sorgu.yaz(self.ayar, yaz)
        self.assertEqual(sorgu.oneri(self.ayar, h), "")

    def test_kilometre_tamam_onerisi(self) -> None:
        h = self.harita()
        sorgu.yaz(self.ayar, {"bulgular": [], "taban": {"bitmis": 10**6, "kilometre": []}})
        tam = sorgu._tam_kilometreler(self.ayar, h)
        self.assertEqual("kilometre" in sorgu.oneri(self.ayar, h), bool(tam))

    def test_kanca_oneriyi_tasir(self) -> None:
        sorgu.yaz(self.ayar, {"bulgular": [], "taban": {"bitmis": -sorgu.ESIK, "kilometre": []}})
        s = kanca.bitis({"cwd": str(self.kok)})
        self.assertIsNotNone(s)
        self.assertIn("yh sorgula tara", s["systemMessage"])  # type: ignore[index]
