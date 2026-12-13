"""EKO-IDX-2a / 2b / 2c / 2d: metadata / hash indeksi, artımlı tarama, import haritası ve sembol indeksi."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from yolharitasi import cli
from yolharitasi.eko import indeks
from yolharitasi.hata import YhHata


class IndeksTest(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.ust = Path(gecici.name).resolve()
        self.kok = self.ust / "proje"
        self.depo = self.ust / "indeks"
        self.kok.mkdir()
        self._ayar(self.depo)

    def _ayar(self, depo: Path) -> None:
        self._yaz(".yolharitasi.toml", f"[eko]\nindeks_koku = '{depo}'\n")

    def _yaz(self, ad: str, metin: str) -> Path:
        yol = self.kok / ad
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(metin.encode("utf-8"))
        return yol

    def _satirlar(self, db: Path) -> dict[str, tuple[int, int, str]]:
        with closing(sqlite3.connect(db)) as bag:
            return {s[0]: (s[1], s[2], s[3]) for s in bag.execute("SELECT * FROM dosya")}

    def _okunanlar(self) -> tuple[indeks.Sonuc, set[str]]:
        with mock.patch.object(indeks, "_kayit", wraps=indeks._kayit) as casus:
            sonuc = indeks.indeksle(self.kok)
        okunan = {c.args[0].relative_to(self.kok).as_posix() for c in casus.call_args_list}
        self.assertEqual(sonuc.okunan, len(okunan))
        return sonuc, okunan

    def _git(self, *argv: str) -> None:
        sabit = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(self.kok), *sabit, *argv], check=True, capture_output=True)

    def test_degismeyen_dosya_okunmaz(self) -> None:
        self._yaz("a.txt", "bir")
        self._yaz("b.txt", "iki")
        ilk, okunan = self._okunanlar()
        self.assertEqual(okunan, {".yolharitasi.toml", "a.txt", "b.txt"})
        once = self._satirlar(ilk.db)
        sonuc, okunan = self._okunanlar()
        self.assertEqual(okunan, set())
        self.assertEqual(self._satirlar(sonuc.db), once)
        self.assertEqual((sonuc.dosya, sonuc.bayt), (ilk.dosya, ilk.bayt))

    def test_boyutu_ya_da_mtime_degisen_ve_yeni_dosya_okunur(self) -> None:
        a = self._yaz("a.txt", "bir")
        b = self._yaz("b.txt", "iki")
        indeks.indeksle(self.kok)
        eski = a.stat().st_mtime_ns
        a.write_bytes(b"uzadi")
        os.utime(a, ns=(eski, eski))
        os.utime(b, ns=(eski + 10**9, eski + 10**9))
        self._yaz("c.txt", "yeni")
        sonuc, okunan = self._okunanlar()
        self.assertEqual(okunan, {"a.txt", "b.txt", "c.txt"})
        self.assertEqual(self._satirlar(sonuc.db)["a.txt"][2], hashlib.sha256(b"uzadi").hexdigest())

    @unittest.skipUnless(shutil.which("git"), "git yok")
    def test_gitin_degismis_saydigi_ayni_boyut_ve_mtime_ile_okunur(self) -> None:
        yol = self._yaz("alt/ğ.txt", "aaa")
        os.utime(yol, ns=(10**18, 10**18))
        self._git("init", "-q")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "ilk")
        for metin in ("bbb", "ccc"):
            yol.write_bytes(metin.encode())
            os.utime(yol, ns=(11 * 10**17, 11 * 10**17))
            sonuc, okunan = self._okunanlar()
        self.assertEqual(okunan, {"alt/ğ.txt"})
        self.assertEqual(self._satirlar(sonuc.db)["alt/ğ.txt"][2], hashlib.sha256(b"ccc").hexdigest())

    def test_farkli_semali_indeks_bastan_okunur(self) -> None:
        db = indeks.indeksle(self.kok).db
        with closing(sqlite3.connect(db)) as bag:
            bag.execute("PRAGMA user_version = 99")
        self.assertEqual(self._okunanlar()[1], {".yolharitasi.toml"})

    def _kenarlar(self) -> set[tuple[str, str, str]]:
        with closing(sqlite3.connect(indeks.indeksle(self.kok).db)) as bag:
            return {(s[0], s[1], s[2]) for s in bag.execute("SELECT kaynak, tur, hedef FROM kenar")}

    def _bos(self, *adlar: str) -> None:
        for ad in adlar:
            self._yaz(ad, "")

    def test_python_import_kenarlari(self) -> None:
        self._bos("src/p/__init__.py", "src/p/b.py", "src/p/alt/__init__.py", "src/p/alt/c.py", "src/p/json.py")
        self._bos("arac/yardim.py", "arac/tek.py")
        self._yaz("src/p/a.py", "import json, os\nimport p.alt.c\nfrom . import b\nfrom .alt import yok\n")
        self._yaz("src/p/alt/d.py", "from .. import b\nfrom ..alt.c import f\nfrom .... import tasma\n")
        self._yaz("arac/kos.py", "def f():\n    import yardim\n")
        self._yaz("test.py", "from p import b\nimport tek\n")
        self.assertEqual(
            self._kenarlar(),
            {
                ("src/p/a.py", "import", "src/p/alt/c.py"),
                ("src/p/a.py", "import", "src/p/b.py"),
                ("src/p/a.py", "import", "src/p/alt/__init__.py"),
                ("src/p/alt/d.py", "import", "src/p/b.py"),
                ("src/p/alt/d.py", "import", "src/p/alt/c.py"),
                ("arac/kos.py", "import", "arac/yardim.py"),
                ("test.py", "import", "src/p/b.py"),
                ("test.py", "import", "arac/tek.py"),
            },
        )

    def test_js_import_ve_require_kenarlari(self) -> None:
        self._bos("js/b.js", "js/c/index.ts", "js/d.ts", "js/e.mjs", "js/f.json", "js/yorum.js", "g.js")
        self._yaz(
            "js/a.js",
            "import x from './b';\nimport {\n y,\n} from \"./c\"\nexport * from './d.js'\n"
            "const u = 'http://x/*'; await import('./e.mjs')\nrequire( './f.json' ); require('../g')\n"
            "// require('./yorum')\n/* import './yorum' */\nimport react from 'react'\n",
        )
        hedefler = ("js/b.js", "js/c/index.ts", "js/d.ts", "js/e.mjs", "js/f.json", "g.js")
        self.assertEqual(self._kenarlar(), {("js/a.js", "import", h) for h in hedefler})

    def test_toml_ve_json_referanslari(self) -> None:
        self._bos("belge/k.md", "belge/yan.txt", "kokte.py")
        self._yaz("belge/a.toml", "x = ['yan.txt', 'kokte.py', 'yok/dosya.py', '../../dis.py']\n[y]\nz = 'a.toml'\n")
        self._yaz("b.json", '{"belge/k.md": {"yol": "belge\\\\yan.txt"}, "surum": "1.2.3"}')
        self.assertEqual(
            self._kenarlar(),
            {
                ("belge/a.toml", "referans", "belge/yan.txt"),
                ("belge/a.toml", "referans", "kokte.py"),
                ("b.json", "referans", "belge/k.md"),
                ("b.json", "referans", "belge/yan.txt"),
            },
        )

    def test_kenarlar_artimli_taramada_korunur_ve_yeniden_cozulur(self) -> None:
        self._yaz("a.py", "import b\n")
        self.assertEqual(self._kenarlar(), set())
        b = self._yaz("b.py", "")
        self.assertEqual(self._okunanlar()[1], {"b.py"})  # a.py okunmadan yeni hedefe bağlanır
        self.assertEqual(self._kenarlar(), {("a.py", "import", "b.py")})
        b.unlink()
        self.assertEqual(self._kenarlar(), set())

    def test_ayristirilamayan_ve_buyuk_dosya_indekste_kalir(self) -> None:
        self._bos("b.py")
        self._yaz("bozuk.py", "import b\ndef (:\n")
        self._yaz("bozuk.json", "{")
        self._yaz("vekil.json", '["\\ud800.py"]')
        self._yaz("buyuk.py", "import b\n" + "#" * indeks._SINIR)
        self.assertEqual(self._kenarlar(), set())
        self.assertEqual(indeks.indeksle(self.kok).dosya, 6)

    def _semboller(self, metin: str = "") -> list[tuple[str, int, str, str]]:
        return [tuple(s) for s in indeks.ara(self.kok, metin)]

    def test_python_sembolleri(self) -> None:
        self._yaz("a.py", "class Ev:\n    def kapi(self):\n        def ic(): pass\n\nasync def çatı():\n    pass\n")
        self.assertEqual(
            self._semboller(),
            [
                ("a.py", 1, "class", "Ev"),
                ("a.py", 2, "def", "Ev.kapi"),
                ("a.py", 3, "def", "Ev.kapi.ic"),
                ("a.py", 5, "def", "çatı"),
            ],
        )

    def test_js_sembolleri_yorum_ve_dize_sayilmaz(self) -> None:
        self._yaz(
            "a.ts",
            "// function yorum() {}\n/*\nclass Blok {}\n*/\nconst s = 'function dize() {}'\n"
            "export default class Ev {}\nexport async function kapi() {}\nfunction* uret() {}\n",
        )
        self.assertEqual(
            self._semboller(),
            [("a.ts", 6, "class", "Ev"), ("a.ts", 7, "function", "kapi"), ("a.ts", 8, "function", "uret")],
        )

    def test_arama_buyuk_kucuk_harf_ayirmaz_tam_ad_once_gelir(self) -> None:
        self._yaz("a.py", "def okuyucu(): pass\n")
        self._yaz("b.py", "class K:\n    def Oku(self): pass\n")
        self.assertEqual([s[3] for s in self._semboller("OKU")], ["K.Oku", "okuyucu"])
        self.assertEqual(self._semboller("yok"), [])

    def test_semboller_artimli_taramada_korunur_ve_yenilenir(self) -> None:
        yol = self._yaz("a.py", "def bir(): pass\n")
        self._yaz("bozuk.py", "def (:\n")
        indeks.indeksle(self.kok)
        self.assertEqual(self._okunanlar()[1], set())
        self.assertEqual(self._semboller(), [("a.py", 1, "def", "bir")])
        yol.write_bytes(b"def uzunca(): pass\n")
        self.assertEqual(self._semboller(), [("a.py", 1, "def", "uzunca")])
        yol.unlink()
        self.assertEqual(self._semboller(), [])

    def _cli(self, *argv: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(io.StringIO()):
            kod = cli.main(["--kok", str(self.kok), "eko", "ara", *argv])
        return kod, cikti.getvalue()

    def test_eko_ara_komutu(self) -> None:
        (self.kok / ".yolharitasi.toml").unlink()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--kok", str(self.kok), "init", "--ad", "p", "--kod", "PRJ"]), 0)
        ayar = self.kok / ".yolharitasi.toml"
        self._yaz(ayar.name, ayar.read_text(encoding="utf-8") + f"\n[eko]\nindeks_koku = '{self.depo}'\n")
        self._yaz("alt/a.py", "def kapi(): pass\n" + "".join(f"def x_{i}(): pass\n" for i in range(60)))
        self.assertEqual(self._cli("kapi"), (0, "alt/a.py:1 · def · kapi\n"))
        self.assertEqual(self._cli("yoktur"), (0, "eşleşen sembol yok\n"))
        kod, cikti = self._cli("x_")
        self.assertEqual(len(cikti.splitlines()), 51)
        self.assertIn("10 sonuç daha", cikti)
        veri = json.loads(self._cli("kapi", "--json")[1])
        self.assertEqual(veri, [{"yol": "alt/a.py", "satir": 1, "tur": "def", "ad": "kapi"}])
        self.assertEqual(self._cli()[0], 2)

    def test_metadata_ve_ozet(self) -> None:
        yol = self._yaz("alt/ğ.py", "x = 1\n")
        sonuc = indeks.indeksle(self.kok)
        self.assertEqual(sonuc.db.parent, self.depo)
        satirlar = self._satirlar(sonuc.db)
        self.assertEqual(set(satirlar), {".yolharitasi.toml", "alt/ğ.py"})
        self.assertEqual(satirlar["alt/ğ.py"], (6, yol.stat().st_mtime_ns, hashlib.sha256(b"x = 1\n").hexdigest()))
        self.assertEqual(sonuc.dosya, 2)
        self.assertEqual(sonuc.bayt, sum(s[0] for s in satirlar.values()))
        self.assertEqual(sonuc.atlanan, ())

    def test_yeniden_tarama_silineni_dusurur(self) -> None:
        yol = self._yaz("a.txt", "bir")
        indeks.indeksle(self.kok)
        yol.unlink()
        self.assertNotIn("a.txt", self._satirlar(indeks.indeksle(self.kok).db))

    def test_uretilen_klasorler_ve_indeksin_kendisi_atlanir(self) -> None:
        self._ayar(self.kok / "indeks")
        for ad in (".git/config", "node_modules/m.js", "__pycache__/a.pyc", "indeks/eski.sqlite3"):
            self._yaz(ad, "x")
        self.assertEqual(set(self._satirlar(indeks.indeksle(self.kok).db)), {".yolharitasi.toml"})

    @unittest.skipUnless(os.name == "nt", "junction Windows'a özgü")
    def test_junction_izlenmez(self) -> None:
        dis = self.ust / "dis"
        dis.mkdir()
        (dis / "gizli.txt").write_bytes(b"x")
        bag = self.kok / "bag"
        subprocess.run(["cmd", "/c", "mklink", "/J", str(bag), str(dis)], check=True, capture_output=True)
        self.addCleanup(os.rmdir, bag)
        sonuc = indeks.indeksle(self.kok)
        self.assertEqual(sonuc.atlanan, ("bag",))
        self.assertEqual(set(self._satirlar(sonuc.db)), {".yolharitasi.toml"})

    def test_ayni_adli_projeler_ayri_dosyaya_yazilir(self) -> None:
        oteki = self.ust / "baska" / "proje"
        oteki.mkdir(parents=True)
        (oteki / ".yolharitasi.toml").write_bytes((self.kok / ".yolharitasi.toml").read_bytes())
        self.assertNotEqual(indeks.db_yolu(self.kok), indeks.db_yolu(oteki))

    def test_ayar_yoksa_ontanim(self) -> None:
        (self.kok / ".yolharitasi.toml").unlink()
        self.assertEqual(indeks.indeks_koku(self.kok), Path(indeks.ONTANIM_KOK))

    def test_goreli_ya_da_yanlis_tur_reddedilir(self) -> None:
        for deger in ("'indeks'", "5"):
            self._yaz(".yolharitasi.toml", f"[eko]\nindeks_koku = {deger}\n")
            with self.assertRaises(YhHata):
                indeks.indeks_koku(self.kok)

    def test_olmayan_kok(self) -> None:
        with self.assertRaises(YhHata):
            indeks.indeksle(self.ust / "yok")


if __name__ == "__main__":
    unittest.main()
