from __future__ import annotations

import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import bilgi, olay, sorgu, sorgu_tara


class SorguTaraTesti(KasaTesti):
    def test_on_bir_gecis(self) -> None:
        self.assertEqual(list(sorgu_tara.GECISLER), list("ABCDEFGHIJK"))
        self.assertEqual(len(sorgu_tara.GECIS_FONKSIYONLARI), 11)

    def test_tara_bulgu_biçimi_ve_kanit(self) -> None:
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertEqual(set(s["sayim"]), set("ABCDEFGHIJK"))
        for b in s["bulgular"]:
            self.assertIn(b["onem"], sorgu_tara.sorgu_paket.ONEMLER)
            self.assertTrue(sorgu_tara.sorgu_paket.kanit_gecerli(self.ayar, b["kanit"]), b)

    def test_celisen_karar_A(self) -> None:
        bilgi.karar_yaz(self.ayar, "Ses nereden?", "mikrofon", kapsam="proje", konu="ses-kaynagi")
        bilgi.karar_yaz(self.ayar, "Ses nereden gelir?", "dosya", kapsam="proje", konu="ses-kaynagi")
        # aynı konu, farklı soru: çelişki değil
        bilgi.karar_yaz(self.ayar, "Bambaşka bir soru", "başka", kapsam="proje", konu="ses-kaynagi")
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertEqual(s["sayim"]["A"], 1)
        self.assertTrue(any(b["gecis"] == "A" and b["onem"] == "YÜKSEK" for b in s["bulgular"]))

    def test_sablon_soru_farkli_madde_celiski_degil_A(self) -> None:
        soru = "{} maddesi iptal edilmiş maddesine bağlı; bağ ne olsun?"
        bilgi.karar_yaz(self.ayar, soru.format("YAY-HER-1"), "bağı kaldır", kapsam="proje", konu="bayat-bag")
        bilgi.karar_yaz(self.ayar, soru.format("YAY-HER-2"), "bağı koru", kapsam="proje", konu="bayat-bag")
        self.assertEqual(sorgu_tara.tara(self.ayar, self.harita())["sayim"]["A"], 0)

    def test_sablon_soru_farkli_karar_celiski_degil_A(self) -> None:
        # K-0100 / K-0649 çifti: aynı şablon soru farklı kararı sınıyor
        soru = "{} kararı proje çapında ama deneme / ölçüm izi yok?"
        bilgi.karar_yaz(self.ayar, soru.format("K-0071"), "ölç", kapsam="proje", konu="sorgu")
        bilgi.karar_yaz(self.ayar, soru.format("K-0403"), "gerek yok", kapsam="proje", konu="sorgu")
        self.assertEqual(sorgu_tara.tara(self.ayar, self.harita())["sayim"]["A"], 0)
        # aynı karar kimliğine farklı cevap hâlâ çelişki: süzgeç gerçek çelişkiyi yutmaz
        bilgi.karar_yaz(self.ayar, soru.format("K-0071"), "gerek yok", kapsam="proje", konu="sorgu")
        self.assertEqual(sorgu_tara.tara(self.ayar, self.harita())["sayim"]["A"], 1)

    def test_riskli_karar_I(self) -> None:
        k = bilgi.karar_yaz(self.ayar, "Veritabanı?", "sqlite", kapsam="proje")
        self.assertEqual(sorgu_tara.tara(self.ayar, self.harita())["sayim"]["I"], 0)  # anılmayan karar riskli değil
        yol = "alanlar/Backend-Çekirdek/Ses yolu.md"
        self.not_yaz(yol, self.not_metni(yol) + "\n" + f"{k.id} " * 6 + "\n")
        self.assertEqual(sorgu_tara.tara(self.ayar, self.harita())["sayim"]["I"], 1)

    def _ses_ekle(self, *satirlar: str) -> None:
        yol = "alanlar/Backend-Çekirdek/Ses yolu.md"
        self.not_yaz(yol, self.not_metni(yol) + "\n".join(satirlar) + "\n")

    def test_kanit_satiri_maddenin_kendi_satiri(self) -> None:
        self._ses_ekle("- [ ] **6** Ekranı uygun yap [id:: be-ses-6] ^be-ses-6")
        e = [b for b in sorgu_tara.tara(self.ayar, self.harita())["bulgular"] if b["gecis"] == "E"]
        self.assertEqual(len(e), 1, e)
        yol, _, no = e[0]["kanit"].rpartition(":")
        satir = (self.ayar.kok / yol).read_text(encoding="utf-8").splitlines()[int(no) - 1]
        self.assertIn("be-ses-6", satir)  # kanıt 1 tabanlı: bir üst satırı göstermez

    def test_belirsiz_sozcuk_E_yanlis_alarm_vermez(self) -> None:
        self._ses_ekle(
            "- [ ] **6** VS Code panelinde göster [id:: be-ses-6] ^be-ses-6",
            "- [ ] **7** Kolay kurulum (test: kurulum betiği) [id:: be-ses-7] ^be-ses-7",
            "- [ ] **8** Sesler, renkler vs. düzenlenir [id:: be-ses-8] ^be-ses-8",
        )
        e = [b["ozet"] for b in sorgu_tara.tara(self.ayar, self.harita())["bulgular"] if b["gecis"] == "E"]
        self.assertEqual(len(e), 1, e)  # "VS Code" kısaltması ve "(test: …)" kabulü bulgu değil
        self.assertIn("BE-SES-8", e[0])

    def test_kaynaksiz_D_amactan_sapma_demez(self) -> None:
        # K-0099: eksik kaynak:: alanı metaveri eksiğidir; ileti "amaca bağlanmıyor" demez
        self._ses_ekle("- [ ] **6** Soru kartı (test) [id:: be-ses-6] ^be-ses-6")
        d = [b["ozet"] for b in sorgu_tara.tara(self.ayar, self.harita())["bulgular"] if b["gecis"] == "D"]
        self.assertTrue(any("BE-SES-6" in o for o in d), d)
        for o in d:
            self.assertIn("kaynak:: yok", o)
            self.assertNotIn("amaca bağlanmıyor", o)

    def test_olmayan_yol_B(self) -> None:
        bilgi.karar_yaz(self.ayar, "Giriş?", "`motor/yok_dosya.py` kullanılır")
        self.assertGreaterEqual(sorgu_tara.tara(self.ayar, self.harita())["sayim"]["B"], 1)

    def test_claude_md_C(self) -> None:
        (self.ayar.kok / "CLAUDE.md").write_text("a\nbak `docs/yok.md` ve XX-YOK-9\n", encoding="utf-8", newline="\n")
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertEqual(s["sayim"]["C"], 2)
        self.assertTrue(all(b["kanit"] == "CLAUDE.md:2" for b in s["bulgular"] if b["gecis"] == "C"))

    def test_en_cok_50_ve_tasan(self) -> None:
        for i in range(60):
            bilgi.karar_yaz(self.ayar, f"Soru {i}?", f"`motor/yok{i}.py`")
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertLessEqual(len(s["bulgular"]), 50)
        self.assertEqual(s["tasan"], s["toplam"] - len(s["bulgular"]))
        self.assertGreater(s["tasan"], 0)

    def test_onem_sirali(self) -> None:
        for i in range(3):
            bilgi.karar_yaz(self.ayar, f"S{i}?", f"`motor/yok{i}.py`")
        sira = [sorgu_tara.sorgu_paket.ONEMLER.index(b["onem"]) for b in sorgu_tara.tara(self.ayar, self.harita())["bulgular"]]
        self.assertEqual(sira, sorted(sira))

    def test_calistir_kayit_ve_olay(self) -> None:
        bilgi.karar_yaz(self.ayar, "Giriş?", "`motor/yok_dosya.py`")
        sorgu.yaz(self.ayar, {"bulgular": [{"mercek": "amac", "onem": "ORTA", "ozet": "ajan", "kanit": "a:1"}]})
        _, metin = sorgu_tara.calistir(self.ayar, self.harita())
        self.assertIn("sorgula tara:", metin)
        veri = json.loads((self.ayar.durum_dizini / "sorgu.json").read_text(encoding="utf-8"))
        self.assertTrue(any(b["mercek"] == "amac" for b in veri["bulgular"]))  # ajan bulgusu korunur
        self.assertTrue(any(b["mercek"] == "motor" for b in veri["bulgular"]))
        self.assertTrue(any(o["olay"] == "sorgu" for o in olay.oku(self.ayar.durum_dizini)))
        sorgu_tara.calistir(self.ayar, self.harita())  # yeniden tarama motor bulgularını çoğaltmaz
        veri2 = json.loads((self.ayar.durum_dizini / "sorgu.json").read_text(encoding="utf-8"))
        self.assertEqual(len(veri["bulgular"]), len(veri2["bulgular"]))

    def test_tasarim_J_tara_sayiminda(self) -> None:
        dosya = self.kok / sorgu_tara.TASARIM
        dosya.parent.mkdir(parents=True, exist_ok=True)
        metin = "# T\n\n- **Durum:** `motor/yok_dosya_j.py` yazılacak\n\n## 1. Giriş\n"
        dosya.write_text(metin, encoding="utf-8")
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertGreaterEqual(s["sayim"]["J"], 1)
        self.assertTrue(any(b["gecis"] == "J" for b in s["bulgular"]))
        self.assertIn("J TASARIM ↔ gerçek dizin", sorgu_tara.calistir(self.ayar, self.harita())[1])

    def test_yuzey_tara(self) -> None:
        self.assertIn("sorgula tara:", sorgu.calistir(self.ayar, self.harita(), "tara"))


if __name__ == "__main__":
    unittest.main()
