"""MOT-BAS-136d: `yh fikir baslat --soru-turu` soru turunu açar, eksik bilgi sorusu kutuya gider."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from typing import Any

from tests.ornek import KasaTesti
from yolharitasi import cli, kutu, surucu


class SoruBayragiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kutu.dosya().unlink(missing_ok=True)
        self.addCleanup(lambda: kutu.dosya().unlink(missing_ok=True))

    def yh(self, *argv: str) -> dict[str, Any]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.ayar.kok), *argv])
        self.assertEqual(kod, 0, cikti.getvalue())
        return json.loads(cikti.getvalue().strip().splitlines()[-1])

    def test_bayrakla_eksik_bilgi_sorusu_kutuya_gider(self) -> None:
        kimlik = str(self.yh("fikir", "baslat", "liste", "--json", "--soru-turu")["kimlik"])
        self.assertEqual(surucu.oku(self.ayar, kimlik)["soru_turu"], "bekliyor")
        c = self.yh("fikir", "surdur", kimlik, "--json")
        self.assertEqual(c["bekliyor"], "kutu")
        self.assertIn("derdini", c["sorular"][0]["soru"])
        self.assertEqual(surucu.oku(self.ayar, kimlik)["soru_turu"], "yapildi")

    def test_bayraksiz_soru_turu_acilmaz(self) -> None:
        kimlik = str(self.yh("fikir", "baslat", "liste", "--json")["kimlik"])
        self.assertNotIn("soru_turu", surucu.oku(self.ayar, kimlik))


if __name__ == "__main__":
    unittest.main()
