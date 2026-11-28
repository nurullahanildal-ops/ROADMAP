"""BEYİN sekmesi (MOT-HRT-22b): ek kasadaki 00_INDEX.md açılır, bağ ve arama çalışır, yazma yok. Node yoksa atlanır."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
KOKPIT = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")


def js(kod: str, *argv: str) -> object:
    assert NODE is not None
    r = subprocess.run([NODE, "-e", kod, *argv], capture_output=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@unittest.skipUnless(NODE, "node kurulu değil")
class BeyinTest(unittest.TestCase):
    def test_indeks_bag_ve_arama(self) -> None:
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as b:
            kok = Path(t)
            (kok / "yol-haritasi").mkdir()
            (Path(b) / "Hatalar").mkdir()
            (Path(b) / "00_INDEX.md").write_text("# İndeks\n[[Hatalar/yama]]", encoding="utf-8")
            (Path(b) / "Hatalar" / "yama.md").write_text("kıl diken sorunu", encoding="utf-8")
            kod = (
                "const e=require(process.argv[1]);const k=process.argv[2],ek=[process.argv[3]];"
                "const y=e.beyinIndeks(k,ek);"
                "console.log(JSON.stringify([y&&e.notOku(k,y,ek).ad,e.beyinIndeks(k,[]),"
                "e.notOku(k,'Hatalar/yama.md',ek).ok,e.notAra(k,'diken',ek).sonuc.map(x=>x.ad)]))"
            )
            r = js(kod, str(EXT), str(kok), b)
            self.assertEqual(r, ["00_INDEX", None, True, ["yama"]])

    def test_ek_kasa_yoksa_dugme_yok_ve_yazma_yok(self) -> None:
        kod = (
            "const k=require(process.argv[1]);const a=k.ustSerit({serit:{}},{});k.beyinVarYap(true);"
            "const b=k.ustSerit({serit:{}},{});k.beyinVarYap(false);console.log(JSON.stringify([a,b]))"
        )
        a, b = js(kod, str(KOKPIT))  # type: ignore[misc]
        self.assertNotIn('class="beyin"', a)
        self.assertIn('class="beyin"', b)
        ext = EXT.read_bytes().decode("utf-8")
        self.assertNotIn("writeFile", ext)
        self.assertIn("{ beyin: true }", HTML.read_text(encoding="utf-8"))

    def test_ek_kasalar_ayari_bos_ve_depoda_yol_yok(self) -> None:
        paket = json.loads((EXT.parent / "package.json").read_text(encoding="utf-8"))
        ayar = paket["contributes"]["configuration"]["properties"]["yh.ekKasalar"]
        self.assertEqual(ayar["type"], "array")
        self.assertEqual(ayar["default"], [])
        ext = EXT.read_bytes().decode("utf-8")
        self.assertIn('getConfiguration("yh").get("ekKasalar")', ext)
        for metin in (ext, json.dumps(paket)):
            self.assertNotRegex(metin, r"[A-Za-z]:\\Users|3D-PROJELER|BEYIN")


if __name__ == "__main__":
    unittest.main()
