"""Önlem: alt süreç çıktısı Windows'ta cp1254 gelirse okuyucu ölür, stdout None kalır.

Testte `text=True` ile alt süreç çalıştıran her çağrı `encoding` de vermeli.
"""

import ast
import unittest
from pathlib import Path

TESTLER = Path(__file__).parent
CAGRILAR = {"run", "check_output", "Popen"}


def _eksikler() -> list[str]:
    bulunan: list[str] = []
    for yol in sorted(TESTLER.glob("*.py")):
        agac = ast.parse(yol.read_text(encoding="utf-8"))
        for n in ast.walk(agac):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in CAGRILAR:
                k = {x.arg for x in n.keywords}
                if ({"text", "universal_newlines"} & k) and "encoding" not in k:
                    bulunan.append(f"{yol.name}:{n.lineno}")
    return bulunan


class AltSurecKodlamaTesti(unittest.TestCase):
    def test_text_true_olan_cagri_encoding_verir(self) -> None:
        self.assertEqual(_eksikler(), [], 'text=True yanına encoding="utf-8", errors="replace" ekle')


if __name__ == "__main__":
    unittest.main()
