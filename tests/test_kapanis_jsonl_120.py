"""Kapanış kapısı .jsonl olay günlüğü alıntısını muaf tutar; öteki dosyalarda K-0202 engeli sürer (MOT-BAS-120a, K-0246)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import sorgu, sorgu_uygula


class KapanisJsonlTesti(KasaTesti):
    def bulgu_bagla(self, kimlik: str) -> None:
        sorgu.yaz(self.ayar, {"bulgular": [{"ozet": "x", "kanit": "x", "madde": kimlik}]})

    def test_jsonl_alintisi_engel_vermez(self) -> None:
        (self.kok / "olaylar.jsonl").write_text('{"a": 1}\n{"b": 2}\n', encoding="utf-8", newline="\n")
        iz = sorgu_uygula.alinti_izi(self.ayar, "olaylar.jsonl:2")
        self.assertTrue(iz)
        self.assertTrue(sorgu_uygula.alinti_duruyor(self.ayar, iz))
        self.bulgu_bagla("be-ses-2")
        self.assertEqual(sorgu_uygula.kapanis_engeli(self.ayar, "be-ses-2", iz), "")

    def test_buyuk_harf_jsonl_de_muaf(self) -> None:
        (self.kok / "OLAY.JSONL").write_text('{"a": 1}\n', encoding="utf-8", newline="\n")
        iz = sorgu_uygula.alinti_izi(self.ayar, "OLAY.JSONL:1")
        self.bulgu_bagla("be-ses-2")
        self.assertEqual(sorgu_uygula.kapanis_engeli(self.ayar, "be-ses-2", iz), "")

    def test_md_alintisi_engel_surer(self) -> None:
        (self.kok / "belge.md").write_text("baş\nBE-SES-2 denendi\n", encoding="utf-8", newline="\n")
        iz = sorgu_uygula.alinti_izi(self.ayar, "belge.md:2")
        self.bulgu_bagla("be-ses-2")
        engel = sorgu_uygula.kapanis_engeli(self.ayar, "be-ses-2", iz)
        self.assertIn("K-0202", engel)

    def test_json_alintisi_muaf_degil(self) -> None:
        (self.kok / "durum.json").write_text('{"a": 1}\n', encoding="utf-8", newline="\n")
        iz = sorgu_uygula.alinti_izi(self.ayar, "durum.json:1")
        self.bulgu_bagla("be-ses-2")
        self.assertIn("K-0202", sorgu_uygula.kapanis_engeli(self.ayar, "be-ses-2", iz))
