"""MOT-KOS-82: kilit bırakılırken gerçek bir okuyucu dosyayı açık tutuyorsa (Windows WinError 32) bırakma çökmez."""

from __future__ import annotations

import contextlib
import tempfile
import threading
import time
import unittest
from pathlib import Path

from yolharitasi.olay import Kilit


class GercekOkuyucuTest(unittest.TestCase):
    def test_okuyucu_kapaninca_silinir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            k = Kilit(Path(d), bekle=2)
            k.__enter__()
            okuyucu = open(k.yol, encoding="utf-8")  # noqa: SIM115 - bilerek açık tutulur
            threading.Timer(0.3, okuyucu.close).start()
            k.__exit__(None, None, None)  # PermissionError fırlatmamalı
            self.assertFalse(k.yol.exists())

    def test_okuyucu_kapanmazsa_sonraki_yazici_alir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            k = Kilit(Path(d), bekle=2)
            k.silme_suresi = 0.2
            k.__enter__()
            okuyucu = open(k.yol, encoding="utf-8")  # noqa: SIM115
            try:
                k.__exit__(None, None, None)
            finally:
                okuyucu.close()
            t0 = time.monotonic()
            with Kilit(Path(d), bekle=2):
                pass
            self.assertLess(time.monotonic() - t0, 2)

    def test_eszamanli_yazicilar_ve_okuyucular(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            hatalar: list[BaseException] = []
            dur = threading.Event()

            def oku() -> None:
                yol = Path(d) / Kilit(Path(d)).yol.name
                while not dur.is_set():
                    with contextlib.suppress(OSError):
                        yol.read_text(encoding="utf-8")

            def yaz() -> None:
                try:
                    for _ in range(15):
                        with Kilit(Path(d), bekle=10):
                            pass
                except BaseException as e:  # noqa: BLE001
                    hatalar.append(e)

            okuyucular = [threading.Thread(target=oku) for _ in range(2)]
            yazicilar = [threading.Thread(target=yaz) for _ in range(3)]
            for t in okuyucular + yazicilar:
                t.start()
            for t in yazicilar:
                t.join()
            dur.set()
            for t in okuyucular:
                t.join()
            self.assertEqual(hatalar, [])


if __name__ == "__main__":
    unittest.main()
