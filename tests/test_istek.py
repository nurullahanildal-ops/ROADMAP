from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, istek, kos, olay


class IstekTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        for ad in ("YH_KOS_SURUCU", "YH_KUYRUK_UYGULA"):
            os.environ.pop(ad, None)

    def yh(self, *argv: str) -> tuple[int, str]:
        cikti, hata = io.StringIO(), io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), *argv])
        return kod, cikti.getvalue() + hata.getvalue()

    def test_istek_kuyrukta_baslar_ve_dosyaya_yazilir(self) -> None:
        i, yeni = istek.ekle(self.ayar, "hata", "BE-SES-1", "ret: kanıt dosyası yok")
        self.assertTrue(yeni)
        self.assertEqual((i.id, i.durum, i.tur), ("I-0001", "kuyrukta", "hata"))
        self.assertTrue((self.ayar.durum_dizini / "istekler" / "I-0001.json").is_file())
        self.assertIn("istek_ekle", [o.get("olay") for o in olay.oku(self.ayar.durum_dizini)])

    def test_ayni_hedef_ikinci_tiklamada_cogalmaz(self) -> None:
        a, _ = istek.ekle(self.ayar, "sorun", "S-1")
        b, yeni = istek.ekle(self.ayar, "sorun", "S-1")
        self.assertFalse(yeni)
        self.assertEqual(a.id, b.id)
        c, yeni = istek.ekle(self.ayar, "soru", "S-1")
        self.assertTrue(yeni)
        self.assertEqual(c.id, "I-0002")

    def test_cozulen_istek_yenisine_yer_acar(self) -> None:
        a, _ = istek.ekle(self.ayar, "hata", "X")
        istek.durum_ata(self.ayar, a.id, "çözüldü", kanit="test geçti")
        b, yeni = istek.ekle(self.ayar, "hata", "X")
        self.assertTrue(yeni)
        self.assertNotEqual(a.id, b.id)

    def test_durum_gecisi_ve_cozuldu_kanit_ister(self) -> None:
        a, _ = istek.ekle(self.ayar, "hata", "X")
        self.assertEqual(istek.durum_ata(self.ayar, a.id, "yapılıyor", madde="MOT-1").madde, "MOT-1")
        with self.assertRaises(istek.IstekHatasi):
            istek.durum_ata(self.ayar, a.id, "çözüldü")
        i = istek.durum_ata(self.ayar, a.id, "çözüldü", kanit="test geçti")
        self.assertEqual((i.durum, i.kanit), ("çözüldü", "test geçti"))
        self.assertEqual(istek.liste(self.ayar)[0].durum, "çözüldü")

    def test_gecersiz_girdi(self) -> None:
        with self.assertRaises(istek.IstekHatasi):
            istek.ekle(self.ayar, "dilek", "X")
        with self.assertRaises(istek.IstekHatasi):
            istek.ekle(self.ayar, "hata", "  ")
        with self.assertRaises(istek.IstekHatasi):
            istek.durum_ata(self.ayar, "I-9999", "yapılıyor")
        with self.assertRaises(istek.IstekHatasi):
            istek.durum_ata(self.ayar, "I-9999", "bitti")

    def test_komut_iste_ve_liste(self) -> None:
        kod, c = self.yh("iste", "hata", "BE-SES-1")
        self.assertEqual(kod, 0)
        self.assertIn("istek alındı: I-0001 [kuyrukta] hata BE-SES-1", c)
        self.assertIn("zaten açık", self.yh("iste", "hata", "BE-SES-1")[1])
        kod, c = self.yh("iste", "liste")
        self.assertIn("I-0001 [kuyrukta]", c)
        kod, c = self.yh("iste", "durum", "I-0001", "--yeni", "çözüldü")
        self.assertEqual(kod, 1)

    def test_surucu_canliyken_istek_kuyruga_girmez_dogrudan_yazilir(self) -> None:
        kos.canli_surucu(self.ayar, os.getpid())
        kod, c = self.yh("iste", "sorun", "S-1")
        self.assertEqual(kod, 0)
        self.assertIn("istek alındı", c)
        self.assertEqual(len(istek.liste(self.ayar)), 1)
        self.assertFalse((self.ayar.durum_dizini / "kuyruk").is_dir() and any((self.ayar.durum_dizini / "kuyruk").glob("*.json")))

    def test_uygula_istek_hedef_alaninda_p0_madde_olur_kaynagi_istek(self) -> None:
        istek.ekle(self.ayar, "hata", "BE-SES-1", "ret")
        acilan = istek.uygula(self.ayar)
        self.assertEqual(len(acilan), 1)
        self.assertTrue(acilan[0].startswith("be-ses-"))
        m = self.harita().madde(acilan[0])
        self.assertEqual(m.deger("oncelik"), "P0")
        self.assertEqual(m.deger("kaynak"), "istek I-0001")
        self.assertEqual(m.deger("bulundu"), "be-ses-1")
        i = istek.liste(self.ayar)[0]
        self.assertEqual((i.durum, i.madde), ("yapılıyor", acilan[0]))
        self.assertEqual(istek.uygula(self.ayar), [])  # ikinci geçiş çoğaltmaz

    def test_uygula_istek_maddesi_sirada_one_girer(self) -> None:
        from yolharitasi import sira

        istek.ekle(self.ayar, "soru", "guv-ony-1")
        (kod,) = istek.uygula(self.ayar)
        h = self.harita()
        self.assertEqual(sira.sirala(h)[0].id, kod)

    def test_uygula_cozulemeyen_hedef_kuyrukta_kalir(self) -> None:
        istek.ekle(self.ayar, "sorun", "S-1")
        self.assertEqual(istek.uygula(self.ayar), [])
        self.assertEqual(istek.liste(self.ayar)[0].durum, "kuyrukta")
        self.assertIn("istek_atla", [o.get("olay") for o in olay.oku(self.ayar.durum_dizini)])

    def test_paket_istek_baglamini_tasir(self) -> None:
        istek.ekle(self.ayar, "hata", "BE-SES-1", "ret: kanıt dosyası yok")
        (kod,) = istek.uygula(self.ayar)
        h = self.harita()
        paket = kos.paket(self.ayar, h, h.madde(kod))
        self.assertIn("istek I-0001: hata BE-SES-1 — ret: kanıt dosyası yok", paket)

    def test_soru_istegi_secenek_zenginlestirme_maddesi_olur_soruyu_kapatmaz(self) -> None:
        istek.ekle(self.ayar, "soru", "guv-ony-1")
        (kod,) = istek.uygula(self.ayar)
        h = self.harita()
        m = h.madde(kod)
        self.assertIn("öneri seçeneklerini zenginleştir", m.baslik)
        self.assertEqual(m.deger("sade"), "Soru için Claude öneri hazırlar, karar kişide kalır.")
        paket = kos.paket(self.ayar, h, m)
        self.assertIn("istek soru kuralı", paket)
        self.assertIn("cevabı kişi verir", paket)
        self.assertEqual(h.madde("guv-ony-1").kutu, " ")  # soru maddesi açık kalır

    def test_ayarla_secenek_hepsini_degistirir_oneri_ilk_olur(self) -> None:
        kod, _ = self.yh("ayarla", "guv-ony-1", "secenek", "Bekle — gerekçe; sonuç | Şimdi yap — risk", "--neden", "istek")
        self.assertEqual(kod, 0)
        m = self.harita().madde("guv-ony-1")
        self.assertEqual(m.alanlar.get("secenek"), ["Bekle — gerekçe; sonuç", "Şimdi yap — risk"])
        self.assertEqual(m.deger("oneri"), "Bekle — gerekçe; sonuç")
        self.yh("ayarla", "guv-ony-1", "secenek", "A | B | C", "--neden", "istek")
        self.assertEqual(self.harita().madde("guv-ony-1").alanlar.get("secenek"), ["A", "B", "C"])
        for kotu in ("tek", "A | B | C | D", "A | a"):
            kod, cikti = self.yh("ayarla", "guv-ony-1", "secenek", kotu, "--neden", "istek")
            self.assertNotEqual(kod, 0)
            self.assertIn("secenek", cikti)
        self.assertEqual(self.harita().madde("guv-ony-1").alanlar.get("secenek"), ["A", "B", "C"])

    def test_paket_son_ret_nedenini_tasir(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "bitti_reddi", id="be-ses-1", neden="kanıt dosyası yok")
        istek.ekle(self.ayar, "hata", "BE-SES-1")
        (kod,) = istek.uygula(self.ayar)
        h = self.harita()
        self.assertIn("istek ret nedeni (be-ses-1): kanıt dosyası yok", kos.paket(self.ayar, h, h.madde(kod)))

    def test_istek_olmayan_madde_baglam_eklemez(self) -> None:
        h = self.harita()
        self.assertEqual(istek.baglam(self.ayar, h, h.madde("be-ses-1")), [])

    def test_madde_bitince_istek_cozuldu_olur(self) -> None:
        from yolharitasi import islem

        istek.ekle(self.ayar, "hata", "BE-SES-1")
        (kod,) = istek.uygula(self.ayar)
        sonuc = islem.bitti(self.ayar, kod, "test 1/1")
        i = istek.liste(self.ayar)[0]
        self.assertEqual((i.durum, i.kanit), ("çözüldü", "test 1/1"))
        self.assertEqual(sonuc["istek"], ["I-0001"])

    def test_sorun_istegi_maddeyle_sorunu_kapatir(self) -> None:
        from yolharitasi import islem

        sid, *_ = islem.sorun(self.ayar, "be-ses-2", "kopuyor", "engel").values()
        istek.ekle(self.ayar, "sorun", str(sid))
        (kod,) = istek.uygula(self.ayar)
        sonuc = islem.bitti(self.ayar, kod, "test 1/1")
        self.assertEqual(sonuc.get("kapanan_sorun"), [str(sid)])
        self.assertEqual(istek.liste(self.ayar)[0].durum, "çözüldü")

    def test_acik_cozum_maddesi_olan_sorun_istegi_ikinci_madde_acmaz(self) -> None:
        from yolharitasi import islem
        from yolharitasi.harita import Harita

        sid = str(islem.sorun(self.ayar, "be-ses-2", "ses bozuk", "engel", cozum="yeni")["sorun"])
        h = Harita.yukle(self.ayar)
        cozum = h.sorunlar[sid].cozum
        once = set(h.maddeler)
        istek.ekle(self.ayar, "sorun", sid)
        istek.ekle(self.ayar, "hata", sid)
        self.assertEqual(istek.uygula(self.ayar), [])
        h = Harita.yukle(self.ayar)
        self.assertEqual(set(h.maddeler), once)
        self.assertEqual(h.madde(cozum).deger("oncelik"), "P0")
        self.assertEqual([(i.durum, i.madde) for i in istek.liste(self.ayar)], [("yapılıyor", cozum)] * 2)
        self.assertTrue(istek.baglam(self.ayar, h, h.madde(cozum))[0].startswith("istek I-0001"))
        sonuc = islem.bitti(self.ayar, cozum, "test 1/1")
        self.assertEqual(sonuc["istek"], ["I-0001", "I-0002"])
        self.assertEqual({i.durum for i in istek.liste(self.ayar)}, {"çözüldü"})

    def test_iptal_edilen_cozum_maddesine_istek_baglanmaz(self) -> None:
        from yolharitasi import islem
        from yolharitasi.harita import Harita

        sid = str(islem.sorun(self.ayar, "be-ses-2", "ses bozuk", "engel", cozum="yeni")["sorun"])
        cozum = Harita.yukle(self.ayar).sorunlar[sid].cozum
        kod, cikti = self.yh("iptal", cozum, "--neden", "vazgeçildi")
        self.assertEqual(kod, 0, cikti)
        istek.ekle(self.ayar, "sorun", sid)
        (yeni,) = istek.uygula(self.ayar)
        self.assertNotEqual(yeni.lower(), cozum)

    def test_dis_sorun_istegi_madde_acmaz_engel_kalkana_dek_bekler(self) -> None:
        from yolharitasi import islem
        from yolharitasi.harita import Harita

        sid = str(islem.sorun(self.ayar, "be-ses-2", "araç kurulu değil", "dis", bekle="kişi kurar")["sorun"])
        istek.ekle(self.ayar, "sorun", sid)
        once = set(Harita.yukle(self.ayar).maddeler)
        self.assertEqual(istek.uygula(self.ayar), [])
        self.assertEqual(istek.uygula(self.ayar), [])  # tekrar çağrı da madde açmaz
        self.assertEqual(set(Harita.yukle(self.ayar).maddeler), once)
        self.assertEqual(istek.liste(self.ayar)[0].durum, "kuyrukta")
        islem.kapat(self.ayar, sid, "kişi kurdu")
        self.assertEqual(istek.uygula(self.ayar), [])
        i = istek.liste(self.ayar)[0]
        self.assertEqual(i.durum, "çözüldü")
        self.assertIn(sid, i.kanit)

    def test_cozumsuz_sorun_durum_ve_devirde_gorunur(self) -> None:
        from yolharitasi import devir, islem
        from yolharitasi.harita import Harita

        sid, *_ = islem.sorun(self.ayar, "be-ses-2", "kopuyor", "engel").values()
        h = Harita.yukle(self.ayar)
        satir = istek.cozumsuz_satiri(h)
        if not [s for s in istek.cozumsuz(h) if s.id == str(sid)]:
            self.skipTest("sorun açılırken çözüm maddesi bağlandı")
        self.assertIn(str(sid), satir)
        self.assertIn(f"sorun {satir}", kos.durum_metni(self.ayar))
        self.assertIn(f"Sorun   {satir}", devir.kart(self.ayar, baglam=0, yaz=False))

    def test_cozum_uret_paketi_zenginlesir(self) -> None:
        from yolharitasi import islem
        from yolharitasi.harita import Harita

        sid, *_ = islem.sorun(self.ayar, "be-ses-2", "kopuyor", "engel").values()
        h = Harita.yukle(self.ayar)
        mid = h.sorunlar[str(sid)].madde
        olay.yaz(self.ayar.durum_dizini, "kos_deneme", id=mid, ozet="ilk deneme kapanmadı: test kırmızı")
        istek.ekle(self.ayar, "sorun", str(sid))
        (kod,) = istek.uygula(self.ayar)
        h = Harita.yukle(self.ayar)
        satirlar = istek.baglam(self.ayar, h, h.maddeler[kod.lower()])
        metin = " | ".join(satirlar)
        self.assertIn("istek deneme 1: ilk deneme kapanmadı: test kırmızı", metin)

    def test_kos_istek_uygula_hata_surucuyu_dusurmez(self) -> None:
        with mock.patch.object(istek, "uygula", side_effect=RuntimeError("x")):
            kos._istek_uygula(self.ayar)
        self.assertIn("kos_istek_hata", [o.get("olay") for o in olay.oku(self.ayar.durum_dizini)])


if __name__ == "__main__":
    unittest.main()
