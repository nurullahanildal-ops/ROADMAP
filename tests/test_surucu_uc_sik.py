"""MOT-BAS-143: üç şıklı boyut / alan sorusu kutuya iki şıkla girer, üçüncü şık kaybolmaz."""

from __future__ import annotations

import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kutu, surucu


class UcSikTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kutu.dosya().unlink(missing_ok=True)  # test ev dizini testler arası paylaşılır
        self.addCleanup(lambda: kutu.dosya().unlink(missing_ok=True))

    def _alan_sorusu(self) -> str:
        with mock.patch.object(surucu, "_alan_adaylari", return_value=["AAA", "BBB", "CCC"]):
            # amaç, kabul ve boyut notta var: geriye yalnız alan sorusu kalır
            kimlik = surucu.baslat(self.ayar, "ekip için küçük araç; testi geçerse kabul", soru_turu=True)["kimlik"]
            self.assertEqual(surucu.surdur(self.ayar, kimlik)["bekliyor"], "kutu")
        return str(kimlik)

    def test_uc_adayli_alan_sorusu_kutuya_sigar(self) -> None:
        self._alan_sorusu()
        k = kutu.bekleyenler()[0]
        self.assertIn("alana", k["soru"])
        self.assertEqual(k["secenekler"], ["AAA", "BBB"])
        self.assertEqual(k["oneri"], "AAA")
        self.assertIn("CCC", k["soru"])

    def test_ucuncu_sik_serbest_cevapla_kayda_girer(self) -> None:
        kimlik = self._alan_sorusu()
        k = kutu.bekleyenler()[0]
        kutu.kapat(k["kimlik"], kutu.coz(k, "ccc"))
        surucu.surdur(self.ayar, kimlik)
        self.assertEqual(surucu.oku(self.ayar, kimlik)["sonuc"]["cevaplar"][-1]["cevap"], "ccc")

    def test_oneri_ucuncu_sirada_olsa_da_kutuda_kalir(self) -> None:
        kimlik = surucu.baslat(self.ayar, "site yap")["kimlik"]
        kayit = surucu.oku(self.ayar, kimlik)
        kayit["sira_sorular"] = [{"soru": "Hangisi?", "secenekler": ["A", "B", "C"], "oneri": "C"}]
        surucu.yaz(self.ayar, kayit)
        surucu.surdur(self.ayar, kimlik)
        k = kutu.bekleyenler()[0]
        self.assertEqual(k["secenekler"], ["C", "A"])
        self.assertEqual(k["oneri"], "C")
        self.assertIn("B", k["soru"])


if __name__ == "__main__":
    unittest.main()
