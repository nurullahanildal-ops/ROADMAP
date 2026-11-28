"""Eklenti not araması (MOT-HRT-20a): ad + gövde, en çok 50, izinli kök; sonuç okuyucuda açılır. Node yoksa atlanır."""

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
class NotAraTest(unittest.TestCase):
    def ara(self, kok: Path, q: str, ek: list[str] | None = None) -> dict[str, object]:
        kod = (
            "const e=require(process.argv[1]);"
            "console.log(JSON.stringify(e.notAra(process.argv[2],process.argv[3],JSON.parse(process.argv[4]))))"
        )
        r = js(kod, str(EXT), str(kok), q, json.dumps(ek or []))
        assert isinstance(r, dict)
        return r

    def test_ad_ve_govde(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            y = kok / "yol-haritasi"
            (y / "_durum").mkdir(parents=True)
            (y / "Kaplan notu.md").write_text("hiç alakasız", encoding="utf-8")
            (y / "b.md").write_text("satır bir\nBurada KAPLAN geçiyor", encoding="utf-8")
            (y / "c.md").write_text("yok", encoding="utf-8")
            (y / "_durum" / "d.md").write_text("kaplan", encoding="utf-8")
            r = self.ara(kok, "kaplan")
            adlar = [n["ad"] for n in r["sonuc"]]  # type: ignore[index, attr-defined]
            self.assertEqual(adlar, ["Kaplan notu", "b"])  # ad önce, _durum dışarıda
            self.assertFalse(r["kesildi"])
            self.assertIn("KAPLAN", r["sonuc"][1]["ek"])  # type: ignore[index]

    def test_en_cok_50(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            (kok / "yol-haritasi").mkdir()
            for i in range(60):
                (kok / "yol-haritasi" / f"n{i}.md").write_text("aranan", encoding="utf-8")
            r = self.ara(kok, "aranan")
            self.assertEqual(len(r["sonuc"]), 50)  # type: ignore[arg-type]
            self.assertTrue(r["kesildi"])

    def test_kisa_sorgu_bos_ve_ek_kasa(self) -> None:
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as ek:
            kok = Path(t)
            (kok / "yol-haritasi").mkdir()
            (kok / "disari.md").write_text("zeytin", encoding="utf-8")
            (Path(ek) / "e.md").write_text("zeytin", encoding="utf-8")
            self.assertEqual(self.ara(kok, "z")["sonuc"], [])
            self.assertEqual(self.ara(kok, "zeytin")["sonuc"], [])  # kök dışı okunmaz
            self.assertEqual([n["ad"] for n in self.ara(kok, "zeytin", [ek])["sonuc"]], ["e"])  # type: ignore[index, attr-defined]

    def test_panel_sonuc_listesi_ve_okuyucu(self) -> None:
        kod = (
            "const k=require(process.argv[1]);"
            "const h=k.araSonucHtml({q:'a',sonuc:[{yol:'/x/<b>.md',ad:'<b>',ek:'ek'}],kesildi:false});"
            "console.log(JSON.stringify([h,k.araSonucHtml({q:'zz',sonuc:[]}),k.araSonucHtml({})]))"
        )
        h = js(kod, str(KOKPIT))
        assert isinstance(h, list)
        self.assertIn('class="arasec"', h[0])
        self.assertIn('data-yol="/x/&lt;b&gt;.md"', h[0])
        self.assertNotIn("<b>", h[0])
        self.assertIn("bulunamadı", h[1])
        self.assertEqual(h[2], "")
        html = HTML.read_text(encoding="utf-8")
        self.assertIn("arasec", html)
        self.assertIn("{ ara: { q: suz.q } }", html)


if __name__ == "__main__":
    unittest.main()
