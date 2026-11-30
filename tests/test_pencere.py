"""Arka plan süreçleri pencere açmaz: konsolsuz (DETACHED_PROCESS) süreçte her konsol çocuğu kendi penceresini açar."""

from __future__ import annotations

import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import kanca, kos

from .ornek import KasaTesti

GERCEK_TAZELE = kanca._limit_tazele_baslat  # KasaTesti bunu yamalar; burada asıl işlev sınanır


@unittest.skipUnless(os.name == "nt", "yalnız Windows")
class PencereTesti(unittest.TestCase):
    def test_surucunun_gizli_konsolu_var(self) -> None:
        """Konsol kod sayfası 0 = konsol yok = sürücünün her çocuğu yeni pencere açar."""
        # MOT-VRM-10: sürücü süreci günlük tutamacını geç bırakabilir (tam takım yükünde); denetlenen temizlik değil
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            gunluk = Path(d) / "g.log"
            pid = kos._surucu_baslat(["-c", "import ctypes; print(ctypes.windll.kernel32.GetConsoleCP())"], gunluk)
            son = time.monotonic() + 30
            while kos.yasiyor(pid) and time.monotonic() < son:
                time.sleep(0.05)
            self.assertNotEqual(gunluk.read_text(encoding="utf-8").strip(), "0")


class LimitTazelemeTesti(KasaTesti):
    @unittest.skipUnless(os.name == "nt", "yalnız Windows")
    def test_gizli_konsolla_baslar(self) -> None:
        with mock.patch.object(subprocess, "Popen") as popen:
            GERCEK_TAZELE(self.ayar, {"source": "startup"})
        bayrak = popen.call_args.kwargs["creationflags"]
        self.assertTrue(bayrak & subprocess.CREATE_NO_WINDOW)
        self.assertFalse(bayrak & subprocess.DETACHED_PROCESS, "DETACHED_PROCESS varken CREATE_NO_WINDOW yok sayılır")

    def test_kasa_testi_gercek_claude_baslatmaz(self) -> None:
        with mock.patch.object(subprocess, "Popen") as popen:
            kanca._limit_tazele_baslat(self.ayar, {"source": "startup"})
        popen.assert_not_called()
