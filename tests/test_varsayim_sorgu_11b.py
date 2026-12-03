"""MOT-SRG-11b (F-0047): sorgula bağlantısı. Varsayım merceği bulgusu varsayım kaydına düşer (tekil); çürüyen varsayım
dayandığı kararı / maddeyi motor taramasında K geçişi bulgusu yapar."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bilgi, cli, sorgu, sorgu_tara, varsayim

KANIT = "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md:1"


class VarsayimSorguTesti(KasaTesti):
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

    def ajan(self, *bulgular: dict[str, str]) -> str:
        return json.dumps(list(bulgular), ensure_ascii=False)

    def mercek(self, ozet: str, oneri: str = "", mercek: str = "varsayim") -> dict[str, str]:
        return {"mercek": mercek, "onem": "YÜKSEK", "ozet": ozet, "kanit": KANIT, "oneri": oneri}

    def k_bulgulari(self) -> list[dict[str, object]]:
        return [b for b in sorgu_tara.tara(self.ayar, self.harita())["bulgular"] if b["gecis"] == "K"]


class MercekKaydaDuserTesti(VarsayimSorguTesti):
    def test_varsayim_mercegi_kayda_duser_oneri_test_olur_dayanan_cikar(self) -> None:
        k = bilgi.karar_yaz(self.ayar, "Ses nereden?", "mikrofon", kapsam="proje")
        cikti = sorgu.bulgu_kaydet(self.ayar, self.ajan(
            self.mercek(f"{k.id} tek mikrofon olduğunu varsayıyor", "iki mikrofonla dene"),
            self.mercek("amaç cümlesi eksik", mercek="amac"),
        ))
        self.assertIn("varsayım kaydı: yeni 1 (V-0001)", cikti)
        vs = varsayim.liste(self.ayar)
        self.assertEqual(len(vs), 1)  # amaç merceği varsayım kaydına girmez
        v = vs[0]
        self.assertEqual((v.durum, v.test, v.dayanan, v.yer), ("acik", "iki mikrofonla dene", [k.id], KANIT))
        self.assertTrue(v.kaynak.startswith("S-"))

    def test_ayni_bulgu_ikinci_kez_varsayim_acmaz(self) -> None:
        b = self.mercek("Kullanıcı tek makinede çalışır", "iki makinede kur")
        sorgu.bulgu_kaydet(self.ayar, self.ajan(b))
        cikti = sorgu.bulgu_kaydet(self.ayar, self.ajan(b))
        self.assertIn("zaten kayıtlı 1", cikti)
        self.assertEqual(len(varsayim.liste(self.ayar)), 1)

    def test_elle_eklenmis_ayni_metin_tekillesir_dayanan_birlesir(self) -> None:
        varsayim.ekle(self.ayar, "Kullanıcı tek makinede çalışır", "iki makinede kur", ["K-0001"])
        sorgu.bulgu_kaydet(self.ayar, self.ajan(self.mercek("Kullanıcı  tek makinede çalışır", "K-0002 buna dayanıyor")))
        vs = varsayim.liste(self.ayar)
        self.assertEqual(len(vs), 1)
        self.assertEqual(vs[0].dayanan, ["K-0001", "K-0002"])
        self.assertEqual(vs[0].test, "iki makinede kur")  # var olanın testi ezilmez

    def test_onerisiz_bulgu_yer_tutucu_testle_kaydolur(self) -> None:
        sorgu.bulgu_kaydet(self.ayar, self.ajan(self.mercek("Ağ her zaman açık")))
        self.assertEqual(varsayim.liste(self.ayar)[0].test, varsayim.TEST_YOK)

    def test_kanitsiz_mercek_bulgusu_suzgecte_duser_kayda_girmez(self) -> None:
        b = self.mercek("Ağ her zaman açık")
        b["kanit"] = "yok.md:3"
        sorgu.bulgu_kaydet(self.ayar, self.ajan(b))
        self.assertEqual(varsayim.liste(self.ayar), [])


class CuruyenSorgulatirTesti(VarsayimSorguTesti):
    def test_curuyen_varsayim_dayanan_karari_K_bulgusu_yapar(self) -> None:
        k = bilgi.karar_yaz(self.ayar, "Ses nereden?", "mikrofon", kapsam="proje")
        v, _ = varsayim.ekle(self.ayar, "Tek mikrofon yeter", "iki mikrofonla dene", [k.id])
        self.assertEqual(self.k_bulgulari(), [])  # açık varsayım sorgulatmaz
        varsayim.sonuc(self.ayar, v.id, "dogrulandi", "test 3/3 tests/x.py")
        self.assertEqual(self.k_bulgulari(), [])  # doğrulanan da
        varsayim.sonuc(self.ayar, v.id, "curudu", "ölçüm: ikinci mikrofon gerekti")
        b = self.k_bulgulari()
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["onem"], "YÜKSEK")
        self.assertIn(k.id, str(b[0]["ozet"]))
        self.assertIn(v.id, str(b[0]["ozet"]))
        self.assertTrue(str(b[0]["kanit"]).endswith(":1"))
        self.assertIn(k.yol.name, str(b[0]["kanit"]))

    def test_dayanan_madde_kendi_satirini_kanit_alir(self) -> None:
        v, _ = varsayim.ekle(self.ayar, "Node yolu gereksiz", "kapatıp dene", ["BE-SES-2"])
        varsayim.sonuc(self.ayar, v.id, "curudu", "test 0/2 düştü")
        b = self.k_bulgulari()
        self.assertEqual(len(b), 1)
        self.assertIn("Ses yolu.md", str(b[0]["kanit"]))
        self.assertTrue(sorgu_tara.sorgu_paket.kanit_gecerli(self.ayar, str(b[0]["kanit"])))

    def test_yerine_gecilen_ve_bilinmeyen_dayanan_atlanir(self) -> None:
        k = bilgi.karar_yaz(self.ayar, "Ses nereden?", "mikrofon", kapsam="proje")
        v, _ = varsayim.ekle(self.ayar, "Tek mikrofon yeter", "dene", [k.id, "K-9999", "YOK-YOK-1"])
        varsayim.sonuc(self.ayar, v.id, "curudu", "ölçüm: yetmedi")
        self.assertEqual(len(self.k_bulgulari()), 1)
        bilgi.karar_yaz(self.ayar, "Ses nereden, yeniden?", f"iki mikrofon ({k.id} yerine)", kapsam="proje")
        self.assertEqual(self.k_bulgulari(), [])

    def test_mercekten_gelen_curuyunce_tarama_ve_kayit_akisi(self) -> None:
        k = bilgi.karar_yaz(self.ayar, "Ses nereden?", "mikrofon", kapsam="proje")
        sorgu.bulgu_kaydet(self.ayar, self.ajan(self.mercek(f"{k.id} tek mikrofon varsayıyor", "iki mikrofonla dene")))
        v = varsayim.liste(self.ayar)[0]
        kod, cikti = self.yh("varsayim", "sonuc", v.id, "curudu", "--kanit", "ölçüm: ikinci mikrofon gerekti")
        self.assertEqual(kod, 0, cikti)
        self.assertIn(f"dayanan yeniden sorgulanır: {k.id}", cikti)
        sorgu_tara.calistir(self.ayar, self.harita())
        kayit = [b for b in sorgu.oku(self.ayar)["bulgular"] if b.get("gecis") == "K"]
        self.assertEqual(len(kayit), 1)
        self.assertEqual(kayit[0]["mercek"], "motor")

    def test_bozuk_kayit_taramayi_dusurmez(self) -> None:
        (self.ayar.durum_dizini / varsayim.DOSYA).write_text("{bozuk", encoding="utf-8")
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertEqual(s["sayim"]["K"], 0)


if __name__ == "__main__":
    unittest.main()
