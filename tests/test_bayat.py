"""MOT-AG-1e: kos durum son çıkışı, devir kartı ve SIMDI kaynağın güncel hâline bakar; kapanan maddeden bayat çıkış kalmaz."""

from __future__ import annotations

import io
import os
import shutil
import tempfile
from contextlib import redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, devir, islem, kos, olay


class BayatDurumTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-BYT", "Bayat", "BE")
        self.bir = islem.ekle(self.ayar, "BE-BYT", "Birinci iş")
        self.iki = islem.ekle(self.ayar, "BE-BYT", "İkinci iş", bagimli=[self.bir])
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def _cli(self, *arg: str) -> str:
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            self.assertEqual(cli.calistir(["--kok", str(self.kok), *arg]), 0)
        return cikti.getvalue()

    def _kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

    def test_son_cikis_kapanan_maddeyi_anmaz(self) -> None:
        kod = self._kod(self.bir)
        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden=f"DUR {kod}: 3 deneme kapanmadı (yh sorunlar)")
        self.assertIn(kod, kos.durum_metni(self.ayar), "madde açıkken çıkış görünür")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        metin = kos.durum_metni(self.ayar)
        self.assertNotIn("son çıkış", metin, metin)
        self.assertEqual(kos.son_cikis(self.ayar), "")

    def test_son_cikis_plan_bitti_yeni_is_gelince_duser(self) -> None:
        islem.bitti(self.ayar, self.bir, "test 1/1")
        islem.bitti(self.ayar, self.iki, "test 1/1")
        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden="DUR plan bitti")
        self.assertIn("son çıkış: DUR plan bitti", kos.durum_metni(self.ayar))
        islem.ekle(self.ayar, "BE-BYT", "Sonradan gelen")
        self.assertEqual(kos.son_cikis(self.ayar), "")

    def test_son_cikis_baska_neden_korunur(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden="DUR azami tur doldu")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        self.assertEqual(kos.son_cikis(self.ayar), "DUR azami tur doldu")

    def test_devir_karti_ve_simdi_guncel(self) -> None:
        kod1, kod2 = self._kod(self.bir), self._kod(self.iki)
        self._cli("bitti", kod1, "--kanit", "test 1/1")
        simdi = (self.ayar.harita / "SIMDI.md").read_text(encoding="utf-8")
        self.assertIn(f"|{kod2}]]**", simdi)
        self.assertNotIn(f"|{kod1}]]**", simdi)
        kart = devir.kart(self.ayar, baglam=10, yaz=False)
        self.assertIn(kod1, kart, "biten madde kartta")
        self.assertIn(kod2, kart, "sıradaki madde kartta")
