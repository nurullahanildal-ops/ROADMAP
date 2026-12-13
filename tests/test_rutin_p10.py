"""P10: rutinler — zaman ifadeleri, ekle / listele / sil, `kos` (sahte saat, aynı dakikada iki tetik tek koşu, kaçırılan
dakika), Windows görevi kurulmadan gösterilir (schtasks çağrılmaz)."""

from __future__ import annotations

import threading
import unittest
from datetime import datetime
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import olay, rutin
from yolharitasi.hata import YhHata

PAZARTESI = datetime(2026, 12, 14, 9, 0)  # 14 Aralık 2026 pazartesi


class ZamanIfadeleri(unittest.TestCase):
    def esler(self, ifade: str, *anlar: datetime) -> list[bool]:
        z = rutin.zaman_coz(ifade)
        return [z.eslesir(a) for a in anlar]

    def test_her_gun(self) -> None:
        self.assertEqual(self.esler("her gun 08:30", datetime(2026, 12, 13, 8, 30), datetime(2026, 12, 13, 8, 31),
                                    datetime(2026, 12, 14, 8, 30)), [True, False, True])
        self.assertEqual(self.esler("Her  gün 8:05", datetime(2026, 12, 13, 8, 5)), [True])

    def test_hafta_gunu(self) -> None:
        self.assertEqual(PAZARTESI.weekday(), 0)
        self.assertEqual(self.esler("pazartesi 09:00", PAZARTESI, PAZARTESI.replace(day=15), PAZARTESI.replace(minute=1)),
                         [True, False, False])
        self.assertEqual(self.esler("salı 09:00", PAZARTESI.replace(day=15)), [True])
        self.assertEqual(self.esler("sali 09:00", PAZARTESI.replace(day=15)), [True])
        self.assertEqual(self.esler("pazar 23:59", datetime(2026, 12, 20, 23, 59)), [True])

    def test_her_n_saat_ve_dakika(self) -> None:
        anlar = [datetime(2026, 12, 13, h, m) for h, m in ((0, 0), (6, 0), (6, 1), (7, 0), (18, 0))]
        self.assertEqual(self.esler("her 6 saat", *anlar), [True, True, False, False, True])
        self.assertEqual(self.esler("her 15 dakika", datetime(2026, 12, 13, 10, 45), datetime(2026, 12, 13, 10, 50)),
                         [True, False])

    def test_gecersiz(self) -> None:
        for ifade in ("her gun 25:00", "yarın 09:00", "her 0 saat", "her 25 saat", "her gun", "pazartesi", ""):
            with self.subTest(ifade=ifade), self.assertRaises(YhHata):
                rutin.zaman_coz(ifade)


class Rutinler(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.kosulan: list[list[str]] = []
        self.giden: list[tuple[str, str]] = []

    def calistir(self, ayar, arg):  # type: ignore[no-untyped-def]
        self.kosulan.append(arg)
        return 0, "özet metni"

    def gonder(self, ayar, r, metin):  # type: ignore[no-untyped-def]
        self.giden.append((r.ad, metin))
        return True

    def kos(self, an: datetime) -> list[str]:
        return rutin.kos(self.ayar, an, calistir=self.calistir, gonder=self.gonder)

    def test_ekle_listele_sil_ve_dosya(self) -> None:
        rutin.ekle(self.ayar, "sabah", "her gun 08:30", komut="yh ozet sabah", kanal="ntfy")
        rutin.ekle(self.ayar, "hafta", "pazartesi 09:00", istem="Haftalık plan: bu hafta ne var? | kısa", kanal="varez")
        rs = rutin.listele(self.ayar)
        self.assertEqual([(r.ad, r.tur, r.kanal) for r in rs], [("sabah", "komut", "ntfy"), ("hafta", "istem", "varez")])
        self.assertEqual(rs[1].is_, "Haftalık plan: bu hafta ne var? | kısa")  # tablo ayırıcısı kaçışlı yazılır
        metin = rutin.yol(self.ayar).read_bytes()
        self.assertNotIn(b"\r", metin)
        self.assertIn("| `sabah` | her gun 08:30 | komut | yh ozet sabah | ntfy |", metin.decode("utf-8"))
        for hatali in ({"komut": "rm -rf /"}, {"komut": "yh"}, {}, {"komut": "yh a", "istem": "b"}):
            with self.subTest(hatali=hatali), self.assertRaises(YhHata):
                rutin.ekle(self.ayar, "x", "her gun 08:30", **hatali)
        with self.assertRaisesRegex(YhHata, "zaten var"):
            rutin.ekle(self.ayar, "sabah", "her gun 09:00", komut="yh durum")
        self.assertTrue(rutin.sil(self.ayar, "sabah"))
        self.assertFalse(rutin.sil(self.ayar, "sabah"))
        self.assertEqual([r.ad for r in rutin.listele(self.ayar)], ["hafta"])

    def test_vakti_gelen_bir_kez_kosar(self) -> None:
        rutin.ekle(self.ayar, "sabah", "her gun 08:30", komut="yh ozet sabah", kanal="ntfy")
        self.assertEqual(self.kos(datetime(2026, 12, 13, 8, 29)), [])
        self.assertEqual(len(self.kos(datetime(2026, 12, 13, 8, 30, 5))), 1)
        self.assertEqual(self.kos(datetime(2026, 12, 13, 8, 30, 40)), [])  # aynı dakikada ikinci tetik
        self.assertEqual(self.kosulan, [["ozet", "sabah"]])
        self.assertEqual(self.giden, [("sabah", "özet metni")])
        self.assertEqual(len(self.kos(datetime(2026, 12, 14, 8, 30))), 1)  # ertesi gün yine
        kayit = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "rutin_kos"]
        self.assertEqual([o["dakika"] for o in kayit], ["2026-12-13T08:30", "2026-12-14T08:30"])

    def test_ayni_dakikada_eszamanli_iki_tetik_tek_kosu(self) -> None:
        rutin.ekle(self.ayar, "sabah", "her gun 08:30", komut="yh ozet sabah")
        an = datetime(2026, 12, 13, 8, 30)
        engel = threading.Barrier(2)

        def tetik() -> None:
            engel.wait()
            rutin.kos(self.ayar, an, calistir=self.calistir, gonder=self.gonder)

        ts = [threading.Thread(target=tetik) for _ in range(2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(len(self.kosulan), 1)

    def test_kilit_doluysa_atlanir(self) -> None:
        rutin.ekle(self.ayar, "sabah", "her gun 08:30", komut="yh ozet sabah")
        self.kos(datetime(2026, 12, 13, 8, 29))  # görev her dakika koşar: önceki tetik kayıtlı
        with olay.Kilit(self.ayar.durum_dizini, bekle=0.0, ad=rutin.KILIT):
            self.assertIn("başka bir koşu sürüyor", self.kos(datetime(2026, 12, 13, 8, 30))[0])
        self.assertEqual(self.kosulan, [])
        self.assertEqual(len(self.kos(datetime(2026, 12, 13, 8, 31))), 1)  # kaçırılan dakika sonraki tetikte yakalanır

    def test_kacirilan_dakika_yakalanir_ama_eskisi_degil(self) -> None:
        rutin.ekle(self.ayar, "sabah", "her gun 08:30", komut="yh ozet sabah")
        self.kos(datetime(2026, 12, 13, 8, 25))
        self.assertEqual(len(self.kos(datetime(2026, 12, 13, 8, 33))), 1)  # 08:30 kaçmıştı
        self.kos(datetime(2026, 12, 14, 7, 0))
        self.assertEqual(self.kos(datetime(2026, 12, 14, 8, 45)), [])  # 15 dk geç: yakalama penceresi 10 dk

    def test_istem_kanala_metin_olarak_gider(self) -> None:
        rutin.ekle(self.ayar, "hafta", "pazartesi 09:00", istem="Haftalık plan zamanı", kanal="varez")
        self.kos(PAZARTESI)
        self.assertEqual((self.kosulan, self.giden), ([], [("hafta", "Haftalık plan zamanı")]))

    def test_komut_satirindan_ekle_listele_kos_sil(self) -> None:
        """`--komut` üst düzey `komut` alanını ezmemeli (alt komut yanlış dala gidiyordu; P10 tam takımı)."""
        import contextlib
        import io

        from yolharitasi import cli

        def yh(*arg: str) -> str:
            cikti = io.StringIO()
            with contextlib.redirect_stdout(cikti):
                self.assertEqual(cli.main(["--kok", str(self.kok), "rutin", *arg]), 0)
            return cikti.getvalue()

        self.assertIn("rutin eklendi: sabah · her gun 08:30 · komut: yh durum · kanal yok",
                      yh("ekle", "sabah", "--zaman", "her gun 08:30", "--komut", "yh durum"))
        self.assertIn("sabah · her gun 08:30 · komut: yh durum", yh("listele"))
        self.assertIn("vakti gelen yok", yh("kos", "--simdi", "2026-12-13T08:29:00"))
        self.assertIn("rutin silindi: sabah", yh("sil", "sabah"))

    def test_gorev_kurulmaz_yalniz_gosterilir(self) -> None:
        calistir = mock.Mock(return_value=0)
        metin = rutin.gorev_kur(self.ayar, onay=False, calistir=calistir)
        calistir.assert_not_called()
        self.assertIn("rutin kos", metin)
        komut = rutin.gorev_komutu(self.kok)
        self.assertEqual(komut[-2:], ["rutin", "kos"])
        self.assertIn(str(self.kok), komut)
        if "Windows" in metin or "kurulacak görev" in metin:
            rutin.gorev_kur(self.ayar, onay=True, calistir=calistir)
            arg = calistir.call_args.args[0]
            self.assertEqual(arg[:5], ["schtasks", "/Create", "/F", "/TN", rutin.GOREV])
            self.assertIn("MINUTE", arg)
