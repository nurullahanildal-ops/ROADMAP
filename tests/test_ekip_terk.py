"""Öteki makinenin bıraktığı iş ve takılan sürücü koşuyu bekletmez; `--zorla` istenmez (kişi isteği 2026-12-07)."""

from __future__ import annotations

import time
import unittest
from dataclasses import replace
from datetime import datetime
from unittest import mock

from tests.ornek import KasaTesti
from tests.test_ekip_kos import EkipKurulum, git, paket_kodu
from yolharitasi import ekip, ekip_kos, ekip_terk, ekip_uzak, kos, olay, sahiplik
from yolharitasi.harita import Harita

DK = 60.0


class EkipTerkTesti(EkipKurulum):
    """`ana` maddeyi tutar, `laptop` bakar. Zaman ileri sarılarak sınanır."""

    def nabiz(self, kosu: bool) -> None:
        sha = ekip_uzak._commit(self.kok, {"kosu": kosu, "makine": "ana", "zaman": ekip_uzak._zaman()})
        git(self.kok, "push", "--quiet", "--force", "origin", f"{sha}:{ekip_uzak.NABIZ}ana")

    def terk(self, dk: float) -> str:
        git(self.laptop, "fetch", "--quiet", "origin")
        return ekip_terk.isaretle(self.lap, ekip.liste(self.laptop), lambda: time.time() + dk * DK)[0].terk

    def test_kosu_yoksa_once_alan_sonra_madde(self) -> None:
        ekip.al(self.kok, "be-ses-2", "main")
        self.nabiz(False)
        self.assertEqual([self.terk(dk) for dk in (5, 31, 121)], ["", "alan", "madde"])

    def test_kosu_varsa_dokunulmaz_susunca_birakilmis_sayilir(self) -> None:
        ekip.al(self.kok, "be-ses-2", "main")
        self.nabiz(True)
        self.assertEqual([self.terk(dk) for dk in (45, 61)], ["", "alan"])

    def test_nabiz_yoksa_yalniz_24_saat(self) -> None:
        ekip.al(self.kok, "be-ses-2", "main")
        self.assertEqual([self.terk(dk) for dk in (600, 25 * 60)], ["", "madde"])

    def test_birlesmemis_dal_hic_acilmaz(self) -> None:
        ekip.al(self.kok, "be-ses-2", "yh/ana/be-ses-2")
        self.nabiz(False)
        git(self.kok, "switch", "--quiet", "-c", "yh/ana/be-ses-2")
        git(self.kok, "commit", "--quiet", "--allow-empty", "-m", "iş")
        git(self.kok, "push", "--quiet", "origin", "yh/ana/be-ses-2")
        self.assertEqual([self.terk(dk) for dk in (121, 25 * 60)], ["", ""])

    def test_alan_engeli_kalkar_madde_kapali_kalir(self) -> None:
        s = ekip.al(self.kok, "be-ses-2", "main")
        h = Harita.yukle(self.lap)

        def engel(id_: str, terk: str) -> str | None:
            return sahiplik._uzak_engel(self.lap, h, h.madde(id_), [replace(s, terk=terk)], False, None, time.time, False)

        self.assertIn("aynı alan", engel("be-ses-3", "") or "")
        self.assertIsNone(engel("be-ses-3", "alan"))
        self.assertIn("başka makinede sahipli", engel("be-ses-2", "alan") or "")
        self.assertIsNone(engel("be-ses-2", "madde"))

    def test_kosu_birakilan_maddeyi_devralir(self) -> None:
        kod = paket_kodu(kos.sonraki(self.ayar))
        self.nabiz(False)
        with mock.patch.object(ekip_terk, "ALAN_SN", -1), mock.patch.object(ekip_terk, "MADDE_SN", -1):
            self.assertEqual(paket_kodu(kos.sonraki(self.lap)), kod)
        self.assertEqual({s.id: s.makine for s in ekip.liste(self.kok)}, {kod.lower(): "laptop"})
        self.assertTrue(any(o.get("olay") == "ekip_terk" and o.get("devralindi") for o in olay.oku(self.lap.durum_dizini)))

    def test_sahibi_tazelediyse_ustune_yazilmaz(self) -> None:
        eski = replace(ekip.al(self.kok, "be-ses-2", "main"), terk="madde")
        ekip.devral(self.kok, "be-ses-2")
        with self.assertRaises(ekip.SahipVar):
            ekip_kos.sahiplen(self.lap, "be-ses-2", [eski])
        self.assertEqual(ekip.liste(self.kok)[0].makine, "ana")


class TakiliSurucuTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.yasayan = {41}
        self.olen: list[int] = []
        olay.yaz(self.ayar.durum_dizini, "kos_devret", pid=41, azami=5, kip="gece")
        self.basladi = datetime.fromisoformat(str(olay.oku(self.ayar.durum_dizini)[-1]["zaman"])).timestamp()

    def oldur(self, pid: int) -> None:
        self.olen.append(pid)
        self.yasayan.discard(pid)

    def devret(self, dogum: float | None) -> str:
        return kos.devret(self.ayar, baslat=lambda k, g: 42, canli=self.yasayan.__contains__,
                          dogum=lambda pid: dogum, oldur=self.oldur)

    def hal(self, sn: float) -> str:
        kayit = {"pid": 41, "zaman": datetime.fromtimestamp(self.basladi).astimezone().isoformat()}
        return kos.takili(self.ayar, kayit, lambda: self.basladi + sn, lambda pid: self.basladi)

    def test_takilan_kapatilir_yenisi_baslar(self) -> None:
        with mock.patch.object(kos, "TAKILI_PAY_SN", -10**6):
            self.assertIn("DEVREDİLDİ pid 42", self.devret(self.basladi))
        self.assertEqual(self.olen, [41])

    def test_calisan_ve_kimligi_bilinmeyen_surec_kapatilmaz(self) -> None:
        self.assertTrue(self.devret(self.basladi).startswith("ZATEN SÜRÜYOR pid 41"))
        with mock.patch.object(kos, "TAKILI_PAY_SN", -10**6):
            self.assertTrue(self.devret(None).startswith("ZATEN SÜRÜYOR pid 41"))
        self.assertEqual(self.olen, [])

    def test_pid_baska_surecinse_oldurmeden_baslar(self) -> None:
        self.assertIn("DEVREDİLDİ pid 42", self.devret(self.basladi + 9000))
        self.assertEqual(self.olen, [])

    def test_limit_ve_ekip_beklemesi_takilma_degil(self) -> None:
        self.assertEqual(self.hal(6000), "takildi")
        kos._canli_kaydet(self.ayar, {"asama": {"ad": "limit", "bitis": self.basladi + 18000}}, self.basladi)
        self.assertEqual([self.hal(18000), self.hal(18000 + 6000)], ["", "takildi"])
        kos._canli_kaydet(self.ayar, {}, self.basladi + 5000)
        self.assertEqual(self.hal(6000), "")
        with mock.patch("yolharitasi.duraklat.duraklatildi_mi", return_value=True):
            self.assertEqual(self.hal(10**6), "")

    def test_bekleme_nedeni_yazilir(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kos_ekip_bekle", neden="DUR X başka makinede sahipli", sn=300)
        self.assertIn("bekliyor: X başka makinede sahipli", self.devret(self.basladi))


if __name__ == "__main__":
    unittest.main()
