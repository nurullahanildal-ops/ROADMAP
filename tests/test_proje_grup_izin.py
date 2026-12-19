"""Çok proje `grup` alanı ve `izin-esitle` (additionalDirectories) sınamaları."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from yolharitasi import ayar as ayar_modulu
from yolharitasi import proje
from yolharitasi.dosya import gecici_sil


class ProjeGrupVeIzinTest(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(gecici_sil, self.d)
        self.surucu = self.d / "ana"
        self.surucu.mkdir()
        self.p1 = self.d / "p1"
        self.p1.mkdir()
        self.p2 = self.d / "p2"
        self.p2.mkdir()
        (self.surucu / ".yolharitasi.toml").write_text(
            '[proje]\nad = "Ana"\nkod = "AN"\n',
            encoding="utf-8",
        )

    def test_motor_grup_ekle_ve_liste(self) -> None:
        a = ayar_modulu.yukle(self.surucu)
        d1 = proje.ekle(a, self.p1, ad="ProjeBir", grup="Projeler")
        self.assertEqual(d1["grup"], "projeler")
        d2 = proje.ekle(a, self.p2, ad="ServisBir", grup="servisler")
        self.assertEqual(d2["grup"], "servisler")

        a2 = ayar_modulu.yukle(self.surucu)
        ms = ayar_modulu.motorlar(a2)
        self.assertEqual([(m.ad, m.grup) for m in ms], [("ProjeBir", "projeler"), ("ServisBir", "servisler")])

        liste = proje.liste(a2)
        self.assertEqual([(x["ad"], x["grup"]) for x in liste], [("ProjeBir", "projeler"), ("ServisBir", "servisler")])

    def test_izin_esitle_kuru_ve_uygula_korumali(self) -> None:
        a = ayar_modulu.yukle(self.surucu)
        proje.ekle(a, self.p1, ad="P1", grup="merkez")
        proje.ekle(a, self.p2, ad="P2", grup="projeler")
        a2 = ayar_modulu.yukle(self.surucu)

        ayar_dosya = self.surucu / ".claude" / "settings.local.json"
        ayar_dosya.parent.mkdir(parents=True)
        eski_veri = {
            "model": "sonnet",
            "effortLevel": "medium",
            "permissions": {
                "allow": ["Read"],
                "additionalDirectories": [self.p1.resolve().as_posix(), "C:/ozel/kullanici"],
            },
        }
        ayar_dosya.write_text(json.dumps(eski_veri, indent=2), encoding="utf-8")

        kuru = proje.izin_esitle(a2, ayar_dosya, uygula=False)
        self.assertFalse(kuru["uygulandi"])
        self.assertEqual(len(kuru["mevcut"]), 2)
        self.assertEqual(
            {p.casefold() for p in kuru["eklenecek"]},
            {self.surucu.resolve().as_posix().casefold(), self.p2.resolve().as_posix().casefold()},
        )
        self.assertFalse(ayar_dosya.with_name(ayar_dosya.name + ".bak").exists())

        uyg = proje.izin_esitle(a2, ayar_dosya, uygula=True)
        self.assertTrue(uyg["uygulandi"])
        yedek = Path(uyg["yedek"])
        self.assertTrue(yedek.is_file())
        self.assertEqual(json.loads(yedek.read_text(encoding="utf-8")), eski_veri)

        yeni = json.loads(ayar_dosya.read_text(encoding="utf-8"))
        self.assertEqual(yeni["model"], "sonnet")
        self.assertEqual(yeni["effortLevel"], "medium")
        self.assertEqual(yeni["permissions"]["allow"], ["Read"])
        self.assertIn("C:/ozel/kullanici", yeni["permissions"]["additionalDirectories"])
        self.assertEqual(len(yeni["permissions"]["additionalDirectories"]), 4)

        tekrar = proje.izin_esitle(a2, ayar_dosya, uygula=False)
        self.assertEqual(tekrar["eklenecek"], [])


if __name__ == "__main__":
    unittest.main()
