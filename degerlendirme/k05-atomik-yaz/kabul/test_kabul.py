import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import notyaz


class Kabul(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.yol = self.d / "not.md"

    def test_lf_utf8(self):
        notyaz.yaz(self.yol, "çğü\nikinci\n")
        self.assertEqual(self.yol.read_bytes(), "çğü\nikinci\n".encode())

    def test_ustune(self):
        self.yol.write_text("eski", encoding="utf-8")
        notyaz.yaz(self.yol, "yeni\n")
        self.assertEqual(self.yol.read_bytes(), b"yeni\n")
        self.assertEqual(sorted(p.name for p in self.d.iterdir()), ["not.md"])

    def test_hata_eskiyi_korur(self):
        self.yol.write_text("eski not\n", encoding="utf-8", newline="\n")
        with self.assertRaises(UnicodeEncodeError):
            notyaz.yaz(self.yol, "yarım \ud800 metin")
        self.assertEqual(self.yol.read_bytes(), b"eski not\n")
        self.assertEqual(sorted(p.name for p in self.d.iterdir()), ["not.md"])

    def test_replace_kullanir(self):
        with mock.patch("os.replace", wraps=os.replace) as r:
            notyaz.yaz(self.yol, "x")
        self.assertTrue(r.called)
        self.assertEqual(self.yol.read_text(encoding="utf-8"), "x")
