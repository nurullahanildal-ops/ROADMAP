"""MOT-BAS-123: ders "Tam takım kırık: test commit'li, kodu commit dışı".

Commit'e giren test dosyası izlenen ama değişmiş bir motor dosyasını içe aktarıyorsa o dosya da commit'e girer; yoksa HEAD
kopyasında tam takım kırılır, çalışma ağacında geçer. Gerçek git deposuyla uçtan uca.
"""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from yolharitasi import koruma, olay
from yolharitasi.dosya import gecici_sil


class CommitKodEksik(unittest.TestCase):
    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp(prefix="yh-123-"))
        self.addCleanup(gecici_sil, self.kok)
        (self.kok / "motor" / "pk").mkdir(parents=True)
        (self.kok / "tests").mkdir()
        (self.kok / "durum").mkdir()
        self._yaz("motor/pk/__init__.py", "")
        self._yaz("motor/pk/hesap.py", "def topla(a, b):\n    return a + b\n")
        self._yaz("motor/pk/baska.py", "X = 1\n")
        self._yaz("motor/pk/uzak.py", "Y = 1\n")
        self._git("init", "-q")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        self._git("add", "-A")
        self._git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "ilk")
        self.ayar = cast(Any, SimpleNamespace(kod_kok=self.kok, durum_dizini=self.kok / "durum"))

    def _yaz(self, y: str, metin: str) -> None:
        (self.kok / y).write_text(metin, encoding="utf-8", newline="\n")

    def _git(self, *a: str) -> str:
        r = subprocess.run(
            ["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=self.kok, check=True, capture_output=True
        )
        return r.stdout.decode("utf-8", errors="replace")

    def _paylasilan_degisiklik(self) -> None:
        # başka işle paylaşılan motor dosyası: ağaçta değişti, commit edilmedi
        self._yaz("motor/pk/hesap.py", "def topla(a, b):\n    return a + b\n\n\ndef carp(a, b):\n    return a * b\n")
        self._yaz("motor/pk/uzak.py", "Y = 2\n")  # testin içe aktarmadığı değişiklik: girmemeli

    def test_testin_aktardigi_degismis_kod_bulunur(self) -> None:
        self._paylasilan_degisiklik()
        self._yaz("tests/test_carp.py", "from pk.hesap import carp\n")
        self.assertEqual(koruma.bagli_degisen_kod(self.ayar, ["tests/test_carp.py"]), ["motor/pk/hesap.py"])

    def test_parantezli_cok_satirli_aktarma(self) -> None:
        self._paylasilan_degisiklik()
        self._yaz("tests/test_carp.py", "from pk import (\n    baska,\n    hesap,\n)\n")
        self.assertEqual(koruma.bagli_degisen_kod(self.ayar, ["tests/test_carp.py"]), ["motor/pk/hesap.py"])

    def test_test_yoksa_ya_da_kod_zaten_listede_bos(self) -> None:
        self._paylasilan_degisiklik()
        self._yaz("tests/test_carp.py", "from pk.hesap import carp\n")
        self.assertEqual(koruma.bagli_degisen_kod(self.ayar, ["motor/pk/baska.py"]), [])
        self.assertEqual(
            koruma.bagli_degisen_kod(self.ayar, ["tests/test_carp.py", "motor/pk/hesap.py"]), []
        )

    def test_degismemis_kod_alinmaz(self) -> None:
        self._yaz("tests/test_b.py", "from pk import baska\n")
        self.assertEqual(koruma.bagli_degisen_kod(self.ayar, ["tests/test_b.py"]), [])

    def test_oto_commit_testle_birlikte_kodu_da_alir(self) -> None:
        self._paylasilan_degisiklik()
        self._yaz("tests/test_carp.py", "from pk.hesap import carp\n")
        m = cast(Any, SimpleNamespace(id="X-1"))
        with mock.patch.object(koruma, "madde_mesaji", return_value="yh kos: X-1"):
            sha = koruma.oto_commit(self.ayar, m, ["tests/test_carp.py"], "yh kos")
        self.assertTrue(sha)
        girdi = self._git("show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(sorted(girdi), ["motor/pk/hesap.py", "tests/test_carp.py"])
        # HEAD sınanan hâli taşır; testin aktarmadığı değişiklik ağaçta kalır
        self.assertIn("def carp", self._git("show", "HEAD:motor/pk/hesap.py"))
        self.assertIn("motor/pk/uzak.py", self._git("status", "--porcelain"))
        kayit = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "oto_commit_kod_eksik"]
        self.assertEqual(kayit[-1]["dosya"], ["motor/pk/hesap.py"])


if __name__ == "__main__":
    unittest.main()
