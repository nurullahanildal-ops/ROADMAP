"""MOT-BAS-27: test / build komutu olmayan projede taban adımı zincirde taze kalır; zincir bitiş kartına varır."""

import contextlib
import io
import os
import uuid
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import taban, yarim, zincir
from yolharitasi.cli import main


class KomutsuzTabanTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        yama = mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": f"test-{uuid.uuid4()}"})
        yama.start()
        self.addCleanup(yama.stop)

    def yh(self, *arg: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(io.StringIO()):
            main(["--kok", str(self.kok), *arg])
        return cikti.getvalue()

    def test_komut_yoksa_taban_taze_ve_yeniden_yazilinca_degismez(self) -> None:
        self.assertEqual(taban.komutlar(self.ayar), {})
        self.yh("yarim", "agac", "--uygula")
        d = yarim.kurulum_dugumu(self.ayar)
        for _ in range(2):  # ikinci tur: aynı çıktı, bayat yok
            self.yh("yarim", "taban", "--tur", "--uygula", "--dugum", d)
            a = zincir.oku(self.ayar)["adimlar"]["MOT-BAS-2c"]
            self.assertFalse(a["bayat"])
            self.assertNotIn("onay", a)
            self.assertNotIn("MOT-BAS-2c", zincir.bayatlar(self.ayar))

    def test_agac_yeniden_yazilinca_taban_bayatlar_ve_taban_tazeler(self) -> None:
        self.yh("yarim", "agac", "--uygula")
        d = yarim.kurulum_dugumu(self.ayar)
        self.yh("yarim", "taban", "--tur", "--uygula", "--dugum", d)
        zincir.kaydet(self.ayar, "MOT-BAS-2d", "agac", "başka çıktı")
        self.assertIn("MOT-BAS-2c", zincir.bayatlar(self.ayar))
        self.yh("yarim", "taban", "--tur", "--uygula", "--dugum", d)
        self.assertNotIn("MOT-BAS-2c", zincir.bayatlar(self.ayar))
