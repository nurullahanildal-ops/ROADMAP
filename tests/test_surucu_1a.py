from __future__ import annotations

import contextlib
import io
import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import cli, fikir, surucu
from yolharitasi.hata import YhHata


class SurucuBaslatTesti(KasaTesti):
    def test_baslat_kayit_ve_ilk_adim(self) -> None:
        c = surucu.baslat(self.ayar, "site yap", "sesli")
        self.assertEqual(c["kimlik"], "FS-0001")
        self.assertEqual(c["adim"], "soru")  # benzer bitti, sırada soru
        self.assertEqual(c["bekliyor"], "")
        self.assertEqual(c["sorular"], [])
        self.assertEqual(c["sonraki_komut"], "yh fikir surdur FS-0001 --json")
        self.assertEqual(c["adimlar"], ["benzer", "soru", "arastir", "kart", "dogrula", "yerlestir", "kos"])
        kayit = surucu.oku(self.ayar, "FS-0001")
        self.assertEqual(kayit["ajan"], "sesli")
        self.assertEqual(kayit["biten"], ["benzer"])
        self.assertEqual(surucu.baslat(self.ayar, "başka not")["kimlik"], "FS-0002")

    def test_benzer_fikir_bulunur(self) -> None:
        fikir.ac(self.ayar, "Müşteri portalı sitesi")
        c = surucu.baslat(self.ayar, "müşteri portalı sitesi yap")
        self.assertEqual(c["benzer"][0]["durum"], "taslak")

    def test_bos_not_hata(self) -> None:
        with self.assertRaises(YhHata):
            surucu.baslat(self.ayar, "  ")

    def test_cli_json(self) -> None:
        tamp = io.StringIO()
        with contextlib.redirect_stdout(tamp):
            kod = cli.main(["--kok", str(self.kok), "fikir", "baslat", "site yap", "--json", "--ajan", "x"])
        self.assertEqual(kod, 0)
        self.assertEqual(json.loads(tamp.getvalue())["kimlik"], "FS-0001")


if __name__ == "__main__":
    unittest.main()
