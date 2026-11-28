"""Eklenti not isteği (MOT-HRT-19a): yol doğrulama, ön bilgi atma, alan sadeleştirme, md çizici. Node yoksa atlanır."""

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
NODE = shutil.which("node")


def js(kod: str, *argv: str) -> object:
    assert NODE is not None
    r = subprocess.run([NODE, "-e", kod, *argv], capture_output=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@unittest.skipUnless(NODE, "node kurulu değil")
class NotIstegiTest(unittest.TestCase):
    def test_yol_dogrulama(self) -> None:
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as ek:
            kok = Path(t)
            (kok / "yol-haritasi").mkdir()
            (kok / "yol-haritasi" / "a.md").write_text("x", encoding="utf-8")
            (kok / "disari.md").write_text("x", encoding="utf-8")
            (kok / "yol-haritasi" / "k.txt").write_text("x", encoding="utf-8")
            (Path(ek) / "e.md").write_text("x", encoding="utf-8")
            kod = (
                "const e=require(process.argv[1]);const [k,ek]=[process.argv[2],process.argv[3]];"
                "const o=(r,x)=>e.notYolu(k,r,x)!==null;"
                "console.log(JSON.stringify([o('a.md'),o('../disari.md'),o('k.txt'),o('yok.md'),"
                "o(ek+'/e.md'),o(ek+'/e.md',[ek]),o('')]))"
            )
            self.assertEqual(js(kod, str(EXT), str(kok), ek), [True, False, False, False, False, True, False])

    def test_on_bilgi_atilir_alanlar_sadelesir(self) -> None:
        girdi = "---\nbaslik: x\n---\n# Baş\n- [ ] **1a** iş [id:: m1] ^m1\n  - kaynak:: [[F]]\n  - amaç:: düz söz\n"
        kod = "const e=require(process.argv[1]);console.log(JSON.stringify(e.notSadelestir(process.argv[2])))"
        s = js(kod, str(EXT), girdi)
        self.assertEqual(s, "# Baş\n- [ ] **1a** iş\n  - amaç: düz söz")

    def test_not_oku_disari_reddeder(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            (kok / "yol-haritasi").mkdir()
            (kok / "yol-haritasi" / "n.md").write_text("---\na: 1\n---\nmerhaba", encoding="utf-8")
            kod = (
                "const e=require(process.argv[1]);"
                "console.log(JSON.stringify([e.notOku(process.argv[2],'n.md'),e.notOku(process.argv[2],'../x.md')]))"
            )
            iyi, kotu = js(kod, str(EXT), str(kok))  # type: ignore[misc]
            self.assertTrue(iyi["ok"])
            self.assertEqual((iyi["ad"], iyi["md"]), ("n", "merhaba"))
            self.assertFalse(kotu["ok"])

    def test_md_cizici(self) -> None:
        kod = "const k=require(process.argv[1]);console.log(JSON.stringify(k.mdCiz(process.argv[2])))"
        h = str(js(kod, str(KOKPIT), "# B\n- [ ] **x** [[Not#b|ad]] <script>\n\n`c` *e*"))
        parcalar = ("<h1>B</h1>", "<strong>x</strong>", 'data-not="Not">ad</a>', "&lt;script&gt;")
        for parca in parcalar + ("<code>c</code>", "<em>e</em>", "☐"):
            self.assertIn(parca, h)
        self.assertNotIn("<script>", h)


if __name__ == "__main__":
    unittest.main()
