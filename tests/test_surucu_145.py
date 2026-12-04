"""MOT-BAS-145: komut satırından soru turu açılır, üç şıklı soru kutuya sığar."""

from __future__ import annotations

import contextlib
import io
import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import cli, kutu, surucu


class SoruTuruTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kutu.dosya().unlink(missing_ok=True)  # test ev dizini testler arası paylaşılır
        self.addCleanup(lambda: kutu.dosya().unlink(missing_ok=True))

    def _kos(self, *argv: str) -> dict:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.ayar.kok), *argv]), 0)
        return json.loads(cikti.getvalue().strip().splitlines()[-1])

    def test_komut_satirindan_tur_acilir(self) -> None:
        kimlik = self._kos("fikir", "baslat", "site yap", "--json", "--soru-turu")["kimlik"]
        self.assertEqual(self._kos("fikir", "surdur", kimlik, "--json")["bekliyor"], "kutu")

    def test_bayraksiz_tur_yok(self) -> None:
        kimlik = self._kos("fikir", "baslat", "site yap", "--json")["kimlik"]
        self.assertNotIn("soru_turu", surucu.oku(self.ayar, kimlik))

    def test_uc_sikli_boyut_sorusu_kutuya_sigar(self) -> None:
        # amaç ve kabul notta var: sıradaki soru üç şıklı boyut sorusu
        kimlik = surucu.baslat(self.ayar, "ekip için araç; testi geçerse kabul", soru_turu=True)["kimlik"]
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c["bekliyor"], "kutu")
        k = kutu.bekleyenler()[0]
        self.assertIn("boyutu", k["soru"])
        self.assertEqual(k["secenekler"], ["Orta (birkaç gün)", "Küçük (bir oturum)"])
        self.assertEqual(k["oneri"], "Orta (birkaç gün)")
        self.assertIn("Büyük (hafta üstü)", k["soru"])
        kutu.kapat(k["kimlik"], "Büyük (hafta üstü)")
        surucu.surdur(self.ayar, kimlik)
        self.assertEqual(surucu.oku(self.ayar, kimlik)["sonuc"]["cevaplar"][-1]["cevap"], "Büyük (hafta üstü)")


if __name__ == "__main__":
    unittest.main()
