"""MOT-KOS-75c: limit duyarlı tavan. 5 saat eşiği geçince tavan 1; haftalık hız bütçenin önündeyse tavan bir iner;
pencere sıfırlanınca tavan geri gelir."""

from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, yuva

SAAT = 3600.0
T0 = 1_000_000_000.0


class LimitTavanTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.a = self.ayar  # ayar özelliği her çağrıda yeniden okur: tek örnek tut
        self.a.ham.setdefault("kos", {})["paralel"] = "oto"
        self.p = mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(True, "geçti"))
        self.p.start()
        self.addCleanup(self.p.stop)

    def _yaz(
        self, bes: float | None, hafta: float | None, bes_kalan: float = 2 * SAAT, hafta_kalan: float = 84 * SAAT
    ) -> None:
        lim: dict[str, dict[str, float | None]] = {}
        if bes is not None:
            lim["five_hour"] = {"utilization": bes, "resetsAt": T0 + bes_kalan}
        if hafta is not None:
            lim["seven_day"] = {"utilization": hafta, "resetsAt": T0 + hafta_kalan}
        kos.limit_yaz(self.a, lim, T0, kos.hesap_etiketi())

    def _n(self, simdi: float = T0) -> tuple[int, str]:
        with mock.patch("yolharitasi.yuva.time.time", return_value=simdi):
            return yuva.genislik_neden(self.a)

    def test_bilgi_yoksa_tavan_aynen(self) -> None:
        self.assertEqual(self._n()[0], yuva.OTO_TAVAN)

    def test_bes_saat_esigi(self) -> None:
        self._yaz(79, 10)
        self.assertEqual(self._n()[0], 3)
        self._yaz(80, 10)
        n, neden = self._n()
        self.assertEqual(n, 1)
        self.assertIn("5 saat", neden)
        # pencere sıfırlanınca geri
        self.assertEqual(self._n(T0 + 2 * SAAT + 1)[0], 3)

    def test_esik_ayari(self) -> None:
        self.a.ham["kos"]["tavan_esigi"] = 50
        self._yaz(60, 10)
        self.assertEqual(self._n()[0], 1)

    def test_haftalik_hiz(self) -> None:
        # yarı hafta geçti: %50 tam çizgide, tavan aynen; %60 önde, tavan bir iner
        self._yaz(10, 50)
        self.assertEqual(self._n()[0], 3)
        self._yaz(10, 60)
        n, neden = self._n()
        self.assertEqual(n, 2)
        self.assertIn("hafta", neden)
        # haftalık sıfırlanınca geri
        self.assertEqual(self._n(T0 + 3.5 * 24 * SAAT + 1)[0], 3)

    def test_tavan_birde_kalir(self) -> None:
        self.a.ham["kos"]["tavan"] = 1
        self._yaz(95, 99)
        self.assertEqual(self._n()[0], 1)

    def test_acik_sayi_etkilenmez(self) -> None:
        self.a.ham["kos"]["paralel"] = 3
        self._yaz(95, 99)
        self.assertEqual(self._n()[0], 3)
