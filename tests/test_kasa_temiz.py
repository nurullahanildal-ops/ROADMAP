"""Kasa temizliği (YAY-HER-2e, F-0004): örnek kasada kararlar, dersler, fikirler, Sözlük, devir ve
olay günlüğü belli bir projenin adını taşımaz; motor günlüğü yine okur."""

import json
import unittest
from pathlib import Path

from yolharitasi import ayar as ayar_mod
from yolharitasi import olay

KOK = Path(__file__).resolve().parent.parent
KASA = KOK / "yol-haritasi"
YASAK = "va" + "rez"  # bu dosyanın kendisi bekçiye takılmasın


def _dosyalar() -> list[Path]:
    liste: list[Path] = []
    for alt in ("kararlar", "hafiza", "fikirler"):
        liste += sorted((KASA / alt).glob("*.md"))
    liste += [KASA / "Sözlük.md", KASA / "_durum" / "devir.md", KASA / "_durum" / "olaylar.jsonl"]
    return liste


class KasaTemizTesti(unittest.TestCase):
    def test_ad_yok(self) -> None:
        for p in _dosyalar():
            self.assertNotIn(YASAK, p.name.lower(), f"dosya adı: {p.name}")
            self.assertNotIn(YASAK, p.read_text(encoding="utf-8").lower(), f"içerik: {p.name}")

    def test_olay_gunlugu_okunur(self) -> None:
        ham = (KASA / "_durum" / "olaylar.jsonl").read_text(encoding="utf-8").splitlines()
        for satir in ham:
            json.loads(satir)  # bozuk satır varsa burada düşer
        ayar = ayar_mod.yukle(KOK)
        kayitlar = olay.oku(ayar.durum_dizini)
        self.assertEqual(len(kayitlar), len([s for s in ham if s.strip()]))

    def test_hafiza_baglari_cozulur(self) -> None:
        indeks = (KASA / "hafiza" / "00_INDEX.md").read_text(encoding="utf-8")
        adlar = {p.stem for p in (KASA / "hafiza").glob("*.md")}
        for satir in indeks.splitlines():
            if satir.startswith("- [["):
                hedef = satir[4 : satir.index("]]")]
                self.assertTrue(any(a.startswith(hedef[:30]) for a in adlar), hedef)


if __name__ == "__main__":
    unittest.main()
