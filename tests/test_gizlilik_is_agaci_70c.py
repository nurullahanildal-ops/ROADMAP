"""MOT-KOS-70c: bağlı iş ağacında (`.yh-is/<kod>`) projenin kendi adı öteki proje sayılmaz; kimlik ana kökten gelir."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import gizlilik
from yolharitasi.dosya import gecici_sil


def _git(yer: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t.t", "-C", str(yer), *argv], check=True, capture_output=True
    )


@unittest.skipIf(shutil.which("git") is None, "git yok")
class IsAgaciKimlikTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-70c-"))
        self.addCleanup(gecici_sil, self.d)
        self.ana = self.d / "anaprojeadi"
        self.ana.mkdir()
        _git(self.ana, "init", "-q")
        (self.ana / "a.txt").write_text("a\n", encoding="utf-8")
        _git(self.ana, "add", "a.txt")
        _git(self.ana, "commit", "-q", "-m", "ilk")
        self.wt = self.ana / ".yh-is" / "mot-x-1"
        _git(self.ana, "worktree", "add", "-q", "--detach", str(self.wt), "HEAD")

    def test_ana_kok_is_agacinda_ana_dizin(self):
        self.assertEqual(gizlilik.ana_kok(self.wt), self.ana.resolve())
        self.assertEqual(gizlilik.ana_kok(self.ana), self.ana.resolve())

    def test_gitsiz_kok_kendisi(self):
        gitsiz = self.d / "gitsiz"
        gitsiz.mkdir()
        self.assertEqual(gizlilik.ana_kok(gitsiz), gitsiz.resolve())

    def test_ana_ad_terim_sayilmaz(self):
        ev = self.d / "ev"
        ev.mkdir()
        satirlar = [{"proje": "anaprojeadi", "kok": str(self.ana)}, {"proje": "obursuzcuk", "kok": str(self.d / "obur")}]
        metin = "".join(json.dumps(s) + "\n" for s in satirlar)
        (ev / "yerimleri.jsonl").write_bytes(metin.encode("utf-8"))
        with mock.patch.object(gizlilik, "_ev_dizinleri", return_value=[ev]):
            adlar = gizlilik.proje_adlari(self.wt)
            terim = gizlilik.terimler(self.wt)
        self.assertIn("obursuzcuk", adlar)  # öteki proje yine yakalanır
        self.assertNotIn("anaprojeadi", adlar)  # kendi adı (ana kök) gizli değil
        self.assertNotIn("anaprojeadi", terim)

    def test_gecici_deneme_projesi_gercek_depoda_terim_degil(self):
        # geçici dizindeki deneme projesinin adı ("surucu") yalnız test kasasında öteki proje sayılır
        ev = self.d / "ev"
        ev.mkdir()
        satir = {"proje": "Denemeprj", "kok": str(self.d / "e2e" / "denemeprj")}
        (ev / "yerimleri.jsonl").write_bytes((json.dumps(satir) + "\n").encode("utf-8"))
        with mock.patch.object(gizlilik, "_ev_dizinleri", return_value=[ev]):
            self.assertIn("denemeprj", gizlilik.proje_adlari(self.ana))  # kasa geçici: sayılır
            with mock.patch.object(gizlilik, "_gecici_kok", side_effect=lambda k: "e2e" in k):
                self.assertNotIn("denemeprj", gizlilik.proje_adlari(self.ana))  # gerçek depo: sayılmaz
            self.assertNotIn("denemeprj", gizlilik.proje_adlari(self.ana, gecici_dahil=False))

    def test_kamu_adi_oteki_proje_adi_sayilmaz(self):
        # MOT-BAS-131: öteki projenin `proje` adı depo sahibinin yayımladığı adla aynıysa gizli ad listesine girmez;
        # o projenin kök klasör adı (kamu adından farklı) yine aranır
        ev = self.d / "ev"
        ev.mkdir()
        (self.ana / ".claude-plugin").mkdir()
        pazar = {"name": "x", "owner": {"name": "kamuadim"}, "plugins": []}
        (self.ana / ".claude-plugin" / "marketplace.json").write_text(json.dumps(pazar), encoding="utf-8")
        satir = {"proje": "KAMUADIM", "kok": str(self.d / "kamuadim sirketi")}
        (ev / "yerimleri.jsonl").write_bytes((json.dumps(satir) + "\n").encode("utf-8"))
        with mock.patch.object(gizlilik, "_ev_dizinleri", return_value=[ev]):
            adlar = gizlilik.proje_adlari(self.ana)
        self.assertNotIn("kamuadim", adlar)
        self.assertIn("kamuadim sirketi", adlar)

    def test_kanit_sizintisi_is_agacinda_ana_adi_reddetmez(self):
        from yolharitasi import islem

        ev = self.d / "ev"
        ev.mkdir()
        satirlar = [{"proje": "anaprojeadi", "kok": str(self.ana)}, {"proje": "obursuzcuk", "kok": str(self.d / "obur")}]
        (ev / "yerimleri.jsonl").write_bytes("".join(json.dumps(s) + "\n" for s in satirlar).encode("utf-8"))
        with mock.patch.object(gizlilik, "_ev_dizinleri", return_value=[ev]):
            kendi = islem.kanit_sizintisi("anaprojeadi testi 5/5 gecti", self.wt)
            oteki = islem.kanit_sizintisi("obursuzcuk testi 5/5 gecti", self.wt)
        self.assertEqual(kendi, [])  # ana proje adı sızıntı sayılmaz
        self.assertTrue(oteki)  # öteki proje adı yine yakalanır


if __name__ == "__main__":
    unittest.main()
