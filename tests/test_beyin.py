from __future__ import annotations

import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import beyin, bilgi, islem, olay
from yolharitasi.hata import YhHata


class NiyetTesti(KasaTesti):
    def test_serbest_metin_eslemesi(self) -> None:
        ornekler = {
            "En son nerede kaldık?": "kaldigimiz_yer",
            "Sıradaki iş ne?": "siradaki",
            "Mikrofon işi neden bekliyor?": "neden_bekliyor",
            "Dün ne yaptık?": "ne_bitti",
            "Açık sorun var mı?": "sorunlar",
            "Benden ne bekliyorsun?": "bekleyen_sorular",
            "Kask renderı nerede?": "dosya_nerede",
            "UI ne durumda?": "ilerleme",
            "Proje ne zaman biter?": "ilerleme",
            "Isıtma için ne demiştim?": "ne_karar_verildi",
            "Onaydan beri ne değişti?": "ne_degisti",
            "Kayıtsız iş var mı?": "sahipsiz",
            "Bekleyen fikir var mı?": "fikirler",
            "Bunu daha önce yaptık mı?": "benzer",
            "Yanlış karar var mı?": "sorgula",
            "Çelişen kararları sorgula": "sorgula",
            "Yanıltıcı belge var mı?": "sorgula",
        }
        for metin, niyet in ornekler.items():
            self.assertEqual(beyin.niyet_bul(metin), niyet, metin)
        self.assertEqual(len(beyin.NIYETLER), 18, "13 + nedir / nasil (Y3) + etki (Y4) + sorgula (1g) + varsayimlar (11c)")

    def test_kaldigimiz_yer_kapanmadi_imlece_alir(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        s = beyin.sor(self.ayar, "kaldigimiz_yer")
        self.assertIn('Son iş: BE-SES-2 "Node yolunu kapat"', s)
        self.assertIn("KAPANMADI", s)
        self.assertLessEqual(len(s.encode("utf-8")), 1024)

    def test_kaldigimiz_yer_kapandi_siradakini_verir(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        islem.bitti(self.ayar, "be-ses-2", "test 3/3")
        s = beyin.sor(self.ayar, "En son nerede kaldık?")
        self.assertIn("KAPANDI", s)
        self.assertIn("Sıradaki: UI-AJN-1b", s)

    def test_kaldigimiz_yer_is_kaydi_yoksa_imlec(self) -> None:
        islem.ekle(self.ayar, "UI-AJN", "yeni iş")  # ekleme "son iş" sayılmaz
        s = beyin.sor(self.ayar, "kaldigimiz_yer")
        self.assertIn("Kayıt yok. Sıradaki: BE-SES-2", s)
        self.assertEqual(self.harita().madde("ui-ajn-3").kutu, " ")

    def test_kaldigimiz_yer_reddedilen_bitti_imlece_alir(self) -> None:
        from yolharitasi.hata import YhHata

        with self.assertRaises(YhHata):
            islem.bitti(self.ayar, "ui-ajn-2b", "oldu")
        s = beyin.sor(self.ayar, "kaldigimiz_yer")
        self.assertIn("UI-AJN-2b", s)
        self.assertIn("[/] yapıldı", s)
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, "/")

    def test_siradaki_ve_neden_bekliyor(self) -> None:
        s = beyin.sor(self.ayar, "siradaki")
        self.assertIn("BE-SES-2", s)
        self.assertIn("1 işin önünü açıyor", s)
        s = beyin.sor(self.ayar, "neden_bekliyor UI-AJN-1b")
        self.assertIn("bekliyor: BE-SES-2", s)
        s = beyin.sor(self.ayar, "Ajan görseli neden bekliyor?")
        self.assertIn("UI-AJN-1b", s)
        with self.assertRaises(YhHata):
            beyin.sor(self.ayar, "neden_bekliyor hiç yok böyle")

    def test_ne_bitti(self) -> None:
        islem.bitti(self.ayar, "be-ses-2", "test 3/3")
        s = beyin.sor(self.ayar, "ne_bitti bugün")
        self.assertIn("1 kayıt", s)
        self.assertIn("BE-SES-2", s)
        self.assertIn("kayıt yok", beyin.sor(self.ayar, "ne_bitti dün"))

    def test_sorunlar_ve_sorular(self) -> None:
        self.assertEqual(beyin.sor(self.ayar, "sorunlar"), "Açık sorun yok.")
        islem.sorun(self.ayar, "be-ses-2", "kopuyor", "engel", cozum="yeni")
        self.assertIn("S-0001 (engel) kopuyor", beyin.sor(self.ayar, "sorunlar"))
        s = beyin.sor(self.ayar, "bekleyen_sorular")
        self.assertIn("## Ajanlar ekranı", s)
        self.assertIn("UI-AJN-2a: düğme her ajanda mı", s)

    def test_dosya_nerede(self) -> None:
        self.assertIn("madde BE-SES-3", beyin.sor(self.ayar, "dosya_nerede ses.py"))
        self.assertIn("bulunamadı", beyin.sor(self.ayar, "dosya_nerede yokdosya"))

    def test_ilerleme(self) -> None:
        s = beyin.sor(self.ayar, "ilerleme")
        self.assertIn("Backend / Çekirdek: %25 (1 / 4)", s, "havuzdaki madde sayılmaz")
        self.assertIn("Şu an: BE-SES-2", s)
        s = beyin.sor(self.ayar, "ilerleme UI")
        self.assertNotIn("Backend", s)

    def test_ne_karar_verildi(self) -> None:
        bilgi.karar_yaz(self.ayar, "Isıtma açılışta mı yapılsın?", "evet, ağ geçidinde", "proje", konu="isitma")
        self.assertIn("evet, ağ geçidinde", beyin.sor(self.ayar, "ne_karar_verildi ısıtma"))
        self.assertIn("karar yok", beyin.sor(self.ayar, "ne_karar_verildi uçak"))

    def test_ne_karar_verildi_uzun_karar_cevabi_kesmez(self) -> None:
        for i in range(3):
            bilgi.karar_yaz(self.ayar, "devloop " + "uzun soru " * 60, f"CEVAP{i}-net sonuç", "proje", konu="devloop")
        s = beyin.sor(self.ayar, "ne_karar_verildi devloop")
        for i in range(3):
            self.assertIn(f"CEVAP{i}-net sonuç", s)
        self.assertLessEqual(len(s.encode("utf-8")), 1024)

    def test_ne_degisti(self) -> None:
        self.assertIn("Anlık görüntü yok", beyin.sor(self.ayar, "ne_degisti"))
        beyin.anlik_yaz(self.ayar, "onay")
        islem.bitti(self.ayar, "be-ses-2", "test 1/1")
        islem.ekle(self.ayar, "BE-SES", "yeni")
        s = beyin.sor(self.ayar, "ne_degisti onay")
        self.assertIn("~ BE-SES-2 [ ] → [x]", s)
        self.assertIn("★ BE-SES-6", s)
        with self.assertRaises(YhHata):
            beyin.anlik_yaz(self.ayar, "onay")

    def test_sahipsiz_git_yoksa_bos(self) -> None:
        self.assertEqual(beyin.sor(self.ayar, "sahipsiz"), "Sahipsiz değişiklik yok.")

    def test_fikirler_ve_benzer(self) -> None:
        from yolharitasi import fikir

        self.assertEqual(beyin.sor(self.ayar, "fikirler"), "Fikir yok.")
        fikir.ac(self.ayar, "Ajan kartlarına canlı durum")
        self.assertIn(
            "F-0001 Ajan kartlarına canlı durum · taslak · eksik: Amaç, Kabul, Boyut gerekçesi", beyin.sor(self.ayar, "fikirler")
        )
        s = beyin.sor(self.ayar, "benzer ajan görseli kartı")
        self.assertIn("madde UI-AJN-1b", s)

    def test_fikirler_yerlesim_ve_ilerleme(self) -> None:
        from yolharitasi import fikir
        from yolharitasi.harita import Harita

        k = fikir.ac(self.ayar, "Yerleşen fikir görünürlüğü")
        h = Harita.yukle(self.ayar)
        yapraklar = [m for m in h.maddeler.values() if m.yaprak and m.kutu in ("x", " ")][:2]
        self.assertEqual(len(yapraklar), 2)
        fikir._durum_yaz(k, "yerlesti", maddeler=", ".join(m.id for m in yapraklar))
        b = sum(1 for m in yapraklar if m.kutu == "x")
        s = beyin.sor(self.ayar, "fikirler")
        self.assertIn(f"yerleşti: {', '.join(m.kod for m in yapraklar)} · {b} / 2 bitti", s)

    def test_sorgula_niyeti(self) -> None:
        cikti = beyin.sor(self.ayar, "yanlış karar var mı")
        self.assertIn("sorgu:", cikti)
        self.assertIn("yh sorgula tara", cikti)

    def test_bilinmeyen_niyet(self) -> None:
        with self.assertRaisesRegex(YhHata, "niyet bulunamadı"):
            beyin.sor(self.ayar, "zzz qqq")


class OlayTesti(KasaTesti):
    def test_olay_satirlari_json(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "deneme", id="x", metin="çğü")
        satir = (self.ayar.durum_dizini / "olaylar.jsonl").read_bytes().splitlines()[-1]
        self.assertEqual(json.loads(satir)["metin"], "çğü")


if __name__ == "__main__":
    unittest.main()
