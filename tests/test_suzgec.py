from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bilgi, kanal, olay, suzgec, yeniden
from yolharitasi.hata import YhHata
from yolharitasi.sira import kapi


class SuzgecTesti(KasaTesti):
    def ayar_ekle(self, metin: str) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(
            yol.read_text(encoding="utf-8").replace("[kurallar]\n", "[kurallar]\n" + metin + "\n"), encoding="utf-8", newline="\n"
        )

    def test_sor_madde_bekler_is_surer(self) -> None:
        r = suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "ui-ajn-2b", ["30 gün", "7 gün"], "7 gün")
        self.assertEqual(r.karar, "SOR")
        self.assertEqual(r.secenekler, ["7 gün", "30 gün"], "önerilen önde")
        m = self.harita().madde("ui-ajn-2b")
        self.assertEqual((m.kutu, m.deger("soru"), m.deger("oneri")), ("?", "Liste kaç gün tutulsun?", "7 gün"))
        self.assertEqual(m.alanlar["secenek"], ["7 gün", "30 gün"])
        with self.assertRaises(YhHata):
            suzgec.suz(self.ayar, "a?", "ui-ajn-2b", ["1", "2", "3", "4"])

    def test_komut_satirina_turkce_baglac_reddedilir(self) -> None:
        for soru in (
            "Koş: powershell -File dump.ps1 -Kur ; sonra Start-ScheduledTask -TaskName X. TAMAM çıktı mı?",
            "git pull && ardından yh durum koş; oldu mu?",
            "Önce dump.ps1 -Kur koş sonra Start-ScheduledTask -TaskName X; oldu mu?",
        ):
            with self.assertRaisesRegex(YhHata, "bağlaç", msg=soru):
                suzgec.suz(self.ayar, soru, "ui-ajn-2b", ["evet", "hayır"], "evet")
        for soru in (
            "Bu iş uzun; sonra yapalım mı?",
            "Şunu koş: dump.ps1 -Kur; Start-ScheduledTask -TaskName X. Sonra günlükte TAMAM çıktı mı?",
        ):
            suzgec._komut_denetle(soru)

    def test_cevap_karar_olur_ikinci_kez_sorulmaz(self) -> None:
        suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "ui-ajn-2b", ["7 gün", "30 gün"], "7 gün")
        r = suzgec.cevap(self.ayar, "ui-ajn-2b", "7 gün", kapsam="alan")
        self.assertEqual(r["karar"], "K-0001")
        m = self.harita().madde("ui-ajn-2b")
        self.assertEqual((m.kutu, m.deger("karar")), (" ", "K-0001"))
        tekrar = suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "ui-ajn-2b")
        self.assertEqual((tekrar.karar, tekrar.metin), ("CEVAP", "7 gün"))
        self.assertIn("K-0001", tekrar.kaynak)
        # alan kapsamı: aynı alandaki başka maddeyi kapsar, başka alandakini kapsamaz
        self.assertEqual(suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "ui-ajn-1b").karar, "CEVAP")
        self.assertEqual(suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "be-ses-2", ["7 gün", "30 gün"], "7 gün").karar, "SOR")

    def test_onden_cevap_suzgec_cevap_verir_kapi_acilir(self) -> None:
        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        self.assertTrue(kapi(self.harita(), self.harita().madde("be-ses-2")).startswith("kapı: kişi"))
        r = suzgec.onden_yaz(self.ayar, "be-ses-2", "onay (panelden)")
        self.assertEqual(r["karar"], "K-0001")
        # sırası gelince madde kendi sorusunu sorsa da süzgeç ön cevabı verir, madde [?] olmaz
        s = suzgec.suz(self.ayar, "Bambaşka sözcüklerle soru?", "be-ses-2")
        self.assertEqual((s.karar, s.metin), ("CEVAP", "onay (panelden)"))
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")
        baska = suzgec.suz(self.ayar, "Bambaşka sözcüklerle soru?", "ui-ajn-1b", ["a", "b"], "a")
        self.assertEqual(baska.karar, "SOR", "başka madde etkilenmez")
        # sürücü başlamadan kapıyı süzgeçten açar
        self.assertEqual(suzgec.onden_uygula(self.ayar), ["BE-SES-2"])
        m = self.harita().madde("be-ses-2")
        self.assertIn("önceden", m.deger("onay"))
        self.assertIsNone(kapi(self.harita(), m))
        self.assertEqual(suzgec.onden_uygula(self.ayar), [], "ikinci kez yazmaz")

    def test_onden_ret_kapiyi_acmaz(self) -> None:
        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        suzgec.onden_yaz(self.ayar, "be-ses-2", "ret: şimdilik yok")
        self.assertEqual(suzgec.onden_uygula(self.ayar), [])
        self.assertTrue(kapi(self.harita(), self.harita().madde("be-ses-2")).startswith("kapı: kişi"))
        with self.assertRaises(YhHata):
            suzgec.onden_yaz(self.ayar, "ui-ajn-2b-yok", "onay")

    def test_onden_cevap_madde_degisince_bayatlar(self) -> None:
        """MOT-KOS-34c: cevaptan sonra madde değiştiyse ön cevap geçmez, madde yeniden sorulur."""
        from yolharitasi import bicim

        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        suzgec.onden_yaz(self.ayar, "be-ses-2", "onay")
        # sistemin kendi yazdığı alan (soru) imzayı bozmaz
        m = self.harita().madde("be-ses-2")
        bicim.alan_yaz(m.alan.satirlar, m, "soru", "başka soru")
        bicim.not_yaz(m.alan.yol, m.alan.satirlar)
        self.assertEqual(suzgec.suz(self.ayar, "Bambaşka?", "be-ses-2", ["a", "b"], "a").karar, "CEVAP")
        # içerik değişir (yeni alan)
        m = self.harita().madde("be-ses-2")
        bicim.alan_yaz(m.alan.satirlar, m, "kapsam", "genişledi")
        bicim.not_yaz(m.alan.yol, m.alan.satirlar)
        self.assertEqual(suzgec.suz(self.ayar, "Bambaşka?", "be-ses-2", ["a", "b"], "a").karar, "SOR", "bayat cevap geçmez")
        self.assertEqual(suzgec.onden_uygula(self.ayar), [], "bayat ön cevap kapıyı açmaz")

    def test_otonom_kapsam(self) -> None:
        self.ayar_ekle('otonom_kapsam = ["dosya_adi"]\nher_zaman_sor = ["push", "silme"]')
        r = suzgec.suz(
            self.ayar, "Test dosyasının adı ne olsun?", "be-ses-2", ["test_ses.py", "ses_test.py"], "test_ses.py", tur="dosya_adi"
        )
        self.assertEqual((r.karar, r.metin), ("OTONOM", "test_ses.py"))
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ", "otonom karar maddeyi bekletmez")
        k = bilgi.kararlar(self.ayar)[0]
        self.assertEqual(k.kaynak, "operator")
        self.assertIn("operator_karari", [x["olay"] for x in olay.oku(self.ayar.durum_dizini)])

    def test_tek_ortak_sozcuk_cevap_sayilmaz(self) -> None:
        """MOT-BEY-7: "nerede dursun" kalıbı + tek ortak konu sözcüğü ("harita") eski kararı cevap yapmaz."""
        bilgi.karar_yaz(self.ayar, "Bu deponun kendi haritası nerede dursun?", "repoda kalır", "proje")
        r = suzgec.suz(self.ayar, "Komut haritası haritada nerede dursun?", "be-ses-2", ["a", "b"], "a")
        self.assertEqual(r.karar, "SOR")
        bilgi.karar_yaz(self.ayar, "Liste kaç gün tutulsun?", "7 gün", "proje")
        self.assertEqual(suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "ui-ajn-1b").karar, "CEVAP")

    def test_her_zaman_sor_onceki_karari_ezer(self) -> None:
        self.ayar_ekle('otonom_kapsam = ["sira"]\nher_zaman_sor = ["push"]')
        bilgi.karar_yaz(self.ayar, "Dalı push edeyim mi?", "evet", "proje")
        r = suzgec.suz(self.ayar, "Dalı push edeyim mi?", "be-ses-2", ["evet", "hayır"], "hayır", tur="sira")
        self.assertEqual(r.karar, "SOR")

    def test_karar_sorunu_cevapla_kapanir(self) -> None:
        from yolharitasi import islem

        islem.sorun(self.ayar, "ui-ajn-2b", "liste kaç gün?", "karar")
        r = suzgec.cevap(self.ayar, "ui-ajn-2b", "7 gün")
        self.assertEqual(r["kapanan_sorun"], ["S-0001"])
        self.assertEqual(self.harita().sorunlar["S-0001"].durum, "kapali")

    def test_kapi_sorusu_onay_cevabi_kapiyi_acar(self) -> None:
        """Koşunun kişi kapısı sorusuna onay gelince maddeye `onay::` yazılır; yalnız `karar::` yazılırsa madde bir daha
        sorulmaz ama kapı da açılmaz, koşu sonsuza dek 'hazır madde yok' der."""
        from yolharitasi import kos

        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        self.assertIn("BE-SES-2", kos.askiya_al(self.ayar))
        self.assertEqual(self.harita().madde("be-ses-2").kutu, "?")
        suzgec.cevap(self.ayar, "be-ses-2", "onay")
        m = self.harita().madde("be-ses-2")
        self.assertEqual(m.kutu, " ")
        self.assertIn("K-0001", m.deger("onay"))
        self.assertIsNone(kapi(self.harita(), m, otomatik=True))
        self.assertEqual(kos.askiya_al(self.ayar), [], "yeniden sorulmaz")

    def test_ekip_uyesi_kapi_sorusu_yazmaz(self) -> None:
        """2026-12-08: iki makine aynı soruyu ayrı numarayla yazıyordu; soruyu yalnız ana makine yazar."""
        from yolharitasi import ekip_kos, kos

        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        with mock.patch.object(ekip_kos, "rol", return_value="uye"):
            self.assertEqual(kos.askiya_al(self.ayar), [])
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")
        with mock.patch.object(ekip_kos, "rol", return_value="ana"):
            self.assertIn("BE-SES-2", kos.askiya_al(self.ayar))

    def test_kapi_sorusu_ret_kapiyi_acmaz(self) -> None:
        from yolharitasi import kos

        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        kos.askiya_al(self.ayar)
        suzgec.cevap(self.ayar, "be-ses-2", "ret: şimdilik yok")
        m = self.harita().madde("be-ses-2")
        self.assertFalse(m.deger("onay"))
        self.assertTrue(kapi(self.harita(), m, otomatik=True).startswith("kapı: kişi"))

    def test_bekle_hayir_cevabi_maddeyi_acmaz(self) -> None:
        """MOT-CEK-12: 'bekle' / 'hayır' / 'şimdilik değil' karar yazar ama madde [?] kalır, karar sorunu açık kalır."""
        from yolharitasi import islem

        for i, c in enumerate(["bekle: 7 kapansın", "Hayır", "şimdilik değil"]):
            with self.subTest(c):
                kod = ["be-ses-2", "ui-ajn-2b", "ui-ajn-1b"][i]
                suzgec.suz(self.ayar, f"Soru {i}?", kod, ["a", "b"], "a")
                islem.sorun(self.ayar, kod, f"engel {i}", "karar")
                r = suzgec.cevap(self.ayar, kod, c)
                self.assertTrue(r["karar"])
                self.assertEqual(r["kapanan_sorun"], [])
                self.assertEqual(self.harita().madde(kod).kutu, "?")
                mid = self.harita().madde(kod).id
                self.assertTrue(any(s.durum == "acik" and s.madde == mid for s in self.harita().sorunlar.values()))

    def test_takili_kapi_cevabi_onarilir(self) -> None:
        """Eski cevap yolu yalnız `karar::` yazmıştı: koşu başlarken onaylı kapı cevabı maddeye `onay::` olarak işlenir."""
        from yolharitasi import bicim

        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        soru = f"BE-SES-2 kişi onayı bekliyor (kapı: kişi (el)); {suzgec.KAPI_SORUSU}"
        k = bilgi.karar_yaz(self.ayar, soru, "onay", "madde", "be-ses-2")
        m = self.harita().madde("be-ses-2")
        bicim.alan_yaz(m.alan.satirlar, m, "karar", k.id)
        bicim.not_yaz(m.alan.yol, m.alan.satirlar)
        self.assertEqual(suzgec.kapi_cevabi_uygula(self.ayar), ["BE-SES-2"])
        self.assertIsNone(kapi(self.harita(), self.harita().madde("be-ses-2"), otomatik=True))
        self.assertEqual(suzgec.kapi_cevabi_uygula(self.ayar), [], "ikinci kez yazmaz")

    def test_son_cevap_olumsuzsa_eski_onay_gecmez(self) -> None:
        """MOT-KOS-40: "Şimdi yap" onayından sonra kişi "Düzende sorun var" dedi: onay geri çekilir, madde [?] olur,
        eski kapı cevabı yeniden uygulanmaz; olumsuzdan sonra gelen onay yine kapıyı açar."""
        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        soru = f"BE-SES-2 yapılsın mı? ({suzgec.KAPI_SORUSU})"
        k1 = bilgi.karar_yaz(self.ayar, soru, "Şimdi yap (panelden)", "madde", "be-ses-2")
        self.assertEqual(suzgec.kapi_cevabi_uygula(self.ayar), ["BE-SES-2"])
        self.assertIsNone(kapi(self.harita(), self.harita().madde("be-ses-2"), otomatik=True))
        k2 = bilgi.karar_yaz(self.ayar, "Düzen tamam mı?", "Düzende sorun var (panelden)", "madde", "be-ses-2")
        self.assertGreater(k2.id, k1.id)
        self.assertEqual(suzgec.olumsuz_cevap_uygula(self.ayar), ["BE-SES-2"])
        m = self.harita().madde("be-ses-2")
        self.assertEqual(m.kutu, "?")
        self.assertTrue(str(m.deger("onay")).startswith("ret"))
        self.assertIn("Düzende sorun var", str(m.deger("soru")))
        self.assertTrue(kapi(self.harita(), m, otomatik=True).startswith("kapı: kişi"))
        self.assertEqual(suzgec.kapi_cevabi_uygula(self.ayar), [], "eski Şimdi yap yeniden yazılmaz")
        self.assertEqual(suzgec.olumsuz_cevap_uygula(self.ayar), [], "ikinci kez yazmaz")
        # kişi sonra yeniden onay verirse kapı açılır
        bilgi.karar_yaz(self.ayar, f"Düzeldi mi? ({suzgec.KAPI_SORUSU})", "Evet, sorun giderildi; yap", "madde", "be-ses-2")
        from yolharitasi import islem

        islem._kutu(self.ayar, self.harita().madde("be-ses-2").id, " ")  # cevap yolu kutuyu açar; burada elle
        self.assertEqual(suzgec.kapi_cevabi_uygula(self.ayar), ["BE-SES-2"])
        self.assertEqual(suzgec.olumsuz_cevap_uygula(self.ayar), [])
        self.assertIsNone(kapi(self.harita(), self.harita().madde("be-ses-2"), otomatik=True))

    def test_olumsuz_cevap_tanima(self) -> None:
        from yolharitasi.sira import onay_cevabi_mi

        for c in ("Düzende sorun var", "Düzen hâlâ bozuk, yazdım", "Hayır, iptal", "Bekle, sonra sor"):
            self.assertFalse(onay_cevabi_mi(c), c)
        for c in ("Şimdi yap", "Düzen tamam, sıradaki işi yazdım", "Evet, yap: bozuk paneli onar", "onay"):
            self.assertTrue(onay_cevabi_mi(c), c)

    def test_soru_en_az_iki_secenek_ve_oneri_ister(self) -> None:
        """MOT-KOS-35b: seçeneksiz / tek seçenekli / önerisiz kişi sorusu reddedilir, madde [?] olmaz."""
        with self.assertRaisesRegex(YhHata, "en az 2 seçenek"):
            suzgec.suz(self.ayar, "Hangi renk?", "be-ses-2")
        with self.assertRaisesRegex(YhHata, "en az 2 seçenek"):
            suzgec.suz(self.ayar, "Hangi renk?", "be-ses-2", ["mavi"], "mavi")
        with self.assertRaisesRegex(YhHata, "öneri"):
            suzgec.suz(self.ayar, "Hangi renk?", "be-ses-2", ["mavi", "kırmızı"])
        with self.assertRaisesRegex(YhHata, "en az 2 seçenek"):
            suzgec.suz(self.ayar, "Fikir mi?", "", konu="fikir")
        self.assertNotEqual(self.harita().madde("be-ses-2").kutu, "?")

    def test_dugumsuz_sor_reddi(self) -> None:
        with self.assertRaisesRegex(YhHata, "--dugum"):
            suzgec.suz(self.ayar, "Hangi renk?")

    def test_teshis_sorusu_maddesiz(self) -> None:
        r = suzgec.suz(self.ayar, "Yavaşlık neden büyüyor?", "", ["Paket", "Test"], "Paket", konu="teshis")
        self.assertEqual(r.karar, "SOR")
        bilgi.karar_yaz(self.ayar, "Yavaşlık neden büyüyor?", "Test", "proje", konu="teshis")
        tekrar = suzgec.suz(self.ayar, "Yavaşlık neden büyüyor?", "", konu="teshis")
        self.assertEqual((tekrar.karar, tekrar.metin), ("CEVAP", "Test"))
        baska = suzgec.suz(self.ayar, "Hafıza hangi alana girsin?", "", ["A", "B"], "A", konu="teshis")
        self.assertEqual(baska.karar, "SOR", "konu 'teshis' kategori: başka teşhis sorusu eski karara eşleşmez")

    def test_fikir_sorusu_maddesiz(self) -> None:
        once = {m.id: m.kutu for m in self.harita().maddeler.values()}
        r = suzgec.suz(self.ayar, "Fikrin boyutu ne?", "", ["M", "L"], "M", konu="fikir")
        self.assertEqual((r.karar, r.secenekler), ("SOR", ["M", "L"]))
        self.assertEqual({m.id: m.kutu for m in self.harita().maddeler.values()}, once, "hiçbir madde [?] olmaz")
        bilgi.karar_yaz(self.ayar, "Fikrin boyutu ne?", "L", "proje", konu="fikir")
        tekrar = suzgec.suz(self.ayar, "Fikrin boyutu ne?", "", konu="fikir")
        self.assertEqual((tekrar.karar, tekrar.metin), ("CEVAP", "L"))
        baska = suzgec.suz(self.ayar, "Hafıza hangi alana girsin?", "", ["A", "B"], "A", konu="fikir")
        self.assertEqual(baska.karar, "SOR", "konu 'fikir' kategori: başka fikir sorusu eski karara eşleşmez")


class YenidenTesti(KasaTesti):
    def test_kucuk(self) -> None:
        yeniden.bagla(self.ayar, "ui-ajn-2b", "be-ses-2", "geçmiş için ses kaydı gerekiyor")
        self.assertIn("be-ses-2", self.harita().madde("ui-ajn-2b").bagimli)
        with self.assertRaisesRegex(YhHata, "döngü"):
            yeniden.bagla(self.ayar, "be-ses-2", "ui-ajn-1b", "x")
        with self.assertRaises(YhHata):
            yeniden.bagla(self.ayar, "be-ses-2", "be-ses-1", "")
        yeniden.oncelik(self.ayar, "ui-ajn-2b", "P1", "canlıyı bozuyor")
        self.assertEqual(self.harita().madde("ui-ajn-2b").deger("oncelik"), "P1")
        self.assertEqual(olay.oku(self.ayar.durum_dizini)[-1]["neden"], "canlıyı bozuyor")

    def test_yapisal_iptal(self) -> None:
        yol = yeniden.oner(self.ayar, "ui-ajn-2b", "iptal", "", "kapsam dışı kaldı", ["UI-AJN-2"])
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, "?")
        self.assertIn("## Eski hâl", yol.read_text(encoding="utf-8"))
        yeniden.uygula(self.ayar, yol.name)
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, "-")
        with self.assertRaises(YhHata):
            yeniden.uygula(self.ayar, yol.name)

    def test_yapisal_tasi_kimlik_degismez(self) -> None:
        yol = yeniden.oner(self.ayar, "ui-ajn-2", "tasi", "BE-SES", "ses alanına ait")
        yeniden.uygula(self.ayar, yol.stem)
        h = self.harita()
        m = h.madde("ui-ajn-2")
        self.assertEqual(m.alan.kod, "BE-SES")
        self.assertEqual([c.id for c in m.cocuklar], ["ui-ajn-2a", "ui-ajn-2b"])
        self.assertEqual(m.deger("tasindi"), "UI-AJN")
        from yolharitasi.dogrula import dogrula

        self.assertEqual([b.mesaj for b in dogrula(self.ayar) if b.seviye == "hata"], [])


class VekilTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory(prefix="yh-ev-")
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        self.kisi = Path(ev.name) / "kisi.toml"
        self.kisi.write_text("[vekil]\nacik = true\n", encoding="utf-8")

    def sor(self, soru: str, **ek: Any) -> suzgec.Sonuc:
        return suzgec.suz(self.ayar, soru, "ui-ajn-2b", ["7 gün", "30 gün"], "7 gün", **ek)

    def test_ic_soru_vekil_karari_olur(self) -> None:
        r = self.sor("Liste kaç gün tutulsun?")
        self.assertEqual((r.karar, r.metin), ("OTONOM", "7 gün"))
        k = bilgi.kararlar_bul(self.ayar, r.kaynak)
        self.assertEqual((k.kaynak, k.cevap), ("vekil", "7 gün"))
        self.assertIn("- Gerekçe: vekil:", k.yol.read_text(encoding="utf-8"))
        m = self.harita().madde("ui-ajn-2b")
        self.assertNotEqual(m.kutu, "?")
        self.assertEqual(m.deger("karar"), k.id)

    def test_geri_donussuz_ic_plan_sorusu_vekile_duser(self) -> None:
        for tur, soru in (("kapanis", "Plan bitti mi, kod başlasın mı?"), ("yer", "gizlilik.py ile aynı dosya. Ne yapılsın?")):
            self.assertEqual(self.sor(soru, tur=tur, geri_donussuz=True).karar, "OTONOM", soru)

    def test_kritik_soru_kisiye_gider(self) -> None:
        for soru, ek in (
            ("API anahtarı depoya yazılsın mı?", {}),
            ("Eski kayıtlar silinsin mi?", {}),
            ("Ücretli plana geçilsin mi?", {}),
            ("Projenin amacı bu yöne mi dönsün?", {}),
            ("Model indirilsin mi?", {"tur": "indirme", "geri_donussuz": True}),
            ("Kime hizmet edecek?", {"konu": "amac"}),
            ("git pull koştun mu?", {}),
        ):
            self.assertIsNotNone(suzgec.kritik(self.ayar, soru, ek.get("tur", ""), ek.get("konu", "")), soru)
        self.assertEqual(self.sor("Eski kayıtlar silinsin mi?").karar, "SOR")
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, "?")
        # [?] maddeye gelen ikinci soru vekilce cevaplanıp ilkini cevaplanmış göstermez
        self.assertEqual(self.sor("Liste kaç gün tutulsun?").karar, "SOR")

    def test_kisinin_proje_karari_oneriden_once(self) -> None:
        bilgi.karar_yaz(self.ayar, "Liste kaç gün tutulsun?", "30 gün", "proje")
        r = self.sor("Liste kaç gün tutulsun?", geri_donussuz=True)
        self.assertEqual((r.karar, r.metin), ("OTONOM", "30 gün"))

    def test_duz_dil_kapisi_kodlu_soruyu_reddeder(self) -> None:
        for soru in (
            "MOT-BEY-12c silinsin mi?",
            "motor/yolharitasi/suzgec silinsin mi?",
            "suzgec.py silinsin mi?",
            "K-0001 kararı silinsin mi?",
            "git pull koştun mu?",
            "`kayit` alanı silinsin mi?",
            "Son commit silinsin mi?",
        ):
            with self.assertRaisesRegex(YhHata, "düz dille yaz", msg=soru):
                self.sor(soru)
        with self.assertRaisesRegex(YhHata, "düz dille yaz"):
            suzgec.suz(self.ayar, "Eski kayıtlar silinsin mi?", "ui-ajn-2b", ["sil_hepsi", "kalsın"], "kalsın")
        self.assertNotEqual(self.harita().madde("ui-ajn-2b").kutu, "?")
        for soru in ("Eski kayıtlar ve/veya yedekler 10/12 tarihinde silinsin mi?", "Ekran / ses kaydı silinsin mi?"):
            self.assertIsNone(suzgec.kod_izi(soru), soru)

    def test_kutu_ve_telefon_duz_metin_gosterir(self) -> None:
        kayit = suzgec.kutuya_yaz(
            self.ayar, "ui-ajn-2b", "UI-AJN-2b liste: korunan dosyaya dokunuyor (motor/a/b.py). Yapılsın mı? (`onay:: kisi`)",
            ["Evet, yap", "Bekle: b.py planı"], "Evet, yap",
        )
        assert kayit is not None
        self.assertIsNone(suzgec.kod_izi(kayit["soru"]), kayit["soru"])
        self.assertEqual(kayit["secenekler"], ["Evet, yap", "Bekle: bir dosya planı"])
        ham = {"kimlik": "s1", "soru": "MOT-BEY-1 liste kalsın mı?", "secenekler": ["evet", "hayır"], "oneri": "evet"}
        with mock.patch.object(kanal, "kanal_komut", return_value="x"), mock.patch.object(kanal.subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertTrue(kanal.gonder(self.ayar, ham))
        self.assertEqual(json.loads(run.call_args.kwargs["input"])["soru"], "liste kalsın mı?")

    def test_vekil_kapaliyken_sorulur(self) -> None:
        self.kisi.unlink()
        self.assertEqual(self.sor("Liste kaç gün tutulsun?").karar, "SOR")
        self.assertEqual(self.sor("suzgec.py kalsın mı?").karar, "SOR", "kapı yalnız vekil açıkken")


if __name__ == "__main__":
    unittest.main()
