"""Okuyucu geri bağlantıları (MOT-HRT-19c): bu nota bağlanan notlar; önbellek dosya değişince düşer. Node yoksa atlanır."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
KOKPIT = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")

# Aynı süreçte üç tur: ilk tarama, değişmeden tekrar, değişiklik sonrası. Önbellek okuma sayısını taşır.
BETIK = """
const e = require(process.argv[1]);
const fs = require('fs'), path = require('path');
const kok = process.argv[2], y = path.join(kok, 'yol-haritasi');
const ob = e.geriOnbellekYeni();
const ad = (l) => l.map((n) => n.ad);
const r1 = ad(e.geriBaglar(kok, 'Hedef.md', [], ob)); const o1 = ob.okunan;
const r2 = ad(e.geriBaglar(kok, 'Hedef.md', [], ob)); const o2 = ob.okunan;
fs.writeFileSync(path.join(y, 'c.md'), 'artık [[Hedef|takma]] bağlı ve daha uzun');
fs.unlinkSync(path.join(y, 'a.md'));
const r3 = ad(e.geriBaglar(kok, 'Hedef.md', [], ob)); const o3 = ob.okunan;
const n = e.notOku(kok, 'Hedef.md', []);
console.log(JSON.stringify({r1, o1, r2, o2, r3, o3, boy: ob.dosya.size, geri: ad(n.geri)}));
"""


@unittest.skipUnless(NODE, "node kurulu değil")
class GeriBagTest(unittest.TestCase):
    def test_geri_bag_ve_onbellek(self) -> None:
        assert NODE is not None
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            y = kok / "yol-haritasi"
            (y / "alt").mkdir(parents=True)
            (y / "Hedef.md").write_text("kendine [[Hedef]] bağ sayılmaz", encoding="utf-8")
            (y / "a.md").write_text("bkz [[Hedef#Bölüm]]", encoding="utf-8")
            (y / "alt" / "b.md").write_text("bkz [[alt/../Hedef]] değil, [[hedef]]", encoding="utf-8")
            (y / "c.md").write_text("bağ yok", encoding="utf-8")
            (y / "d.md").write_text("[[Hedefli]] benzer ad sayılmaz", encoding="utf-8")
            r = subprocess.run([NODE, "-e", BETIK, str(EXT), str(kok)], capture_output=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            d = json.loads(r.stdout)
            self.assertEqual(d["r1"], ["a", "b"])
            self.assertEqual(d["o1"], 5)  # beş dosya ilk turda okunur
            self.assertEqual(d["r2"], ["a", "b"])
            self.assertEqual(d["o2"], 5)  # değişmeyen dosya yeniden okunmaz
            self.assertEqual(d["r3"], ["b", "c"])  # c bağlandı, a silindi
            self.assertEqual(d["o3"], 6)  # yalnız değişen c yeniden okundu
            self.assertEqual(d["boy"], 4)  # silinen a önbellekten düştü
            self.assertEqual(d["geri"], ["b", "c"])  # notOku sonucu geri listesini taşır

    def test_izinsiz_hedef_bos(self) -> None:
        assert NODE is not None
        with tempfile.TemporaryDirectory() as t:
            kod = "const e=require(process.argv[1]);console.log(JSON.stringify(e.geriBaglar(process.argv[2],'../x.md',[])))"
            r = subprocess.run([NODE, "-e", kod, str(EXT), t], capture_output=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout), [])

    def test_okuyucu_cizer(self) -> None:
        assert NODE is not None
        kod = (
            "const k=require(process.argv[1]);"
            "const a=k.okuyucuHtml({ok:true,ad:'H',yol:'H.md',md:'x',geri:[{yol:'/v/a.md',ad:'a<b'}]});"
            "const b=k.okuyucuHtml({ok:true,ad:'H',yol:'H.md',md:'x',geri:[]});"
            "const c=k.okuyucuHtml({ok:true,ad:'H',yol:'H.md',md:'x'});"
            "console.log(JSON.stringify({a,b,c}))"
        )
        r = subprocess.run([NODE, "-e", kod, str(KOKPIT)], capture_output=True, encoding="utf-8", env=os.environ)
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertIn("Geri bağlantılar (1)", d["a"])
        self.assertIn('class="arasec" data-yol="/v/a.md"', d["a"])  # tıklayınca okuyucuda açılır
        self.assertIn("a&lt;b", d["a"])
        self.assertIn("bağlanan not yok", d["b"])
        self.assertNotIn("geribag", d["c"])


if __name__ == "__main__":
    unittest.main()
