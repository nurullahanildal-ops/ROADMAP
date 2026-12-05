"""MOT-EKP-1a: uzak ref sahipliği — al / bırak / listele; çıplak depo üzerinde iki klonla yarış."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from yolharitasi import ekip
from yolharitasi.hata import YhHata


def git(kok: Path, *argv: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class EkipSahipTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._gecici.cleanup)
        kok = Path(self._gecici.name)
        self.uzak = kok / "uzak.git"
        git(kok, "init", "--quiet", "--bare", str(self.uzak))
        self.ana = self._klon(kok, "ana")
        self.laptop = self._klon(kok, "laptop")

    def _klon(self, kok: Path, ad: str) -> Path:
        git(kok, "clone", "--quiet", str(self.uzak), str(kok / ad))
        git(kok / ad, "config", "yh.makine", ad)
        return kok / ad

    def test_al_ref_olusturur_ve_oteki_klon_icerigi_gorur(self) -> None:
        s = ekip.al(self.ana, "MOT-EKP-1a")
        self.assertEqual(git(self.uzak, "rev-parse", "refs/yh/sahip/mot-ekp-1a"), s.sha)
        self.assertEqual(git(self.uzak, "rev-list", "--count", s.sha), "1", "kök commit")
        self.assertEqual((s.id, s.makine, s.dal), ("mot-ekp-1a", "ana", "yh/ana/mot-ekp-1a"))
        self.assertTrue(s.zaman)
        self.assertEqual(ekip.liste(self.laptop), [s])

    def test_sahipli_madde_red(self) -> None:
        ilk = ekip.al(self.ana, "mot-ekp-1a")
        for klon in (self.laptop, self.ana):
            with self.assertRaisesRegex(ekip.SahipVar, "MOT-EKP-1A zaten sahipli: makine ana"):
                ekip.al(klon, "MOT-EKP-1A")
        self.assertEqual(ekip.liste(self.ana), [ilk])

    def test_yaris_tek_kazanan(self) -> None:
        def dene(klon: Path, kimlik: str) -> ekip.Sahiplik | None:
            try:
                return ekip.al(klon, kimlik)
            except ekip.SahipVar:
                return None

        for i in range(5):
            kimlik = f"mot-yar-{i}"
            with ThreadPoolExecutor(2) as h:
                sonuc = list(h.map(dene, (self.ana, self.laptop), (kimlik, kimlik)))
            kazanan = [s for s in sonuc if s]
            self.assertEqual(len(kazanan), 1, sonuc)
            self.assertEqual(git(self.uzak, "rev-parse", ekip.ONEK + kimlik), kazanan[0].sha)

    def test_birak_siler_ve_yeniden_alinir(self) -> None:
        ekip.al(self.ana, "mot-ekp-1a")
        ekip.al(self.ana, "mot-ekp-1b", dal="yh/ozel")
        self.assertTrue(ekip.birak(self.ana, "MOT-EKP-1a"))
        self.assertEqual([(s.id, s.dal) for s in ekip.liste(self.laptop)], [("mot-ekp-1b", "yh/ozel")])
        self.assertFalse(ekip.birak(self.ana, "mot-ekp-1a"))
        self.assertEqual(ekip.al(self.laptop, "mot-ekp-1a").makine, "laptop")

    def test_baskasinin_sahipligi_yalniz_zorla_birakilir(self) -> None:
        ekip.al(self.ana, "mot-ekp-1a")
        with self.assertRaisesRegex(ekip.SahipVar, "başka makinenin: ana"):
            ekip.birak(self.laptop, "mot-ekp-1a")
        self.assertEqual(len(ekip.liste(self.ana)), 1)
        self.assertTrue(ekip.birak(self.laptop, "mot-ekp-1a", zorla=True))
        self.assertEqual(ekip.liste(self.ana), [])

    def test_ulasilamayan_uzak_sahipli_sayilmaz(self) -> None:
        git(self.ana, "remote", "set-url", "origin", str(self.uzak) + "-yok")
        with self.assertRaises(YhHata) as c:
            ekip.al(self.ana, "mot-ekp-1a")
        self.assertNotIsInstance(c.exception, ekip.SahipVar)
        with self.assertRaises(YhHata):
            ekip.liste(self.ana)

    def test_gecersiz_kimlik_red(self) -> None:
        for kotu in ("", "a/b", "../x", "a b", "*"):
            with self.assertRaisesRegex(YhHata, "geçersiz madde kimliği"):
                ekip.al(self.ana, kotu)


if __name__ == "__main__":
    unittest.main()
