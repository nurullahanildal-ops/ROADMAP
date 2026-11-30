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
        self.assertEqual(kalip.anahtar("sorun", {"neden": "x", "tur": "engel", "sinif": "hata"}), "sorun-engel-hata|x")
        self.assertIsNone(kalip.anahtar("sorun", {"neden": "x", "tur": "karar", "sinif": "kapi"}))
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

    def taslak_ac(self) -> str:
        self.hafiza_ac()
        for m in ("be-ses-2", "be-ses-4", "be-ses-2"):
            self.ret(m)
        return self.taslaklar()[0]["ders"]

    def test_bekleyen_ve_doldur(self) -> None:
        ad = self.taslak_ac()
        self.assertEqual([a for a, _ in kalip.bekleyenler(self.ayar)], [ad])
        kalip.doldur(self.ayar, ad, "Kanıt biçimi yanlış.", "Kanıta test sonucunu yaz.")
        self.assertEqual(kalip.bekleyenler(self.ayar), [])
        hafiza = self.kok / "yol-haritasi" / "hafiza"
        metin = (hafiza / f"{ad}.md").read_text(encoding="utf-8")
        self.assertNotIn("taslak: evet", metin)
        self.assertNotIn("TASLAK", metin)
        self.assertIn("## Sebep\nKanıt biçimi yanlış.", metin)
        self.assertIn("## Çözüm\nKanıta test sonucunu yaz.", metin)
        self.assertNotIn("TASLAK", (hafiza / "00_INDEX.md").read_text(encoding="utf-8"))
        self.assertTrue(any(k["olay"] == "ders_doldu" for k in olay.oku(self.ayar.durum_dizini)))

    def test_dolmayan_taslak_isaretli_kalir(self) -> None:
        ad = self.taslak_ac()
        with self.assertRaises(YhHata):
            kalip.doldur(self.ayar, ad, "sebep var", "  ")
        with self.assertRaises(YhHata):
            kalip.doldur(self.ayar, "olmayan-ders", "a", "b")
        self.assertEqual([a for a, _ in kalip.bekleyenler(self.ayar)], [ad])
        self.assertIn("taslak: evet", (self.kok / "yol-haritasi" / "hafiza" / f"{ad}.md").read_text(encoding="utf-8"))

    def test_paket_taslak_dersi_onde_soyler(self) -> None:
        from yolharitasi import kos
        from yolharitasi.harita import Harita

        ad = self.taslak_ac()
        h = Harita.yukle(self.ayar)
        m = h.madde("be-ses-2")
        self.assertIn(f"önce taslak ders (1): {ad}", kos.paket(self.ayar, h, m))
        kalip.doldur(self.ayar, ad, "a", "b")
        self.assertNotIn("önce taslak ders", kos.paket(self.ayar, h, m))

    def test_paket_surec_dersi_en_cok_iki(self) -> None:
        from yolharitasi import kos
        from yolharitasi.harita import Harita

        self.hafiza_ac()
        hd = self.kok / "yol-haritasi" / "hafiza"
        hd.mkdir(parents=True, exist_ok=True)

        def yaz(ad: str, *satir: str) -> None:
            (hd / f"{ad}.md").write_text("\n".join(satir) + "\n", encoding="utf-8", newline="\n")

        for i in range(3):
            yaz(f"Süreç {i}", "---", "etiket: surec", "---", f"# Süreç {i}")
        yaz("Taslak", "---", "taslak: evet", "etiket: surec", "---", "# T")
        yaz("Dosyalı", "# D", "kos.py")
        h = Harita.yukle(self.ayar)
        paket = kos.paket(self.ayar, h, h.madde("be-ses-2"))
        self.assertEqual(len([x for x in paket.splitlines() if x.startswith("süreç dersi: ")]), 2)
        self.assertNotIn("süreç dersi: Taslak", paket)
        self.assertNotIn("Dosyalı", paket)



class DersDongusuTesti(TaslakTesti):
    def uc_sorun(self) -> list[dict[str, str]]:
        self.hafiza_ac()
        islem.basla(self.ayar, "be-ses-2")
        return [islem.sorun(self.ayar, "be-ses-2", f"WebSocket kopuyor {i}", "engel", cozum="yeni") for i in range(3)]

    def test_dolmamis_taslakla_engel_kapanmaz(self) -> None:
        sonuc = self.uc_sorun()
        islem.bitti(self.ayar, sonuc[0]["cozum"], "test 3/3")
        with self.assertRaises(YhHata) as e:
            islem.kapat(self.ayar, sonuc[0]["sorun"])
        self.assertIn("taslak ders dolmadan", str(e.exception))

    def test_doldurunca_ders_baglanir_ve_tekrar_onerisi_gelir(self) -> None:
        sonuc = self.uc_sorun()
        islem.bitti(self.ayar, sonuc[0]["cozum"], "test 3/3")
        kalip.doldur(self.ayar, self.taslaklar()[0]["ders"], "Bağlantı zaman aşımı.", "Yeniden bağlan.")
        _, uyari = islem.kapat_uyarili(self.ayar, sonuc[0]["sorun"])
        self.assertFalse(any("ders yazılmadan" in u for u in uyari))
        self.assertTrue(any("tekrarladı" in u and "paket kuralına" in u for u in uyari))


    def test_ders_sonradan_dolunca_acik_kalan_sorun_kapanir(self) -> None:
        """Çözüm maddesi bittiğinde ders taslağı boştu: kapanış düştü, sorun panelde açık kaldı. Ders dolunca
        `cozulenleri_kapat` (koşu madde arası ve `yh ders doldur`) onu kapatır."""
        from yolharitasi.harita import Harita

        sonuc = self.uc_sorun()
        islem.bitti(self.ayar, sonuc[0]["cozum"], "test 3/3")
        sid = sonuc[0]["sorun"]
        self.assertEqual(Harita.yukle(self.ayar).sorunlar[sid].durum, "acik")
        ilk = islem.cozulenleri_kapat(self.ayar)
        self.assertIn(sid, ilk["kapanmadi"])
        self.assertIn("taslak ders dolmadan", ilk["kapanmadi"][sid])
        kalip.doldur(self.ayar, self.taslaklar()[0]["ders"], "Bağlantı zaman aşımı.", "Yeniden bağlan.")
        self.assertEqual(islem.cozulenleri_kapat(self.ayar)["kapanan_sorun"], [sid])
        self.assertEqual(Harita.yukle(self.ayar).sorunlar[sid].durum, "kapali")
        self.assertEqual(islem.cozulenleri_kapat(self.ayar)["kapanan_sorun"], [], "ikinci tarama boş")

if __name__ == "__main__":
    unittest.main()
