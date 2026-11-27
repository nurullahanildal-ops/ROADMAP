"""yh-agac eklentisinin node sınaması (sahte obsidian + sahte DOM): tests/js/agac_sinama.js. Node yoksa atlanır."""

from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

JS = Path(__file__).resolve().parent / "js" / "agac_sinama.js"
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node kurulu değil: eklenti sınaması atlandı")
class AgacEklentisiNodeTesti(unittest.TestCase):
    def test_node_sinamasi_gecer(self) -> None:
        assert NODE is not None
        r = subprocess.run([NODE, "--test", str(JS)], capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-2000:])


if __name__ == "__main__":
    unittest.main()
