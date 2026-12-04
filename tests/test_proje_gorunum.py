"""Çok proje: sürücü haritasında salt okunur Motorlar bölümü (MOT-PRJ-3a)."""

from __future__ import annotations

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import gorunum, haritaveri, islem
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita


class MotorlarGorunumTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.motor = ornek.kur(self._gecici / "modelleyici")
        (self._gecici / "yalin").mkdir()

    def _motor_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n" + metin, encoding="utf-8", newline="\n")

    def _iki_motor(self) -> None:
        self._motor_ekle(
            '[[motor]]\nad = "Modelleyici"\nkok = "../modelleyici"\n\n[[motor]]\nad = "Yalın"\nkok = "../yalin"\n'
        )

    def _roadmap(self) -> str:
        return (self.ayar.harita / "Roadmap.md").read_text(encoding="utf-8")

    def test_motor_yoksa_blok_yazilmaz(self) -> None:
        gorunum.uret(self.ayar)
        self.assertNotIn("yh:motorlar", self._roadmap())
        self.assertEqual(haritaveri.veri(self.ayar, Harita.yukle(self.ayar))["motorlar"], [])

    def test_roadmap_motor_satiri_ve_baglanti(self) -> None:
        self._iki_motor()
        islem.basla(yukle(self.motor), "be-ses-2")
        motor_dosyalar = {p: p.read_bytes() for p in self.motor.rglob("*") if p.is_file() and ".git" not in p.parts}
        gorunum.uret(self.ayar)
        r = self._roadmap()
        self.assertIn("<!-- yh:roadmap -->", r, "sürücünün kendi bloğu yerinde")
        self.assertIn("<!-- yh:motorlar -->", r)
        satir = next(s for s in r.splitlines() if s.startswith("- **Modelleyici**"))
        self.assertIn("%", satir)
        self.assertIn("yarım BE-SES-2", satir)
        self.assertIn("sıradaki BE-SES-2", satir)
        self.assertIn("soru", satir)
        self.assertIn("[harita](<file:", satir)
        self.assertIn("Roadmap.md>)", satir)
        self.assertIn("- **Yalın** · yh kurulu değil", r)
        self.assertNotIn("[[", satir, "kopya madde / iç bağlantı yok")
        sonra = {p: p.read_bytes() for p in self.motor.rglob("*") if p.is_file() and ".git" not in p.parts}
        self.assertEqual(motor_dosyalar, sonra, "motora yazılmaz")

    def test_ikinci_uretim_blogu_tekrarlamaz_kisi_notu_kalir(self) -> None:
        self._iki_motor()
        gorunum.uret(self.ayar)
        yol = self.ayar.harita / "Roadmap.md"
        yol.write_text(self._roadmap() + "\nKişinin notu\n", encoding="utf-8", newline="\n")
        gorunum.uret(self.ayar)
        r = self._roadmap()
        self.assertEqual(r.count("<!-- yh:motorlar -->"), 1)
        self.assertIn("Kişinin notu", r)

    def test_motor_kaldirilinca_blok_bosalir(self) -> None:
        self._iki_motor()
        gorunum.uret(self.ayar)
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8").split("[[motor]]")[0], encoding="utf-8", newline="\n")
        gorunum.uret(self.ayar)
        r = self._roadmap()
        self.assertIn("Motor yok", r)
        self.assertNotIn("Modelleyici", r)

    def test_harita_verisi_motorlar(self) -> None:
        self._iki_motor()
        ds = {d["ad"]: d for d in haritaveri.veri(self.ayar, Harita.yukle(self.ayar))["motorlar"]}
        m = ds["Modelleyici"]
        self.assertTrue(m["kurulu"])
        self.assertTrue(m["harita"].endswith("Roadmap.md"))
        for ad in ("yuzde", "yarim", "imlec", "soru"):
            self.assertIn(ad, m)
        self.assertFalse(ds["Yalın"]["kurulu"])

    def test_bozuk_motor_ayari_haritayi_durdurmaz(self) -> None:
        self._motor_ekle('[[motor]]\nad = "Eksik"\n')
        gorunum.uret(self.ayar)
        self.assertIn("**motor ayarı** · ", self._roadmap())
        ds = haritaveri.veri(self.ayar, Harita.yukle(self.ayar))["motorlar"]
        self.assertFalse(ds[0]["kurulu"])
        self.assertIn("hata", ds[0])
