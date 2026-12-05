"""Kasa temizliği (YAY-HER-2e, F-0004): örnek kasada kararlar, dersler, fikirler, Sözlük, devir ve
olay günlüğü belli bir projenin adını taşımaz; motor günlüğü yine okur."""

import tempfile
import unittest
from pathlib import Path

from tests.canli import jsonl_oku
from yolharitasi import ayar as ayar_mod
from yolharitasi import gizlilik, olay
from yolharitasi.dosya import gecici_sil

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
        kamu = gizlilik.kamu_kimligi(KOK)  # yazar adı istisnası (gizlilik.yazar_kararlari)
        for p in _dosyalar():
            if p.parent.name == "_durum" and not p.is_file():
                continue  # izlenmeyen durum dosyaları: yeni iş ağacında / klonda yoktur
            self.assertTrue(gizlilik.serbest_mi(p.name, YASAK, kamu), f"dosya adı: {p.name}")  # MOT-KOS-54
            self.assertTrue(gizlilik.serbest_mi(p.read_text(encoding="utf-8"), YASAK, kamu), f"içerik: {p.name}")

    def test_olay_gunlugu_okunur(self) -> None:
        # Tek anlık görüntü: koşu sırasında başka yh süreci satır ekleyebilir (MOT-CEK-7).
        gunluk = ayar_mod.yukle(KOK).durum_dizini / olay.GUNLUK
        if not gunluk.is_file():
            self.skipTest("olay günlüğü izlenmiyor: yeni iş ağacında / klonda yok")
        metin = gunluk.read_text(encoding="utf-8")
        ham = jsonl_oku(metin)  # bozuk tam satır varsa burada düşer; yazılmakta olan yarım son satır atlanır
        d = Path(tempfile.mkdtemp(prefix="yh-olay-"))
        try:
            (d / olay.GUNLUK).write_text(metin[: metin.rfind("\n") + 1], encoding="utf-8", newline="\n")
            self.assertEqual(len(olay.oku(d)), len(ham))
        finally:
            gecici_sil(d)

    def test_hafiza_baglari_cozulur(self) -> None:
        indeks = (KASA / "hafiza" / "00_INDEX.md").read_text(encoding="utf-8")
        adlar = {p.stem for p in (KASA / "hafiza").glob("*.md")}
        for satir in indeks.splitlines():
            if satir.startswith("- [["):
                hedef = satir[4 : satir.index("]]")]
                self.assertTrue(any(a.startswith(hedef[:30]) for a in adlar), hedef)


if __name__ == "__main__":
    unittest.main()
