# ruff: noqa: E501
"""Panelde Komutlar sekmesi (MOT-HRT-27a): veri `commands/` ile eşleşir; sekme komut, ne yapar, ne zaman, tarifler,
sıradaki adım vurgusu ve kopyala düğmesini çizer."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from yolharitasi import komutlar

KOK = Path(__file__).resolve().parent.parent
KOKPIT = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")


def node(veri: dict, kod: str) -> str:
    betik = "const k=require(process.argv[1]);const v=JSON.parse(process.argv[2]);" + kod
    r = subprocess.run([NODE or "node", "-e", betik, str(KOKPIT), json.dumps(veri)], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


class VeriTest(unittest.TestCase):
    def test_her_komut_dosyasi_listede_ve_ne_zaman_dolu(self) -> None:
        dosyalar = {"/" + p.stem for p in (KOK / "commands").glob("*.md")}
        liste = komutlar.komutlar()["liste"]
        self.assertEqual({c["ad"] for c in liste}, dosyalar)
        for c in liste:
            self.assertTrue(c["ne"], c["ad"])
            self.assertTrue(c["zaman"], c["ad"])

    def test_yedi_tarif_ve_yarim_proje_sirasi(self) -> None:
        t = {x["anahtar"]: x for x in komutlar.komutlar()["tarifler"]}
        self.assertEqual(set(t), {"yeni", "yarim", "gunduz", "gece", "fikir", "sorgu", "yayin"})
        self.assertEqual([a["komut"] for a in t["yarim"]["adimlar"]], ["/yh-kur", "/yh sorular", "/yh-kos"])
        self.assertNotIn("/yh-sorgula", [a["komut"] for a in t["yarim"]["adimlar"]])

    def test_siradaki_adim_asamaya_gore(self) -> None:
        def s(k: str, **kw: object) -> int:
            return next(x["siradaki"] for x in komutlar.komutlar(**kw)["tarifler"] if x["anahtar"] == k)  # type: ignore[arg-type]
        self.assertEqual(s("yarim", kurulu=False), 0)
        self.assertEqual(s("yarim", kurulu=True, soru=2), 1)
        self.assertEqual(s("yarim", kurulu=True, soru=0), 2)
        self.assertEqual(s("gece", canli=True), 1)
        self.assertEqual(s("gece", canli=False), 0)


@unittest.skipUnless(NODE, "node yok")
class SekmeTest(unittest.TestCase):
    def test_sekme_komut_tarif_siradaki_ve_kopyala(self) -> None:
        veri = {"komutlar": komutlar.komutlar(kurulu=True, soru=1)}
        h = node(veri, "process.stdout.write(k.komutlarHtml(v))")
        for c in veri["komutlar"]["liste"]:
            self.assertIn(c["ad"], h)
            self.assertIn(c["zaman"], h)
        self.assertIn("Tarifler", h)
        self.assertEqual(h.count('aria-current="step"'), 7)  # tarif başına bir sıradaki adım
        self.assertIn('data-metin="/yh sorular"', h)
        self.assertIn("sıradaki", h)

    def test_yerlesim_iki_sekme_ve_secim(self) -> None:
        veri = {"komutlar": komutlar.komutlar()}
        k = "k.sekmeYap('komutlar');const a=k.yerlesimHtml(v,{},null);k.sekmeYap('pano');const b=k.yerlesimHtml(v,{},null);process.stdout.write(JSON.stringify([a,b]))"
        a, b = json.loads(node(veri, k))
        self.assertIn('data-sekme="komutlar"', a)
        self.assertIn('id="komutlar" class="sekmegovde">', a)
        self.assertIn('id="panoSekme" hidden', a)
        self.assertIn('id="komutlar" class="sekmegovde" hidden', b)

    def test_sayfada_sekme_ve_kopya_islemi(self) -> None:
        s = HTML.read_text(encoding="utf-8")
        self.assertIn('t.closest(".sekme")', s)
        self.assertIn("clipboard.writeText", s)


if __name__ == "__main__":
    unittest.main()
