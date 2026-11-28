import json
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from yolharitasi import vsix
from yolharitasi.hata import YhHata


class VsixTest(unittest.TestCase):
    def test_uret_icerik_ve_ayni_bayt(self):
        with tempfile.TemporaryDirectory() as t:
            a = vsix.uret(Path(t) / "a")
            b = vsix.uret(Path(t) / "b")
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as z:
                ad = z.namelist()
                self.assertIn("extension.vsixmanifest", ad)
                self.assertIn("[Content_Types].xml", ad)
                self.assertIn("extension/package.json", ad)
                self.assertIn("extension/extension.js", ad)
                self.assertEqual(json.loads(z.read("extension/package.json"))["name"], "yh-harita")

    def test_paket_sayfa_dosyalarini_ve_motor_yolunu_tasir(self):
        """MOT-HRT-14: kurulu eklenti depo dışında; harita.html / kokpit.js pakette, motor yolu kaynak.json'da."""
        with tempfile.TemporaryDirectory() as t, zipfile.ZipFile(vsix.uret(Path(t))) as z:
            ad = z.namelist()
            self.assertIn("extension/harita/harita.html", ad)
            self.assertIn("extension/harita/kokpit.js", ad)
            motor = json.loads(z.read("extension/kaynak.json"))["motor"]
            self.assertTrue((Path(motor) / "yolharitasi" / "vsix.py").is_file(), motor)
            self.assertIn('Extension=".html"', z.read("[Content_Types].xml").decode("utf-8"))

    @unittest.skipUnless(shutil.which("node"), "node yok")
    def test_kurulu_duzende_sayfa_acilir(self):
        """Paketi ~/.vscode/extensions benzeri bir yere açınca eklenti sayfayı ve motoru kendi içinden bulur."""
        with tempfile.TemporaryDirectory() as t:
            yer = Path(t) / ".vscode" / "extensions" / "yh.yh-harita-0.1.0"
            with zipfile.ZipFile(vsix.uret(Path(t) / "paket")) as z:
                for ad in z.namelist():
                    if ad.startswith("extension/"):
                        hedef = yer / ad[len("extension/"):]
                        hedef.parent.mkdir(parents=True, exist_ok=True)
                        hedef.write_bytes(z.read(ad))
            betik = (
                "const e = require(process.argv[1]);"
                "process.stdout.write(JSON.stringify({kaynak: e.KAYNAK, motor: e.MOTOR, uzun: e.sayfa({}).length}));"
            )
            r = subprocess.run(["node", "-e", betik, str(yer / "extension.js")], capture_output=True, text=True,
                               encoding="utf-8", timeout=60, check=False)
            self.assertEqual(r.returncode, 0, r.stderr)
            v = json.loads(r.stdout)
            self.assertEqual(Path(v["kaynak"]), yer / "harita")
            self.assertTrue((Path(v["motor"]) / "yolharitasi").is_dir(), v["motor"])
            self.assertGreater(v["uzun"], 1000)

    def test_vsix_kaynak_ozetini_tasir(self):
        """MOT-HRT-18: kaynak.json'da özet ve depo yolu var; özet kaynak dosyalarından hesaplanır."""
        with tempfile.TemporaryDirectory() as t, zipfile.ZipFile(vsix.uret(Path(t))) as z:
            bilgi = json.loads(z.read("extension/kaynak.json"))
            self.assertEqual(bilgi["ozet"], vsix.ozet())
            self.assertTrue((Path(bilgi["depo"]) / "eklenti" / "yh-harita").is_dir())

    @unittest.skipUnless(shutil.which("node"), "node yok")
    def test_js_ozeti_python_ile_ayni_ve_eskiyi_yakalar(self):
        betik = (
            "const e = require(process.argv[1]); const b = JSON.parse(process.argv[2]);"
            "process.stdout.write(JSON.stringify({ozet: e.ozet(process.argv[3], process.argv[4]),"
            "taze: e.eskiMi(b), eski: e.eskiMi(Object.assign({}, b, {ozet: 'x'})), yok: e.eskiMi({})}));"
        )
        depo = vsix.KAYNAK.parent.parent
        bilgi = {"depo": depo.as_posix(), "ozet": vsix.ozet()}
        r = subprocess.run(["node", "-e", betik, str(vsix.KAYNAK / "extension.js"), json.dumps(bilgi), str(vsix.KAYNAK),
                            str(depo / "harita")], capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        v = json.loads(r.stdout)
        self.assertEqual(v["ozet"], vsix.ozet())
        self.assertIs(v["taze"], False)
        self.assertIs(v["eski"], True)
        self.assertIsNone(v["yok"])

    def test_guncelle_eski_vsix_yeniler(self):
        import sys
        sys.path.insert(0, str(Path(vsix.__file__).resolve().parents[2]))
        import kur_kullanici
        depo = vsix.KAYNAK.parent.parent
        with tempfile.TemporaryDirectory() as t:
            ev = Path(t)
            self.assertIsNone(kur_kullanici.vsix_yenile(depo, lambda s: True, ev))  # kurulu değil: sessiz
            yer = ev / ".vscode" / "extensions" / "yh.yh-harita-0.1.0"
            yer.mkdir(parents=True)
            (yer / "kaynak.json").write_text(json.dumps({"ozet": "eski"}), encoding="utf-8")
            cagri = []
            self.assertIn("eski", kur_kullanici.vsix_yenile(depo, lambda s: False, ev, cagri.append))
            self.assertEqual(cagri, [])  # onay yok: kurulmaz
            ileti = kur_kullanici.vsix_yenile(depo, lambda s: True, ev, lambda c: cagri.append(c) or 0, "code")
            self.assertIn("kuruldu", ileti)
            self.assertEqual(len(cagri), 1)
            (yer / "kaynak.json").write_text(json.dumps({"ozet": vsix.ozet()}), encoding="utf-8")
            self.assertIsNone(kur_kullanici.vsix_yenile(depo, lambda s: True, ev, cagri.append))  # güncel: sessiz

    def test_kur_onaysiz_calistirmaz(self):
        cagri = []
        s = vsix.kur(Path("x.vsix"), False, cagri.append, code="code")
        self.assertEqual(cagri, [])
        self.assertIn("kişiye sorulur", s)

    def test_kur_ve_kaldir_onayli(self):
        cagri = []
        vsix.kur(Path("x.vsix"), True, lambda c: cagri.append(c) or 0, code="code")
        vsix.kaldir(vsix.KAYNAK, True, lambda c: cagri.append(c) or 0, code="code")
        self.assertEqual(cagri[0][1], "--install-extension")
        self.assertEqual(cagri[1], ["code", "--uninstall-extension", "yh.yh-harita"])

    def test_hata(self):
        with self.assertRaises(YhHata):
            vsix.kur(Path("x"), True, lambda c: 1, code="code")


if __name__ == "__main__":
    unittest.main()
