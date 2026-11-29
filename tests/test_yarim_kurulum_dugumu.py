"""MOT-BAS-25: yarım proje kurulumu tek düğüm maddesi; yh yarim adımları --dugum'suz çalışır."""

import contextlib
import io
import unittest

from tests.ornek import KasaTesti
from yolharitasi import yarim
from yolharitasi.cli import main


def _calistir(*arg: str) -> tuple[int, str]:
    cikti = io.StringIO()
    with contextlib.redirect_stdout(cikti):
        kod = main(list(arg))
    return kod, cikti.getvalue()


class KurulumDugumuTesti(KasaTesti):
    def test_acar_ve_tekrar_acmaz(self) -> None:
        k1 = yarim.kurulum_dugumu(self.ayar)
        k2 = yarim.kurulum_dugumu(self.ayar)
        self.assertEqual(k1, k2)
        m = self.harita().madde(k1)
        self.assertEqual(m.baslik, yarim.KURULUM_BASLIK)
        adaylar = [x for x in self.harita().maddeler.values() if x.baslik == yarim.KURULUM_BASLIK]
        self.assertEqual(len(adaylar), 1)

    def test_bulgular_dugumsuz_kurulum_maddesine_baglanir(self) -> None:
        kod, cikti = _calistir("--kok", str(self.kok), "yarim", "bulgular")
        self.assertEqual(kod, 0, cikti)
        kurulum = [x for x in self.harita().maddeler.values() if x.baslik == yarim.KURULUM_BASLIK]
        self.assertEqual(len(kurulum), 1)

    def test_sira_uygula_dugumsuz(self) -> None:
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata):
            _calistir("--kok", str(self.kok), "yarim", "sira", "--uygula")
        self.assertNotIn("--dugum", hata.getvalue())  # düğüm istemez; yarım dal yokluğu ayrı konu
        kurulum = [x for x in self.harita().maddeler.values() if x.baslik == yarim.KURULUM_BASLIK]
        self.assertEqual(len(kurulum), 1)

    def test_kurulum_sonrasi_taban_adimi_dugumsuz(self) -> None:
        """MOT-BAS-47: kurulum kök düğümü açar; taban adımı (zincir ve doğrudan) --dugum istemeden çalışır."""
        kod, cikti = _calistir("--kok", str(self.kok), "yarim", "agac", "--uygula")
        self.assertEqual(kod, 0, cikti)
        kurulum = [x for x in self.harita().maddeler.values() if x.baslik == yarim.KURULUM_BASLIK]
        self.assertEqual(len(kurulum), 1, "kurulum kök düğümü açtı")
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata):
            kod, cikti = _calistir("--kok", str(self.kok), "yarim", "taban", "--tur", "--uygula")
        self.assertNotIn("--dugum", hata.getvalue() + cikti)
        self.assertEqual(kod, 0, hata.getvalue() + cikti)
        kurulum = [x for x in self.harita().maddeler.values() if x.baslik == yarim.KURULUM_BASLIK]
        self.assertEqual(len(kurulum), 1, "ikinci kurulum düğümü açılmadı")


if __name__ == "__main__":
    unittest.main()
