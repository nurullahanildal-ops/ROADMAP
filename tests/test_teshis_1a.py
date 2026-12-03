"""MOT-SRG-13a: teşhis ölçüm çekirdeği."""

from __future__ import annotations

import unittest
from datetime import datetime

from yolharitasi import teshis


def _o(zaman: str, olay: str, **k: object) -> dict[str, object]:
    return {"zaman": f"2026-12-0{zaman}+03:00", "olay": olay, **k}


def _kaydet(z: str, kod: str, sure: int, token: int, sonuc: str = "tamam", ozet: str = "durum: bitti", **k: object):
    olay = "kos_kaydet" if sonuc == "tamam" else "kos_deneme"
    return _o(z, olay, id=kod, sonuc=sonuc, sure=sure, token=token, arac=10, ozet=ozet, **k)


OLAYLAR = [
    _o("1T10:00:00", "ekle", id="mot-kos-1"),
    _o("1T10:01:00", "ekle", id="mot-kos-2"),
    _o("1T10:02:00", "ekle", id="mot-bas-3"),
    _o("1T11:00:00", "bitti", id="mot-kos-1"),
    _kaydet("1T11:00:01", "mot-kos-1", 100, 1000, isabet={"onerilen": 2, "okunan": 4, "ortak": 2, "eksik_ornek": ["a.py"]}),
    _kaydet("1T12:00:00", "mot-kos-2", 100, 1000, isabet={"onerilen": 2, "okunan": 2, "ortak": 0, "eksik_ornek": ["a.py"]}),
    _kaydet("2T09:00:00", "mot-bas-3", 300, 5000, sonuc="kapanmadi", ozet="durum: kapanmadı · kabul koşulu sağlanmadı"),
    _kaydet("2T09:30:00", "mot-bas-3", 300, 4000, sonuc="kapanmadi", ozet="durum: kapanmadı · kabul koşulu sağlanmadı"),
    _o("2T10:00:00", "bitti_reddi", id="mot-bas-3", neden="testler geçmemiş: 1837/1838; hata önceden varsa"),
    _o("2T10:10:00", "bitti_reddi", id="mot-kos-2", neden="testler geçmemiş: 1900/1901"),
    _kaydet("2T11:00:00", "mot-kos-2", 400, 9000, ozet="durum: bitti · iş · bayrak: bulgu MOT-KOS-9 dosyası 3 yerde eski"),
    _kaydet("2T12:00:00", "mot-bas-3", 500, 9000, bayrak="bulgu", bayrak_not="MOT-KOS-12 dosyası 7 yerde eski"),
    _o("2T12:00:01", "otomatik_bitti", id="mot-kos-2"),
    _o("2T13:00:00", "kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor"),
    _o("2T14:00:00", "kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor"),
    {"olay": "zamansiz"},
]


class TeshisTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.r = teshis.olc(OLAYLAR)

    def test_gun_basina_ekleme_bitirme(self) -> None:
        g = self.r["gunluk"]
        self.assertEqual(g["2026-12-01"], {"ekle": 3, "bitti": 1, "net": 2})
        self.assertEqual(g["2026-12-02"], {"ekle": 0, "bitti": 1, "net": -1})
        self.assertEqual(self.r["toplam"], {"ekle": 3, "bitti": 2})

    def test_is_basina_sure_ve_jeton_egilimi(self) -> None:
        i = self.r["is"]
        self.assertEqual(i["sayi"], 4)
        self.assertEqual(i["sure"]["egilim"]["yon"], "artıyor")
        self.assertEqual(i["token"]["en_buyuk"], ("mot-kos-2", 9000))
        self.assertEqual(teshis.egilim([5, 5, 5, 5])["yon"], "sabit")
        self.assertEqual(teshis.egilim([10, 10, 2, 2])["yon"], "azalıyor")
        self.assertEqual(teshis.egilim([1, 2])["yon"], "az veri")

    def test_bosa_deneme(self) -> None:
        b = self.r["bosa"]
        self.assertEqual((b["deneme"], b["toplam_kosu"], b["token"], b["sure"], b["ret"]), (2, 6, 9000, 600, 2))
        self.assertEqual(b["tekrar_eden"], [("mot-bas-3", 3)])

    def test_dosya_isabeti(self) -> None:
        s = self.r["isabet"]
        self.assertEqual((s["olculen"], s["ortak"], s["okunan"], s["onerilen"]), (2, 2, 6, 4))
        self.assertEqual(s["isabet"], 0.33)
        self.assertEqual(s["kapsama"], 0.5)
        self.assertEqual(s["sik_eksik"], [("a.py", 2)])

    def test_durma_nedenleri_kaliba_iner(self) -> None:
        d = dict(self.r["durma"])
        self.assertEqual(d["sürücü: motor kodu değişti: sürücü yeni süreçte yeniden başlıyor"], 2)
        self.assertEqual(d["ret: testler geçmemiş: <yol>"], 2)  # 1837/1838 ve 1900/1901 aynı kalıp
        self.assertEqual(d["deneme: durum: kapanmadı · kabul koşulu sağlanmadı"], 2)

    def test_alan_dagilimi(self) -> None:
        a = self.r["alan"]
        self.assertEqual(a["MOT-KOS"], {"ekle": 2, "bitti": 2, "bosa": 0})
        self.assertEqual(a["MOT-BAS"], {"ekle": 1, "bitti": 0, "bosa": 2})
        self.assertEqual(teshis.alan("x"), "?")

    def test_tekrar_eden_bayrak(self) -> None:
        b = self.r["bayrak"]
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["sayi"], 2)
        self.assertEqual(b[0]["maddeler"], ["mot-kos-2", "mot-bas-3"])
        self.assertIn("<kod>", b[0]["kalip"])

    def test_gun_suzgeci(self) -> None:
        r = teshis.olc(OLAYLAR, gun=1, simdi=datetime.fromisoformat("2026-12-02T23:00:00+03:00"))
        self.assertEqual(r["toplam"], {"ekle": 0, "bitti": 1})
        self.assertEqual(r["olay"], 9)

    def test_bos_gunluk_ve_metin(self) -> None:
        bos = teshis.olc([])
        self.assertEqual(bos["toplam"], {"ekle": 0, "bitti": 0})
        self.assertIn("boşa deneme 0/0", teshis.metin(bos))
        m = teshis.metin(self.r)
        for parca in ("eklenen 3, biten 2", "eğilim artıyor", "boşa deneme 2/6", "dosya isabeti 33%", "MOT-KOS", "×2"):
            self.assertIn(parca, m)


if __name__ == "__main__":
    unittest.main()
