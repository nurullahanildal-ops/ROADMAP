"""EKO-DSK-5a: eski düzenli projenin harita geçiş planı (`proje.gecis_plani`); plan hiçbir şey yazmaz."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import unittest
from pathlib import Path
from unittest import mock

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import ayar as ayar_modulu
from yolharitasi import cli, proje
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata


def _agac(kok: Path) -> dict[str, bytes]:
    return {p.relative_to(kok).as_posix(): p.read_bytes() for p in kok.rglob("*") if p.is_file()}


class GecisPlaniTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.eski = ornek.kur(self._gecici / "eski proje")
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8") + '\n[[motor]]\nad = "Eski"\nkok = "../eski proje"\n',
            encoding="utf-8",
            newline="\n",
        )
        yama = mock.patch.object(ayar_modulu, "DEPO_KOKU", self.kok)
        yama.start()
        self.addCleanup(yama.stop)

    def _komut(self, *arg: str) -> tuple[int, str, str]:
        cikti, hata = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), *arg])
        return kod, cikti.getvalue(), hata.getvalue()

    def _ayara_ekle(self, metin: str) -> None:
        t = self.eski / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n" + metin, encoding="utf-8", newline="\n")

    def test_plan_yazmaz(self) -> None:
        once = _agac(self._gecici)
        p = proje.gecis_plani(self.ayar, "eski")
        self.assertEqual(_agac(self._gecici), once)
        self.assertFalse((self.kok / "projeler").exists())
        self.assertEqual(p["engeller"], [])
        self.assertEqual(p["hedef"], str(self.kok / "projeler" / "Eski"))
        self.assertEqual(p["klasorler"], ["yol-haritasi"])
        self.assertEqual(
            sorted(d["yol"] for d in p["dosyalar"]),
            sorted(f"yol-haritasi/{y}" for y in _agac(self.eski / "yol-haritasi")),
        )
        self.assertIn("kuru, hiçbir şey yazılmadı", proje.gecis_plani_metni(p))

    def test_komut_plani_basar_ve_yazmaz(self) -> None:
        once = _agac(self._gecici)
        kod, cikti, _ = self._komut("proje", "gec", "Eski", "--kuru")
        self.assertEqual((kod, _agac(self._gecici)), (0, once))
        self.assertIn("kuru, hiçbir şey yazılmadı", cikti)
        kod, cikti, _ = self._komut("proje", "gec", "Eski", "--kuru", "--json")
        self.assertEqual((kod, json.loads(cikti)["ad"]), (0, "Eski"))

    def test_komut_kurusuz_reddedilir_engelde_bir_doner(self) -> None:
        once = _agac(self._gecici)
        kod, _, hata = self._komut("proje", "gec", "Eski")
        self.assertNotEqual(kod, 0)
        self.assertIn("--kuru", hata)
        self.assertEqual(_agac(self._gecici), once)
        with mock.patch.object(ayar_modulu, "DEPO_KOKU", self._gecici / "baska"):
            kod, cikti, _ = self._komut("proje", "gec", "Eski", "--kuru")
        self.assertEqual(kod, 1)
        self.assertIn("ENGEL:", cikti)

    def test_plan_uygulaninca_ayni_harita_okunur(self) -> None:
        once = len(Harita.yukle(yukle(self.eski)).maddeler)
        p = proje.gecis_plani(self.ayar, "Eski")
        hedef = Path(p["hedef"])
        shutil.copytree(self.eski / "yol-haritasi", hedef / "yol-haritasi")
        (hedef / ".yolharitasi.toml").write_text(p["yeni_ayar"], encoding="utf-8", newline="\n")
        (self.eski / ".yolharitasi.toml").write_text(p["hafif_ayar"], encoding="utf-8", newline="\n")
        a = yukle(self.eski)
        self.assertEqual((a.kok, a.kod_kok), (hedef, self.eski))
        self.assertEqual((len(Harita.yukle(a).maddeler), p["madde"] > 0), (once, True))

    def test_proje_disindaki_hafiza_klasoru_tasinir_oteki_goreli_yol_uyarilir(self) -> None:
        (self.eski / "hafiza").mkdir()
        (self.eski / "hafiza" / "ders.md").write_text("x\n", encoding="utf-8")
        self._ayara_ekle('[baglayicilar]\nhafiza = "hafiza"\nkatalog = "veri/katalog.db"\n')
        p = proje.gecis_plani(self.ayar, "Eski")
        self.assertEqual(p["klasorler"], ["yol-haritasi", "hafiza"])
        self.assertIn("hafiza/ders.md", [d["yol"] for d in p["dosyalar"]])
        self.assertTrue(any("katalog" in u for u in p["uyarilar"]))

    def test_dolu_hedef_ve_yabanci_depo_engel(self) -> None:
        hedef = self.kok / "projeler" / "Eski"
        hedef.mkdir(parents=True)
        (hedef / "x").write_text("x", encoding="utf-8")
        with mock.patch.object(ayar_modulu, "DEPO_KOKU", self._gecici / "baska"):
            p = proje.gecis_plani(self.ayar, "Eski")
        self.assertEqual(len(p["engeller"]), 2)
        self.assertIn("ENGEL:", proje.gecis_plani_metni(p))

    def test_uygula_tasir_hash_ve_madde_esit_eski_harita_kalir(self) -> None:
        eski_harita = _agac(self.eski / "yol-haritasi")
        eski_ayar = (self.eski / ".yolharitasi.toml").read_bytes()
        once = len(Harita.yukle(yukle(self.eski)).maddeler)
        kod, cikti, _ = self._komut("proje", "gec", "Eski", "--uygula")
        self.assertEqual(kod, 0)
        self.assertIn("hash eşit", cikti)
        hedef = self.kok / "projeler" / "Eski"
        self.assertEqual(_agac(hedef / "yol-haritasi"), eski_harita)
        self.assertEqual(_agac(self.eski / "yol-haritasi"), eski_harita)
        self.assertEqual((self.eski / proje.GECIS_YEDEK).read_bytes(), eski_ayar)
        self.assertIn("[baglanti]", (self.eski / ".yolharitasi.toml").read_text(encoding="utf-8"))
        self.assertEqual((hedef / ".gitignore").read_text(encoding="utf-8"), "yol-haritasi/_durum/\n")
        a = yukle(self.eski)
        self.assertEqual((a.kok, len(Harita.yukle(a).maddeler)), (hedef, once))
        with self.assertRaises(YhHata):  # ikinci kez: artık eski düzen değil
            proje.gecis_uygula(self.ayar, "Eski")

    def test_uygula_hash_bozulursa_geri_alir(self) -> None:
        once = _agac(self._gecici)
        p = proje.gecis_plani(self.ayar, "Eski")
        p["dosyalar"][0]["sha256"] = "0" * 64
        with mock.patch.object(proje, "gecis_plani", return_value=p), self.assertRaises(YhHata) as h:
            proje.gecis_uygula(self.ayar, "Eski")
        self.assertIn("hash", str(h.exception))
        self.assertEqual(_agac(self._gecici), once)
        self.assertFalse((self.kok / "projeler" / "Eski").exists())

    def test_uygula_engelde_hic_yazmaz_ve_kuru_ile_birlikte_reddedilir(self) -> None:
        once = _agac(self._gecici)
        with mock.patch.object(ayar_modulu, "DEPO_KOKU", self._gecici / "baska"), self.assertRaises(YhHata):
            proje.gecis_uygula(self.ayar, "Eski")
        kod, _, hata = self._komut("proje", "gec", "Eski", "--kuru", "--uygula")
        self.assertNotEqual(kod, 0)
        self.assertIn("--uygula", hata)
        self.assertEqual(_agac(self._gecici), once)

    def test_eski_duzen_olmayan_ve_surucu_reddedilir(self) -> None:
        with self.assertRaises(YhHata):
            proje.gecis_plani(self.ayar, self.ayar.ad)
        (self.eski / ".yolharitasi.toml").write_text('[baglanti]\nharita = "projeler/Eski"\n', encoding="utf-8")
        with self.assertRaises(YhHata):
            proje.gecis_plani(self.ayar, "Eski")


if __name__ == "__main__":
    unittest.main()
