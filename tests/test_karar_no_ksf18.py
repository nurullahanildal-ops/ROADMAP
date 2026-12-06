"""EKO-KSF-18: ana dala alınmamış daldaki K numarası yeniden verilmez; çift numara `yh dogrula`da hata."""

from __future__ import annotations

import subprocess
import unittest

from tests.ornek import KasaTesti
from yolharitasi import bilgi, dogrula


class KararNumarasiTesti(KasaTesti):
    def git(self, *argv: str) -> str:
        r = subprocess.run(
            ["git", "-C", str(self.kok), "-c", "user.name=t", "-c", "user.email=t@t", *argv],
            capture_output=True, text=True, encoding="utf-8", check=True, stdin=subprocess.DEVNULL,
        )
        return r.stdout.strip()

    def _dalda_karar(self, ref: str) -> str:
        """Dalda bir karar yazıp commit eder, ana dala döner; dal yalnız `ref` adıyla kalır."""
        self.git("init", "--quiet")
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "ilk")
        ana = self.git("rev-parse", "--abbrev-ref", "HEAD")
        self.git("checkout", "--quiet", "-b", "gecici")
        kid = bilgi.karar_yaz(self.ayar, "laptop sorusu", "evet").id
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "laptop")
        self.git("update-ref", ref, "HEAD")
        self.git("checkout", "--quiet", ana)
        self.git("branch", "--quiet", "-D", "gecici")
        return kid

    def _sonraki_mi(self, onceki: str) -> None:
        yeni = bilgi.karar_yaz(self.ayar, "ana sorusu", "hayır").id
        self.assertEqual(int(yeni[2:]), int(onceki[2:]) + 1)

    def test_uzak_yh_dalindaki_numara_atlanir(self) -> None:
        self._sonraki_mi(self._dalda_karar("refs/remotes/origin/yh/laptop/is"))

    def test_uzak_ana_daldaki_numara_atlanir(self) -> None:
        self._sonraki_mi(self._dalda_karar("refs/remotes/origin/main"))

    def test_yh_olmayan_yerel_dal_sayilmaz(self) -> None:
        diger = self._dalda_karar("refs/heads/deneme")
        self.assertEqual(bilgi.karar_yaz(self.ayar, "ana sorusu", "hayır").id, diger)

    def test_cift_numara_dogrulamada_hata(self) -> None:
        k = bilgi.karar_yaz(self.ayar, "bir soru", "evet")
        (k.yol.parent / f"{k.id} öteki karar.md").write_bytes(k.yol.read_bytes())
        hatalar = [b.mesaj for b in dogrula.dogrula(self.ayar) if "karar numarası iki kez" in b.mesaj]
        self.assertEqual(len(hatalar), 1)
        self.assertIn(k.id, hatalar[0])


if __name__ == "__main__":
    unittest.main()
