"""Konsolsuz süreçte (pythonw görevi) alt süreç pencere açmaz: `konsol.kur` CREATE_NO_WINDOW ekler."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import konsol

MOTOR = Path(__file__).resolve().parent.parent / "motor"


@unittest.skipUnless(os.name == "nt", "yalnız Windows")
class KonsolTesti(unittest.TestCase):
    def tearDown(self) -> None:
        konsol.kaldir()

    def test_konsol_varken_sarmaz(self) -> None:
        konsol.kaldir()
        self.assertFalse(konsol.kur(konsol=True))
        self.assertFalse(getattr(subprocess.Popen.__init__, konsol._ISARET, False))

    def test_konsolsuzken_bayrak_ekler(self) -> None:
        konsol.kaldir()
        asil = subprocess.Popen.__init__
        with mock.patch.object(subprocess.Popen, "__init__", autospec=True, return_value=None) as sahte:
            self.assertTrue(konsol.kur(konsol=False))
            subprocess.Popen(["git", "--version"])
            subprocess.Popen(["git"], creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
            subprocess.Popen(["x"], creationflags=subprocess.CREATE_NEW_CONSOLE)
            subprocess.Popen(["x"], creationflags=subprocess.DETACHED_PROCESS)
            konsol.kaldir()
        bayraklar = [c.kwargs["creationflags"] for c in sahte.call_args_list]
        self.assertEqual(bayraklar[0], subprocess.CREATE_NO_WINDOW)
        self.assertEqual(bayraklar[1], subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW)
        self.assertEqual(bayraklar[2], subprocess.CREATE_NEW_CONSOLE, "bilerek yeni konsol isteyene dokunulmaz")
        self.assertEqual(bayraklar[3], subprocess.DETACHED_PROCESS)
        self.assertIs(subprocess.Popen.__init__, asil)

    def test_iki_kez_kurulmaz(self) -> None:
        konsol.kaldir()
        with mock.patch.object(subprocess.Popen, "__init__", autospec=True, return_value=None):
            konsol.kur(konsol=False)
            ilk = subprocess.Popen.__init__
            self.assertTrue(konsol.kur(konsol=False))
            self.assertIs(subprocess.Popen.__init__, ilk)
            konsol.kaldir()

    def test_pythonw_altinda_cocuk_gizli_konsol_alir(self) -> None:
        """Gerçek ölçüm: pythonw (konsolsuz) motoru içe aktarır, çocuğu konsollu ama penceresiz (gizli) açılır."""
        pyw = Path(sys.executable).with_name("pythonw.exe")
        if not pyw.exists():
            self.skipTest("pythonw yok")
        betik = (
            "import subprocess, sys, yolharitasi\n"
            "olc = 'import ctypes; k = ctypes.windll.kernel32; print(k.GetConsoleCP() != 0, k.GetConsoleWindow() == 0)'\n"
            "c = subprocess.run([sys.argv[1], '-c', olc], capture_output=True, text=True)\n"
            "open(sys.argv[2], 'w').write(c.stdout.strip())\n"
        )
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            cikti = Path(d) / "c.txt"
            ortam = {**os.environ, "PYTHONPATH": str(MOTOR)}
            subprocess.run(  # noqa: S603
                [str(pyw), "-c", betik, sys.executable, str(cikti)], env=ortam, timeout=60, check=True,
                creationflags=subprocess.DETACHED_PROCESS,
            )
            self.assertEqual(cikti.read_text(encoding="utf-8"), "True True", "çocuk gizli konsol almadı: pencere açar")
