"""EKO-CKR-11a: şirket haritası iskeleti."""

from __future__ import annotations

import dataclasses
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))

from yolharitasi import dogrula, kurulum
from yolharitasi.ayar import yukle
from yolharitasi.bicim import not_yaz
from yolharitasi.eko import sirket
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata


def _alan(kok: Path, kod: str, basliklar: list[str]) -> Path:
    ayar = yukle(kok)
    yol = ayar.harita / "alanlar" / f"{kod}.md"
    satirlar = ["---", "tur: alan", f"kod: {kod}", "---", f"# {kod}", ""]
    for i, b in enumerate(basliklar, 1):
        k = f"{kod.lower()}-{i}"
        satirlar.append(f"- [ ] **{i}** {b} [id:: {k}] ^{k}")
    not_yaz(yol, satirlar)
    return yol


class SirketHaritasi(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.depo = Path(tmp.name).resolve()
        sirket.ac(self.depo)
        self.kok = sirket.dizin(self.depo)
        self.not_yolu = _alan(self.kok, "SR-IS", ["Üst iş", "Öteki üst iş"])
        self.proje = self.depo / "projeler" / "demo"
        self.proje.mkdir()
        kurulum.init(self.proje, ad="demo", kod="DM", sablon="yazilim")
        self.proje_notu = _alan(self.proje, "DM-IS", ["Gizli alt başlık", "İkinci"])
        self.ayar = yukle(self.kok)

    def _baglar(self) -> sirket.Baglar:
        return sirket.baglar(Harita.yukle(self.ayar))

    def test_harita_projeler_sirket_altinda_acilir(self) -> None:
        self.assertEqual(self.kok, self.depo / "projeler" / "sirket")
        self.assertEqual(self.ayar.ad, "sirket")
        self.assertTrue((self.ayar.harita / "alanlar").is_dir())

    def test_yeniden_acmak_var_olani_bozmaz(self) -> None:
        once = self.not_yolu.read_bytes()
        self.assertEqual(sirket.ac(self.depo), [])
        self.assertEqual(self.not_yolu.read_bytes(), once)

    def test_olmayan_depo_hata(self) -> None:
        with self.assertRaises(YhHata):
            sirket.ac(self.depo / "yok")

    def test_ust_is_birden_cok_alt_ise_baglanir_kopya_yok(self) -> None:
        proje_once = self.proje_notu.read_bytes()
        self.assertTrue(sirket.bagla(self.ayar, "SR-IS-1", "demo:DM-IS-1"))
        self.assertTrue(sirket.bagla(self.ayar, "SR-IS-1", "demo:dm-is-2"))
        metin = self.not_yolu.read_text(encoding="utf-8")
        self.assertIn("- alt:: demo:DM-IS-1", metin)
        self.assertIn("- alt:: demo:DM-IS-2", metin)
        self.assertNotIn("Gizli alt başlık", metin)
        self.assertEqual(self.proje_notu.read_bytes(), proje_once)
        b = self._baglar()
        self.assertEqual(b.hatalar, ())
        self.assertEqual([a.kimlik for a in b.altlar("SR-IS-1")], ["dm-is-1", "dm-is-2"])
        self.assertEqual(b.altlar("SR-IS-2"), ())

    def test_alt_satiri_bilinmeyen_alan_uyarisi_vermez(self) -> None:
        sirket.bagla(self.ayar, "SR-IS-1", "demo:DM-IS-1")
        bulgular = dogrula.dogrula(self.ayar)
        self.assertEqual([b for b in bulgular if "bilinmeyen alan" in str(b)], [])

    def test_ayni_bag_iki_kez_yazilmaz(self) -> None:
        sirket.bagla(self.ayar, "SR-IS-1", "demo:DM-IS-1")
        once = self.not_yolu.read_bytes()
        self.assertFalse(sirket.bagla(self.ayar, "SR-IS-1", "demo:dm-is-1"))
        self.assertEqual(self.not_yolu.read_bytes(), once)

    def test_olmayan_hedef_yazilmaz(self) -> None:
        once = self.not_yolu.read_bytes()
        for bag in ("yok:DM-IS-1", "demo:DM-IS-9", "demo", "../demo:DM-IS-1", "..:DM-IS-1", "sirket:SR-IS-2"):
            with self.subTest(bag=bag), self.assertRaises(YhHata):
                sirket.bagla(self.ayar, "SR-IS-1", bag)
        self.assertEqual(self.not_yolu.read_bytes(), once)

    def test_bozuk_bag_yalniz_kendini_dusurur(self) -> None:
        metin = self.not_yolu.read_text(encoding="utf-8")
        metin = metin.replace("^sr-is-1\n", "^sr-is-1\n  - alt:: demo:DM-IS-1, yok:XX-1\n  - alt:: bozuk\n")
        self.not_yolu.write_text(metin, encoding="utf-8", newline="\n")
        b = self._baglar()
        self.assertEqual([a.metin() for a in b.altlar("sr-is-1")], ["demo:DM-IS-1"])
        self.assertEqual(len(b.hatalar), 2)

    def _kutu(self, kimlik: str, kutu: str) -> None:
        metin = self.proje_notu.read_text(encoding="utf-8")
        satir = next(x for x in metin.splitlines() if x.endswith(f"^{kimlik}"))
        metin = metin.replace(satir, satir.replace("- [ ]", f"- [{kutu}]"))
        self.proje_notu.write_text(metin, encoding="utf-8", newline="\n")

    def _ilerleme(self, ust: str = "SR-IS-1") -> sirket.Ilerleme:
        return sirket.ilerleme(Harita.yukle(self.ayar), ust)

    def test_ilerleme_alt_haritadan_canli_hesaplanir_kopya_yok(self) -> None:
        sirket.bagla(self.ayar, "SR-IS-1", "demo:DM-IS-1")
        sirket.bagla(self.ayar, "SR-IS-1", "demo:DM-IS-2")
        once = self.not_yolu.read_bytes()
        self.assertEqual(self._ilerleme(), sirket.Ilerleme(0, 2))
        self._kutu("dm-is-1", "x")
        self.assertEqual(self._ilerleme(), sirket.Ilerleme(1, 2))
        self.assertEqual(self._ilerleme().yuzde, 50)
        self._kutu("dm-is-2", "-")
        self.assertEqual(self._ilerleme(), sirket.Ilerleme(1, 1))
        self.assertEqual(self.not_yolu.read_bytes(), once)

    def test_ilerleme_yapraklari_bir_kez_sayar(self) -> None:
        metin = self.proje_notu.read_text(encoding="utf-8")
        metin = metin.replace(
            "^dm-is-1\n",
            "^dm-is-1\n  - [x] **1a** A [id:: dm-is-1a] ^dm-is-1a\n  - [ ] **1b** B [id:: dm-is-1b] ^dm-is-1b\n",
        )
        self.proje_notu.write_text(metin, encoding="utf-8", newline="\n")
        sirket.bagla(self.ayar, "SR-IS-1", "demo:DM-IS-1")
        sirket.bagla(self.ayar, "SR-IS-1", "demo:DM-IS-1a")
        self.assertEqual(self._ilerleme(), sirket.Ilerleme(1, 2))

    def test_ilerleme_bagsiz_ve_bozuk_bag(self) -> None:
        self.assertEqual(self._ilerleme("SR-IS-2"), sirket.Ilerleme())
        self.assertEqual(self._ilerleme("SR-IS-2").yuzde, 0)
        metin = self.not_yolu.read_text(encoding="utf-8")
        metin = metin.replace("^sr-is-1\n", "^sr-is-1\n  - alt:: demo:DM-IS-1, yok:XX-1\n")
        self.not_yolu.write_text(metin, encoding="utf-8", newline="\n")
        i = self._ilerleme()
        self.assertEqual((i.biten, i.toplam, len(i.hatalar)), (0, 1, 1))

    def test_salt_okuma_yazmaz(self) -> None:
        with self.assertRaises(YhHata):
            sirket.bagla(dataclasses.replace(self.ayar, salt_okuma=True), "SR-IS-1", "demo:DM-IS-1")


if __name__ == "__main__":
    unittest.main()
