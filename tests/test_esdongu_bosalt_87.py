"""MOT-KOS-87: sürücünün `[ ]` geri alışı (`esdongu._bosalt`) olay kilidi altında yazar; işçinin `yh bitti` yazısıyla
yarışıp onu silmez."""

from __future__ import annotations

import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from yolharitasi import esdongu, islem, olay


class BosaltKilitTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.ayar = SimpleNamespace(durum_dizini=Path(self._tmp.name))

    def test_yazi_kilit_altinda(self) -> None:
        gorulen: list[bool] = []

        def kutu(ayar: object, kimlik: str, yeni: str) -> None:
            gorulen.append((Path(self._tmp.name) / olay.KILIT).exists())

        with mock.patch.object(islem, "_kutu", side_effect=kutu):
            esdongu._bosalt(self.ayar, "mot-x-1")  # type: ignore[arg-type]
        self.assertEqual(gorulen, [True])
        self.assertFalse((Path(self._tmp.name) / olay.KILIT).exists())

    def test_baska_yazici_bitene_kadar_bekler(self) -> None:
        sira: list[str] = []

        def kutu(ayar: object, kimlik: str, yeni: str) -> None:
            sira.append("bosalt")

        with mock.patch.object(islem, "_kutu", side_effect=kutu):
            with olay.Kilit(Path(self._tmp.name)):
                t = threading.Thread(target=esdongu._bosalt, args=(self.ayar, "mot-x-1"))
                t.start()
                time.sleep(0.3)
                sira.append("bitti")  # işçinin `yh bitti` yazısı kilit içinde
            t.join(10)
        self.assertFalse(t.is_alive())
        self.assertEqual(sira, ["bitti", "bosalt"])


if __name__ == "__main__":
    unittest.main()
