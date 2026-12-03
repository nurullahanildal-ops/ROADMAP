"""Sorgula `fikir` cevabı: karar yazılır, düzeltme maddesi yerine fikir kartı açılır (MOT-SRG-14a, F-0055)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import bilgi, fikir, sorgu, sorgu_uygula


class SorguFikirTesti(KasaTesti):
    def kaydet(self, *bul: dict[str, object]) -> list[dict[str, object]]:
        liste = list(bul)
        sorgu.yaz(self.ayar, {"bulgular": liste})
        return liste

    def duzeltmeler(self) -> list[object]:
        return [x for x in self.harita().maddeler.values() if x.baslik.startswith("Sorgu düzeltmesi")]

    def test_fikir_cevabi_karar_ve_kart(self) -> None:
        b = {
            "gecis": "E",
            "onem": "YÜKSEK",
            "ozet": "BE-SES-2 test edilemez kabul: 'uygun'",
            "kanit": "motor/ses.py:12",
            "mercek": "amac",
            "oneri": "Kabulü sayıyla yaz",
        }
        self.kaydet(b)
        no = sorgu_uygula.bulgu_no(b)
        m = sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{no}=fikir"])
        k = bilgi.kararlar(self.ayar)
        self.assertEqual(len(k), 1)
        self.assertEqual(k[0].kaynak, "kisi")
        self.assertEqual(k[0].dugum.lower(), "be-ses-2")
        kartlar = fikir.kartlar(self.ayar)
        self.assertEqual(len(kartlar), 1)
        kart = kartlar[0]
        self.assertIn(k[0].id, m)
        self.assertIn(f"fikir {kart.id}", m)
        self.assertIn(f"/yh-fikir {kart.id}", m)
        self.assertEqual(kart.durum, "taslak")
        self.assertEqual(kart.on.get("kaynak"), "kisi")
        self.assertIn("Kabulü sayıyla yaz", "\n".join(kart.bolumler["Amaç"]))
        ic = "\n".join(kart.bolumler["İç tarama"])
        self.assertIn("motor/ses.py:12", ic)
        self.assertIn(no, ic)
        self.assertIn(k[0].id, ic)
        self.assertEqual(self.duzeltmeler(), [])  # düzeltme maddesi açılmaz
        kayit = sorgu.oku(self.ayar)["bulgular"][0]
        self.assertEqual((kayit["durum"], kayit["karar"], kayit["fikir"]), ("karar", k[0].id, kart.id))
        self.assertNotIn("madde", kayit)

    def test_oneri_yoksa_gecis_onerisi_amac(self) -> None:
        b = {"gecis": "I", "onem": "ORTA", "ozet": "K-0001 sınanmadı", "kanit": "", "mercek": "varsayim"}
        self.kaydet(b)
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{sorgu_uygula.bulgu_no(b)}=Fikir"])
        kart = fikir.kartlar(self.ayar)[0]
        self.assertIn(sorgu_uygula.ONERI["I"], "\n".join(kart.bolumler["Amaç"]))
        self.assertIn("kanıt: —", "\n".join(kart.bolumler["İç tarama"]))

    def test_ayni_konu_tek_kart(self) -> None:
        a = {"gecis": "B", "onem": "YÜKSEK", "ozet": "giriş dosyası yok", "kanit": "motor/a.py:3", "mercek": "motor"}
        b = {"gecis": "B", "onem": "YÜKSEK", "ozet": "giriş dosyası yok", "kanit": "motor/a.py:3", "mercek": "amac"}
        bul = self.kaydet(a, b)
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{sorgu_uygula.bulgu_no(a)}=fikir"])
        self.assertEqual(len(fikir.kartlar(self.ayar)), 1)
        kayit = sorgu.oku(self.ayar)["bulgular"]
        self.assertEqual(len(bul), 2)
        self.assertEqual({x.get("fikir") for x in kayit}, {fikir.kartlar(self.ayar)[0].id})

    def test_yeniden_taramada_fikir_tasinir(self) -> None:
        b = {"gecis": "E", "onem": "DÜŞÜK", "ozet": "BE-SES-2 kabul belirsiz", "kanit": "a:1", "mercek": "motor"}
        e = dict(b, durum="karar", karar="K-0001", fikir="F-0001")
        yeni = [dict(b)]
        self.assertEqual(sorgu_uygula.durumu_tasi([e], yeni), 1)
        self.assertEqual(yeni[0]["fikir"], "F-0001")


if __name__ == "__main__":
    import unittest

    unittest.main()
