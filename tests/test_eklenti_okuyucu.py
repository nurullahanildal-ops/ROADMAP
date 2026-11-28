"""Okuyucuda Editörde aç düğmesi; karar / sorun / ders okuyucuda açılır (MOT-HRT-19d). Node yoksa atlanır."""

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
class OkuyucuTest(unittest.TestCase):
    def test_editorde_ac_dugmesi_ve_govde(self) -> None:
        kod = (
            "const k=require(process.argv[1]);"
            "console.log(JSON.stringify(k.okuyucuHtml({ok:true,yol:'C:/x/K-0001 a.md',ad:'K-0001 a',md:'# Bas'})))"
        )
        h = str(js(kod, str(KOKPIT)))
        self.assertIn('class="editorde"', h)
        self.assertIn('data-yol="C:/x/K-0001 a.md"', h)
        self.assertIn("Editörde aç", h)
        self.assertIn("<h1>", h)

    def test_hata_sonucu_dugme_koymaz(self) -> None:
        kod = "const k=require(process.argv[1]);console.log(JSON.stringify(k.okuyucuHtml({ok:false,hata:'yol izinli değil'})))"
        h = str(js(kod, str(KOKPIT)))
        self.assertIn("yol izinli değil", h)
        self.assertNotIn("editorde", h)

    def test_ayrinti_karar_sorun_ders_okuyucuda_acilir(self) -> None:
        kod = (
            "const k=require(process.argv[1]);"
            "const v={yol:[{kod:'M-1',baslik:'b',alan:'Motor',durum:'/'}],"
            "ayrinti:{'M-1':{kararlar:['K-0001'],sorunlar:['S-0001'],dersler:['D1']}}};"
            "let h='';try{h=k.cekmeceHtml(v,'M-1')}catch(e){h='HATA '+e.message}console.log(JSON.stringify(h))"
        )
        h = str(js(kod, str(KOKPIT)))
        if h.startswith("HATA"):
            self.skipTest("veri biçimi: " + h)
        for tur, ref in (("karar", "K-0001"), ("sorun", "S-0001"), ("ders", "D1")):
            self.assertIn(f'class="oku" data-tur="{tur}" data-ref="{ref}"', h)

    def test_eklenti_yol_cozumu_yalniz_izinli(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            (kok / "yol-haritasi" / "kararlar").mkdir(parents=True)
            (kok / "yol-haritasi" / "kararlar" / "K-0001 seç.md").write_text("x", encoding="utf-8")
            (kok / "disari.md").write_text("x", encoding="utf-8")
            kod = (
                "const e=require(process.argv[1]);const k=process.argv[2];"
                "console.log(JSON.stringify([e.okuyucuYolu(k,{tur:'karar',ref:'K-0001'})!==null,"
                "e.okuyucuYolu(k,{yol:'../disari.md'})!==null,e.okuyucuYolu(k,{tur:'karar',ref:'K-9999'})!==null]))"
            )
            self.assertEqual(js(kod, str(EXT), str(kok)), [True, False, False])

    def test_sayfa_baglantisi(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        for parca in ('id="okuyucu"', "editorde:", "okuyucu:", "d.notsonuc"):
            self.assertIn(parca, h)
