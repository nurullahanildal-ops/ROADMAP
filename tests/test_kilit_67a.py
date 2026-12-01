import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, olay
from yolharitasi import kanit as kanit_mod
from yolharitasi.hata import YhHata


class KilitTesti(unittest.TestCase):
    def test_olu_pid_bayat_canli_pid_degil(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            dd = Path(d)
            (dd / olay.KILIT).write_text("99999999")
            with olay.Kilit(dd, bekle=1):
                pass
            (dd / olay.KILIT).write_text(str(os.getpid()))
            with self.assertRaises(YhHata):
                olay.Kilit(dd, bekle=0.2).__enter__()

    def test_kilit_disinda_ikinci_yazici(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            with olay.Kilit(Path(d)):
                pass
            with olay.Kilit(Path(d)):
                pass

    def test_varsayilan_bekle_60(self) -> None:
        self.assertEqual(olay.Kilit(Path(".")).bekle, 60.0)


class BittiIkiAsamaTesti(KasaTesti):
    def _madde(self) -> str:
        m = islem.ekle(self.ayar, "BE-SES", "dogrulamali is", alanlar={"dogrulama": "python -c pass"})
        return m.kod if hasattr(m, "kod") else str(m)

    def test_dogrulama_kilit_disinda_ikinci_surec_yazar(self) -> None:
        kod = self._madde()

        def sahte(komut: str, kok: object, sure: object) -> tuple[bool, str]:
            islem.ekle(self.ayar, "BE-SES", "arada eklenen")  # kilit dışında değilse YhHata (kilit 60 sn) olurdu
            return True, "ok"

        with mock.patch.object(kanit_mod, "komut_calistir", sahte):
            islem.bitti(self.ayar, kod, "test 3/3 geçti")

    def test_madde_arada_degisirse_ret(self) -> None:
        kod = self._madde()

        def sahte(komut: str, kok: object, sure: object) -> tuple[bool, str]:
            islem.iptal(self.ayar, kod, "arada iptal")
            return True, "ok"

        with mock.patch.object(kanit_mod, "komut_calistir", sahte), self.assertRaises(YhHata):
            islem.bitti(self.ayar, kod, "test 3/3 geçti")
