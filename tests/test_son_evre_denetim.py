"""MOT-KOS-60d: son güvenlik denetimi maddesi yayınla aynı kurala girer: proje bitmeden (ya da `yh evre ac son` olmadan)
sorusu sorulmaz, istemi verilmez, kapanmaz; kişi onayı, cevabı ya da `evre::` alanını değiştirmek kapıyı açmaz."""

from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti, elle_yaz
from tests.test_son_skill import skill_yaz
from yolharitasi import guvenlik_paket, hat, islem, olay, sonmadde, suzgec
from yolharitasi.bicim import alan_yaz, kutu_degistir
from yolharitasi.hata import YhHata
from yolharitasi.sira import bekleme_nedeni, evre_degeri, imlec, son_kapisi


class SonEvreDenetimTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = self.kok.parent / "ev"
        ev.mkdir(exist_ok=True)
        yama = mock.patch("pathlib.Path.home", return_value=ev)  # kişinin gerçek ~ dizini okunmaz
        yama.start()
        self.addCleanup(yama.stop)
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        m = sonmadde.bul(self.harita(), sonmadde.DENETIM)
        assert m is not None
        self.kod = m.kod

    def m(self):  # type: ignore[no-untyped-def]
        return self.harita().madde(self.kod)

    def alan(self, ad: str, deger: str) -> None:
        m = self.m()
        alan_yaz(m.alan.satirlar, m, ad, deger)
        elle_yaz(m.alan.yol, m.alan.satirlar)

    def kutu(self, k: str) -> None:
        m = self.m()
        kutu_degistir(m.alan.satirlar, m, k)
        elle_yaz(m.alan.yol, m.alan.satirlar)

    def cevapli(self) -> None:
        """Kişi kapsamı (zorla başlatıp) cevapladı; kapı hâlâ kapalı."""
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")
        islem.basla(self.ayar, self.kod, zorla=True)
        suzgec.cevap(self.ayar, self.kod, "yalnız kayıtlılar")
        olay.yaz(self.ayar.durum_dizini, "evre_kapandi", evre="son")

    def test_evre_alani_degisse_de_son_evre(self) -> None:
        self.alan("evre", "ana")
        h = self.harita()
        self.assertEqual(evre_degeri(h, self.m()), "son")
        self.assertIn("son evre: proje bitmedi", son_kapisi(h, self.m()) or "")

    def test_onay_ve_cevap_kapiyi_acmaz(self) -> None:
        self.cevapli()
        self.alan("onay", "kişi 2026-12-01")
        h = self.harita()
        self.assertIn("son evre", bekleme_nedeni(h, self.m()) or "")
        im = imlec(h)
        self.assertTrue(im is None or im.id != self.m().id)

    def test_kapi_kapaliyken_soru_sorulmaz(self) -> None:
        self.kutu("/")
        with self.assertRaises(YhHata) as e:
            sonmadde.sor(self.ayar)
        self.assertIn("son evre", str(e.exception))
        self.assertEqual(self.m().kutu, "/", "soru kişiye gitmedi, madde [?] olmadı")

    def test_kapi_kapaliyken_istem_verilmez(self) -> None:
        self.cevapli()
        with self.assertRaises(YhHata) as e:
            guvenlik_paket.paket(self.ayar)
        self.assertIn("istem verilmez: son evre: proje bitmedi", str(e.exception))
        self.assertFalse((self.ayar.durum_dizini / guvenlik_paket.PAKET_DOSYA).exists())
        skill_yaz(self.kok.parent / "ev" / ".claude" / "skills")
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")
        self.assertIn("denetim istemi", guvenlik_paket.paket(self.ayar))

    def test_baslamis_denetim_kapi_kapaliyken_kapanmaz(self) -> None:
        self.cevapli()
        self.kutu("/")
        with self.assertRaises(YhHata) as e:
            islem.bitti(self.ayar, self.kod, "kişi: atla K-0001")
        self.assertIn("son evre", str(e.exception))
        self.assertEqual(self.m().kutu, "/")
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")
        islem.bitti(self.ayar, self.kod, "kişi: atla K-0001")
        self.assertEqual(self.m().kutu, "x")

    def test_durum_kapi_nedenini_soyler(self) -> None:
        durum = sonmadde.denetim_durumu(self.ayar)
        self.assertIn("son evre: proje bitmedi", durum)
        self.assertIn("yh evre ac son", durum)
