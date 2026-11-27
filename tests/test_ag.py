from __future__ import annotations

import io
import unittest
from contextlib import redirect_stderr
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ag, cli
from yolharitasi.ayar import yukle


class AgTesti(KasaTesti):
    def test_tablo_degistiren_ve_yerimi(self) -> None:
        self.assertIn("bitti", ag.DEGISTIREN)
        self.assertNotIn("devir", ag.DEGISTIREN)
        for olay in ("basla", "bitti", "iptal", "devir"):
            self.assertIn(ag.YERIMI, ag.tuketiciler(olay))
        self.assertEqual(ag.tuketiciler("bilinmeyen"), ())
        for ad in {t for ts in ag.OLAYLAR.values() for t in ts}:
            self.assertIn(ad, ag.TUKETICILER)

    def test_yay_tuketicileri_sirayla_calistirir(self) -> None:
        ayar = yukle(self.kok)
        cagri: list[str] = []
        sahte = {ag.GORUNUM: lambda a: cagri.append("g"), ag.YERIMI: lambda a: cagri.append("y")}
        with mock.patch.dict(ag.TUKETICILER, sahte):
            self.assertEqual(ag.yay(ayar, "bitti"), [])
        self.assertEqual(cagri, ["g", "y"])

    def test_salt_kip_hicbir_sey_calistirmaz(self) -> None:
        ayar = yukle(self.kok)
        sahte = mock.Mock()
        with mock.patch.dict(ag.TUKETICILER, {ag.GORUNUM: sahte, ag.YERIMI: sahte}):
            self.assertEqual(ag.yay(ayar, "bitti", salt=True), [])
        sahte.assert_not_called()

    def test_tuketici_hatasi_uyari_kalan_calisir(self) -> None:
        ayar = yukle(self.kok)
        kalan = mock.Mock()

        def bozuk(a: object) -> None:
            raise RuntimeError("patladı")

        with mock.patch.dict(ag.TUKETICILER, {ag.GORUNUM: bozuk, ag.YERIMI: kalan}):
            u = ag.yay(ayar, "bitti")
        self.assertEqual(len(u), 1)
        self.assertIn("gorunum", u[0])
        self.assertIn("patladı", u[0])
        kalan.assert_called_once()

    def test_cli_tuketici_hatasi_komutu_bozmaz(self) -> None:
        bozuk = mock.Mock(side_effect=RuntimeError("yok"))
        err = io.StringIO()
        with mock.patch.dict(ag.TUKETICILER, {ag.GORUNUM: bozuk, ag.YERIMI: mock.Mock()}), redirect_stderr(err):
            kod = cli.calistir(["--kok", str(self.kok), "basla"])
        self.assertEqual(kod, 0)
        self.assertIn("uyarı: gorunum yenilenemedi", err.getvalue())


if __name__ == "__main__":
    unittest.main()
