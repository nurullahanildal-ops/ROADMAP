"""MOT-BAS-146: koşu sürücüsü canlıyken `fikir surdur` kuyruğa girmez, salt JSON durum döner."""

from __future__ import annotations

import contextlib
import io
import json
import os
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, kos, kutu, kuyruk, surucu


class CanliSurdurTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kutu.dosya().unlink(missing_ok=True)  # test ev dizini testler arası paylaşılır
        self.addCleanup(lambda: kutu.dosya().unlink(missing_ok=True))
        yama = mock.patch.dict(os.environ)
        yama.start()
        self.addCleanup(yama.stop)
        for ad in ("YH_KOS_SURUCU", kuyruk.UYGULA_ORTAM):
            os.environ.pop(ad, None)

    def _surdur(self, kimlik: str) -> dict:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.ayar.kok), "fikir", "surdur", kimlik, "--json"]), 0)
        return json.loads(cikti.getvalue().strip())

    def _canli(self) -> None:
        kos.canli_surucu(self.ayar, os.getpid())

    def test_adim_yurumez_kuyruga_girmez(self) -> None:
        kimlik = surucu.baslat(self.ayar, "site yap")["kimlik"]
        once = surucu.oku(self.ayar, kimlik)
        self._canli()
        for _ in range(2):
            c = self._surdur(kimlik)
        self.assertEqual((c["bekliyor"], c["ertelendi"], c["adim"]), ("kos", True, "soru"))
        self.assertEqual(kuyruk.bekleyen(self.ayar), [])
        self.assertEqual(surucu.oku(self.ayar, kimlik), once)

    def test_kutu_sorusu_okunur_cevap_tuketilmez(self) -> None:
        kimlik = surucu.baslat(self.ayar, "site yap", soru_turu=True)["kimlik"]
        kid = surucu.surdur(self.ayar, kimlik)["sorular"][0]["kutu"]
        self._canli()
        c = self._surdur(kimlik)
        self.assertEqual((c["bekliyor"], c["sorular"][0]["kutu"]), ("kutu", kid))
        kutu.kapat(kid, "1")
        self.assertTrue(self._surdur(kimlik)["ertelendi"])
        self.assertEqual(surucu.oku(self.ayar, kimlik)["bekleyen_kutu"], kid)

    def _kos_kaydi(self) -> str:
        kimlik = surucu.baslat(self.ayar, "site yap")["kimlik"]
        kayit = surucu.oku(self.ayar, kimlik)
        kayit["adim"] = "kos"
        kayit["sonuc"]["yerlestir"] = {"maddeler": ["X-1"]}
        surucu.yaz(self.ayar, kayit)
        self._canli()
        return kimlik

    def _izle(self, biten: int) -> dict:
        durum = "bitti" if biten else "suruyor"
        return {"maddeler": [{"kod": "X-1", "durum": durum}], "toplam": 1, "biten": biten, "calisiyor": True, "son_cikis": ""}

    def test_kos_adimi_durum_doner_devretmez(self) -> None:
        kimlik = self._kos_kaydi()
        with mock.patch.object(kos, "izle", return_value=self._izle(0)), mock.patch.object(kos, "devret") as devret:
            c = self._surdur(kimlik)
        devret.assert_not_called()
        self.assertEqual((c["bekliyor"], c["kos"]["biten"]), ("kos", 0))

    def test_maddeler_bitince_kayit_kapanir(self) -> None:
        kimlik = self._kos_kaydi()
        with mock.patch.object(kos, "izle", return_value=self._izle(1)):
            self.assertEqual(self._surdur(kimlik)["durum"], "bitti")
        self.assertEqual(surucu.oku(self.ayar, kimlik)["durum"], "bitti")


if __name__ == "__main__":
    unittest.main()
