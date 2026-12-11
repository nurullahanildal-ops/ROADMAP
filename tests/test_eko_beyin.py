"""EKO-BYN-1b: proje beyni şablonu ve denetimi."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, proje
from yolharitasi.ayar import yukle
from yolharitasi.eko import beyin


def _agac(kok: Path) -> dict[str, bytes]:
    return {p.relative_to(kok).as_posix(): p.read_bytes() for p in kok.rglob("*") if p.is_file()}


class SablonTestleri(unittest.TestCase):
    def test_sablon_butun_bolumleri_tasir(self) -> None:
        self.assertEqual(beyin.eksik_bolumler(beyin.sablon()), ())
        self.assertEqual(len(beyin.BOLUMLER), 10)

    def test_numarali_ve_uzatilmis_baslik_sayilir(self) -> None:
        eksik = beyin.eksik_bolumler("## 1. Amaç\n### Komutlar ve test\n## Durumlar\n")
        self.assertNotIn("Amaç", eksik)
        self.assertNotIn("Komutlar", eksik)
        self.assertIn("Durum", eksik)  # başka sözcük, bölüm sayılmaz

    def test_kod_blogundaki_baslik_sayilmaz(self) -> None:
        self.assertIn("Amaç", beyin.eksik_bolumler("```\n# Amaç\n```\n"))


class DenetleTestleri(KasaTesti):
    def kos(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", "beyin", *arg])
        return kod, cikti.getvalue()

    def hazirla(self) -> Path:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        koku = Path(gecici.name)
        (koku / "Tam").mkdir()
        (koku / "Tam" / "CLAUDE.md").write_text(beyin.sablon("Tam"), encoding="utf-8")
        (koku / "Yarim" / ".claude").mkdir(parents=True)
        (koku / "Yarim" / ".claude" / "CLAUDE.md").write_text("# Yarım\n## Amaç\n", encoding="utf-8")
        (koku / "Bos").mkdir()
        (koku / "baska-klasor").mkdir()
        ayar = self.kok / ".yolharitasi.toml"
        ek = (
            f'\n[eko]\nprojeler_koku = "{koku.as_posix()}"\n'
            f'\n[[motor]]\nad = "Motor"\nkok = "{(koku / "baska-klasor").as_posix()}"\n'
        )
        ayar.write_text(ayar.read_text(encoding="utf-8") + ek, encoding="utf-8")
        eko = self.kok / "yol-haritasi" / "eko"
        eko.mkdir(parents=True, exist_ok=True)
        kayit = "".join(f'\n[[proje]]\nad = "{a}"\n' for a in ("Tam", "Yarim", "Bos", "Yok"))
        (eko / "projeler.toml").write_text("bicim = 2\n" + kayit, encoding="utf-8")
        return koku

    def test_her_kayitli_proje_raporlanir_ve_yazilmaz(self) -> None:
        koku = self.hazirla()
        once = _agac(koku)
        kod, cikti = self.kos("denetle", "--json")
        self.assertEqual(kod, 1)
        self.assertEqual(_agac(koku), once)
        d = {p["ad"]: p for p in json.loads(cikti)["projeler"]}
        self.assertEqual(set(d), {"Tam", "Yarim", "Bos", "Yok", "Motor"})
        self.assertTrue(d["Tam"]["tamam"])
        self.assertEqual(d["Yarim"]["dosya"], ".claude/CLAUDE.md")
        self.assertNotIn("Amaç", d["Yarim"]["eksik"])
        self.assertIn("Mimari", d["Yarim"]["eksik"])
        self.assertEqual(d["Bos"]["dosya"], "")
        self.assertIn("bulunamadı", d["Yok"]["hata"])

    def test_metin_yol_tasimaz(self) -> None:
        koku = self.hazirla()
        _, cikti = self.kos("denetle")
        self.assertIn("Bos · CLAUDE.md yok", cikti)
        self.assertIn("1/5 proje beyni tam", cikti)
        self.assertNotIn(koku.name, cikti)

    def test_sablon_ve_gecersiz_eylem(self) -> None:
        kod, cikti = self.kos("sablon")
        self.assertEqual((kod, cikti), (0, beyin.sablon()))
        kod, cikti = self.kos("yaz")
        self.assertNotEqual(kod, 0)
        self.assertIn("denetle", cikti)


class DepoAyariTesti(unittest.TestCase):
    """EKO-BYN-9: depodaki ayar, taşınan proje klasörlerini yeni yerlerinde gösterir."""

    def test_kayitli_her_projenin_klasoru_bulunur(self) -> None:
        ayar = yukle(Path(__file__).resolve().parents[1])
        koku, ayardan = proje.projeler_koku(ayar)
        self.assertTrue(ayardan, "[eko] projeler_koku ayarda yok")
        if not koku.is_dir():
            self.skipTest("bu makinede projeler klasörü yok")
        bulunamayan = [p.ad for p in beyin.denetle(ayar).projeler if "bulunamadı" in p.hata]
        self.assertEqual(bulunamayan, [])


if __name__ == "__main__":
    unittest.main()
