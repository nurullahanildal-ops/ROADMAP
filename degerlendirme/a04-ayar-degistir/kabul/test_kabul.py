import tomllib
import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_ayar(self):
        metin = Path("ayar.toml").read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertEqual(tomllib.loads(metin)["sunucu"]["port"], 9090)
        self.assertEqual(metin, '[sunucu]\nadres = "127.0.0.1"\nport = 9090\nzaman_asimi = 30\n\n[gunluk]\nduzey = "bilgi"\n')  # noqa: E501
