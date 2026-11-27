from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, kalip, olay
from yolharitasi.hata import YhHata


class IndirgeTesti(unittest.TestCase):
    def test_sayi_kimlik_yol_atilir(self) -> None:
        a = kalip.indirge("kanıt dosyası yok: eklenti/yh-harita/{package.json,extension.js}")
        b = kalip.indirge("kanıt dosyası yok: motor/yolharitasi/kos.py")
        self.assertEqual(a, b)
        self.assertEqual(a, "kanıt dosyası yok")
        self.assertEqual(kalip.indirge("MOT-GOR-3a bağımlılığı bitmemiş: mot-kos-12"), "bağımlılığı bitmemiş")
        self.assertEqual(kalip.indirge("test 12/14 geçmedi abc1234def"), kalip.indirge("test 3/9 geçmedi 0f9e8d7c"))

    def test_farkli_neden_farkli_kalip(self) -> None:
        self.assertNotEqual(kalip.indirge("kanıt tanınmadı"), kalip.indirge("kanıt dosyası yok"))

    def test_anahtar_ret_ve_sorun(self) -> None:
        self.assertEqual(kalip.anahtar("bitti_reddi", {"neden": "x 5"}), "ret|x")
        self.assertEqual(kalip.anahtar("sorun", {"neden": "x 5", "tur": "engel"}), "sorun-engel|x")
        self.assertIsNone(kalip.anahtar("sorun", {"tur": "engel"}))
        self.assertIsNone(kalip.anahtar("bitti", {"neden": "x"}))

    def test_say(self) -> None:
        kayit = [
            {"zaman": "2026-11-20T10:00:00", "olay": "bitti_reddi", "id": "a-1", "neden": "kanıt yok 1"},
            {"zaman": "2026-11-21T10:00:00", "olay": "bitti_reddi", "id": "a-2", "neden": "kanıt yok 2"},
            {"zaman": "2026-11-22T10:00:00", "olay": "bitti_reddi", "id": "a-1", "neden": "kanıt yok 3"},
        ]
        s = kalip.say(kayit)["ret|kanıt yok"]
        self.assertEqual((s["sayi"], s["ilk"], s["son"], s["maddeler"]), (3, "2026-11-20", "2026-11-22", ["a-1", "a-2"]))


class TaslakTesti(KasaTesti):
    def hafiza_ac(self) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n', encoding="utf-8")

    def ret(self, kimlik: str) -> None:
        with self.assertRaises(YhHata):
            islem.bitti(self.ayar, kimlik, "bu kanıt değil")

    def taslaklar(self) -> list[dict]:
        return [k for k in olay.oku(self.ayar.durum_dizini) if k["olay"] == kalip.TASLAK_OLAY]

    def test_ucuncu_retde_taslak_ders(self) -> None:
        self.hafiza_ac()
        self.ret("be-ses-2")
        self.ret("be-ses-4")
        self.assertEqual(self.taslaklar(), [], "2. retde ders yok")
        self.ret("be-ses-2")
        t = self.taslaklar()
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0]["sayi"], 3)
        dosya = self.kok / "yol-haritasi" / "hafiza" / f"{t[0]['ders']}.md"
        metin = dosya.read_text(encoding="utf-8")
        self.assertIn("taslak: evet", metin)
        self.assertIn("etiket: surec", metin)
        self.assertIn("3 kez", metin)
        self.assertIn("be-ses-2, be-ses-4", metin)
        self.assertIn(t[0]["ders"], (self.kok / "yol-haritasi" / "hafiza" / "00_INDEX.md").read_text(encoding="utf-8"))
        self.ret("be-ses-4")
        self.assertEqual(len(self.taslaklar()), 1, "4. retde ikinci taslak açılmaz")

    def test_hafiza_baglayicisi_yoksa_ret_yine_de_calisir(self) -> None:
        for m in ("be-ses-2", "be-ses-4", "be-ses-2"):
            self.ret(m)
        self.assertEqual(self.taslaklar(), [])

    def test_sorun_nedeni_sayilir(self) -> None:
        self.hafiza_ac()
        islem.basla(self.ayar, "be-ses-2")
        for i in range(3):
            islem.sorun(self.ayar, "be-ses-2", f"WebSocket kopuyor {i}", "engel", cozum="yeni")
        t = self.taslaklar()
        self.assertEqual(len(t), 1)
        self.assertTrue(t[0]["kalip"].startswith("sorun-engel|"))


if __name__ == "__main__":
    unittest.main()
