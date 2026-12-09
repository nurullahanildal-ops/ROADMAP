import json
import subprocess
import unittest
from pathlib import Path

from yolharitasi import haritaveri
from yolharitasi.eko import sema

KOK = Path(__file__).resolve().parent.parent


def _js(ifade: str):
    c = subprocess.run(["node", "-e", f"const k=require('./harita/kokpit.js');process.stdout.write(JSON.stringify({ifade}))"],
                       cwd=KOK, capture_output=True, text=True, encoding="utf-8")
    assert c.returncode == 0, c.stderr
    return json.loads(c.stdout)


class EkoSemaUyariTesti(unittest.TestCase):
    def test_beklenen_surum_motorla_ayni(self):
        self.assertEqual(_js("k.EKO_SEMA_BEKLENEN"), haritaveri.EKO_SEMA)
        self.assertEqual(_js("k.EKO_SEMA_BEKLENEN"), sema.BICIM)

    def test_uyan_surumde_uyari_yok(self):
        self.assertEqual(_js(f"k.ekoSemaUyari({{sema:{haritaveri.EKO_SEMA}}})"), "")

    def test_fark_gorunur_uyari(self):
        u = _js("k.ekoSemaUyari({sema:99})")
        self.assertIn("role=\"alert\"", u)
        self.assertIn("99", u)

    def test_surum_yoksa_uyari(self):
        for v in ("{}", "null", "'x'"):
            self.assertIn("sürümü yok", _js(f"k.ekoSemaUyari({v})"))


if __name__ == "__main__":
    unittest.main()
