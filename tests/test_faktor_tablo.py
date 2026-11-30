"""MOT-BAS-40a: faktör tablosu (mimari, teknoloji, backend, uiux) ve ortak bölüm başlıkları şablondan gelir."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import faktor
from yolharitasi.ayar import sablon_oku
from yolharitasi.hata import YhHata

BOLUM = ["Bağlam", "Seçenekler", "Karar", "Yapı", "Riskler", "Açık sorular"]


class FaktorTabloTesti(KasaTesti):
    def ayar_ekle(self, ust: str = "", son: str = "") -> None:
        t = self.kok / ".yolharitasi.toml"
        metin = t.read_text(encoding="utf-8").replace("bicim = 1\n", f"bicim = 1\n{ust}", 1)
        t.write_text(metin + son, encoding="utf-8", newline="\n")

    def test_iki_sablonda_dort_faktor_ve_ortak_bolum(self) -> None:
        for ad in ("yazilim", "donanim-3b"):
            sab = sablon_oku(ad)
            self.assertEqual([f["kod"] for f in sab["faktor"]], ["mimari", "teknoloji", "backend", "uiux"], ad)
            self.assertTrue(all(f.get("baslik") and f.get("sade") for f in sab["faktor"]), ad)
            self.assertEqual(sab["faktor_bolum"], BOLUM, ad)
            self.assertNotIn("faktor_bolum", sab["son_madde"][-1], f"{ad}: üst düzey anahtar son tabloya düşmemeli")

    def test_tanimlar_sablondan(self) -> None:
        t = faktor.tanimlar(self.ayar)
        self.assertEqual(faktor.kodlar(self.ayar), faktor.FAKTORLER)
        self.assertEqual(t[3].baslik, "UI/UX düzeni")
        self.assertTrue(all(x.bolumler == tuple(BOLUM) for x in t), "her plan aynı bölümlerle başlar")
        self.assertIsNone(faktor.tanim(self.ayar, "yok"))

    def test_iskelet_bos_bolumler_kaynak_olmaz(self) -> None:
        govde = faktor.iskelet(self.ayar, "mimari")
        self.assertTrue(govde.startswith("# Mimari planı\n"))
        self.assertEqual([s[3:] for s in govde.splitlines() if s.startswith("## ")], BOLUM)
        yol = faktor.plan_yolu(self.ayar, "mimari")
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(f"---\ntur: plan\nfaktor: mimari\n---\n{govde}", encoding="utf-8", newline="\n")
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "taslak")
        self.assertEqual(faktor.bolumler(self.ayar, "mimari"), [], "doldurulmamış bölüm kaynak olmaz")
        with self.assertRaises(YhHata):
            faktor.iskelet(self.ayar, "pazarlama")

    def test_proje_tablosu_sablonun_yerine_gecer(self) -> None:
        self.ayar_ekle(
            ust='faktor_bolum = ["Bağlam", "Karar"]\n',
            son='\n[[faktor]]\nkod = "veri"\nbaslik = "Veri planı"\n',
        )
        self.assertEqual(faktor.kodlar(self.ayar), ("veri",))
        self.assertEqual(faktor.iskelet(self.ayar, "veri").count("## "), 2)
        yol = faktor.plan_yolu(self.ayar, "mimari")
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text("# x\n\n## Karar\n\nA.\n", encoding="utf-8", newline="\n")
        self.assertEqual(faktor.planlar(self.ayar), {}, "tabloda olmayan faktör planı sayılmaz")
        self.assertEqual(faktor.bul(self.ayar, "planlar/mimari", "Karar"), (None, "yok"))

    def test_bozuk_tablo_hata_verir(self) -> None:
        for son in ('\n[[faktor]]\nkod = "Mimari Plan"\nbaslik = "x"\n', '\n[[faktor]]\nkod = "a"\n'):
            with self.subTest(son=son):
                t = self.kok / ".yolharitasi.toml"
                eski = t.read_text(encoding="utf-8")
                self.ayar_ekle(son=son)
                with self.assertRaises(YhHata):
                    faktor.tanimlar(self.ayar)
                t.write_text(eski, encoding="utf-8", newline="\n")
        self.ayar_ekle(ust='faktor_bolum = ["Karar", "karar"]\n')
        with self.assertRaises(YhHata):
            faktor.tanimlar(self.ayar)
