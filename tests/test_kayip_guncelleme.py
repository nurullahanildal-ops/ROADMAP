"""P02: harita notunda kayıp güncelleme. İki yuva aynı alan notuna yazarken biri notu kilitsiz okuyup eski hâliyle geri
yazarsa öbürünün `[x]`'i kaybolur (test_limit_dur_71d kararsızlığı). Sürücünün kilitsiz yolları (`kos._sonraki` geri
bırakma, `_ssh_elle_isaretle`, `_sinir_genislet` ...) `islem._kutu` / `_alan` / `_alan_temizle` / `_bagimli` üzerinden
yazar; her biri okuma ile yazma arasında öbür yuvanın `yh bitti` yazısına açıktı.

Yarış zamanlamaya bırakılmaz: yazıcı B notu okuduktan sonra (değişiklik işlevinde) A'nın `bitti`sini bekler. Kilitsiz
B'de A araya girer ve B eski notu yazar: `[x]` kaybolur. B harita kilidini tutuyorsa A araya giremez; B kısa bir an
(`KISA`) bekleyip yazar, A kilidi alınca yazar: iki yazı da kalır. Her yol 30 kez denenir."""

from __future__ import annotations

import threading
from collections.abc import Callable
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bicim, islem, olay
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata

TEKRAR = 30
BEKLE = 30.0  # sn: kilitsiz B, A bitene dek bekler (A takılırsa test düşer, asılı kalmaz)
KISA = 0.05  # sn: kilitli B, A'ya kilidi denemesi için tanınan süre


class KayipGuncellemeTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.a = self.ayar

    def _yaris(self, islev: str, yazici: Callable[[str], None], dogrula: Callable[[Harita, str], None]) -> None:
        """`islev` (islem içindeki bicim değiştiricisi) okunan notu değiştirmeden önce A'nın bitmesini bekler."""
        for i in range(TEKRAR):
            with self.subTest(tekrar=i):
                self._bir_yaris(i, islev, yazici, dogrula)

    def _bir_yaris(
        self, i: int, islev: str, yazici: Callable[[str], None], dogrula: Callable[[Harita, str], None]
    ) -> None:
        bir = islem.ekle(self.a, "BE-SES", f"A işi {i}")
        iki = islem.ekle(self.a, "BE-SES", f"B işi {i}")
        a_bitti = threading.Event()
        b_okudu = threading.Event()
        hatalar: list[BaseException] = []
        asil = getattr(islem, islev)
        b_kimlik = threading.get_ident()

        def bekleyen(*args: object, **kw: object) -> object:
            if threading.get_ident() != b_kimlik:  # A'nın kendi yazısı beklemez
                return asil(*args, **kw)
            b_okudu.set()
            # B harita kilidini tutuyorsa A araya giremez: kısa bekleme yeter; tutmuyorsa A'nın yazısı beklenir
            a_bitti.wait(KISA if olay.tutuyor_mu(self.a.durum_dizini) else BEKLE)
            return asil(*args, **kw)

        def a_isi() -> None:
            try:
                b_okudu.wait(10)
                islem.bitti(self.a, bir, "test 1/1")
            except BaseException as e:  # noqa: BLE001 - test iletisinde görünsün
                hatalar.append(e)
            finally:
                a_bitti.set()

        t = threading.Thread(target=a_isi)
        t.start()
        with mock.patch.object(islem, islev, bekleyen):
            yazici(iki)
        t.join(30)
        self.assertFalse(t.is_alive())
        self.assertEqual(hatalar, [])
        h = Harita.yukle(self.a)
        self.assertEqual(h.madde(bir).kutu, "x", f"{islev}: A'nın [x]'i kayboldu (tekrar {i})")
        dogrula(h, iki)

    def test_kutu_geri_birakma_bitti_ile_yarisir(self) -> None:
        # kos._sonraki: `[/]` kalmış maddeyi geri bırakır (kilitsiz `islem._kutu`)
        def yaz(k: str) -> None:
            islem._kutu(self.a, k, "!")

        self._yaris("kutu_degistir", yaz, lambda h, k: self.assertEqual(h.madde(k).kutu, "!"))

    def test_alan_yazimi_bitti_ile_yarisir(self) -> None:
        # kos._ssh_elle_isaretle / _sinir_genislet: kilitsiz `islem._alan`
        def yaz(k: str) -> None:
            islem._alan(self.a, k, "oturum", "elle")

        self._yaris("alan_yaz", yaz, lambda h, k: self.assertEqual(h.madde(k).deger("oturum"), "elle"))

    def test_alan_temizleme_bitti_ile_yarisir(self) -> None:
        def yaz(k: str) -> None:
            with mock.patch.object(islem, "alan_yaz", bicim.alan_yaz):
                islem._alan(self.a, k, "soru", "eski")
            islem._alan_temizle(self.a, k, "soru")

        self._yaris("alan_sil", yaz, lambda h, k: self.assertIsNone(h.madde(k).deger("soru")))

    def test_bagimli_yazimi_bitti_ile_yarisir(self) -> None:
        def yaz(k: str) -> None:
            islem._bagimli(self.a, k, "be-ses-1")

        self._yaris("bagimli_ekle", yaz, lambda h, k: self.assertIn("be-ses-1", h.madde(k).bagimli))


class KilitDenetimiTesti(KasaTesti):
    """Testlerde (`YH_KILIT_DENETIMI=1`) harita kilidi tutulmadan alan notu yazılamaz: yeni kilitsiz yol hemen düşer."""

    def test_kilitsiz_alan_notu_yazimi_reddedilir(self) -> None:
        a = self.ayar
        kimlik = islem.ekle(a, "BE-SES", "iş")
        m = Harita.yukle(a).madde(kimlik)
        with self.assertRaisesRegex(YhHata, "kilitsiz harita yazısı"):
            bicim.not_yaz(m.alan.yol, m.alan.satirlar)
        with olay.harita_kilidi(a.durum_dizini):
            bicim.not_yaz(m.alan.yol, m.alan.satirlar)

    def test_harita_kilidi_ic_ice_alinir_baska_is_parcacigi_bekler(self) -> None:
        a = self.ayar
        with olay.harita_kilidi(a.durum_dizini):
            with olay.harita_kilidi(a.durum_dizini):  # aynı iş parçacığı: yeniden almaz, beklemez
                self.assertTrue(olay.tutuyor_mu(a.durum_dizini))
            self.assertTrue(olay.tutuyor_mu(a.durum_dizini))  # iç blok kilidi bırakmadı
            sonuc: list[BaseException] = []

            def baska() -> None:
                try:
                    with olay.harita_kilidi(a.durum_dizini, bekle=0.2):
                        pass
                except YhHata as e:
                    sonuc.append(e)

            t = threading.Thread(target=baska)
            t.start()
            t.join(10)
            self.assertEqual(len(sonuc), 1)  # başka iş parçacığı kilidi alamaz
        self.assertFalse(olay.tutuyor_mu(a.durum_dizini))
        self.assertFalse((a.durum_dizini / olay.KILIT).exists())
