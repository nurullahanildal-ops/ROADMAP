"""Keşif amaç adayı (MOT-BAS-124): ayarda [proje] amac varken aday o cümledir."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi import amac

CUMLE = "Kişi yarım projede kaybolmuşken ona yol gösterir."


class AyarAmaciTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        # defterdeki alakasız "Amaç:" satırı ile README, ayardaki cümleyi geçmemeli
        (self.kok / "STATE.md").write_text("Amaç: Geçen haftaki render hatasını ayıklamak.\n", encoding="utf-8")
        (self.kok / "README.md").write_text("# X\n\nBambaşka bir tanıtım paragrafı burada durur.\n", encoding="utf-8")

    def _ayar(self, metin: str) -> None:
        (self.kok / ".yolharitasi.toml").write_text(metin, encoding="utf-8")

    def test_ayardaki_amac_ilk_aday(self) -> None:
        self._ayar(f'[proje]\nad = "x"\namac = "{CUMLE} Ardından ikinci cümle gelir."\n')
        a = amac.adaylar(self.kok, commit=[])[0]
        self.assertEqual(a.cumle, CUMLE)
        self.assertIn("ayar", a.kaynaklar)
        self.assertIn(f"**Amaç adayı (kişi doğrular):** {CUMLE} (ayar)", amac.kesif_satiri(self.kok))

    def test_cok_kaynakli_aday_ayari_gecemez(self) -> None:
        tekrar = "Geçen haftaki render hatasını ayıklamak."
        (self.kok / "README.md").write_text(f"# X\n\n{tekrar}\n", encoding="utf-8")
        (self.kok / "CLAUDE.md").write_text(f"# X\n\n{tekrar}\n", encoding="utf-8")
        self._ayar(f'[proje]\namac = "{CUMLE}"\n')
        self.assertEqual(amac.adaylar(self.kok, commit=[])[0].cumle, CUMLE)

    def test_amac_yoksa_ya_da_ayar_bozuksa_eski_davranis(self) -> None:
        for metin in ('[proje]\nad = "x"\n', "[proje\n"):
            self._ayar(metin)
            a = amac.adaylar(self.kok, commit=[])[0]
            self.assertNotIn("ayar", a.kaynaklar)
            self.assertIn("render", a.cumle)


if __name__ == "__main__":
    unittest.main()
