"""Eklenti bağ çözücü (MOT-HRT-19b-1): [[ad]], [[ad#bölüm]], [[ad|takma]] not yoluna çözülür. Node yoksa atlanır."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")


def bag(kok: Path, ek: Path, girdi: str) -> dict[str, object]:
    assert NODE is not None
    kod = (
        "const e=require(process.argv[1]);"
        "console.log(JSON.stringify(e.bagCoz(process.argv[2],process.argv[4],[process.argv[3]])))"
    )
    r = subprocess.run([NODE, "-e", kod, str(EXT), str(kok), str(ek), girdi], capture_output=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    out: dict[str, object] = json.loads(r.stdout)
    return out


@unittest.skipUnless(NODE, "node kurulu değil")
class BagCozTest(unittest.TestCase):
    def test_uc_bicim_ve_cozulmeyen(self) -> None:
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as e:
            kok, ek = Path(t), Path(e)
            (kok / "yol-haritasi" / "alanlar").mkdir(parents=True)
            (kok / "yol-haritasi" / "alanlar" / "Not A.md").write_text("x", encoding="utf-8")
            (ek / "Hatalar").mkdir()
            (ek / "Hatalar" / "ders.md").write_text("x", encoding="utf-8")
            a = bag(kok, ek, "[[Not A]]")
            self.assertTrue(a["cozuldu"])
            self.assertTrue(str(a["yol"]).endswith("Not A.md"))
            b = bag(kok, ek, "[[Not A#Giriş]]")
            self.assertEqual((b["cozuldu"], b["bolum"], b["takma"]), (True, "Giriş", ""))
            c = bag(kok, ek, "[[not a|Takma Ad]]")
            self.assertEqual((c["cozuldu"], c["takma"], c["ad"]), (True, "Takma Ad", "not a"))
            d = bag(kok, ek, "[[ders#x|y]]")
            self.assertEqual((d["cozuldu"], d["bolum"], d["takma"]), (True, "x", "y"))
            z = bag(kok, ek, "[[yok]]")
            self.assertEqual((z["cozuldu"], z["yol"]), (False, None))
            self.assertFalse(bag(kok, ek, "[[]]")["cozuldu"])


if __name__ == "__main__":
    unittest.main()
