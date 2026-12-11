"""EKO-KSF-58: taşınan projenin eski kopyasında açılış uyarır."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from tests.test_kanca_karsilama import _calistir
from yolharitasi import yerimi
from yolharitasi.ayar import yukle


def _git(kok: Path, *argv: str) -> None:
    kimlik = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", str(kok), *kimlik, *argv], check=True, capture_output=True)


class EskiKopyaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(gecici.cleanup)
        self.yeni = Path(gecici.name) / "yeni"
        yama = mock.patch.dict(os.environ, {"YH_EV": gecici.name, "CLAUDE_CONFIG_DIR": gecici.name})
        yama.start()
        self.addCleanup(yama.stop)
        for hedef in ("yolharitasi.kanca._limit_tazele_baslat", "yolharitasi.harita_sayfa.ac"):
            sahte = mock.patch(hedef, return_value="x")
            sahte.start()
            self.addCleanup(sahte.stop)
        _git(self.kok, "init")
        _git(self.kok, "add", "-A")
        _git(self.kok, "commit", "-m", "ilk")
        _git(self.kok, "clone", str(self.kok), str(self.yeni))
        yerimi.guncelle(yukle(self.yeni))

    def _ilerlet(self, kok: Path) -> None:
        _git(kok, "commit", "--allow-empty", "-m", "is")

    def test_eski_kopyada_uyarir(self) -> None:
        self._ilerlet(self.yeni)
        c = _calistir(self.kok)
        self.assertIn("eski kopya", c["systemMessage"])
        self.assertIn(str(self.yeni.name), c["hookSpecificOutput"]["additionalContext"])

    def test_ayni_noktadaki_ya_da_geride_kalan_kopya_uyarmaz(self) -> None:
        self.assertIsNone(yerimi.yeni_kopya(yukle(self.kok)))
        self._ilerlet(self.kok)
        self.assertIsNone(yerimi.yeni_kopya(yukle(self.kok)))

    def test_ayni_deponun_is_agaci_uyarmaz(self) -> None:
        agac = self.yeni.parent / "agac"
        _git(self.kok, "worktree", "add", "-b", "yan", str(agac))
        self._ilerlet(self.kok)
        yerimi.guncelle(yukle(self.kok))
        self.assertNotEqual(yerimi.yeni_kopya(yukle(agac)), self.kok)
