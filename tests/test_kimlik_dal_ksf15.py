"""EKO-KSF-15: ana dala alınmamış `yh/*` dalındaki madde kodu yeniden verilmez."""

from __future__ import annotations

import subprocess
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem


class DalKimlikTesti(KasaTesti):
    def git(self, *argv: str) -> str:
        r = subprocess.run(
            ["git", "-C", str(self.kok), "-c", "user.name=t", "-c", "user.email=t@t", *argv],
            capture_output=True, text=True, encoding="utf-8", check=True, stdin=subprocess.DEVNULL,
        )
        return r.stdout.strip()

    def _dalda_madde(self, ref: str) -> str:
        """Dalda bir madde açıp commit eder, ana dala döner; dal yalnız `ref` adıyla kalır."""
        self.git("init", "--quiet")
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "ilk")
        ana = self.git("rev-parse", "--abbrev-ref", "HEAD")
        self.git("checkout", "--quiet", "-b", "gecici")
        alan = next(n.kod for n in self.harita().notlar if n.kod and n.maddeler)
        self.alan = alan
        kimlik = islem.ekle(self.ayar, alan, "laptop maddesi")
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "laptop")
        self.git("update-ref", ref, "HEAD")
        self.git("checkout", "--quiet", ana)
        self.git("branch", "--quiet", "-D", "gecici")
        return kimlik

    def test_uzak_yh_dalindaki_kod_atlanir(self) -> None:
        laptop = self._dalda_madde("refs/remotes/origin/yh/laptop/is")
        self.assertNotIn(laptop, self.harita().maddeler)
        yeni = islem.ekle(self.ayar, self.alan, "yeni madde")
        onek, _, no = laptop.rpartition("-")
        self.assertEqual(yeni, f"{onek}-{int(no) + 1}")

    def test_yh_olmayan_dal_sayilmaz(self) -> None:
        diger = self._dalda_madde("refs/heads/deneme")
        self.assertEqual(islem.ekle(self.ayar, self.alan, "yeni madde"), diger)


if __name__ == "__main__":
    unittest.main()
