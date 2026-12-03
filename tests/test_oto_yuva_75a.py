"""MOT-KOS-75a: oto kip yuva sayısı."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import yuva
from yolharitasi.ayar import yukle


class OtoYuvaTesti(unittest.TestCase):
    def ayar(self, kos: str):  # type: ignore[no-untyped-def]
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        k = Path(t.name)
        (k / ".yolharitasi.toml").write_text(f'[proje]\nad = "t"\nkod = "T"\n[kos]\n{kos}\n', encoding="utf-8")
        return yukle(k)

    def test_acik_sayi_sinamasiz(self) -> None:
        self.assertEqual(yuva.genislik_neden(self.ayar("paralel = 2"))[0], 2)

    def test_oto_sinama_yok(self) -> None:
        n, neden = yuva.genislik_neden(self.ayar('paralel = "oto"'))
        self.assertEqual(n, 1)
        self.assertIn("sınama yok / geçmedi", neden)

    def test_oto_sinama_gecti_tavan(self) -> None:
        a = self.ayar('paralel = "oto"\ntavan = 2')
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(True, "ok")):
            self.assertEqual(yuva.genislik(a), 2)
        a = self.ayar('paralel = "oto"')
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(True, "ok")):
            self.assertEqual(yuva.genislik(a), 3)
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(False, "x")):
            self.assertEqual(yuva.genislik(a), 1)


if __name__ == "__main__":
    json.dumps({})
    unittest.main()
