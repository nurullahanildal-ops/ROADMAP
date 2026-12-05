"""MOT-KOS-116: koşu nasıl biterse bitsin CANLI.md'de "Şimdi yürüyen" kalmaz."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos


class CanliNotuKapanisTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.kimlik = islem.ekle(self.ayar, "BE-KOS", "Bir", alanlar={"kabul": "çıktı doğru"})
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def md(self) -> str:
        return kos.adim_notu_yolu(self.ayar).read_text(encoding="utf-8")

    def ac(self) -> None:
        kos.canli_madde(self.ayar, self.harita().madde(self.kimlik), "sonnet", "medium", "bu sohbet")
        self.assertIn("Şimdi yürüyen", self.md())

    def test_sohbette_bitti_kaydetsiz_notu_kapatir(self) -> None:
        islem.basla(self.ayar, self.kimlik)
        self.ac()
        islem.bitti(self.ayar, self.kimlik, "test 1/1")
        self.assertRegex(self.md(), r"^# Son yürüyen: \S+ — bitti \d\d:\d\d:\d\d \(madde kapandı\)")

    def test_surucu_yasarken_bitti_notu_acik_birakir(self) -> None:
        islem.basla(self.ayar, self.kimlik)
        kos.canli_surucu(self.ayar, os.getpid())
        self.ac()
        islem.bitti(self.ayar, self.kimlik, "test 1/1")
        self.assertIn("Şimdi yürüyen", self.md())

    def test_sohbet_kosusu_dur_ile_bitince_kapanir(self) -> None:
        self.ac()
        islem.basla(self.ayar, self.kimlik)
        islem.bitti(self.ayar, self.kimlik, "test 1/1")
        kos._adim_notu_ac(self.ayar, self.harita().madde(self.kimlik), "sonnet", "yer", 100.0)  # bayat not
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith("DUR"), p)
        self.assertNotIn("Şimdi yürüyen", self.md())

    def test_yalniz_bakis_notu_degistirmez(self) -> None:
        islem.basla(self.ayar, self.kimlik)
        islem.bitti(self.ayar, self.kimlik, "test 1/1")
        kos._adim_notu_ac(self.ayar, self.harita().madde(self.kimlik), "sonnet", "yer", 100.0)
        self.assertTrue(kos.sonraki(self.ayar, baslat=False).startswith("DUR"))
        self.assertIn("Şimdi yürüyen", self.md())

    def test_surucu_hatayla_cikinca_kapanir(self) -> None:
        def patla(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            raise RuntimeError("işçi patladı")

        with self.assertRaises(RuntimeError):
            kos.sur(self.ayar, calistir=patla, kip="kos", dal_ac=False)
        self.assertIn("sürücü hatayla durdu: RuntimeError", self.md().splitlines()[0])
        self.assertNotIn("Şimdi yürüyen", self.md())
        self.assertFalse(kos.canli_yolu(self.ayar).exists())


if __name__ == "__main__":
    unittest.main()
