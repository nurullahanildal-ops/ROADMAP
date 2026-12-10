"""EKO-KSF-44: bitmiş faza eklenen iş sonraki sıralı fazı yeniden kilitlemez, çalışılan faza yazılır."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, sira


class YenidenKilitTesti(KasaTesti):
    def kur_fazlar(self) -> tuple[str, str]:
        islem.kilometre_ac(self.ayar, "Faz A", "ilk", "biter", sira=1, kapi="sirali")
        islem.kilometre_ac(self.ayar, "Faz B", "ikinci", "biter", sira=2, kapi="sirali")
        kat = self.ayar.kategoriler[0].kod
        for kod, ad in ((f"{kat}-ILK", "Faz A"), (f"{kat}-SON", "Faz B")):
            islem.alan_ac(self.ayar, kod, f"{ad} işleri", kat, kilometre=ad)
        return f"{kat}-ILK", f"{kat}-SON"

    def bitir(self, kimlik: str) -> None:
        islem._kutu(self.ayar, kimlik, "x")

    def test_bitmis_faza_eklenen_calisilan_faza_gider(self) -> None:
        ilk, son = self.kur_fazlar()
        a = islem.ekle(self.ayar, ilk, "ilk iş")
        b = islem.ekle(self.ayar, son, "ikinci iş")
        self.bitir(a)
        yeni = islem.ekle(self.ayar, ilk, "sonradan bulunan iş")
        h = self.harita()
        self.assertEqual(h.kilometre(h.madde(yeni)), "Faz B")
        self.assertIsNone(sira.faz_kapisi(h, h.madde(b)))
        self.assertIsNone(sira.faz_kapisi(h, h.madde(yeni)))

    def test_acik_faza_eklenen_yerinde_kalir(self) -> None:
        ilk, son = self.kur_fazlar()
        islem.ekle(self.ayar, ilk, "ilk iş")
        islem.ekle(self.ayar, son, "ikinci iş")
        yeni = islem.ekle(self.ayar, ilk, "aynı faza iş")
        h = self.harita()
        self.assertEqual(h.kilometre(h.madde(yeni)), "Faz A")
        self.assertIsNone(h.madde(yeni).deger("kilometre"))

    def test_sonraki_fazda_is_yoksa_tasinmaz(self) -> None:
        ilk, _ = self.kur_fazlar()
        self.bitir(islem.ekle(self.ayar, ilk, "ilk iş"))
        yeni = islem.ekle(self.ayar, ilk, "sonradan bulunan iş")
        h = self.harita()
        self.assertEqual(h.kilometre(h.madde(yeni)), "Faz A")


if __name__ == "__main__":
    unittest.main()
