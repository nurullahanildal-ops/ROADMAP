"""Çok proje: metinden hedef motoru bulma (MOT-PRJ-2a) ve kaynak izi (MOT-PRJ-2b)."""

from __future__ import annotations

import unittest

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import proje


class ProjeCozTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.motor = ornek.kur(self._gecici / "modelleyici")
        (self._gecici / "yalniz claude").mkdir()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + '\n[[motor]]\nad = "Modelleyici"\nkok = "../modelleyici"\ntakma = ["model"]\n\n'
            + f'[[motor]]\nad = "Ses Motoru"\nkok = "{(self._gecici / "yalniz claude").as_posix()}"\n\n'
            + '[[motor]]\nad = "Kayıp"\nkok = "../yok"\n',
            encoding="utf-8",
            newline="\n",
        )

    def _coz(self, metin: str) -> dict:
        return proje.coz(self.ayar, metin)

    def test_ekli_ad_bulunur(self) -> None:
        for metin in (
            "Modelleyici motoruna yeni madde aç",
            "modelleyiciye fikir yaz",
            "MODELLEYİCİ'nin haritası",
            "Modelleyicideki yarım iş",
            "model tarafında bak",
            "modeldeki hata",
        ):
            d = self._coz(metin)
            self.assertEqual(d["durum"], "bulundu", metin)
            self.assertEqual(d["motor"], "Modelleyici", metin)

    def test_ek_olmayan_uzanti_eslesmez(self) -> None:
        d = self._coz("modelleme üzerine bir not")
        self.assertEqual(d["durum"], "yok")
        self.assertEqual(d["secenek"], ["Modelleyici", "Ses Motoru", "Kayıp"])

    def test_unsuz_yumusamasi(self) -> None:
        for metin in ("kayıba yaz", "KAYIBIN haritası", "kayıbı aç", "kayıbında ne var"):
            d = self._coz(metin)
            self.assertEqual(d.get("motor"), "Kayıp", metin)
        for ad, sozcuk in (("ağaç", "ağaca"), ("umut", "umudun"), ("kaynak", "kaynağa"), ("renk", "rengi")):
            self.assertTrue(proje._gecer_mi([sozcuk], ad), sozcuk)

    def test_yumusama_yalniz_unlu_ekle(self) -> None:
        for ad, sozcuk in (("kayıp", "kayıb"), ("kayıp", "kayıbda"), ("kayıp", "kayıblar"), ("at", "ada"), ("kaynak", "kaynaga")):
            self.assertFalse(proje._gecer_mi([sozcuk], ad), sozcuk)
        self.assertFalse(proje._gecer_mi(["kayıba", "motoru"], "kayıp motoru"))

    def test_cok_sozcuklu_ad(self) -> None:
        d = self._coz("ses motoruna karar yaz")
        self.assertEqual(d["motor"], "Ses Motoru")

    def test_belirsiz_secenek_verir(self) -> None:
        d = self._coz("modelleyici ile ses motorunu bağla")
        self.assertEqual(d["durum"], "belirsiz")
        self.assertEqual(d["secenek"], ["Modelleyici", "Ses Motoru"])
        self.assertIn("seç:", proje.coz_satir(d))

    def test_kurulu_olmayana_yazmaz_yh_kur_onerir(self) -> None:
        d = self._coz("ses motorunda madde aç")
        self.assertEqual(d["durum"], "kurulu-degil")
        self.assertIn("/yh-kur", d["oneri"])
        self.assertIn("/yh-kur", proje.coz_satir(d))
        self.assertFalse((self._gecici / "yalniz claude" / ".yolharitasi.toml").exists())
        d = self._coz("kayıptaki iş")
        self.assertEqual((d["durum"], d["hata"]), ("kurulu-degil", "klasör yok"))

    def test_coz_motora_yazmaz(self) -> None:
        once = {p: p.stat().st_mtime_ns for p in self.motor.rglob("*") if p.is_file()}
        self._coz("modelleyiciye yaz")
        sonra = {p: p.stat().st_mtime_ns for p in self.motor.rglob("*") if p.is_file()}
        self.assertEqual(once, sonra)

    def test_motor_yoksa(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        metin = t.read_text(encoding="utf-8")
        t.write_text(metin.split("\n[[motor]]")[0], encoding="utf-8", newline="\n")
        from yolharitasi.ayar import yukle

        d = proje.coz(yukle(self.kok), "modelleyici")
        self.assertEqual(d, {"durum": "yok", "secenek": []})
        self.assertIn("motor yok", proje.coz_satir(d))


class CliTesti(ProjeCozTesti):
    """MOT-PRJ-2d: `yh proje coz` ve `yh fikir <başlık> --motor <ad>`."""

    def _cli(self, *arg: str) -> tuple[int, str]:
        import contextlib
        import io

        from yolharitasi import cli

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            kod = cli.main(["--kok", str(self.kok), *arg])
        return kod, out.getvalue()

    def test_proje_coz_satir_ve_json(self) -> None:
        import json

        kod, cikti = self._cli("proje", "coz", "modelleyiciye", "fikir", "yaz")
        self.assertEqual(kod, 0)
        self.assertTrue(cikti.startswith("hedef: Modelleyici · "), cikti)
        kod, cikti = self._cli("proje", "coz", "ses motoruna yaz", "--json")
        self.assertEqual(kod, 1)
        d = json.loads(cikti)
        self.assertEqual((d["durum"], d["motor"]), ("kurulu-degil", "Ses Motoru"))
        kod, cikti = self._cli("proje", "coz", "hiçbir şey")
        self.assertEqual(kod, 1)
        self.assertIn("motor bulunamadı", cikti)

    def test_fikir_motor_hedefe_yazar(self) -> None:
        from yolharitasi import fikir, olay
        from yolharitasi.ayar import yukle

        kod, cikti = self._cli("fikir", "Yeni kesit aracı", "--motor", "model", "--amac", "kesit al")
        self.assertEqual(kod, 0, cikti)
        hedef = yukle(self.motor)
        kartlar = fikir.kartlar(hedef)
        self.assertEqual(len(kartlar), 1)
        self.assertIn(kartlar[0].id, cikti)
        self.assertEqual(kartlar[0].geldigi, self.ayar.ad)
        self.assertEqual(fikir.kartlar(self.ayar), [])
        iz = [x for x in olay.oku(self.ayar.durum_dizini) if x.get("olay") == "motor_fikir"]
        self.assertEqual(iz[-1]["fikir"], kartlar[0].id)

    def test_fikir_motor_kurulu_degilse_yazmaz(self) -> None:
        from yolharitasi import fikir

        kod, cikti = self._cli("fikir", "ses fikri", "--motor", "Ses Motoru")
        self.assertEqual(kod, 1)
        self.assertIn("/yh-kur", cikti)
        self.assertFalse((self._gecici / "yalniz claude" / ".yolharitasi.toml").exists())
        self.assertEqual(list((self._gecici / "yalniz claude").iterdir()), [])
        self.assertEqual(fikir.kartlar(self.ayar), [])
        kod, cikti = self._cli("fikir", "x", "--motor", "bilinmeyen")
        self.assertEqual(kod, 1)
        self.assertIn("motor bulunamadı", cikti)


class KaynakIziTesti(KasaTesti):
    """MOT-PRJ-2b: hedef kartta `geldigi`, sürücü günlüğünde `motor_fikir`, devir kartında satır."""

    def setUp(self) -> None:
        super().setUp()
        self.motor = ornek.kur(self._gecici / "modelleyici")

    def test_hedef_kartta_geldigi_surucu_gunlugunde_iz(self) -> None:
        from yolharitasi import fikir, olay
        from yolharitasi.ayar import yukle

        surucu, hedef = self.ayar, yukle(self.motor)
        k = fikir.motor_fikir_ac(surucu, hedef, "Yeni kesit aracı", amac="kesit al")
        self.assertTrue(k.yol.is_relative_to(self.motor))
        self.assertEqual(k.geldigi, surucu.ad)
        self.assertIn(f"geldigi: {surucu.ad}", k.yol.read_text(encoding="utf-8"))
        hedef_olay = [x for x in olay.oku(hedef.durum_dizini) if x.get("olay") == "fikir"]
        self.assertEqual(hedef_olay[-1].get("geldigi"), surucu.ad)
        iz = [x for x in olay.oku(surucu.durum_dizini) if x.get("olay") == "motor_fikir"]
        self.assertEqual(len(iz), 1)
        self.assertEqual((iz[0]["motor"], iz[0]["fikir"]), (hedef.ad, k.id))
        self.assertEqual(fikir.kartlar(surucu), [])  # sürücünün haritasına fikir yazılmaz

    def test_duz_fikir_geldigi_yazmaz(self) -> None:
        from yolharitasi import fikir

        k = fikir.ac(self.ayar, "yerel fikir")
        self.assertEqual(k.geldigi, "")
        self.assertNotIn("geldigi:", k.yol.read_text(encoding="utf-8"))

    def test_kendine_ve_salt_okunura_yazmaz(self) -> None:
        import dataclasses

        from yolharitasi import fikir
        from yolharitasi.ayar import yukle
        from yolharitasi.hata import YhHata

        with self.assertRaises(YhHata):
            fikir.motor_fikir_ac(self.ayar, self.ayar, "kendine")
        with self.assertRaises(YhHata):
            fikir.motor_fikir_ac(self.ayar, dataclasses.replace(yukle(self.motor), salt_okuma=True), "salt")
        self.assertEqual(fikir.kartlar(yukle(self.motor)), [])

    def test_devir_kartinda_motorlara_acilan(self) -> None:
        from yolharitasi import devir, fikir
        from yolharitasi.ayar import yukle

        self.assertNotIn("Motorlara açılan", devir.kart(self.ayar, baglam=10, yaz=False))
        hedef = yukle(self.motor)
        a = fikir.motor_fikir_ac(self.ayar, hedef, "bir")
        b = fikir.motor_fikir_ac(self.ayar, hedef, "iki")
        kart = devir.kart(self.ayar, baglam=10, yaz=False)
        self.assertIn(f"Motorlara açılan  {hedef.ad} {a.id}, {b.id}", kart)
        self.assertEqual(devir.motorlara_acilan([]), "")

class BelgeTesti(unittest.TestCase):
    """MOT-PRJ-13: `proje tara` / `proje ekle` tasarım, skill ve komut belgesinde anlatılır."""

    def test_tara_ekle_belgelerde(self) -> None:
        from pathlib import Path

        kok = Path(__file__).resolve().parents[1]
        for yol in ("docs/TASARIM.md", "skills/yh/SKILL.md", "commands/yh.md"):
            metin = (kok / yol).read_text(encoding="utf-8")
            for komut in ("yh proje tara", "yh proje ekle"):
                self.assertIn(komut, metin, yol)
        self.assertIn("proje liste|coz|tara|ekle", (kok / "skills/yh/SKILL.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
