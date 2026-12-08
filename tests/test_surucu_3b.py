from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, kutu, olay, surucu


class KosuDevriTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kutu.dosya().unlink(missing_ok=True)
        self.addCleanup(lambda: kutu.dosya().unlink(missing_ok=True))
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-SUR", "Sürücü denemesi", "BE")
        self.bir = islem.ekle(self.ayar, "BE-SUR", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.iki = islem.ekle(self.ayar, "BE-SUR", "İkinci iş", bagimli=[self.bir])
        self.kodlar = [str(self.harita().madde(k).kod) for k in (self.bir, self.iki)]
        self.komutlar: list[list[str]] = []
        self.yasayan = True

        def baslat(komut: list[str], gunluk: Path) -> int:
            self.komutlar.append(komut)
            return 4000000 + len(self.komutlar)

        # süreç açan ve süreç yoklayan en alt katman testte kapalı
        for ad, sahte in (("_surucu_baslat", baslat), ("yasiyor", lambda pid: self.yasayan)):
            yama = mock.patch.object(kos, ad, sahte)
            yama.start()
            self.addCleanup(yama.stop)
        self.kimlik = str(surucu.baslat(self.ayar, "site yap")["kimlik"])
        kayit = surucu.oku(self.ayar, self.kimlik)
        kayit["adim"] = "kos"
        kayit["sonuc"]["yerlestir"] = {"alan": "BE-SUR", "maddeler": self.kodlar}
        surucu.yaz(self.ayar, kayit)

    def surdur(self) -> dict[str, Any]:
        c = surucu.surdur(self.ayar, self.kimlik)
        json.dumps(c)
        return c

    def test_ilk_cagri_devreder_ikincisi_yalniz_izler(self) -> None:
        c = self.surdur()
        self.assertEqual((c["adim"], c["bekliyor"]), ("kos", "kos"))
        self.assertIn("DEVREDİLDİ", c["kos"]["devir"])
        self.assertEqual([m["kod"] for m in c["kos"]["maddeler"]], self.kodlar)
        self.assertEqual((c["kos"]["biten"], c["kos"]["toplam"]), (0, 2))
        self.assertEqual(self.komutlar[0][self.komutlar[0].index("--kip") + 1], "gece")
        c = self.surdur()
        self.assertEqual((c["bekliyor"], c["kos"]["devir"]), ("kos", ""))
        self.assertEqual(len(self.komutlar), 1)

    def test_kisi_karariyla_duran_kosu_yeniden_acilmaz(self) -> None:
        self.surdur()
        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden="DUR sorun açıldı")
        c = self.surdur()
        self.assertEqual(c["bekliyor"], "durdu")
        self.assertIn("sorun", c["kos"]["son_cikis"])
        self.assertEqual(len(self.komutlar), 1)

    def test_olu_surucu_yeniden_baslar_dur_istegi_keser(self) -> None:
        self.surdur()
        self.yasayan = False
        self.surdur()
        self.assertEqual(len(self.komutlar), 2)
        kos.dur_iste(self.ayar, kisi=True)
        self.assertEqual(self.surdur()["bekliyor"], "durdu")
        self.assertEqual(len(self.komutlar), 2)

    def test_madde_sorusu_kutudan_doner_baska_projeninki_donmez(self) -> None:
        self.surdur()
        k = kutu.ekle(self.ayar.kok.name, self.ayar.kok, "Yayınlansın mı?", ["Evet", "Hayır"], "Evet", madde=self.kodlar[0])
        kutu.ekle("baska", self.kok / "baska", "Silinsin mi?", ["Evet", "Hayır"], "Hayır", madde=self.kodlar[0])
        c = self.surdur()
        self.assertEqual(c["bekliyor"], "kutu")
        self.assertEqual([(s["kutu"], s["madde"]) for s in c["sorular"]], [(k["kimlik"], self.kodlar[0])])

    def test_kosu_maddeleri_alir_surucu_biter(self) -> None:
        self.surdur()
        self.yasayan = False
        alinan: list[str] = []

        def sahte(ayar: Any, istem: str, model: str, efor: str) -> tuple[int, str]:
            kimlik = self.bir if f"PAKET {self.kodlar[0]}" in istem else self.iki
            alinan.append(kimlik)
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(self.ayar, calistir=sahte, kip="kos")
        self.assertEqual(alinan[0], self.bir)
        c = self.surdur()
        self.assertEqual((c["durum"], c["kos"]["biten"]), ("bitti", 2))
        self.assertEqual(surucu.surdur(self.ayar, self.kimlik)["durum"], "bitti")
        self.assertIn("kos", surucu.oku(self.ayar, self.kimlik)["biten"])


if __name__ == "__main__":
    unittest.main()
