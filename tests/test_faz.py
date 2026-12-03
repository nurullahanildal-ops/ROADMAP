from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import faz, islem
from yolharitasi.hata import YhHata

ZINCIR = (
    "Bu araç ayrı bir depoya yüklenecek. ( Fikir verilir ve araştırılır > Ön skill kontrol edilir. Benzer var mı bakılır."
    " > İndirilecekler sorulur > Dallara ayrılır > Dosya düzeni hazırlanır )"
)
BASLIKLI = """Genel not: ses önce gelir.

## Faz 1 Ses yolu
- Mikrofon kaydı ağ geçidine gider.
- Node yolu kapanır.

## Faz 2 Ekran
- Ajan kartları görünür.
"""
SATIR = "Faz listesi: F0 Envanter · F1 Çekirdek taşıma · F2 Ses yolu · F3 Ekran."


class AyirTesti(unittest.TestCase):
    def test_zincir_onsoz_ve_fazlar(self) -> None:
        onsoz, fazlar = faz.ayir(ZINCIR)
        self.assertEqual(onsoz, ["Bu araç ayrı bir depoya yüklenecek."])
        self.assertEqual(len(fazlar), 5)
        self.assertEqual(fazlar[1].cumleler, ["Ön skill kontrol edilir.", "Benzer var mı bakılır."])

    def test_baslikli(self) -> None:
        onsoz, fazlar = faz.ayir(BASLIKLI)
        self.assertEqual(onsoz, ["Genel not: ses önce gelir."])
        self.assertEqual([f.baslik for f in fazlar], ["Faz 1 Ses yolu", "Faz 2 Ekran"])
        self.assertEqual(len(fazlar[0].cumleler), 2)

    def test_tek_satir_ayirici(self) -> None:
        _, fazlar = faz.ayir(SATIR)
        self.assertEqual(len(fazlar), 4)
        self.assertTrue(fazlar[1].baslik.startswith("F1 Çekirdek"))

    def test_taslak_kimlikleri(self) -> None:
        t = faz.taslak(BASLIKLI)
        self.assertIn("cümleler: c1 c2 c3 c4", t)
        self.assertEqual(t.count(f"- {faz.YOK}:"), 4)


class UygulaTesti(KasaTesti):
    def taslak_yaz(self, degistir: dict[str, str]) -> str:
        t = faz.taslak(BASLIKLI)
        for a, b in degistir.items():
            t = t.replace(a, b)
        yol = self.kok / "taslak.md"
        yol.write_text(t, encoding="utf-8", newline="\n")
        return t

    def doldur(self) -> dict[str, str]:
        return {
            f"- {faz.YOK}: Genel not: ses önce gelir. {{c1}}": "dışarıda: {c1} bağlam notu",
            f"- {faz.YOK}: Mikrofon": "- BE-SES: Mikrofon",
            f"- {faz.YOK}: Node yolu kapanır. {{c3}}": "  - Node yolu kapanır. | dosyalar: node.js, `ag.py` {c3}",
            f"- {faz.YOK}: Ajan kartları görünür. {{c4}}": "- UI-AJN: Ajan kartları görünür. | dosyalar: ekran.py {c4}",
        }

    def test_kuru_sonra_uygula_ve_faz_kapisi(self) -> None:
        self.taslak_yaz(self.doldur())
        once = len(self.harita().maddeler)
        kuru = faz.uygula(self.ayar, self.kok / "taslak.md", kuru=True)
        self.assertEqual((kuru["kilometre"], kuru["madde"]), (["Faz 1 Ses yolu", "Faz 2 Ekran"], 3))
        self.assertEqual(len(self.harita().maddeler), once, "kuru çalışma yazmaz")
        oz = faz.uygula(self.ayar, self.kok / "taslak.md")
        h = self.harita()
        self.assertEqual(len(oz["eklenen"]), 3)
        self.assertEqual(h.kilometre_bilgi()["Faz 1 Ses yolu"], (1, "sirali"))
        ses, alt, ekran = (h.madde(i) for i in oz["eklenen"])
        self.assertEqual(alt.baslik, "Node yolu kapanır.", "işaret başlığa girmez")
        self.assertEqual(alt.alanlar.get("dosyalar"), ["node.js, ag.py"], "yaprağa kesin liste")
        self.assertNotIn("dosyalar", ses.alanlar, "alt maddesi olan üste liste yazılmaz")
        self.assertEqual(h.kilometre(alt), "Faz 1 Ses yolu", "alt madde fazı üstten alır")
        self.assertEqual(h.not_kategori_kodu(ekran.alan), "UI")
        with self.assertRaisesRegex(YhHata, "faz kapısı: Faz 1"):
            islem.basla(self.ayar, ekran.id)
        islem.basla(self.ayar, alt.id)
        islem.bitti(self.ayar, alt.id, "test 1/1")
        self.assertEqual(islem.basla(self.ayar, ekran.id).kutu, "/")

    def test_kayip_ve_bos_dal_reddi(self) -> None:
        d = self.doldur()
        d[f"- {faz.YOK}: Ajan kartları görünür. {{c4}}"] = ""
        self.taslak_yaz(d)
        with self.assertRaisesRegex(YhHata, "karşılıksız cümle.*c4"):
            faz.uygula(self.ayar, self.kok / "taslak.md", kuru=True)
        self.taslak_yaz({})
        with self.assertRaisesRegex(YhHata, "dal seçilmemiş"):
            faz.uygula(self.ayar, self.kok / "taslak.md", kuru=True)

    def test_dosya_kapisi_eksik_tahmin_ve_sira(self) -> None:
        # MOT-BAS-110b: listesiz yaprak varken kuru dahil uygulanmaz; eksikler ve tahmin söylenir
        d = self.doldur()
        d[f"- {faz.YOK}: Node yolu kapanır. {{c3}}"] = "  - Node yolu kapanır. {c3}"
        self.taslak_yaz(d)
        once = len(self.harita().maddeler)
        with self.assertRaises(YhHata) as ctx:
            faz.uygula(self.ayar, self.kok / "taslak.md", kuru=True)
        self.assertIn("1 yaprakta dosya listesi yok, uygulanmadı", str(ctx.exception))
        self.assertIn("Node yolu kapanır.: dosya listesi yok, tahmin", str(ctx.exception))
        with self.assertRaises(YhHata):
            faz.uygula(self.ayar, self.kok / "taslak.md")
        self.assertEqual(len(self.harita().maddeler), once, "hiçbir şey yazılmaz")
        # kardeş alt maddeler: `| sonra` önceki kardeşe dependsOn, `| paralel` sırasız; işaretsiz olan uyarı alır
        d = self.doldur()
        d[f"- {faz.YOK}: Node yolu kapanır. {{c3}}"] = (
            "  - Node yolu kapanır. | dosyalar: node.js {c3}\n"
            "  - Ağ geçidi kapanır. | dosyalar: ag.py | sonra\n"
            "  - Kayıt temizlenir. | dosyalar: kayit.py | paralel\n"
            "  - Günlük yazılır. | dosyalar: gunluk.py"
        )
        self.taslak_yaz(d)
        oz = faz.uygula(self.ayar, self.kok / "taslak.md")
        self.assertEqual(oz["uyari"], ["Günlük yazılır.: kardeş sırası yok (`| sonra` ya da `| paralel`)"])
        h = self.harita()
        _, node, ag, kayit, gunluk, _ = (h.madde(i) for i in oz["eklenen"])
        self.assertEqual(ag.bagimli, [node.id], "sonra: önceki kardeşi bekler")
        self.assertEqual((kayit.bagimli, gunluk.bagimli), ([], []))
        self.assertEqual(kayit.baslik, "Kayıt temizlenir.")


if __name__ == "__main__":
    unittest.main()
