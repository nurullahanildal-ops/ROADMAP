"""Sorgula düzeltme: mekanik yama, en çok 5 soru, kişi cevabı → karar + bulundu:: madde (MOT-SRG-1e)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import bilgi, sorgu, sorgu_tara, sorgu_uygula
from yolharitasi.hata import YhHata


class SorguUygulaTesti(KasaTesti):
    def ses(self) -> str:
        return (self.kok / "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md").read_text(encoding="utf-8")

    def bozuk_bag(self) -> None:
        y = self.kok / "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md"
        yeni = self.ses().replace("[dependsOn:: be-ses-1]", "[dependsOn:: be-ses-1, be-ses-99]")
        y.write_text(yeni, encoding="utf-8", newline="\n")

    def test_bulgu_yoksa(self) -> None:
        self.assertIn("kayıtlı bulgu yok", sorgu.calistir(self.ayar, self.harita(), "uygula"))

    def test_mekanik_yama_bagi_siler(self) -> None:
        self.bozuk_bag()
        sorgu_tara.calistir(self.ayar, self.harita())
        m = sorgu.calistir(self.ayar, self.harita(), "uygula")
        self.assertIn("mekanik yama: 1", m)
        self.assertIn("[dependsOn:: be-ses-1]", self.ses())
        self.assertNotIn("be-ses-99", self.ses())
        self.assertEqual(sorgu_tara.tara(self.ayar, self.harita())["sayim"]["G"], 0)

    def test_en_cok_5_soru_puan_sirali(self) -> None:
        bul = [{"gecis": "D", "onem": "DÜŞÜK", "ozet": f"madde {i}", "kanit": "a:1", "mercek": "motor"} for i in range(6)]
        bul.append({"gecis": "A", "onem": "YÜKSEK", "ozet": "karar çelişkisi", "kanit": "a:1", "mercek": "amac"})
        s = sorgu_uygula.sorular(bul)
        self.assertEqual(len(s), 5)
        self.assertEqual(s[0]["soru"].split(" — ")[0], "karar çelişkisi")  # 3 × 3 = 9 en önde
        self.assertTrue(all(x["oneri"] for x in s))
        self.assertEqual([x["puan"] for x in s], sorted((x["puan"] for x in s), reverse=True))

    def test_cevapsiz_karar_yazmaz(self) -> None:
        bilgi.karar_yaz(self.ayar, "Giriş?", "`motor/yok_dosya.py`")
        sorgu_tara.calistir(self.ayar, self.harita())
        m = sorgu.calistir(self.ayar, self.harita(), "uygula")
        self.assertIn("önerili:", m)
        self.assertEqual(len(bilgi.kararlar(self.ayar)), 1)

    def test_cevap_karar_ve_madde(self) -> None:
        ozet = "BE-SES-2 test edilemez kabul: 'uygun'"
        bul = [{"gecis": "E", "onem": "DÜŞÜK", "ozet": ozet, "kanit": "a:1", "mercek": "motor"}]
        sorgu.yaz(self.ayar, {"bulgular": bul})
        no = sorgu_uygula.bulgu_no(bul[0])
        m = sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{no}=öneri"])
        k = bilgi.kararlar(self.ayar)
        self.assertEqual(len(k), 1)
        self.assertEqual(k[0].kaynak, "kisi")
        self.assertEqual(k[0].dugum.lower(), "be-ses-2")
        self.assertIn(k[0].id, m)
        h = self.harita()
        yeni = [x for x in h.maddeler.values() if x.baslik.startswith("Sorgu düzeltmesi")]
        self.assertEqual(len(yeni), 1)
        self.assertEqual(yeni[0].deger("bulundu"), "be-ses-2")
        self.assertEqual(sorgu.oku(self.ayar)["bulgular"][0]["durum"], "karar")

    def test_koru_madde_acmaz_atla_karar_yazmaz(self) -> None:
        a = {"gecis": "E", "onem": "DÜŞÜK", "ozet": "BE-SES-2 test edilemez kabul: 'uygun'", "kanit": "a:1", "mercek": "motor"}
        b = {"gecis": "E", "onem": "DÜŞÜK", "ozet": "BE-SES-3 test edilemez kabul: 'iyi'", "kanit": "a:1", "mercek": "motor"}
        sorgu.yaz(self.ayar, {"bulgular": [a, b]})
        cev = [f"{sorgu_uygula.bulgu_no(a)}=koru", f"{sorgu_uygula.bulgu_no(b)}=atla"]
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=cev)
        self.assertEqual(len(bilgi.kararlar(self.ayar)), 1)
        self.assertFalse([x for x in self.harita().maddeler.values() if x.baslik.startswith("Sorgu düzeltmesi")])

    def test_karar_bulgusu_yerine_anar(self) -> None:
        b = {"gecis": "B", "onem": "ORTA", "ozet": "K-0001 var olmayan yolu anıyor: a/b.py", "kanit": "a:1", "mercek": "motor"}
        sorgu.yaz(self.ayar, {"bulgular": [b]})
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{sorgu_uygula.bulgu_no(b)}=yolu düzelt"])
        k = bilgi.kararlar(self.ayar)[0]
        self.assertIn("yerine K-0001", k.cevap)
        self.assertEqual(k.dugum, "")

    def test_ozet_ortasindaki_karar_ve_koru_yerine_yazmaz(self) -> None:
        a = {"mercek": "varsayim", "onem": "ORTA", "ozet": "Harita K-0071 kararındaki varsayıma dayanıyor", "kanit": "a:1"}
        b = {"gecis": "B", "onem": "ORTA", "ozet": "K-0002 var olmayan yolu anıyor: a/b.py", "kanit": "a:1", "mercek": "motor"}
        sorgu.yaz(self.ayar, {"bulgular": [a, b]})
        cev = [f"{sorgu_uygula.bulgu_no(a)}=yeni ölçüt maddesi", f"{sorgu_uygula.bulgu_no(b)}=koru"]
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=cev)
        k = bilgi.kararlar(self.ayar)
        self.assertEqual(len(k), 2)
        self.assertFalse([x.cevap for x in k if "yerine" in x.cevap])  # bağlamda anılan karar eskimiş sayılmaz

    def test_karar_adi_kirik_ek_birakmaz(self) -> None:
        b = {"gecis": "A", "onem": "ORTA", "ozet": "K-0071'in cevabı belgeyle çelişiyor", "kanit": "a:1", "mercek": "amac"}
        sorgu.yaz(self.ayar, {"bulgular": [b]})
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{sorgu_uygula.bulgu_no(b)}=belgeyi düzelt"])
        k = bilgi.kararlar(self.ayar)[0]
        self.assertNotIn("'in", k.yol.stem)
        self.assertIn("kararının cevabı belgeyle çelişiyor", k.yol.stem)
        self.assertIn("K-0071", k.yol.read_text(encoding="utf-8"))  # kimlik içerikte korunur

    def test_karar_sorusu_ekleri(self) -> None:
        self.assertEqual(sorgu_uygula.karar_sorusu("MOT-SRG-2'ye bağlı"), "MOT-SRG-2 maddesine bağlı")
        self.assertEqual(sorgu_uygula.karar_sorusu("K-0003'ten dönüldü"), "K-0003 kararından dönüldü")
        self.assertEqual(sorgu_uygula.karar_sorusu("Harita K-0071 kararındaki"), "Harita K-0071 kararındaki")

    def test_yanlis_no(self) -> None:
        sorgu.yaz(self.ayar, {"bulgular": [{"gecis": "D", "onem": "DÜŞÜK", "ozet": "x", "kanit": "a:1"}]})
        with self.assertRaises(YhHata):
            sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=["S-yok000=öneri"])


if __name__ == "__main__":
    import unittest

    unittest.main()


class YedekAlanTesti(KasaTesti):
    """Düzeltme alanı: kanıt dosyasını anan bitmiş ya da son evre maddesi değil, açık madde seçilir (MOT-SRG-12)."""

    def dosya_ekle(self, goreli: str, eski: str, yeni: str) -> None:
        self.not_yaz(goreli, self.not_metni(goreli).replace(eski, yeni))

    def test_bitmis_ve_son_evre_atlanir(self) -> None:
        ses = "alanlar/Backend-Çekirdek/Ses yolu.md"
        self.dosya_ekle(ses, "  - kanit:: test 12/12\n", "  - kanit:: test 12/12\n  - dosyalar:: .yolharitasi.toml\n")
        onay = "alanlar/Güvenlik ve onay/Onay akışı.md"
        self.dosya_ekle(onay, "^guv-ony-1\n", "^guv-ony-1\n  - evre:: son\n  - dosyalar:: .yolharitasi.toml\n")
        b = {"gecis": "D", "onem": "ORTA", "ozet": "yanıltıcı ayar", "kanit": ".yolharitasi.toml:3", "mercek": "motor"}
        # yalnız bitmiş + son evre madde anıyor: ilk kategorinin açık alanı (gerçek kasada Motor)
        self.assertEqual(sorgu_uygula.yedek_alan(self.ayar, self.harita(), b), "UI-AJN")
        self.dosya_ekle(ses, "^be-ses-2\n", "^be-ses-2\n  - dosyalar:: .yolharitasi.toml\n")
        self.assertEqual(sorgu_uygula.yedek_alan(self.ayar, self.harita(), b), "BE-SES")


class BaskaSatirKapanisTesti(KasaTesti):
    """Düzeltme alıntılanan dosyanın başka satırındaysa madde kapanabilir (MOT-SRG-26)."""

    def kur(self) -> str:
        (self.kok / "kod.py").write_text("tuzak = 1\nduzeltildi = 2\n\n", encoding="utf-8", newline="\n")
        (self.kok / "test_kod.py").write_text("x\n", encoding="utf-8", newline="\n")
        sorgu.yaz(self.ayar, {"bulgular": [{"ozet": "x", "kanit": "kod.py:1", "madde": "be-ses-2"}]})
        return sorgu_uygula.alinti_izi(self.ayar, "kod.py:1")

    def engel(self, kanit: str) -> str:
        return sorgu_uygula.kapanis_engeli(self.ayar, "be-ses-2", self.kur(), kanit)

    def test_baska_satir_kapatir(self) -> None:
        self.assertEqual(self.engel("test 3/3 · düzeltme: kod.py:2 · dosya: test_kod.py"), "")

    def test_eksik_ya_da_sahte_kanit_kapatmaz(self) -> None:
        for kanit in (
            "test 3/3 · dosya: kod.py · dosya: test_kod.py",  # satır gösterilmedi
            "test 3/3 · düzeltme: kod.py:1 · dosya: test_kod.py",  # alıntılanan satırın kendisi
            "test 3/3 · düzeltme: kod.py:3 · dosya: test_kod.py",  # boş satır
            "test 3/3 · düzeltme: kod.py:9 · dosya: test_kod.py",  # olmayan satır
            "test 3/3 · düzeltme: test_kod.py:1 · dosya: test_kod.py",  # başka dosya
            "test 2/3 · düzeltme: kod.py:2 · dosya: test_kod.py",
            "test 3/3 · düzeltme: kod.py:2",
        ):
            self.assertIn("K-0202", self.engel(kanit), kanit)
