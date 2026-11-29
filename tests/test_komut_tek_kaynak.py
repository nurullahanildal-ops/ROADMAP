"""MOT-HRT-27c: README, TASARIM tablosu ve "Buradan başla" kartı komut kaynağından gelir; her komut haritada."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "motor"))

from yolharitasi import komutlar  # noqa: E402


def blok(yol: Path) -> str:
    m = yol.read_text(encoding="utf-8")
    a, b = m.index(komutlar.IS_BAS), m.index(komutlar.IS_SON)
    return m[a + len(komutlar.IS_BAS):b].strip()


class TekKaynakTest(unittest.TestCase):
    def test_readme_ve_tasarim_tablosu_kaynakla_ayni(self) -> None:
        beklenen = komutlar.md_tablo()
        self.assertEqual(blok(KOK / "README.md"), beklenen)
        self.assertEqual(blok(KOK / "docs" / "TASARIM.md"), beklenen)

    def test_her_komut_dosyasi_tabloda_ve_haritada(self) -> None:
        veri = komutlar.komutlar()
        haritada = {k["ad"] for k in veri["liste"]}
        tabloda = {c for c, _ in komutlar.kisa_satirlar()}
        for yol in (KOK / "commands").glob("*.md"):
            ad = "/" + yol.stem
            self.assertIn(ad, haritada, ad)
            self.assertIn(ad, tabloda, ad)
            self.assertIn(f"`{ad}`", blok(KOK / "README.md"))
            self.assertIn(f"`{ad}`", blok(KOK / "docs" / "TASARIM.md"))

    def test_basla_karti_veriden_gelir(self) -> None:
        veri = komutlar.komutlar()
        self.assertEqual([b["komut"] for b in veri["basla"]], [c for c, _ in komutlar.BASLA])
        js = (KOK / "harita" / "kokpit.js").read_text(encoding="utf-8")
        self.assertIn("komutlar || {}).basla", js)

    def test_basla_komutlari_gercek(self) -> None:
        for c, _ in komutlar.BASLA:
            if c.startswith("/"):
                ad = c[1:]
                var = (KOK / "commands" / f"{ad}.md").is_file() or (KOK / "skills" / ad).is_dir()
                self.assertTrue(var, c)


if __name__ == "__main__":
    unittest.main()
