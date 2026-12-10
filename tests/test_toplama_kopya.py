"""MOT-BAS-31b: kopya / yedek klasör envanteri: ad deseni, dosya karması, ana kodda olmayan ya da farklı dosyalar."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import kesif, toplama, toplama_kopya
from yolharitasi.hata import YhHata
from yolharitasi.kesif import gecici_ayar


class AdDeseniTesti(unittest.TestCase):
    def test_kopya_adlari(self) -> None:
        for ad in ("yedek", "src_yedek", "src-backup", "eski kod", "proje (1)", "proje - Copy", "kod_old", "a.orig", "kod_v2",
                   "kod_20261120", "Kopya", "x~"):
            self.assertTrue(toplama_kopya.ad_uygun(ad), ad)

    def test_kopya_olmayanlar(self) -> None:
        for ad in ("src", "motor", "tests", "bakim", "gold", "holder", "docs", "yolharitasi", "kopyalayici"):
            self.assertFalse(toplama_kopya.ad_uygun(ad), ad)

    def test_temel_ad(self) -> None:
        self.assertEqual(toplama_kopya.temel_ad("src_yedek"), "src")
        self.assertEqual(toplama_kopya.temel_ad("proje (1)"), "proje")
        self.assertEqual(toplama_kopya.temel_ad("kod_v2"), "kod")
        self.assertEqual(toplama_kopya.temel_ad("yedek"), "yedek")


class KopyaEnvanterTesti(KasaTesti):
    def yaz_dosya(self, yol: str, icerik: str) -> None:
        p: Path = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")

    def kur_kopya(self) -> None:
        self.yaz_dosya("src/a.py", "a\n")
        self.yaz_dosya("src/b.py", "b\n")
        self.yaz_dosya("src_yedek/a.py", "a\n")  # aynı
        self.yaz_dosya("src_yedek/b.py", "b ESKI\n")  # farklı
        self.yaz_dosya("src_yedek/c.py", "yalnız burada\n")  # ana kodda yok
        self.yaz_dosya("src_yedek/alt/tasindi.py", "a\n")  # aynı karma, başka yerde (karma ile eşleşir)
        self.yaz_dosya("yedek/eski_proje/d.py", "d\n")  # kardeş özgün yok; yol eşleşmesi yok
        self.yaz_dosya("src/yedek/ic.py", "ic\n")  # iç içe: src/yedek ayrı aday

    def bul(self, env: dict, yol: str) -> dict:
        return next(k for k in env["kopya"] if k["yol"] == yol)

    @unittest.skipUnless(os.name == "nt", "junction Windows'a özgü")
    def test_junction_izlenmez(self) -> None:
        self.yaz_dosya("src/a.py", "a")
        with tempfile.TemporaryDirectory() as dis:
            (Path(dis) / "eski").mkdir()
            (Path(dis) / "eski" / "gizli.py").write_text("x", encoding="utf-8")
            (Path(dis) / "TODO.md").write_text("x", encoding="utf-8")
            (Path(dis) / ".obsidian").mkdir()
            baglar = [self.kok / "bag", self.kok / "src" / "bag_yedek"]
            for bag in baglar:
                subprocess.run(["cmd", "/c", "mklink", "/J", str(bag), dis], check=True, capture_output=True)
            try:
                env = toplama_kopya.envanter(gecici_ayar(self.kok))
                dosyalar = kesif._dosyalar(self.kok)
                planlar = kesif.plan_dosyalari(self.kok)
            finally:
                for bag in baglar:
                    os.rmdir(bag)
        self.assertEqual(env["kopya"], [])
        self.assertEqual([p for p in dosyalar if p.name in ("gizli.py", "TODO.md")], [])
        self.assertEqual([p for p in planlar if "bag" in p.parts], [])

    def test_siniflandirma(self) -> None:
        self.kur_kopya()
        env = toplama_kopya.envanter(self.ayar)
        k = self.bul(env, "src_yedek")
        self.assertEqual((k["dosya_sayisi"], k["ayni"], k["farkli"], k["yok"]), (4, 2, 1, 1))
        self.assertEqual(k["farkli_dosyalar"], ["b.py"])
        self.assertEqual(k["yok_dosyalar"], ["c.py"])
        self.assertEqual(k["ozgun"], "src")

    def test_ana_kodda_olmayan_klasor(self) -> None:
        self.kur_kopya()
        k = self.bul(toplama_kopya.envanter(self.ayar), "yedek")
        self.assertEqual((k["ayni"], k["farkli"], k["yok"]), (0, 0, 1))

    def test_ana_kod_adaylari_icermez(self) -> None:
        self.kur_kopya()
        env = toplama_kopya.envanter(self.ayar)
        self.assertEqual({k["yol"] for k in env["kopya"]}, {"src_yedek", "yedek", "src/yedek"})

    def test_tum_dosya_ayni_ise_kayipsiz(self) -> None:
        self.yaz_dosya("lib/x.py", "x\n")
        self.yaz_dosya("lib_backup/x.py", "x\n")
        k = toplama_kopya.kalemler(toplama_kopya.envanter(self.ayar))
        kk = next(x for x in k if x["ad"] == "lib_backup")
        self.assertIn("kayıpsız atılabilir", kk["ozet"])

    def test_atlanan_klasorler(self) -> None:
        self.yaz_dosya("node_modules/yedek/z.js", "z\n")
        self.yaz_dosya(".git/yedek/z", "z\n")
        self.assertEqual(toplama_kopya.envanter(self.ayar)["kopya"], [])

    def test_salt_okuma_dosya_degismez(self) -> None:
        self.kur_kopya()
        once = sorted(p.relative_to(self.kok).as_posix() for p in self.kok.rglob("*") if p.is_file())
        toplama_kopya.envanter(self.ayar)
        sonra = sorted(p.relative_to(self.kok).as_posix() for p in self.kok.rglob("*") if p.is_file())
        self.assertEqual(once, sonra)

    def test_yaz_ote_turleri_korur(self) -> None:
        self.kur_kopya()
        yol = toplama.veri_yolu(self.ayar)
        yol.parent.mkdir(parents=True, exist_ok=True)
        eski = {"envanter": {"dal": 2}, "kalemler": [{"id": "dal.x", "tur": "dal", "ad": "x"}]}
        yol.write_text(json.dumps(eski), encoding="utf-8")
        env = toplama_kopya.envanter(self.ayar)
        toplama_kopya.yaz(self.ayar, env, "2026-11-29T10:00:00+00:00")
        toplama_kopya.yaz(self.ayar, env, "2026-11-29T11:00:00+00:00")  # yeniden tarama çiftlemez
        v = json.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual(v["envanter"], {"dal": 2, "kopya_klasor": 3})
        self.assertEqual([k["tur"] for k in v["kalemler"]].count("kopya_klasor"), 3)
        self.assertEqual([k["id"] for k in v["kalemler"] if k["tur"] == "dal"], ["dal.x"])
        p = toplama.panel(self.ayar)
        assert p is not None
        self.assertEqual(next(s["sayi"] for s in p["sayilar"] if s["tur"] == "kopya_klasor"), 3)

    def test_kararli_kalem_no_ve_onay(self) -> None:
        self.kur_kopya()
        env = toplama_kopya.envanter(self.ayar)
        toplama_kopya.yaz(self.ayar, env, "t1")
        kid = next(k["id"] for k in toplama_kopya.kalemler(env) if k["ad"] == "src_yedek")
        toplama.karar_yaz(self.ayar, kid, "onay")
        toplama_kopya.yaz(self.ayar, toplama_kopya.envanter(self.ayar), "t2")
        p = toplama.panel(self.ayar)
        assert p is not None
        self.assertEqual(next(k["karar"] for k in p["kalemler"] if k["id"] == kid), "onay")

    def test_salt_okuma_kipinde_yazma_yok(self) -> None:
        a = self.ayar
        a.salt_okuma = True
        with self.assertRaises(YhHata):
            toplama_kopya.yaz(a, {"kopya": []}, "t")


if __name__ == "__main__":
    unittest.main()
