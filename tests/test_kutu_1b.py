"""MOT-KOS-97b: `yh kutu [--json]` bekleyen soruları bütün projelerden listeler."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import cli, kutu, sozlesme


class KutuListeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        p = mock.patch.dict(os.environ, {"YH_EV": self._d.name})
        p.start()
        self.addCleanup(p.stop)
        self.kok = Path(self._d.name)

    def _cli(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main([*arg])
        return kod or 0, cikti.getvalue()

    def test_bos(self) -> None:
        self.assertIn("bekleyen soru yok", kutu.komut())

    def test_iki_projeden_bekleyenler_kapali_yok(self) -> None:
        a = kutu.ekle("pa", self.kok / "a", "Soru A?", ["X", "Y"], "X", madde="M-1")
        kutu.ekle("pb", self.kok / "b", "Soru B?", ["X", "Y"], "Y")
        kutu.kapat(a["kimlik"], "X")
        m = kutu.komut()
        self.assertIn("Soru B?", m)
        self.assertNotIn("Soru A?", m)
        kutu.ekle("pa", self.kok / "a", "Soru C?", ["X", "Y"], "X")
        self.assertIn("2 bekleyen", kutu.komut())

    def test_json(self) -> None:
        kutu.ekle("pa", self.kok / "a", "Soru?", ["X", "Y"], "X")
        veri = json.loads(kutu.komut(True))  # P06: {"sozlesme": "v1", "sorular": [...]}
        self.assertEqual(veri["sozlesme"], "v1")
        self.assertEqual(len(veri["sorular"]), 1)
        self.assertEqual(veri["sorular"][0]["soru"], "Soru?")

    def test_komut_girisi(self) -> None:
        kutu.ekle("pa", self.kok / "a", "Soru?", ["X", "Y"], "X")
        kod, cikti = self._cli("--kok", str(self.kok), "kutu", "--json")
        self.assertEqual(kod, 0)
        self.assertEqual(sozlesme.kutu_sorulari(json.loads(cikti))[0]["proje"], "pa")

    def test_okuyucu_iki_bicimi_de_alir(self) -> None:
        """P06: v1 nesnesi ve v1 öncesi düz liste aynı sonucu verir; tanınmayan biçim reddedilir."""
        kutu.ekle("pa", self.kok / "a", "Soru?", ["X", "Y"], "X")
        yeni = json.loads(kutu.komut(True))
        eski = yeni["sorular"]  # v1 öncesi çıktı
        self.assertEqual(sozlesme.kutu_sorulari(yeni), sozlesme.kutu_sorulari(eski))
        self.assertEqual(sozlesme.kutu_sorulari({"sorular": []}), [])
        for bozuk in ({"sozlesme": "v2", "sorular": []}, {"sozlesme": "v1"}, "metin", [1, 2]):
            with self.assertRaises(ValueError):
                sozlesme.kutu_sorulari(bozuk)


if __name__ == "__main__":
    unittest.main()
