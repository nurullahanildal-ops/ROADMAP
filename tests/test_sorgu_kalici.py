"""Sorgu bulgusunun kalıcılığı ve maddeye dönüşü (MOT-SRG-5, 6, 7) + tırnaklı SQL birleştirme (MOT-BAS-59)."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import bilgi, sorgu, sorgu_tara, sorgu_uygula
from yolharitasi.backend import SQL_BIRLESTIR

SES = "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md"


class BulguNoTesti(unittest.TestCase):
    def test_olcum_sayisi_ve_satir_kimligi_degistirmez(self) -> None:
        a = {"gecis": "mimari", "ozet": "yığılma: kodun %74'i tek dalda (app)", "kanit": "app/main.py:3"}
        b = {"gecis": "mimari", "ozet": "yığılma: kodun %75'i tek dalda (app)", "kanit": "app/main.py:9"}
        self.assertEqual(sorgu_uygula.bulgu_no(a), sorgu_uygula.bulgu_no(b))

    def test_madde_ve_karar_kodu_kimlikte_kalir(self) -> None:
        a = {"gecis": "D", "ozet": "MOT-BAS-52 kaynak:: yok", "kanit": "x.md:1"}
        b = {"gecis": "D", "ozet": "MOT-BAS-53 kaynak:: yok", "kanit": "x.md:1"}
        self.assertNotEqual(sorgu_uygula.bulgu_no(a), sorgu_uygula.bulgu_no(b))
        k1 = {"gecis": "I", "ozet": "K-0020 deneme yok", "kanit": "k.md:1"}
        k2 = {"gecis": "I", "ozet": "K-0021 deneme yok", "kanit": "k.md:1"}
        self.assertNotEqual(sorgu_uygula.bulgu_no(k1), sorgu_uygula.bulgu_no(k2))

    def test_durumu_tasi(self) -> None:
        eski = [{"gecis": "A", "ozet": "x %3", "kanit": "a:1", "durum": "karar", "karar": "K-0009", "madde": "be-ses-9"}]
        yeni = [{"gecis": "A", "ozet": "x %4", "kanit": "a:2"}, {"gecis": "A", "ozet": "başka", "kanit": "a:1"}]
        self.assertEqual(sorgu_uygula.durumu_tasi(eski, yeni), 1)
        self.assertEqual(yeni[0]["karar"], "K-0009")
        self.assertIsNone(yeni[1].get("durum"))


class SqlTesti(unittest.TestCase):
    def test_tirnakli_birlestirme_bulunur(self) -> None:
        bulunur = [
            "db.execute(\"SELECT * FROM notlar WHERE metin LIKE '%\" + q + \"%'\")",
            "q = \"SELECT * FROM t WHERE ad = '\" + ad + \"'\"",
            "c.execute('SELECT * FROM t WHERE ad = \"%s\"' % ad)",
            "f\"SELECT * FROM t WHERE ad = '{ad}'\"",
            'db.execute("SELECT * FROM t WHERE id=" + q)',
        ]
        for s in bulunur:
            self.assertTrue(any(k.search(s) for k in SQL_BIRLESTIR), s)

    def test_parametreli_sorgu_bulunmaz(self) -> None:
        for s in ['db.execute("SELECT * FROM t WHERE id = ?", (q,))', 'log("UPDATE done") + n', 'x = "SELECT"']:
            self.assertFalse(any(k.search(s) for k in SQL_BIRLESTIR), s)


class KaliciTesti(KasaTesti):
    def test_cevapli_bulgu_yeniden_taramada_sorulmaz(self) -> None:
        bilgi.karar_yaz(self.ayar, "Giriş?", "`motor/yok_dosya.py`")
        sorgu_tara.calistir(self.ayar, self.harita())
        bul = [b for b in sorgu.oku(self.ayar)["bulgular"] if b.get("durum") is None]
        self.assertTrue(bul)
        no = sorgu_uygula.bulgu_no(bul[0])
        sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{no}=koru"])
        sorgu_tara.calistir(self.ayar, self.harita())
        ayni = [b for b in sorgu.oku(self.ayar)["bulgular"] if sorgu_uygula.bulgu_no(b) == no]
        self.assertEqual(len(ayni), 1)
        self.assertEqual(ayni[0].get("durum"), "karar", "cevap yeniden taramada korunur")
        self.assertNotIn(no, [s["no"] for s in sorgu.oku(self.ayar).get("sorular", [])])

    def test_ajan_ayni_bulguyu_iki_kez_eklemez(self) -> None:
        cikti = f'[{{"mercek": "amac", "onem": "ORTA", "ozet": "Ses yolu amaçla çelişiyor", "kanit": "{SES}:1"}}]'
        sorgu.bulgu_kaydet(self.ayar, cikti)
        m = sorgu.bulgu_kaydet(self.ayar, cikti)
        self.assertIn("zaten kayıtlı 1", m)
        self.assertEqual(len(sorgu.oku(self.ayar)["bulgular"]), 1)

    def test_kodsuz_bulgu_oneri_cevabi_madde_acar(self) -> None:
        b = {"mercek": "varsayim", "onem": "ORTA", "ozet": "Ses yolu notu ölçülmemiş varsayıma dayanıyor", "kanit": f"{SES}:4"}
        sorgu.yaz(self.ayar, {"bulgular": [b]})
        m = sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{sorgu_uygula.bulgu_no(b)}=ölç"])
        yeni = [x for x in self.harita().maddeler.values() if x.baslik.startswith("Sorgu düzeltmesi")]
        self.assertEqual(len(yeni), 1, m)
        self.assertEqual(yeni[0].alan.kod, "BE-SES")
        k = bilgi.kararlar(self.ayar)[0]
        self.assertEqual(yeni[0].deger("kaynak"), k.id)

    def test_bulundu_zinciri_kaynakli_sayilir(self) -> None:
        from yolharitasi import islem

        h = self.harita()
        kaynakli = next(m for m in h.maddeler.values() if sorgu_tara._kaynakli(m, h))
        yeni = islem.ekle(self.ayar, kaynakli.alan.kod, "Yolda bulunan iş", bulundu=kaynakli.id)
        h = self.harita()
        self.assertTrue(sorgu_tara._kaynakli(h.madde(yeni), h))


if __name__ == "__main__":
    unittest.main()
