"""MOT-BEY-9b (F-0049): devir kartı, sohbetin özetten yeniden kurulduğunu `Kurtarma` satırında söyler."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import devir, olay


def satir(kart: str, bas: str) -> str:
    return next((s[len(bas) :].strip() for s in kart.splitlines() if s.startswith(bas)), "")


class DevirKurtarmaTesti(KasaTesti):
    def test_kurtarma_yoksa_satir_yok(self) -> None:
        self.assertNotIn("Kurtarma", devir.kart(self.ayar, yaz=False))

    def test_ara_kayitli_kurtarma(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kurtarma", id="be-ses-2", kod="BE-SES-2", ara="yol-haritasi/_durum/ara/x.md")
        k = devir.kart(self.ayar, yaz=False)
        self.assertEqual(
            satir(k, "Kurtarma"),
            "sohbet 1 kez özetlendi, yeniden kuruldu: BE-SES-2 işi ara kayıt yol-haritasi/_durum/ara/x.md",
        )

    def test_sayi_son_olay_ve_ozet(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kurtarma", id="be-ses-2", kod="BE-SES-2", ara="a.md")
        olay.yaz(self.ayar.durum_dizini, "kurtarma", id=None, kod=None, ara=None)
        self.assertEqual(
            satir(devir.kart(self.ayar, yaz=False), "Kurtarma"),
            "sohbet 2 kez özetlendi, yeniden kuruldu: süren iş yoktu; yalnız sohbet özeti",
        )

    def test_onceki_devirden_once_sayilmaz(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kurtarma", id="be-ses-2", kod="BE-SES-2", ara=None)
        devir.kart(self.ayar)  # devir olayı yazar: yeni oturum başlar
        self.assertNotIn("Kurtarma", devir.kart(self.ayar, yaz=False))
        olay.yaz(self.ayar.durum_dizini, "kurtarma", id="be-ses-2", kod="BE-SES-2", ara=None)
        self.assertEqual(
            satir(devir.kart(self.ayar, yaz=False), "Kurtarma"),
            "sohbet 1 kez özetlendi, yeniden kuruldu: BE-SES-2 işi yalnız sohbet özeti",
        )


if __name__ == "__main__":
    unittest.main()
