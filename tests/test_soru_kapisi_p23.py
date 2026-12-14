"""P23: soru kapısı türleri — `bitmis_hal` kişiye (iki şık + öneri şart), `ara_adim` kişiye gitmez (ara kayda not),
`geri_alinamaz` hep kişiye; türü olmayan eski kutu kaydı `bitmis_hal` okunur."""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import os
import shutil
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ara, cli, islem, kanal, kutu, suzgec
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata


class SoruKapisi(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = self._gecici / "yh-ev"
        ev.mkdir()
        yama = mock.patch.dict(os.environ, {"YH_EV": str(ev)})
        yama.start()
        self.addCleanup(yama.stop)
        self.gonderilen: list[dict] = []
        yama2 = mock.patch.object(kanal, "gonder", side_effect=lambda a, k: self.gonderilen.append(k) or True)
        yama2.start()
        self.addCleanup(yama2.stop)
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.m = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "x"})

    def madde(self):  # type: ignore[no-untyped-def]
        return Harita.yukle(self.ayar).madde(self.m)

    # --- ara_adim -------------------------------------------------------------------------------------------------------

    def test_ara_adim_kisiye_gitmez_ara_kayda_not_duser(self) -> None:
        r = suzgec.suz(self.ayar, "Dosya adı alt çizgili mi tireli mi?", self.m, ["alt_cizgi", "tire"], "tire",
                       soru_turu="ara_adim")
        self.assertEqual((r.karar, r.metin), ("ARA", "tire"))
        self.assertEqual(kutu.oku(), [])  # kutuya yazılmadı
        self.assertEqual(self.gonderilen, [])  # kanala gitmedi
        self.assertEqual(self.madde().kutu, " ")  # madde [?] olmadı
        notlar = ara.oku(self.ayar, self.m)
        self.assertEqual(len(notlar), 1)
        self.assertIn("ara adım: Dosya adı alt çizgili mi tireli mi? → makul varsayılanı seç, gerekçeyi karar notuna "
                      "yaz, geri alınabilir uygula (varsayılan: tire)", notlar[0])

    def test_ara_adim_kanaldan_da_gitmez_ve_kutuya_dogrudan_yazilamaz(self) -> None:
        sonuc = kanal.ekle_ve_gonder(self.ayar, "Sıra hangisi?", ["A", "B"], "A", madde=self.m, tur="ara_adim")
        self.assertEqual((sonuc["tur"], sonuc["yonlendirme"]), ("ara_adim", "ara_kayit"))
        self.assertEqual((kutu.oku(), self.gonderilen), ([], []))
        with self.assertRaisesRegex(YhHata, "ara_adim sorusu kişiye gitmez"):
            kutu.ekle("p", self.kok, "Sıra?", ["A", "B"], "A", tur="ara_adim")
        with self.assertRaisesRegex(YhHata, "--dugum"):
            suzgec.suz(self.ayar, "Sıra?", "", ["A", "B"], "A", soru_turu="ara_adim")

    # --- bitmis_hal -----------------------------------------------------------------------------------------------------

    def test_bitmis_hal_kisiye_gider(self) -> None:
        r = suzgec.suz(self.ayar, "Ürün adı ne olsun?", self.m, ["Varez", "Nova"], "Varez", soru_turu="bitmis_hal")
        self.assertEqual(r.karar, "SOR")
        self.assertEqual(self.madde().kutu, "?")
        k = kutu.bekleyenler()
        self.assertEqual((len(k), kutu.tur_al(k[0]), k[0]["tur"]), (1, "bitmis_hal", "bitmis_hal"))

    def test_seceneksiz_bitmis_hal_reddi(self) -> None:
        for secenekler, oneri in (([], ""), (["Tek"], "Tek"), (["A", "B"], "")):
            with self.subTest(secenekler=secenekler, oneri=oneri), self.assertRaisesRegex(YhHata, "en az iki seçenek"):
                suzgec.suz(self.ayar, "Ne yapalım?", self.m, secenekler, oneri, soru_turu="bitmis_hal")
        self.assertEqual(self.madde().kutu, " ")
        with self.assertRaisesRegex(YhHata, "bitmiş hâl sorusu seçeneksiz sorulmaz"):
            kutu.ekle("p", self.kok, "Ne yapalım?", [], "", tur="bitmis_hal")
        with self.assertRaisesRegex(YhHata, "bitmiş hâl sorusu seçeneksiz sorulmaz"):
            kanal.ekle_ve_gonder(self.ayar, "Ne yapalım?", ["Tek"], "Tek", madde=self.m)
        with self.assertRaisesRegex(YhHata, "soru türü"):
            kutu.ekle("p", self.kok, "Ne?", ["A", "B"], "A", tur="belki")

    # --- geri_alinamaz --------------------------------------------------------------------------------------------------

    def test_geri_alinamaz_hep_gider_vekil_ve_onceki_karar_cevaplamaz(self) -> None:
        r1 = suzgec.suz(self.ayar, "Eski veritabanı silinsin mi?", self.m, ["Sil", "Tut"], "Tut", soru_turu="bitmis_hal")
        self.assertEqual(r1.karar, "SOR")
        suzgec.cevap(self.ayar, self.m, "Tut")
        # aynı soru yeniden: önceki karar bitmiş hâli cevaplar, geri alınamazı cevaplamaz
        r2 = suzgec.suz(self.ayar, "Eski veritabanı silinsin mi?", self.m, ["Sil", "Tut"], "Tut", soru_turu="bitmis_hal")
        self.assertEqual(r2.karar, "CEVAP")
        vekilli = dataclasses.replace(self.ayar, vekil=True)  # vekil açık olsa da
        r3 = suzgec.suz(vekilli, "Eski veritabanı silinsin mi?", self.m, ["Sil", "Tut"], "Tut", soru_turu="geri_alinamaz")
        self.assertEqual(r3.karar, "SOR")
        k = [x for x in kutu.bekleyenler() if x.get("tur") == "geri_alinamaz"]
        self.assertEqual(len(k), 1)
        self.assertIn("geri alınamaz", kutu.satir(k[0]))

    def test_geri_alinamaz_kanaldan_gonderilir(self) -> None:
        kayit = kanal.ekle_ve_gonder(self.ayar, "Yayımlansın mı?", ["Evet", "Hayır"], "Hayır", madde="FS-0001",
                                     tur="geri_alinamaz")
        self.assertEqual(kayit["tur"], "geri_alinamaz")
        self.assertEqual([g["kimlik"] for g in self.gonderilen], [kayit["kimlik"]])

    # --- eski kayıtlar ve komut -----------------------------------------------------------------------------------------

    def test_eski_kayitlar_okunur(self) -> None:
        eski = {"kimlik": "Q-0001", "proje": "p", "kok": str(self.kok), "ajan": "", "madde": "", "soru": "Eski soru?",
                "oneri": "A", "secenekler": ["A", "B"], "serbest": True, "zaman": "2026-12-01T10:00:00", "durum": "bekliyor"}
        kutu.dosya().parent.mkdir(parents=True, exist_ok=True)
        kutu.dosya().write_text(json.dumps(eski, ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertEqual(kutu.tur_al(kutu.oku()[0]), "bitmis_hal")
        self.assertEqual(kutu.tur_al({**eski, "tur": "tanimsiz"}), "bitmis_hal")
        veri = json.loads(kutu.komut(True))
        self.assertEqual(veri["sorular"][0]["tur"], "bitmis_hal")  # dışarıya her kayıt türüyle gider
        self.assertNotIn("tur", kutu.oku()[0])  # dosyadaki eski kayıt yeniden yazılmadı
        yeni = kutu.ekle("p", self.kok, "Yeni soru?", ["A", "B"], "A")
        self.assertEqual(yeni["tur"], "bitmis_hal")  # tür verilmezse bitmiş hâl

    def test_komut_soru_turu(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "sor", "--kisiye", "Hangi sıra?", "--dugum", self.m,
                            "--secenek", "A", "--secenek", "B", "--oneri", "A", "--soru-turu", "ara_adim"])
        self.assertEqual(kod, 0)
        self.assertTrue(cikti.getvalue().startswith("ARA: A"), cikti.getvalue())
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), "sor", "--kisiye", "Ne olsun?", "--dugum", self.m,
                            "--soru-turu", "bitmis_hal"])
        self.assertEqual(kod, 2)
        self.assertIn("en az iki seçenek", hata.getvalue())
