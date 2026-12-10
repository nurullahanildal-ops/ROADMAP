"""EKO-KSF-1: Metadata tarayıcı — salt okuma, içerik açılmaz."""

from __future__ import annotations

import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli
from yolharitasi.envanter import Proje, TaramaSonucu, metin, ozet, ozet_metin, tara


def _proje_kur(kok: Path, ad: str, isaretler: tuple[str, ...] = (".git",)) -> Path:
    """Geçici dizinde basit proje klasörü oluştur."""
    p = kok / ad
    p.mkdir(parents=True, exist_ok=True)
    for i in isaretler:
        (p / i).mkdir(exist_ok=True) if i == ".git" else (p / i).write_text("", encoding="utf-8")
    return p


class TaramaTemelTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.kok = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_bos_dizin_proje_bulmaz(self) -> None:
        sonuc = tara(self.kok)
        self.assertEqual(sonuc.projeler, [])
        self.assertEqual(sonuc.atlanan, [])

    @unittest.skipUnless(os.name == "nt", "junction Windows'a özgü")
    def test_junction_atlanir(self) -> None:
        with tempfile.TemporaryDirectory() as dis:
            _proje_kur(Path(dis), "gizli", (".git",))
            bag = self.kok.resolve() / "bag"
            subprocess.run(["cmd", "/c", "mklink", "/J", str(bag), dis], check=True, capture_output=True)
            try:
                sonuc = tara(self.kok)
            finally:
                os.rmdir(bag)
        self.assertEqual(sonuc.projeler, [])
        self.assertEqual(sonuc.atlanan, [str(bag)])

    def test_git_projesi_bulunur(self) -> None:
        _proje_kur(self.kok, "myapp", (".git",))
        sonuc = tara(self.kok)
        self.assertEqual(len(sonuc.projeler), 1)
        self.assertEqual(sonuc.projeler[0].ad, "myapp")
        self.assertIn(".git", sonuc.projeler[0].isaretler)

    def test_yolharitasi_toml_projesi_bulunur(self) -> None:
        _proje_kur(self.kok, "plan", (".yolharitasi.toml",))
        sonuc = tara(self.kok)
        self.assertEqual(len(sonuc.projeler), 1)
        self.assertIn(".yolharitasi.toml", sonuc.projeler[0].isaretler)

    def test_claude_md_projesi_bulunur(self) -> None:
        _proje_kur(self.kok, "agent", ("CLAUDE.md",))
        sonuc = tara(self.kok)
        self.assertEqual(len(sonuc.projeler), 1)
        self.assertIn("CLAUDE.md", sonuc.projeler[0].isaretler)

    def test_birden_cok_isaretli_proje(self) -> None:
        _proje_kur(self.kok, "full", (".git", "CLAUDE.md"))
        sonuc = tara(self.kok)
        self.assertEqual(len(sonuc.projeler), 1)
        self.assertIn(".git", sonuc.projeler[0].isaretler)
        self.assertIn("CLAUDE.md", sonuc.projeler[0].isaretler)

    def test_isaretsiz_klasor_atlanir(self) -> None:
        (self.kok / "sadece_klasor").mkdir()
        sonuc = tara(self.kok)
        self.assertEqual(sonuc.projeler, [])

    def test_gizli_klasor_atlanir(self) -> None:
        _proje_kur(self.kok, ".gizli_proje", (".git",))
        sonuc = tara(self.kok)
        self.assertEqual(sonuc.projeler, [])

    def test_derinlik_siniri(self) -> None:
        # derinlik=1: yalnız doğrudan alt klasörler
        alt = self.kok / "ust" / "ic_proje"
        alt.mkdir(parents=True)
        (alt / ".git").mkdir()
        sonuc = tara(self.kok, derinlik=1)
        self.assertEqual(sonuc.projeler, [])

    def test_iki_derinlikte_ic_proje(self) -> None:
        alt = self.kok / "ust" / "ic_proje"
        alt.mkdir(parents=True)
        (alt / ".git").mkdir()
        sonuc = tara(self.kok, derinlik=2)
        self.assertEqual(len(sonuc.projeler), 1)
        self.assertEqual(sonuc.projeler[0].ad, "ic_proje")

    def test_oge_sayisi_dolu(self) -> None:
        p = _proje_kur(self.kok, "sayili", (".git",))
        (p / "dosya.txt").write_text("x", encoding="utf-8")
        sonuc = tara(self.kok)
        self.assertGreaterEqual(sonuc.projeler[0].oge_sayisi, 2)

    def test_son_degisim_dolu(self) -> None:
        _proje_kur(self.kok, "zamanlı", (".git",))
        sonuc = tara(self.kok)
        self.assertGreater(sonuc.projeler[0].son_degisim, 0.0)

    def test_sozluk_alanlari(self) -> None:
        _proje_kur(self.kok, "sozluklu", (".git",))
        sonuc = tara(self.kok)
        d = sonuc.projeler[0].sozluk()
        self.assertIn("ad", d)
        self.assertIn("kok", d)
        self.assertIn("isaretler", d)
        self.assertIn("oge_sayisi", d)
        self.assertIn("son_degisim", d)

    def test_yok_dizin_hata(self) -> None:
        with self.assertRaises(ValueError):
            tara(self.kok / "yok_yok")


class MetinTesti(unittest.TestCase):
    def test_bos_metin(self) -> None:
        s = TaramaSonucu()
        self.assertIn("bulunamadı", metin(s))

    def test_proje_satirda(self) -> None:
        from pathlib import Path

        p = Proje(ad="myapp", kok=Path("/tmp/myapp"), isaretler=(".git",), oge_sayisi=5, son_degisim=1.0)
        s = TaramaSonucu(projeler=[p])
        m = metin(s)
        self.assertIn("myapp", m)
        self.assertIn(".git", m)

    def test_atlanan_satirda(self) -> None:
        s = TaramaSonucu(atlanan=["/tmp/junction"])
        self.assertIn("atlanan", metin(s))


class OzetTesti(unittest.TestCase):
    def test_bos_ozet(self) -> None:
        s = TaramaSonucu()
        o = ozet(s)
        self.assertEqual(o["toplam"], 0)
        self.assertEqual(o["isaretler"], {})
        self.assertEqual(o["atlanan"], 0)

    def test_proje_sayisi(self) -> None:
        p = Proje(ad="a", kok=Path("/tmp/a"), isaretler=(".git",), oge_sayisi=1, son_degisim=1.0)
        s = TaramaSonucu(projeler=[p])
        o = ozet(s)
        self.assertEqual(o["toplam"], 1)
        self.assertEqual(o["isaretler"][".git"], 1)

    def test_isaretci_dagilimi(self) -> None:
        p1 = Proje(ad="a", kok=Path("/tmp/a"), isaretler=(".git",), oge_sayisi=1, son_degisim=1.0)
        p2 = Proje(ad="b", kok=Path("/tmp/b"), isaretler=(".git", "CLAUDE.md"), oge_sayisi=2, son_degisim=1.0)
        s = TaramaSonucu(projeler=[p1, p2])
        o = ozet(s)
        self.assertEqual(o["isaretler"][".git"], 2)
        self.assertEqual(o["isaretler"]["CLAUDE.md"], 1)
        self.assertNotIn(".yolharitasi.toml", o["isaretler"])

    def test_atlanan_sayisi(self) -> None:
        s = TaramaSonucu(atlanan=["/tmp/a", "/tmp/b"])
        o = ozet(s)
        self.assertEqual(o["atlanan"], 2)

    def test_ozet_metin_bos(self) -> None:
        s = TaramaSonucu()
        m = ozet_metin(s)
        self.assertIn("0", m)
        self.assertIn("proje", m)

    def test_ozet_metin_dolu(self) -> None:
        p = Proje(ad="a", kok=Path("/tmp/a"), isaretler=(".git",), oge_sayisi=1, son_degisim=1.0)
        s = TaramaSonucu(projeler=[p], atlanan=["/tmp/x"])
        m = ozet_metin(s)
        self.assertIn("1", m)
        self.assertIn(".git", m)
        self.assertIn("atlanan", m)


class EkoCliTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self._tmp2 = __import__("tempfile").TemporaryDirectory()
        self._tarama_kok = Path(self._tmp2.name)

    def tearDown(self) -> None:
        self._tmp2.cleanup()
        super().tearDown()

    def _calistir(self, *args: str) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            kod = cli.calistir(["--kok", str(self.kok), *args])
        return kod, buf.getvalue()

    def test_eko_tara_bos(self) -> None:
        kod, cikti = self._calistir("eko", "tara", str(self._tarama_kok))
        self.assertEqual(kod, 0)
        self.assertIn("bulunamadı", cikti)

    def test_eko_tara_proje_bulur(self) -> None:
        p = self._tarama_kok / "demo"
        p.mkdir()
        (p / ".git").mkdir()
        kod, cikti = self._calistir("eko", "tara", str(self._tarama_kok))
        self.assertEqual(kod, 0)
        self.assertIn("demo", cikti)

    def test_eko_tara_json(self) -> None:
        p = self._tarama_kok / "app"
        p.mkdir()
        (p / "CLAUDE.md").write_text("", encoding="utf-8")
        kod, cikti = self._calistir("eko", "tara", str(self._tarama_kok), "--json")
        self.assertEqual(kod, 0)
        veri = json.loads(cikti)
        self.assertIsInstance(veri, list)
        self.assertEqual(len(veri), 1)
        self.assertEqual(veri[0]["ad"], "app")

    def test_eko_tara_ozet(self) -> None:
        p = self._tarama_kok / "demo"
        p.mkdir()
        (p / ".git").mkdir()
        kod, cikti = self._calistir("eko", "tara", str(self._tarama_kok), "--ozet")
        self.assertEqual(kod, 0)
        self.assertIn("1", cikti)
        self.assertIn("proje", cikti)

    def test_eko_tara_ozet_bos(self) -> None:
        kod, cikti = self._calistir("eko", "tara", str(self._tarama_kok), "--ozet")
        self.assertEqual(kod, 0)
        self.assertIn("0", cikti)

    def test_eko_tara_ozet_json(self) -> None:
        p = self._tarama_kok / "proj"
        p.mkdir()
        (p / ".git").mkdir()
        kod, cikti = self._calistir("eko", "tara", str(self._tarama_kok), "--ozet", "--json")
        self.assertEqual(kod, 0)
        veri = json.loads(cikti)
        self.assertIn("toplam", veri)
        self.assertEqual(veri["toplam"], 1)
        self.assertIn("isaretler", veri)
        self.assertIn("atlanan", veri)
