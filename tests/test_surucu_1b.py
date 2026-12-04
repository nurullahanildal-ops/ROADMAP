from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, kutu, surucu
from yolharitasi.hata import YhHata

SORU = {"soru": "Site kimin için?", "secenekler": ["Müşteri", "Ekip"], "oneri": "Müşteri"}


class SurucuSurdurTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        # soru kutusu süreç boyunca ortak (YH_EV): başka testlerin bekleyen soruları sayıma karışmasın
        ev = tempfile.TemporaryDirectory(prefix="yh-ev-")
        self.addCleanup(ev.cleanup)
        ortam = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        ortam.start()
        self.addCleanup(ortam.stop)

    def _baslat(self, sorular: list[dict[str, object]] | None = None) -> str:
        kimlik = surucu.baslat(self.ayar, "site yap")["kimlik"]
        if sorular is not None:
            k = surucu.oku(self.ayar, kimlik)
            k["sira_sorular"] = sorular
            surucu.yaz(self.ayar, k)
        return str(kimlik)

    def test_soru_yoksa_arastira_ilerler(self) -> None:
        kimlik = self._baslat()
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c["adim"], "arastir")
        self.assertEqual(c["bekliyor"], "adim")
        self.assertEqual(surucu.oku(self.ayar, kimlik)["biten"], ["benzer", "soru"])

    def test_bekleyen_soruda_kutu(self) -> None:
        kimlik = self._baslat([dict(SORU)])
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c["bekliyor"], "kutu")
        self.assertEqual(c["adim"], "soru")
        self.assertEqual(c["sorular"][0]["soru"], SORU["soru"])
        # yeniden sürmek ikinci soru açmaz, hâlâ kutuda
        c2 = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c2["bekliyor"], "kutu")
        self.assertEqual(len(kutu.bekleyenler()), 1)

    def test_cevap_sonrasi_surer(self) -> None:
        kimlik = self._baslat([dict(SORU)])
        c = surucu.surdur(self.ayar, kimlik)
        kutu.kapat(c["sorular"][0]["kutu"], "Müşteri")
        c2 = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c2["adim"], "arastir")
        self.assertEqual(surucu.oku(self.ayar, kimlik)["sonuc"]["cevaplar"][0]["cevap"], "Müşteri")

    def test_kayit_yok_hata(self) -> None:
        with self.assertRaises(YhHata):
            surucu.surdur(self.ayar, "FS-9999")

    def test_cli_json(self) -> None:
        kimlik = self._baslat()
        tamp = io.StringIO()
        with contextlib.redirect_stdout(tamp):
            kod = cli.main(["--kok", str(self.kok), "fikir", "surdur", kimlik, "--json"])
        self.assertEqual(kod, 0)
        self.assertEqual(json.loads(tamp.getvalue())["adim"], "arastir")


if __name__ == "__main__":
    unittest.main()
