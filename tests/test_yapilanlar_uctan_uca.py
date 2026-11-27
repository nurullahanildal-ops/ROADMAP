"""Uçtan uca yapılanlar (MOT-GOR-4e): örnek kasada koşu olayları, iki komut, iki not güncel, sade blok korunur, dogrula temiz."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cizim, olay, yapilanlar
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula


class YapilanlarUcTanUcaTesti(KasaTesti):
    def _cli(self, *argv: str) -> tuple[int, str]:
        o = io.StringIO()
        with (
            mock.patch.object(cizim, "obsidian_ac"),
            contextlib.redirect_stdout(o),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            kod = main(["--kok", str(self.kok), "yapilanlar", *argv])
        return kod, o.getvalue()

    def test_iki_komut_iki_not(self) -> None:
        d = self.ayar.durum_dizini
        olay.yaz(d, "bitti", id="be-ses-1", kanit="eski koşu kanıtı")
        olay.yaz(d, "kos_sur_basla")
        olay.yaz(d, "bitti", id="ui-ajn-1a", kanit="test 4/4")
        olay.yaz(d, "iptal", id="be-ses-4", neden="gerek yok")

        kod, cikti = self._cli()
        self.assertEqual(kod, 0)
        self.assertLessEqual(len(cikti.split("harita")[0].strip().splitlines()), 10)
        kod, _ = self._cli("--tum")
        self.assertEqual(kod, 0)

        son = yapilanlar.not_yolu(self.ayar, False)
        tum = yapilanlar.not_yolu(self.ayar, True)
        self.assertNotEqual(son, tum)
        ms, mt = son.read_text(encoding="utf-8"), tum.read_text(encoding="utf-8")
        self.assertIn("UI-AJN-1a", ms)
        self.assertNotIn("BE-SES-1", ms)  # son koşu yalnız kendi aralığı
        self.assertIn("UI-AJN-1a", mt)
        self.assertIn("BE-SES-1", mt)  # tüm: baştan beri

        # ajan sade bloğu yazar; koşu sürer, komutlar yeniden çalışır
        for yol, met in ((son, ms), (tum, mt)):
            yol.write_text(met.replace(yapilanlar.SADE_BOS, "Ajanın sade anlatımı."), encoding="utf-8", newline="\n")
        olay.yaz(d, "bitti", id="ui-ajn-1b", kanit="yeni kanıt")
        self._cli()
        self._cli("--tum")
        for yol in (son, tum):
            met = yol.read_text(encoding="utf-8")
            self.assertIn("Ajanın sade anlatımı.", met)
            self.assertIn("UI-AJN-1b", met)
            self.assertIn("yeni kanıt", met)
            self.assertEqual(met.count(yapilanlar.OLGU_BAS), 1)

        self.assertEqual(self._cli("--denetle")[0], 0)
        self.assertEqual(self._cli("--tum", "--denetle")[0], 0)
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])


if __name__ == "__main__":
    unittest.main()
