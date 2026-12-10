"""`[kos.makine.<ad>] yalniz`: makineye özel koşu kapsamı (kişi isteği 2026-12-07)."""

from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import operasyon, sira
from yolharitasi.harita import Harita


class KapsamMakineTesti(KasaTesti):
    def test_makine_tablosu_yoksa_git_sorulmaz(self) -> None:
        a = self.ayar  # özellik her çağrıda diskten okur
        a.ham["kos"] = {"yalniz": ["BE"]}
        with mock.patch.object(sira, "_makine_ad", side_effect=AssertionError("git sorulmamalı")):
            self.assertEqual(sira.kapsam(Harita.yukle(a)), ["BE"])

    def test_makineye_ozel_kapsam_ortaginin_yerine_gecer(self) -> None:
        a = self.ayar  # özellik her çağrıda diskten okur
        a.ham["kos"] = {"yalniz": ["EKO"], "makine": {"laptop": {"yalniz": ["EKO", "mot"]}}}
        with mock.patch.object(sira, "_makine_ad", return_value="laptop"):
            self.assertEqual(sira.kapsam(Harita.yukle(a)), ["EKO", "MOT"])
        with mock.patch.object(sira, "_makine_ad", return_value="ana"):
            self.assertEqual(sira.kapsam(Harita.yukle(a)), ["EKO"])

    def test_bos_makine_kapsami_butun_proje(self) -> None:
        a = self.ayar  # özellik her çağrıda diskten okur
        a.ham["kos"] = {"yalniz": ["EKO"], "makine": {"laptop": {"yalniz": []}}}
        with mock.patch.object(sira, "_makine_ad", return_value="laptop"):
            self.assertEqual(sira.kapsam(Harita.yukle(a)), [])

    def test_kuyruk_gorunumu_dal_yazilmamis_makinede_genel_kapsami_kullanir(self) -> None:
        a = self.ayar  # özellik her çağrıda diskten okur
        a.ham["kos"] = {"yalniz": "eko", "makine": {"ana": {"bosta_hepsi": True}, "laptop": {"yalniz": ["MOT"]},
                                                    "bos": {"yalniz": []}}}
        k = operasyon._makine_kapsami(mock.Mock(ham=a.ham))
        self.assertEqual(k, {"ana": ["EKO"], "laptop": ["MOT"], "bos": []})
        self.assertEqual(operasyon._alabilir("MOT-KOS-1", k), ["laptop", "bos"])
