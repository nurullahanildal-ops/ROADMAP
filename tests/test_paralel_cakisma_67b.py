"""MOT-KOS-67b: dosya bilgisi varsa aynı alan serbest, bilgisiz madde herkesle çakışır, ortak dosya sayılmaz, paralel:: hayir."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import ikinci, islem, sahiplik


class ParalelCakismaTesti(KasaTesti):
    def ekle(self, alan: str, **alanlar: str) -> str:
        return islem.ekle(self.ayar, alan, "Deneme işi", alanlar=dict(alanlar))

    def cak(self, a: str, b: str, ortak: list[str] | None = None) -> str | None:
        h = self.harita()
        return sahiplik.cakisma(h.madde(a), h.madde(b), ortak, paralel=True)

    def test_ayni_alan_dosyalar_ayriksa_serbest(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("BE-SES", dosyalar="motor/b.py")
        self.assertIsNone(self.cak(a, b))

    def test_ayni_alan_ortak_dosyada_cakisir(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py, motor/x.py")
        b = self.ekle("BE-SES", dosyalar="motor/x.py")
        self.assertIn("aynı dosya", self.cak(a, b) or "")

    def test_bilgisiz_madde_herkesle_cakisir(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("UI-AJN")  # farklı alan, dosya bilgisi yok
        self.assertIn("dosya bilgisi yok", self.cak(a, b) or "")

    def test_ortak_liste_cakisma_saymaz(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py, yol-haritasi/SIMDI.md")
        b = self.ekle("UI-AJN", dosyalar="motor/b.py, yol-haritasi/SIMDI.md")
        self.assertIn("aynı dosya", self.cak(a, b) or "")
        self.assertIsNone(self.cak(a, b, ["yol-haritasi/SIMDI.md"]))

    def test_paralel_hayir_tek_kosar(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py", paralel="hayir")
        b = self.ekle("UI-AJN", dosyalar="motor/b.py")
        self.assertIn("paralel:: hayir", self.cak(a, b) or "")

    def paralel_ac(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[kos]\nparalel = 3\n", encoding="utf-8", newline="\n")

    def test_paralel_1_iken_eski_kural(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("BE-SES", dosyalar="motor/b.py")
        h = self.harita()
        self.assertFalse(sahiplik.paralel_acik(self.ayar))
        self.assertIn("aynı alan", sahiplik.cakisma(h.madde(a), h.madde(b)) or "")

    def test_ikinci_denetim_ayni_kurali_kullanir(self) -> None:
        self.paralel_ac()
        self.assertTrue(sahiplik.paralel_acik(self.ayar))
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("BE-SES", dosyalar="motor/b.py")
        islem.basla(self.ayar, a, oturum="A")
        self.assertEqual(ikinci.denetle(self.harita(), b, self.ayar)["uyari"], [])
        c = self.ekle("BE-SES")  # bilgisiz
        self.assertTrue(ikinci.denetle(self.harita(), c, self.ayar)["uyari"])
