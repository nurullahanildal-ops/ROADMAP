"""MOT-KOS-128a: Sürekli koşu — gece kipinde hazır iş yoksa çıkmaz, 5 dk bekleyip yeniden seçer."""

from __future__ import annotations

import subprocess
import time
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import esdongu, kos

HAZIR_YOK = "DUR sırada hazır madde yok (1 açık yaprak kapı arkasında)"
PLAN_BITTI = "DUR plan bitti"
KISI_SORU = "DUR kişi: 2 soru bekliyor · 1 madde atlandı"
SORGU = "DUR sorgu: kritik_soru henüz cevaplanmadı"
LIMIT_DUR = "DUR limit: five_hour >=99%"
BASKA_MAKINEDE = "DUR EKO-X başlatılamaz: MOT-Y başka makinede sahipli"


class SurekliBekerMiTest(unittest.TestCase):
    """_surekli_bekler_mi birim testleri."""

    def test_gece_hazir_yok_bekler(self) -> None:
        self.assertTrue(kos._surekli_bekler_mi(True, HAZIR_YOK))

    def test_gece_plan_bitti_bekler(self) -> None:
        self.assertTrue(kos._surekli_bekler_mi(True, PLAN_BITTI))

    def test_gece_kisi_soru_bekler(self) -> None:
        self.assertTrue(kos._surekli_bekler_mi(True, KISI_SORU))

    def test_gece_sorgu_bekler(self) -> None:
        self.assertTrue(kos._surekli_bekler_mi(True, SORGU))

    def test_gece_limit_cikar(self) -> None:
        self.assertFalse(kos._surekli_bekler_mi(True, LIMIT_DUR))

    def test_gece_baska_makinede_cikar(self) -> None:
        self.assertFalse(kos._surekli_bekler_mi(True, BASKA_MAKINEDE))

    def test_kos_kipinde_cikar(self) -> None:
        self.assertFalse(kos._surekli_bekler_mi(False, HAZIR_YOK))
        self.assertFalse(kos._surekli_bekler_mi(False, PLAN_BITTI))


class SurekliKosSirali(KasaTesti):
    """Sıralı (tekli) döngüde sürekli koşu."""

    def _sur(self, cevaplar: list[str], kip: str = "gece") -> tuple[str, list[float]]:
        kalan = list(cevaplar)
        uykular: list[float] = []

        def sonraki(*_a: object, **_k: object) -> str:
            return kalan.pop(0) if kalan else PLAN_BITTI

        with mock.patch.object(kos, "sonraki", side_effect=sonraki):
            son = kos._sur(self.ayar, calistir=lambda *a: (0, ""), azami=3,
                          uyku=uykular.append, dal_ac=False, kip=kip)
        return son, uykular

    def test_kos_kipinde_hemen_cikar(self) -> None:
        """Kos kipinde hazır madde yok → hemen çıkar, beklemez."""
        son, uykular = self._sur([HAZIR_YOK], kip="kos")
        self.assertTrue(son.startswith("DUR sırada hazır madde yok"))
        self.assertEqual(uykular, [])

    def test_gece_hazir_yok_bekler_dur_kisi_keser(self) -> None:
        """Gece kipinde hazır iş yoksa bekler; dur --kisi bekleyişi keser."""
        uykular: list[float] = []

        def kesen_uyku(sn: float) -> None:
            uykular.append(sn)
            kos.dur_iste(self.ayar, kisi=True)

        with mock.patch.object(kos, "sonraki", return_value=HAZIR_YOK):
            son = kos._sur(self.ayar, calistir=lambda *a: (0, ""), azami=3,
                          uyku=kesen_uyku, dal_ac=False, kip="gece")

        self.assertIn("dur isteği", son)
        self.assertGreater(len(uykular), 0)
        self.assertLessEqual(sum(uykular), kos.HAZIR_YOK_BEKLE_SN)

    def test_gece_plan_bitti_bekler_dur_kisi_keser(self) -> None:
        """Plan bitti → gece kipinde bekler; dur --kisi keser."""
        uykular: list[float] = []

        def kesen_uyku(sn: float) -> None:
            uykular.append(sn)
            kos.dur_iste(self.ayar, kisi=True)

        with mock.patch.object(kos, "sonraki", return_value=PLAN_BITTI):
            son = kos._sur(self.ayar, calistir=lambda *a: (0, ""), azami=3,
                          uyku=kesen_uyku, dal_ac=False, kip="gece")

        self.assertIn("dur isteği", son)
        self.assertGreater(len(uykular), 0)

    def test_gece_kisi_soru_bekler_dur_kisi_keser(self) -> None:
        """Kişi soru bekliyorsa → gece kipinde bekler; dur --kisi keser."""
        uykular: list[float] = []

        def kesen_uyku(sn: float) -> None:
            uykular.append(sn)
            kos.dur_iste(self.ayar, kisi=True)

        with mock.patch.object(kos, "sonraki", return_value=KISI_SORU):
            son = kos._sur(self.ayar, calistir=lambda *a: (0, ""), azami=3,
                          uyku=kesen_uyku, dal_ac=False, kip="gece")

        self.assertIn("dur isteği", son)
        self.assertGreater(len(uykular), 0)

    def test_gece_sorgu_bekler_dur_kisi_keser(self) -> None:
        """Sorgu bekleniyorsa → gece kipinde bekler; dur --kisi keser."""
        uykular: list[float] = []

        def kesen_uyku(sn: float) -> None:
            uykular.append(sn)
            kos.dur_iste(self.ayar, kisi=True)

        with mock.patch.object(kos, "sonraki", return_value=SORGU):
            son = kos._sur(self.ayar, calistir=lambda *a: (0, ""), azami=3,
                          uyku=kesen_uyku, dal_ac=False, kip="gece")

        self.assertIn("dur isteği", son)
        self.assertGreater(len(uykular), 0)


class SurekliKosParalel(KasaTesti):
    """Paralel döngüde (esdongu) sürekli koşu."""

    def setUp(self) -> None:
        super().setUp()
        kok = self.ayar.kok
        for argv in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
            subprocess.run(["git", "-C", str(kok), *argv], check=True)
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(kok), "add", "."], check=True)
        subprocess.run(["git", "-C", str(kok), "commit", "-q", "-m", "ilk"], check=True)
        self.ayar.ham.setdefault("kos", {})["paralel"] = 2

    def test_paralel_hazir_yok_bekler_dur_kisi_keser(self) -> None:
        """Paralel döngüde gece kipinde hazır iş yoksa bekler; dur --kisi keser."""
        uykular: list[float] = []

        def kesen_uyku(sn: float) -> None:
            uykular.append(sn)
            kos.dur_iste(self.ayar, kisi=True)

        with mock.patch.object(kos, "sonraki", return_value=HAZIR_YOK):
            son = esdongu.surdur(
                self.ayar, lambda *a: (0, ""), 3, kesen_uyku, time.time, True, False, True, lambda: False
            )

        self.assertIn("dur isteği", son)
        self.assertGreater(len(uykular), 0)

    def test_paralel_kos_kipinde_hemen_cikar(self) -> None:
        """Paralel döngüde kos kipinde (gece=False) beklemez."""
        uykular: list[float] = []

        with mock.patch.object(kos, "sonraki", return_value=HAZIR_YOK):
            son = esdongu.surdur(
                self.ayar, lambda *a: (0, ""), 3, uykular.append, time.time, False, False, False, lambda: False
            )

        self.assertTrue(son.startswith("DUR"))
        self.assertEqual(uykular, [])


if __name__ == "__main__":
    unittest.main()
