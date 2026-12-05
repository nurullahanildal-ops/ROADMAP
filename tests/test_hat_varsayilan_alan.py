"""MOT-BAS-62: yeni projede `yh hat kur` alan uydurtmaz: boş projede plan alanı açılır, tek alan varsa o, çoksa sorulur."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from yolharitasi import hat, islem, kurulum
from yolharitasi.ayar import yukle
from yolharitasi.cli import main
from yolharitasi.dosya import gecici_sil
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata


class VarsayilanAlanTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-hat-alan-"))
        self.addCleanup(gecici_sil, self.d)
        self.kok = self.d / "proje"
        self.kok.mkdir()
        kurulum.init(self.kok, "Sayaç", "SAY")

    def test_bos_projede_plan_alani_acilir_hat_kurulur(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            kod = main(["--kok", str(self.kok), "hat", "kur"])
        self.assertEqual(kod, 0, out.getvalue())
        self.assertIn("hat kuruldu", out.getvalue())
        h = Harita.yukle(yukle(self.kok))
        self.assertEqual([n.kod for n in h.notlar if n.kod], [hat.PLAN_ALANI[0]])
        self.assertTrue(hat.hat_ustleri(h))

    def test_tek_alan_varsa_o(self) -> None:
        ayar = yukle(self.kok)
        islem.alan_ac(ayar, "UI-EKR", "Ekran", ayar.kategoriler[0].ad)
        self.assertEqual(hat.varsayilan_alan(ayar), "UI-EKR")

    def test_cok_alan_varsa_sorar(self) -> None:
        ayar = yukle(self.kok)
        islem.alan_ac(ayar, "UI-EKR", "Ekran", ayar.kategoriler[0].ad)
        islem.alan_ac(ayar, "BE-VER", "Veri", ayar.kategoriler[0].ad)
        with self.assertRaisesRegex(YhHata, "hangi alanda.*BE-VER, UI-EKR"):
            hat.varsayilan_alan(ayar)


if __name__ == "__main__":
    unittest.main()
