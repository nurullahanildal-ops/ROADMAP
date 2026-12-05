from __future__ import annotations

import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import bilgi, sorgu, sorgu_paket


class SorguPaketTesti(KasaTesti):
    def test_yuk_tasiyan_bagli_maddeyi_one_alir(self) -> None:
        yuk = sorgu_paket.yuk_tasiyan(self.ayar, self.harita())
        self.assertTrue(any(a["tur"] == "madde" and a["id"] == "BE-SES-2" for a in yuk), yuk)
        self.assertLessEqual(len(yuk), sorgu_paket.YUK_SAYISI)

    def test_yerine_gecilen_karar_yuk_tasiyan_degil(self) -> None:
        a = bilgi.karar_yaz(self.ayar, "Harita nerede?", "Obsidian eklentisi", kapsam="proje")
        b = bilgi.karar_yaz(self.ayar, "Harita dosyası?", "Harita.html", kapsam="proje")
        c = bilgi.karar_yaz(self.ayar, "Ana harita ne?", f"VS Code paneli. {a.id} ve {b.id}'nin yerine.", kapsam="proje")
        d = bilgi.karar_yaz(self.ayar, "Panel nerede?", "sohbetin yanında", kapsam="proje")
        e = bilgi.karar_yaz(self.ayar, "Panel yeri?", f"alt panel (yerine {d.id})", kapsam="proje")
        self.assertEqual(sorgu_paket.yerine_gecilen(bilgi.kararlar(self.ayar)), {a.id, b.id, d.id})
        ids = {x["id"] for x in sorgu_paket.yuk_tasiyan(self.ayar, self.harita(), sayi=50)}
        self.assertTrue({c.id, e.id} <= ids, ids)
        self.assertFalse({a.id, b.id, d.id} & ids, ids)

    def test_yarim_hat_maddesi_yuk_tasiyan_degil(self) -> None:
        from yolharitasi import sorgu_tara

        yuk = sorgu_paket.yuk_tasiyan(self.ayar, self.harita(), sayi=500)
        h = self.harita()
        for a in yuk:
            if a["tur"] == "madde":
                self.assertFalse(sorgu_tara.hat_yarim(h.maddeler[a["id"]], h) if a["id"] in h.maddeler else False)

    def test_adr_yuk_tasiyan_olarak_cikar(self) -> None:
        yol = self.kok / "docs/adr/0001-db.md"
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text("# SQLite seç\n\nStatus: Accepted\n", encoding="utf-8", newline="\n")
        yuk = sorgu_paket.yuk_tasiyan(self.ayar, self.harita(), sayi=500)
        self.assertTrue(any(a["tur"] == "adr" and a["id"] == "docs/adr/0001-db.md" for a in yuk), yuk)

    def test_paket_dort_kb_sinirinda(self) -> None:
        kanit = "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md:1"
        bulgular = [{"id": f"B{i}", "onem": "ORTA", "ozet": "çok uzun özet " * 40, "kanit": kanit} for i in range(60)]
        for i in range(20):
            bilgi.karar_yaz(self.ayar, f"Soru {i} " + "uzun " * 60, "cevap " * 60, kapsam="proje")
        p = sorgu_paket.paket(self.ayar, self.harita(), bulgular)
        self.assertLessEqual(len(p.encode("utf-8")), sorgu_paket.SINIR)
        for ad in sorgu_paket.MERCEKLER:
            self.assertIn(ad, p)

    def test_paket_onemli_bulgu_once(self) -> None:
        b = [
            {"id": "D", "onem": "DÜŞÜK", "ozet": "küçük", "kanit": "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md:1"},
            {"id": "K", "onem": "KRİTİK", "ozet": "büyük", "kanit": "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md:1"},
        ]
        p = sorgu_paket.paket(self.ayar, self.harita(), b)
        self.assertLess(p.index("[KRİTİK]"), p.index("[DÜŞÜK]"))

    def test_kanit_dosyasi_olmayan_bayat_bulgu_pakete_girmez(self) -> None:
        b = [
            {"id": "VAR", "onem": "ORTA", "ozet": "güncel bulgu", "kanit": "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md:1"},
            {"id": "YOK", "onem": "KRİTİK", "ozet": "bayat bulgu", "kanit": "yol-haritasi/silindi.md:4"},
            {"id": "DIS", "onem": "YÜKSEK", "ozet": "kasa dışı", "kanit": "../disari.md:1"},
        ]
        p = sorgu_paket.paket(self.ayar, self.harita(), b)
        self.assertIn("güncel bulgu", p)
        self.assertNotIn("bayat bulgu", p)
        self.assertNotIn("kasa dışı", p)
        p2 = sorgu_paket.paket(self.ayar, self.harita(), b[1:])
        self.assertIn("## Motor bulguları\n(yok)", p2)

    def test_kanitsiz_bulgu_duser(self) -> None:
        dosya = "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md"
        iyi = {"mercek": "amac", "onem": "YÜKSEK", "ozet": "çelişki", "kanit": f"{dosya}:3"}
        r = sorgu_paket.incele(
            self.ayar,
            [
                iyi,
                {**iyi, "kanit": ""},
                {**iyi, "kanit": "yol-haritasi/yok.md:1"},
                {**iyi, "kanit": f"{dosya}:999"},
                {**iyi, "kanit": "../disari.md:1"},
                {**iyi, "mercek": "uydurma"},
            ],
        )
        self.assertEqual(len(r["bulgular"]), 1)
        self.assertEqual(len(r["dusen"]), 5)
        self.assertFalse(r["yeniden_bak"])

    def test_dusuk_guven_sorun_acmaz_belirsize_gider(self) -> None:
        kanit = "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md:3"
        taban = {"mercek": "amac", "onem": "KRİTİK", "kanit": kanit}
        ham = [
            {**taban, "ozet": "sağlam", "guven": 80},
            {**taban, "ozet": "zayıf", "guven": 79},
            {**taban, "ozet": "okunmaz", "guven": "çok"},
            {**taban, "ozet": "taşkın", "guven": 140},
        ]
        metin = sorgu.bulgu_kaydet(self.ayar, json.dumps(ham))
        veri = sorgu.oku(self.ayar)
        self.assertEqual([b["ozet"] for b in veri["bulgular"]], ["sağlam"])
        self.assertEqual([b["ozet"] for b in veri["belirsiz"]], ["zayıf", "okunmaz", "taşkın"])
        self.assertEqual([b["ozet"] for b in sorgu.kritik_acik(self.ayar)], ["sağlam"])
        self.assertIn("belirsiz listesine", metin)

    def test_belirsiz_tekil_ve_guvenle_gelince_cikar(self) -> None:
        kanit = "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md:3"
        zayif = {"mercek": "amac", "onem": "KRİTİK", "ozet": "zayıf", "kanit": kanit, "guven": 40}
        r = sorgu_paket.incele(self.ayar, [zayif])
        self.assertFalse(r["yeniden_bak"])
        sorgu_paket.incele(self.ayar, [zayif])
        self.assertEqual(len(sorgu.oku(self.ayar)["belirsiz"]), 1)
        self.assertEqual(sorgu.kritik_acik(self.ayar), [])
        sorgu.bulgu_kaydet(self.ayar, json.dumps([{**zayif, "guven": 95}]))
        veri = sorgu.oku(self.ayar)
        self.assertEqual((len(veri["bulgular"]), veri["belirsiz"]), (1, []))

    def test_sifir_bulguda_bir_kez_yeniden_bak(self) -> None:
        r = sorgu_paket.incele(self.ayar, [])
        self.assertTrue(r["yeniden_bak"])
        r2 = sorgu_paket.incele(self.ayar, [], ikinci_tur=[])
        self.assertFalse(r2["yeniden_bak"], "ikinci turdan sonra tekrar istenmez")

    def test_ajan_ciktisi_cit_icinden_okunur(self) -> None:
        cikti = "Bulgular:\n```json\n" + json.dumps([{"mercek": "amac"}]) + "\n```"
        self.assertEqual(sorgu_paket.bulgulari_oku(cikti), [{"mercek": "amac"}])
        self.assertEqual(sorgu_paket.bulgulari_oku("hiçbir şey"), [])
        self.assertEqual(sorgu_paket.bulgulari_oku("[bozuk"), [])

    def test_istem_paketi_ve_kurali_tasir(self) -> None:
        i = sorgu_paket.ajan_istemi("PAKET")
        self.assertIn("PAKET", i)
        self.assertIn("dosya:satır", i)
        self.assertIn('"guven"', i)


if __name__ == "__main__":
    unittest.main()
