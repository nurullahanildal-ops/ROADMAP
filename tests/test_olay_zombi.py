"""olay.pid_canli Linux'ta zombi süreci canlı sayıyordu: `os.kill(pid, 0)` zombiye de başarı döner. Kilit sahibi ölmüş
ama ebeveyni toplamamışsa bayat kilit hiç silinmezdi. `_zombi` `/proc/<pid>/stat` durum harfini okur."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import olay


def stat(icerik: str):  # type: ignore[no-untyped-def]
    def oku(yol: Path, *a: object, **k: object) -> str:
        if str(yol).replace("\\", "/") != "/proc/4242/stat":
            raise AssertionError(f"beklenmeyen yol: {yol}")
        return icerik

    return mock.patch.object(Path, "read_text", oku)


class ZombiTesti(unittest.TestCase):
    def test_durum_z_zombi(self) -> None:
        with stat("4242 (yh) Z 1 4242 4242 0 -1"):
            self.assertTrue(olay._zombi(4242))

    def test_calisan_ve_uyuyan_zombi_degil(self) -> None:
        for durum in ("R", "S", "D", "T"):
            with self.subTest(durum=durum), stat(f"4242 (yh) {durum} 1 4242"):
                self.assertFalse(olay._zombi(4242))

    def test_ad_parantez_ve_z_icerse_son_parantez_sonrasi_okunur(self) -> None:
        with stat("4242 (kötü ) Z (ad) S 1 4242"):
            self.assertFalse(olay._zombi(4242))
        with stat("4242 (a) S) Z 1 4242"):
            self.assertTrue(olay._zombi(4242))

    def test_okunamazsa_zombi_degil(self) -> None:
        with mock.patch.object(Path, "read_text", side_effect=FileNotFoundError("/proc yok")):
            self.assertFalse(olay._zombi(4242))
        with stat("bozuk"):
            self.assertFalse(olay._zombi(4242))


class PidCanliPosixTesti(unittest.TestCase):
    """POSIX dalı: os.kill başarılı olsa da zombi canlı sayılmaz."""

    def kos(self, kill: object = None, zombi: bool = False) -> bool:
        with mock.patch.object(olay.os, "name", "posix"), mock.patch.object(olay.os, "kill", create=True,
                                                                             side_effect=kill), \
                mock.patch.object(olay, "_zombi", return_value=zombi) as z:
            sonuc = olay.pid_canli(4242)
        self.z = z
        return sonuc

    def test_canli_surec(self) -> None:
        self.assertTrue(self.kos())

    def test_zombi_canli_sayilmaz(self) -> None:
        self.assertFalse(self.kos(zombi=True))
        self.z.assert_called_once_with(4242)

    def test_surec_yok(self) -> None:
        self.assertFalse(self.kos(kill=ProcessLookupError()))

    def test_baska_kullanicinin_sureci_canli_ama_zombiyse_degil(self) -> None:
        self.assertTrue(self.kos(kill=PermissionError()))
        self.assertFalse(self.kos(kill=PermissionError(), zombi=True))

    def test_gecersiz_pid(self) -> None:
        self.assertFalse(olay.pid_canli(0))


if __name__ == "__main__":
    unittest.main()
