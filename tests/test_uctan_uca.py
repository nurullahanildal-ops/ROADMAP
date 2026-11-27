"""Sorgula uçtan uca: yanlış karar ekili örnek harita → bulgu, soru, yerine geçen karar, madde (MOT-SRG-1h)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import bilgi, sorgu, sorgu_tara, sorgu_uygula


class UctanUcaTesti(KasaTesti):
    def test_yanlis_karar_bulgu_soru_yerine_gecen_karar_madde(self) -> None:
        # 1) yanlış karar ek: var olmayan dosyayı dayanak gösteriyor
        eski = bilgi.karar_yaz(self.ayar, "Ses yolu nerede?", "`motor/yok_dosya.py` kullan", konu="ses")
        # 2) tara: bulgu doğar
        s, _ = sorgu_tara.calistir(self.ayar, self.harita())
        b = [x for x in s["bulgular"] if x["gecis"] == "B" and eski.id in x["ozet"]]
        self.assertEqual(len(b), 1)
        # 3) uygula (cevapsız): soru çıkar, önerili; karar yazılmaz
        m = sorgu.calistir(self.ayar, self.harita(), "uygula")
        self.assertIn(eski.id, m)
        self.assertIn("önerili:", m)
        self.assertEqual(len(bilgi.kararlar(self.ayar)), 1)
        # 4) kişi cevaplar: yerine geçen karar
        no = sorgu_uygula.bulgu_no(b[0])
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{no}=`motor/yolharitasi/sorgu.py` kullan"])
        k = bilgi.kararlar(self.ayar)
        self.assertEqual(len(k), 2)
        yeni = k[-1]
        self.assertIn(f"yerine {eski.id}", yeni.cevap)
        self.assertEqual(yeni.kaynak, "kisi")
        self.assertEqual(sorgu.oku(self.ayar)["bulgular"][0]["durum"], "karar")
        # 5) madde: anlamsız kabul bulgusu karar + bulundu:: madde açar
        e = {"gecis": "E", "onem": "DÜŞÜK", "ozet": "BE-SES-2 test edilemez kabul: 'uygun'", "kanit": "a:1", "mercek": "motor"}
        veri = sorgu.oku(self.ayar)
        veri["bulgular"].append(e)
        sorgu.yaz(self.ayar, veri)
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{sorgu_uygula.bulgu_no(e)}=öneri"])
        acilan = [x for x in self.harita().maddeler.values() if x.baslik.startswith("Sorgu düzeltmesi")]
        self.assertEqual(len(acilan), 1)
        self.assertEqual(acilan[0].deger("bulundu"), "be-ses-2")


if __name__ == "__main__":
    import unittest

    unittest.main()
