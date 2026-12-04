"""EKL-KUR-3d: oturum başına tek [/], farklı alanda paralel, aynı alan / dosyada red, yalnız kapanmış oturumdan devralma."""

from __future__ import annotations

import time

from tests.ornek import KasaTesti
from tests.test_dogrula import hatalar
from yolharitasi import islem, kanca, olay, sahiplik
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata


class OturumBasinaTekTesti(KasaTesti):
    def olaylar(self) -> list[dict[str, object]]:
        return olay.oku(self.ayar.durum_dizini)

    def test_basla_oturum_kimligini_yazar(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        son = self.olaylar()[-1]
        self.assertEqual((son["olay"], son["oturum"]), ("basla", "A"))
        self.assertEqual(sahiplik.benim(self.ayar, self.harita(), "A").id, "be-ses-2")  # type: ignore[union-attr]
        self.assertIsNone(sahiplik.benim(self.ayar, self.harita(), "B"))

    def test_ayni_oturumda_ikinci_red(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        with self.assertRaisesRegex(YhHata, "aynı anda tek \\[/\\]: bu oturumda BE-SES-2"):
            islem.basla(self.ayar, "ui-ajn-2b", oturum="A")
        self.assertEqual(islem.basla(self.ayar, "be-ses-2", oturum="A").kutu, "/", "kendi işini yeniden başlatmak sorun değil")

    def test_farkli_alanda_paralel_dogrula_temiz(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        islem.basla(self.ayar, "ui-ajn-2b", oturum="B")
        h = self.harita()
        self.assertEqual((h.madde("be-ses-2").kutu, h.madde("ui-ajn-2b").kutu), ("/", "/"))
        metin = " | ".join(hatalar(dogrula(self.ayar)))
        self.assertNotIn("aynı anda tek", metin)
        self.assertNotIn("çakışan [/]", metin)

    def test_ayni_alanda_red(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        with self.assertRaisesRegex(YhHata, "BE-SES-3 başlatılamaz: BE-SES-2 ile aynı alan.*başka oturumda sürüyor"):
            islem.basla(self.ayar, "be-ses-3", zorla=True, oturum="B")
        self.assertEqual(self.harita().madde("be-ses-3").kutu, " ")

    def test_ayni_dosyada_red_alt_klasor_dahil(self) -> None:
        yeni = islem.ekle(self.ayar, "GUV-ONY", "Ses ayarını okur", alanlar={"dosyalar": "çekirdek/"})
        islem.basla(self.ayar, "be-ses-3", zorla=True, oturum="A")
        with self.assertRaisesRegex(YhHata, "aynı dosya"):
            islem.basla(self.ayar, yeni, oturum="B")
        self.assertIsNone(sahiplik.cakisma(self.harita().madde("guv-ony-1"), self.harita().madde("be-ses-3")))

    def test_canli_oturumun_isi_devralinmaz_kapaninca_devralinir(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        with self.assertRaisesRegex(YhHata, "BE-SES-2 başka oturumda sürüyor.*yalnız sahibi kapanınca devralınır"):
            islem.basla(self.ayar, "be-ses-2", oturum="B")
        olay.yaz(self.ayar.durum_dizini, sahiplik.KAPANDI, oturum="A", id="be-ses-2")
        islem.basla(self.ayar, "be-ses-2", oturum="B")
        son = self.olaylar()[-1]
        self.assertEqual((son["olay"], son["oturum"], son["eski"]), ("devral", "B", "A"))
        self.assertEqual(sahiplik.benim(self.ayar, self.harita(), "B").id, "be-ses-2")  # type: ignore[union-attr]

    def test_kapanmis_sahibin_ayni_alandaki_isi_once_devralinir(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        olay.yaz(self.ayar.durum_dizini, sahiplik.KAPANDI, oturum="A", id="be-ses-2")
        with self.assertRaisesRegex(YhHata, "sahibi kapanmış, önce onu devral \\(yh basla BE-SES-2\\)"):
            islem.basla(self.ayar, "be-ses-3", zorla=True, oturum="B")

    def test_kilitli_birak_sahibi_kapanmis_isi_soruya_alir_sirayi_acar(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        olay.yaz(self.ayar.durum_dizini, sahiplik.KAPANDI, oturum="A", id="be-ses-2")
        self.assertEqual(sahiplik.kilitli_birak(self.ayar, self.harita(), "B"), ["BE-SES-2"])
        self.assertEqual(self.harita().madde("be-ses-2").kutu, "?", "madde kişiye soru oldu")
        self.assertEqual(islem.basla(self.ayar, "be-ses-3", zorla=True, oturum="B").kutu, "/", "sıra açıldı")

    def test_kilitli_birak_canli_ve_kendi_isine_dokunmaz(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        self.assertEqual(sahiplik.kilitli_birak(self.ayar, self.harita(), "B"), [], "A canlı")
        self.assertEqual(sahiplik.kilitli_birak(self.ayar, self.harita(), "A"), [], "kendi işi")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, "/")

    def test_kapanmis_olcutu(self) -> None:
        ayar = self.ayar
        simdi = time.time()
        z = olay.simdi()
        bas = [{"zaman": z, "olay": "basla", "id": "x", "oturum": "A"}]
        self.assertFalse(sahiplik.kapanmis(ayar, "A", bas, lambda: simdi))
        self.assertTrue(sahiplik.kapanmis(ayar, "A", bas, lambda: simdi + 3601), "oturum_sn (3600) aşıldı: bayat")
        self.assertTrue(sahiplik.kapanmis(ayar, "", [], lambda: simdi), "sahibi bilinmeyen eski [/]")
        kap = [*bas, {"zaman": z, "olay": sahiplik.KAPANDI, "oturum": "A"}]
        self.assertTrue(sahiplik.kapanmis(ayar, "A", kap, lambda: simdi))
        sonra = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(simdi + 60))
        sonra = sonra[:-2] + ":" + sonra[-2:]
        geri = [*kap, {"zaman": sonra, "olay": "bitti", "id": "y", "oturum": "A"}]
        self.assertFalse(sahiplik.kapanmis(ayar, "A", geri, lambda: simdi + 60), "--resume ile yeniden açıldı")

    def test_idsiz_basla_baska_oturumun_isini_ve_alanini_gecer(self) -> None:
        a = islem.basla(self.ayar, oturum="A")
        self.assertEqual(a.id, "be-ses-2")
        b = islem.basla(self.ayar, oturum="B")
        self.assertNotEqual(b.alan.kod, "BE-SES", b.kod)
        self.assertEqual(b.kutu, "/")
        self.assertEqual(islem.basla(self.ayar, oturum="B").id, b.id, "oturumun kendi [/] işi döner")

    def test_dogrula_ayni_oturum_ve_cakisma(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        islem.basla(self.ayar, "ui-ajn-2b", oturum="B")
        olay.yaz(self.ayar.durum_dizini, "basla", id="ui-ajn-2b", oturum="A")  # elle bozulmuş günlük
        self.assertIn("aynı anda tek [/] olmalı (oturum A)", " | ".join(hatalar(dogrula(self.ayar))))

    def test_sessionend_kancasi_yalniz_sahibine_yazar(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        kanca.kapanis({"cwd": str(self.kok), "session_id": "B", "reason": "exit"})
        self.assertNotEqual(self.olaylar()[-1]["olay"], sahiplik.KAPANDI, "B'nin [/] işi yok: yazılmaz")
        kanca.kapanis({"cwd": str(self.kok), "session_id": "A", "reason": "exit"})
        son = self.olaylar()[-1]
        self.assertEqual((son["olay"], son["oturum"], son["id"]), (sahiplik.KAPANDI, "A", "be-ses-2"))
        self.assertEqual(islem.basla(self.ayar, "be-ses-2", oturum="B").kutu, "/")

    def test_devral_bayragi_canli_gorunen_isi_alir(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        m = islem.basla(self.ayar, "be-ses-2", oturum="B", devral=True)
        self.assertEqual(m.kutu, "/")
        self.assertEqual(self.olaylar()[-1]["olay"], "devral")
        with self.assertRaisesRegex(YhHata, "aynı anda tek"):
            islem.basla(self.ayar, "ui-ajn-2b", oturum="B", devral=True)
