"""MOT-VRM-22: bitmiş tam takım geç okununca zaman aşımı sayılmaz; süre günlüğün son yazılma anından."""

import json
import os
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, olay

BASLANGIC = 1_000_000.0
GEC = BASLANGIC + 10 * kos.TAM_TAKIM_SURE


class GecOkumaTesti(KasaTesti):
    def denetle(self, cikti: str, canli: bool) -> dict:
        gunluk = self.kok / "parca.log"
        gunluk.write_text(cikti, encoding="utf-8")
        os.utime(gunluk, (BASLANGIC + 120, BASLANGIC + 120))
        kayit = kos._tam_takim_kaydi(self.ayar)
        kayit.parent.mkdir(parents=True, exist_ok=True)
        veri = {"baslangic": BASLANGIC, "sha": "abc", "parcalar": [{"pid": 4242, "gunluk": str(gunluk)}]}
        kayit.write_text(json.dumps(veri), encoding="utf-8")
        # kopya silme ve süreç öldürme gerçek sisteme dokunmasın
        with mock.patch("yolharitasi.koruma._git"), mock.patch.object(kos, "gecici_sil"), \
                mock.patch.object(kos.subprocess, "run"), mock.patch.object(kos.os, "kill"):
            kos.tam_takim_denetle(self.ayar, saat=lambda: GEC, canli=lambda _p: canli)
        return [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_tam_takim"][-1]

    def test_olu_surec_gecti(self) -> None:
        s = self.denetle("Ran 3 tests in 1.0s\n\nOK\n", canli=False)
        self.assertEqual((s["sonuc"], s["sure"]), ("geçti", 120))

    def test_olu_surec_kirik(self) -> None:
        s = self.denetle("Ran 3 tests in 1.0s\n\nFAILED (failures=1)\n", canli=False)
        self.assertEqual((s["sonuc"], s["sure"]), ("kırık", 120))

    def test_oldurulen_kosu_kesildi_kirik_degil(self) -> None:
        """2026-12-08: oturum kapanınca test süreçleri 0x40010004 ile öldü, yarım koşu "kırık 422" kaydedildi."""
        cikti = (
            "Ran 5 tests in 1.0s\n\nOK\n"
            "\nERROR: tests.test_kos (sonuçsuz, çıkış 1073807364)\nFAILED (errors=1)\n"
        )
        s = self.denetle(cikti, canli=False)
        self.assertEqual(s["sonuc"], "kesildi")
        self.assertFalse(any(o.get("olay") == "sorun" for o in olay.oku(self.ayar.durum_dizini)))
        s2 = self.denetle(cikti.replace("1073807364", "3"), canli=False)
        self.assertEqual(s2["sonuc"], "kırık", "çökme (öldürülme değil) yine kırık")

    def test_canli_surec_zaman_asimi(self) -> None:
        s = self.denetle("sürüyor\n", canli=True)
        self.assertEqual((s["sonuc"], s["sure"]), ("zaman aşımı", round(GEC - BASLANGIC)))


if __name__ == "__main__":
    unittest.main()
