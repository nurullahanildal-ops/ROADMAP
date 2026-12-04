"""MOT-BAS-157 önlemi: uzak ajan istemi ssh stdin'inden 4 KB üstünde takılır.

Ders: küçük deneme istemi geçti, gerçek boyutlu istem uzak betiği `ReadToEnd`'de bekletti. Önlem: uzak yol gerçek
boyutlu girdiyle sınanır (200, 2000, 8000, 30000 karakter) ve ssh stdin'ine 4096 bayttan büyük veri hiç yazılmaz;
büyük istem ssh açılmadan, dal itilmeden `UzakHazirDegil` olur. Sınanan kural taşıma biçimine bağlı değildir: istem
dosyayla gitmeye başlayınca (MOT-KOS-117) da geçerlidir.
"""

from __future__ import annotations

import contextlib
import io
import unittest
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import uzak_yuva
from yolharitasi.makine import Makine

SINIR = 4096
BOYUTLAR = (200, 2000, 8000, 30000)
M = Makine(ad="ikinci", ssh="kisi@ikinci", kok="C:/proje", cikti="C:/cikti")


class _Girdi(io.StringIO):
    def __init__(self, yazilan: list[str]):
        super().__init__()
        self.yazilan = yazilan

    def write(self, s: str) -> int:
        self.yazilan.append(s)
        return len(s)


class _Surec:
    pid = 1

    def __init__(self, yazilan: list[str]):
        self.stdin = _Girdi(yazilan)
        self.stdout = io.StringIO("YH|kod|0\n")

    def wait(self, timeout: float | None = None) -> int:
        return 0

    def kill(self) -> None:
        pass


class UzakStdinSiniri(KasaTesti):
    def _kos(self, istem: str) -> tuple[list[str], bool, str]:
        """Dönüş: (ssh stdin'ine yazılanlar, dal itildi mi, hazır değil nedeni)."""
        yazilan: list[str] = []
        neden = ""

        def popen(*_a: Any, **_k: Any) -> _Surec:
            return _Surec(yazilan)

        with (
            mock.patch.object(uzak_yuva, "secim_engeli", return_value=""),
            mock.patch.object(uzak_yuva, "_hazirla", return_value=("ad", "a@b")) as hazirla,
            mock.patch.object(uzak_yuva, "_cek", return_value=""),
            mock.patch.object(uzak_yuva.subprocess, "Popen", popen),
            mock.patch.object(uzak_yuva.threading, "Timer", mock.MagicMock()),  # 3600 sn'lik sayaç testi bloklamasın
            mock.patch.object(uzak_yuva.threading.Thread, "start", lambda t: t.run()),
        ):
            try:
                uzak_yuva.calistir(self.ayar, M, "MOT-X-1", istem, "sonnet", "medium", 1, lambda m, bt: ["ssh"])
            except uzak_yuva.UzakHazirDegil as e:
                neden = str(e)
        return yazilan, hazirla.called, neden

    def test_gercek_boyutlarda_stdin_siniri_asilmaz(self) -> None:
        for harf in ("a", "ş"):
            for n in BOYUTLAR:
                with self.subTest(harf=harf, karakter=n), contextlib.suppress(OSError):
                    yazilan, _, _ = self._kos(harf * n)
                    self.assertLessEqual(len("".join(yazilan).encode("utf-8")), SINIR)

    def test_buyuk_istem_dal_itilmeden_reddedilir(self) -> None:
        yazilan, itildi, neden = self._kos("ş" * 30000)
        if not neden:  # istem başka yoldan gidiyor: stdin boş kalmalı
            self.assertEqual(yazilan, [])
            return
        self.assertFalse(itildi)
        self.assertEqual(yazilan, [])


if __name__ == "__main__":
    unittest.main()
