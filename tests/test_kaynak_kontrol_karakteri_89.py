"""MOT-BAS-89: kaynakta görünmez kontrol karakteri (ör. backspace) kalmaz.

Bash heredoc içinde yazılan `\b` tek `\b`ye dönüp gerçek backspace baytı olur; regex sessizce bozulur.
"""

from __future__ import annotations

import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
IZINLI = {"\t", "\n", "\r", "\x0c"}  # sekme, satır sonu, sayfa sonu
KLASORLER = ("motor", "tests")


def kontrol_karakterleri(metin: str) -> list[tuple[int, str]]:
    sonuc = []
    for no, satir in enumerate(metin.split("\n"), 1):
        for ch in satir:
            if ord(ch) < 32 and ch not in IZINLI:
                sonuc.append((no, hex(ord(ch))))
    return sonuc


class KaynakKontrolKarakteriTest(unittest.TestCase):
    def test_dedektor_backspace_yakalar(self) -> None:
        self.assertEqual(kontrol_karakterleri("a\x08b\nc"), [(1, "0x8")])
        self.assertEqual(kontrol_karakterleri("düz\tmetin\r\n"), [])

    def test_py_kaynaklarinda_kontrol_karakteri_yok(self) -> None:
        kotu = []
        for klasor in KLASORLER:
            for yol in sorted((KOK / klasor).rglob("*.py")):
                for no, kod in kontrol_karakterleri(yol.read_text(encoding="utf-8")):
                    kotu.append(f"{yol.relative_to(KOK).as_posix()}:{no} {kod}")
        self.assertEqual(kotu, [], "kaynakta kontrol karakteri (heredoc ters bölü?): " + ", ".join(kotu))


if __name__ == "__main__":
    unittest.main()
