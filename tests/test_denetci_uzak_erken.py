"""MOT-KOS-121: uzak yuvada iş yürürken sağlık turu aralığı kısalır; yerelde ve tur kapalıyken değişmez."""

from __future__ import annotations

import threading
import unittest
from typing import Any
from unittest import mock

from tests.test_esdongu_71c import EsDonguTesti
from yolharitasi import esdongu, kos, uzak_yuva
from yolharitasi.ayar import Ayar
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")


class AralikTesti(unittest.TestCase):
    def dongu(self, kos_ayar: dict[str, object], uzakta: bool, simdi: float = 1000.0) -> esdongu.Dongu:
        ayar = mock.Mock(ham={"kos": kos_ayar})
        d = esdongu.Dongu.__new__(esdongu.Dongu)
        d.ayar = ayar
        d.saglik = lambda a, c: None
        d.saglik_aralik = esdongu._saglik_araligi(ayar)
        d.uzak_aralik = esdongu._uzak_saglik_araligi(ayar)
        d.saglik_son = None
        d.saat = lambda: simdi
        d.calisan = {mock.Mock(): mock.Mock(makine=M if uzakta else None)}
        return d

    def test_uzak_is_yururken_kisa_yerelde_uzun(self) -> None:
        self.assertEqual(self.dongu({}, True)._bekleme(), esdongu.UZAK_SAGLIK_SN)
        self.assertEqual(self.dongu({}, False)._bekleme(), esdongu.SAGLIK_SN)
        self.assertLess(esdongu.UZAK_SAGLIK_SN, esdongu.SAGLIK_SN)

    def test_ayar_uzatmaz_sifir_kisaltmayi_kapatir(self) -> None:
        self.assertEqual(self.dongu({"uzak_saglik_sn": 20}, True)._bekleme(), 20)
        self.assertEqual(self.dongu({"saglik_sn": 10}, True)._bekleme(), 10)
        self.assertEqual(self.dongu({"uzak_saglik_sn": 0}, True)._bekleme(), esdongu.SAGLIK_SN)
        self.assertEqual(self.dongu({"uzak_saglik_sn": "bozuk"}, True)._bekleme(), esdongu.UZAK_SAGLIK_SN)

    def test_tur_kapaliyken_uzak_da_acmaz(self) -> None:
        self.assertIsNone(self.dongu({"saglik_sn": 0}, True)._bekleme())

    def test_tur_uzak_aralikla_dolar(self) -> None:
        for uzakta, beklenen in ((True, 1), (False, 0)):
            d = self.dongu({}, uzakta)
            cagri: list[int] = []
            d.saglik = lambda a, c, kayit=cagri: kayit.append(1)
            d.saglik_son = 1000.0 - esdongu.UZAK_SAGLIK_SN
            d._saglik_turu()
            self.assertEqual(len(cagri), beklenen, uzakta)

    def test_bekleme_son_turdan_kalan_sure(self) -> None:
        """Arada biten iş döngüyü uyandırırsa sonraki tur tam aralık daha ertelenmez."""
        d = self.dongu({}, True)
        d.saglik_son = 1000.0 - esdongu.UZAK_SAGLIK_SN + 5
        self.assertEqual(d._bekleme(), 5)


class UzakDonguTesti(EsDonguTesti):
    """Sürücü döngüsü: uzak yuvadaki iş sürerken tur kısa aralıkla koşar."""

    test_iki_yuva_ayni_anda_cakisan_beklemede = None  # type: ignore[assignment]
    test_birlesim_cakismasi_seri_yeniden_dener = None  # type: ignore[assignment]
    test_paralel_1_eski_yol = None  # type: ignore[assignment]

    def test_uzak_is_surerken_tur_kisa_aralikla(self) -> None:
        self.a.ham["kos"]["saglik_sn"] = 300
        self.a.ham["kos"]["uzak_saglik_sn"] = 0.05
        x = self.ekle("motor/zz_a.py")
        kx = self.harita().madde(x).kod
        goruldu = threading.Event()

        def tur(a: Ayar, canli: set[str]) -> object:
            if kx in canli:
                goruldu.set()
            return []

        def uzakta(*_: Any) -> tuple[int, str]:
            if not goruldu.wait(30):  # 300 sn'lik aralıkta bu sürede tur gelmez
                raise AssertionError("uzak iş sürerken sağlık turu koşmadı")
            raise uzak_yuva.UzakHazirDegil("sınama: iş yerelde yürüsün")

        with (
            mock.patch.object(uzak_yuva, "dagit", return_value={1: M, 2: M}),
            mock.patch.object(uzak_yuva, "calistir", uzakta),
            mock.patch.object(esdongu, "_saglik", tur),
        ):
            son = self.calistir()
        self.assertTrue(goruldu.is_set(), (son, kos.durum_metni(self.a)))
        self.assertEqual(self.harita().madde(x).kutu, "x", son)


del EsDonguTesti  # taban sınıfın testleri bu dosyada yeniden koşmasın

if __name__ == "__main__":
    unittest.main()
