"""EKO-IDX-2a: ilk metadata / hash indeksi."""

from __future__ import annotations

import hashlib
import os
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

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
