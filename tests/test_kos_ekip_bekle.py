"""Gece koşusu öbür makineyi bekler (kişi isteği 2026-12-06): iki makine aynı zinciri dönüşümlü sürer."""

from __future__ import annotations

import subprocess
import time
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import esdongu, kos

SAHIPLI = "DUR EKO-KSF-1a başlatılamaz: MOT-EKP-5a ile aynı dosya (cli.py), MOT-EKP-5a başka makinede sahipli (laptop)"


class EkipBekleTest(KasaTesti):
    def test_sahipli_beklenir_digerleri_beklenmez(self) -> None:
        self.assertTrue(kos.ekip_bekler_mi(self.ayar, SAHIPLI))
        self.assertFalse(kos.ekip_bekler_mi(self.ayar, "DUR plan bitti"))
        self.assertFalse(kos.ekip_bekler_mi(self.ayar, "DUR kişi: 2 soru bekliyor"))
        # ekip kipi kapalı: hazır iş yoksa beklemek için neden yok
        self.assertFalse(kos.ekip_bekler_mi(self.ayar, "DUR sırada hazır madde yok (3 açık yaprak)"))

    def _sur(self, cevaplar: list[str], kip: str) -> tuple[str, list[float]]:
        kalan = list(cevaplar)
        uykular: list[float] = []

        def sonraki(*_a: object, **_k: object) -> str:
            return kalan.pop(0) if kalan else "DUR plan bitti"

        with mock.patch.object(kos, "sonraki", side_effect=sonraki):
            son = kos._sur(self.ayar, calistir=lambda *a: (0, ""), azami=3, uyku=uykular.append, dal_ac=False, kip=kip)
        return son, uykular

    def test_gece_kipi_sahiplide_bekler_sonra_surer(self) -> None:
        son, uykular = self._sur([SAHIPLI, SAHIPLI], "gece")
        self.assertEqual(son, "DUR plan bitti")
        self.assertEqual(uykular, [kos.EKIP_BEKLE_SN, kos.EKIP_BEKLE_SN])

    def test_kos_kipi_beklemez(self) -> None:
        son, uykular = self._sur([SAHIPLI], "kos")
        self.assertEqual(son, SAHIPLI)
        self.assertEqual(uykular, [])

    def test_dal_birlesince_uyumaz(self) -> None:
        uykular: list[float] = []
        with mock.patch("yolharitasi.ekip_kos.oto_al", return_value=["ekip al: yh/laptop/x → main birleşti (1 commit)"]):
            kos.ekip_bekle(self.ayar, SAHIPLI, uykular.append)
        self.assertEqual(uykular, [])
        with mock.patch("yolharitasi.ekip_kos.oto_al", side_effect=RuntimeError("ağ yok")):
            kos.ekip_bekle(self.ayar, SAHIPLI, uykular.append)  # oto al hatası bekleyişi bozmaz
        self.assertEqual(uykular, [kos.EKIP_BEKLE_SN])

    def test_bekleyis_nedeni_canliya_yazilir_ana_dal_gelince_uyumaz(self) -> None:
        uykular: list[float] = []
        with (
            mock.patch.object(kos, "_surucu_mu", return_value=True),
            mock.patch("yolharitasi.ekip_kos.oto_al", return_value=[]),
            mock.patch("yolharitasi.ekip_kos.bosta_esitle", return_value=False),
        ):
            kos.ekip_bekle(self.ayar, "DUR sırada hazır madde yok (11 açık yaprak)", uykular.append)
        self.assertEqual(kos.canli_oku(self.ayar).get("bekliyor"), "sırada hazır madde yok (11 açık yaprak)")
        self.assertEqual(uykular, [kos.EKIP_BEKLE_SN])
        with (
            mock.patch("yolharitasi.ekip_kos.oto_al", return_value=[]),
            mock.patch("yolharitasi.ekip_kos.bosta_esitle", return_value=True),
        ):
            kos.ekip_bekle(self.ayar, SAHIPLI, uykular.append)
        self.assertEqual(uykular, [kos.EKIP_BEKLE_SN], "uzak ana dal geldi: beklemeden yeniden seçer")

    def test_bekleme_tavani(self) -> None:
        with mock.patch.object(kos, "EKIP_BEKLE_AZAMI_SN", 2 * kos.EKIP_BEKLE_SN):
            son, uykular = self._sur([SAHIPLI] * 5, "gece")
        self.assertEqual(son, SAHIPLI)
        self.assertEqual(len(uykular), 2)

    def test_bekleyiste_motor_degisince_yeniden_baslar(self) -> None:
        """2026-12-10: madde alamayan sürücü motor değişikliğini görmüyor, eski kodla saatlerce ekip dalı sınıyordu."""
        izler = iter(["eski"])
        uykular: list[float] = []
        with (
            mock.patch.object(kos, "sonraki", return_value=SAHIPLI),
            mock.patch.object(kos, "devret", return_value="sürücü başladı") as devret,
        ):
            son = kos._sur(
                self.ayar, calistir=lambda *a: (0, ""), azami=3, uyku=uykular.append, dal_ac=False, kip="gece",
                iz=lambda: next(izler, "yeni"),
            )
        self.assertTrue(son.startswith("YENİDEN "), son)
        self.assertEqual(devret.call_args.kwargs["azami"], 3)
        self.assertEqual(uykular, [], "motor değişti: uyumadan yeniden başlar")


class EsDonguEkipBekleTest(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kok = self.ayar.kok
        for argv in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
            subprocess.run(["git", "-C", str(kok), *argv], check=True)
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(kok), "add", "."], check=True)
        subprocess.run(["git", "-C", str(kok), "commit", "-q", "-m", "ilk"], check=True)
        self.ayar.ham.setdefault("kos", {})["paralel"] = 2

    def test_paralel_dongu_de_bekler(self) -> None:
        kalan = [SAHIPLI]
        uykular: list[float] = []

        def sonraki(*_a: object, **_k: object) -> str:
            return kalan.pop(0) if kalan else "DUR plan bitti"

        with mock.patch.object(kos, "sonraki", side_effect=sonraki):
            son = esdongu.surdur(
                self.ayar, lambda *a: (0, ""), 3, uykular.append, time.time, True, False, True, lambda: False
            )
        self.assertEqual(son, "DUR plan bitti")
        self.assertEqual(uykular.count(kos.EKIP_BEKLE_SN), 1)

    def test_paralel_bekleyiste_motor_degisince_cikar(self) -> None:
        izler = iter(["eski"])
        with (
            mock.patch.object(kos, "sonraki", return_value=SAHIPLI),
            mock.patch.object(kos, "kod_izi", side_effect=lambda *a: next(izler, "yeni")),
        ):
            son = esdongu.surdur(
                self.ayar, lambda *a: (0, ""), 3, lambda _s: None, time.time, True, False, True, lambda: False
            )
        self.assertEqual(son, esdongu.MOTOR_DEGISTI)
        self.assertTrue(any(a in son for a in kos._BEKCI_YENIDEN), "bekçi yeni kodla diriltir")


if __name__ == "__main__":
    unittest.main()
