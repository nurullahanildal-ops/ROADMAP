"""Alt-dal (atomik teslimat paketi) kilit modu testleri (`[kos] yurutme_kipi = "alt_dal"`)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi import ayar as ayar_mod
from yolharitasi import islem, sira
from yolharitasi.harita import Harita


def _proje_kur(kok: Path, kip: str = "alt_dal") -> ayar_mod.Ayar:
    (kok / ".yolharitasi.toml").write_text(
        f"""bicim = 1

[proje]
ad = "Deneme"
kod = "DN"
harita = "yol-haritasi"

[kos]
yurutme_kipi = "{kip}"
""",
        encoding="utf-8",
    )
    yh = kok / "yol-haritasi"
    (yh / "alanlar").mkdir(parents=True)
    (yh / "kategoriler").mkdir(parents=True)
    (yh / "kilometre").mkdir(parents=True)
    (yh / "_durum").mkdir(parents=True)
    (yh / "kategoriler" / "GEN.md").write_text("---\nkod: GEN\nad: Genel\n---\n", encoding="utf-8")
    (yh / "alanlar" / "A1.md").write_text(
        """---
kod: GEN-A1
kategori: GEN
---
# Alt Dal A1

- [ ] **1** Paket A [id:: gen-a1-1] ^gen-a1-1
  - teslimat_kapisi:: py -3 -m unittest -q
  - [x] **1a** Ilk adim [id:: gen-a1-1a] ^gen-a1-1a
  - [ ] **1b** Ikinci adim [id:: gen-a1-1b] ^gen-a1-1b
  - [ ] **1c** Ucuncu adim [id:: gen-a1-1c] ^gen-a1-1c
""",
        encoding="utf-8",
    )
    (yh / "alanlar" / "B1.md").write_text(
        """---
kod: GEN-B1
kategori: GEN
---
# Alt Dal B1

- [ ] **1** Paket B [id:: gen-b1-1] ^gen-b1-1
  - [ ] **1a** Araya giren P1 [id:: gen-b1-1a] ^gen-b1-1a
    - oncelik:: P1
  - [ ] **1b** Diger adim [id:: gen-b1-1b] ^gen-b1-1b
""",
        encoding="utf-8",
    )
    return ayar_mod.yukle(kok)


class AltDalSiraTesti(unittest.TestCase):
    def test_alt_dal_kilidi_araya_giren_p1_ve_istegi_bekletir(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            ay = _proje_kur(kok, kip="alt_dal")
            # B1-1a icin istek_madde olayi ekle -> normalde one gecerdi
            islem._olay(ay, "istek_madde", madde="gen-b1-1a")
            h = Harita.yukle(ay)
            self.assertEqual(sira.yurutme_kipi(h), "alt_dal")
            self.assertEqual(sira.aktif_alt_dal(h), "gen-a1-1")
            sirali = sira.sirala(h)
            self.assertEqual(sirali[0].id, "gen-a1-1b")
            self.assertEqual(sirali[1].id, "gen-a1-1c")
            self.assertEqual(sirali[2].id, "gen-b1-1a")

            oz = sira.alt_dal_ozet(h)
            a_oz = next(x for x in oz if x["anahtar"] == "gen-a1-1")
            self.assertTrue(a_oz["aktif"])
            self.assertEqual((a_oz["bitti"], a_oz["toplam"]), (1, 3))
            self.assertIn("unittest", a_oz["teslimat_kapisi"])

    def test_p0_bloker_aktif_alt_dali_oncelikler_ve_bitince_b1_gecer(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            ay = _proje_kur(kok, kip="alt_dal")
            b1_yol = kok / "yol-haritasi" / "alanlar" / "B1.md"
            a1_yol = kok / "yol-haritasi" / "alanlar" / "A1.md"
            # B1-1a P0 olsa bile A1'i engellemiyorsa A1 bitmeden araya girmez
            b1_yol.write_text(
                b1_yol.read_text(encoding="utf-8").replace("oncelik:: P1", "oncelik:: P0"),
                encoding="utf-8",
            )
            h = Harita.yukle(ay)
            self.assertEqual(sira.sirala(h)[0].id, "gen-a1-1b")

            # A1 icindeki son adimlar kapaninca sira temiz sekilde B1'e gecer
            a1_yol.write_text(
                a1_yol.read_text(encoding="utf-8")
                .replace("[ ] **1b**", "[x] **1b**")
                .replace("[ ] **1c**", "[x] **1c**"),
                encoding="utf-8",
            )
            h2 = Harita.yukle(ay)
            self.assertIsNone(sira.aktif_alt_dal(h2))
            self.assertEqual(sira.sirala(h2)[0].id, "gen-b1-1a")

    def test_varsayilan_madde_kipi_degismez(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            ay = _proje_kur(kok, kip="madde")
            h = Harita.yukle(ay)
            self.assertEqual(sira.yurutme_kipi(h), "madde")
            # madde kipinde P1 one gecer
            self.assertEqual(sira.sirala(h)[0].id, "gen-b1-1a")


if __name__ == "__main__":
    unittest.main()
