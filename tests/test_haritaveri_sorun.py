"""MOT-HRT-1b: harita veri dosyası `sorunlar` bölümü (sorunlar, dersler, reddedilen kanıtlar)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import bilgi, gorunum, haritaveri, islem, olay
from yolharitasi.hata import YhHata


class SorunPanoTesti(KasaTesti):
    def sorunlar(self) -> dict:  # type: ignore[type-arg]
        return haritaveri.veri(self.ayar, self.harita())["sorunlar"]  # type: ignore[no-any-return]

    def test_bos(self) -> None:
        s = self.sorunlar()
        self.assertEqual((s["acik"], s["kapanan"], s["dersler"], s["reddedilen"]), ([], [], [], []))

    def test_acik_sorun_ve_engellenen_madde(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "Ses kesiliyor", "engel", cozum="yeni")
        s = self.sorunlar()
        self.assertEqual(len(s["acik"]), 1)
        a = s["acik"][0]
        self.assertEqual((a["id"], a["tur"], a["durum"], a["madde"]["kod"]), ("S-0001", "engel", "acik", "BE-SES-2"))
        self.assertIn("BE-SES-2", s["engellenen"])
        self.assertEqual(s["kapanan"], [])

    def test_kapanan_sorun_engellemez(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "Ses kesiliyor", "engel", cozum="yeni")
        y = next((self.kok / "yol-haritasi" / "sorunlar").glob("S-0001*.md"))
        y.write_text(y.read_text(encoding="utf-8").replace("durum: acik", "durum: kapali"), encoding="utf-8", newline="\n")
        s = self.sorunlar()
        self.assertEqual((s["acik"], len(s["kapanan"]), s["engellenen"]), ([], 1, []))

    def test_ders_belirti_sebep_cozum(self) -> None:
        ayar = self.ayar
        ayar.ham.setdefault("baglayicilar", {})["hafiza"] = "yol-haritasi/hafiza"
        (self.kok / "yol-haritasi" / "hafiza").mkdir()
        bilgi.ders_yaz(ayar, "Kilit takıldı", "komut asılı", "eski kilit", "kilidi sil", "test")
        s = haritaveri.veri(ayar, self.harita())["sorunlar"]
        self.assertEqual(s["ders_sayi"], 1)
        d = s["dersler"][0]
        self.assertEqual(
            (d["baslik"], d["belirti"], d["sebep"], d["cozum"]),
            ("Kilit takıldı", "komut asılı", "eski kilit", "kilidi sil"),
        )

    def test_reddedilen_kanit(self) -> None:
        with self.assertRaises(YhHata):
            islem.bitti(self.ayar, "be-ses-2", "")
        s = self.sorunlar()
        self.assertEqual(s["reddedilen_sayi"], len(s["reddedilen"]))
        if s["reddedilen"]:
            self.assertEqual(s["reddedilen"][0]["madde"]["kod"], "BE-SES-2")

    def test_reddedilen_olaydan(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "bitti_reddi", id="be-ses-2", neden="kanıt dosyası yok")
        s = self.sorunlar()
        self.assertEqual(s["reddedilen_sayi"], 1)
        r = s["reddedilen"][0]
        self.assertEqual((r["madde"]["kod"], r["neden"]), ("BE-SES-2", "kanıt dosyası yok"))

    def test_uret_dosyaya_yazar(self) -> None:
        import json

        gorunum.uret(self.ayar)
        v = json.loads(haritaveri.yol(self.ayar).read_text(encoding="utf-8"))
        self.assertIn("sorunlar", v)
