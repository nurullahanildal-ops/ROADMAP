import json
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


class PanelKayitTesti(unittest.TestCase):
    def test_kayit_semali_ve_benzersiz(self):
        js = ("const k=require('./harita/kokpit.js');"
              "process.stdout.write(JSON.stringify({r:k.panelKayit(),b:k.panelBul('yol'),y:k.panelBul('yok')}))")
        c = subprocess.run(["node", "-e", js], cwd=KOK, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(c.returncode, 0, c.stderr)
        d = json.loads(c.stdout)
        ids = [r["kimlik"] for r in d["r"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(r["sema"] == "panel.v1" and r["baslik"] for r in d["r"]))
        self.assertEqual(d["b"]["kimlik"], "yol")
        self.assertIsNone(d["y"])


if __name__ == "__main__":
    unittest.main()
