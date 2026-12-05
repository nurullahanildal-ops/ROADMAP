from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi.dogrula import dogrula

NOT = """---
tur: alan
kod: UI-MAK
kategori: "[[UI-UX]]"
---
# Makine

- [ ] **1** uzak iş [id:: ui-mak-1] ^ui-mak-1
  - efor:: dusuk
  - sade:: uzak makinede yapılan iş
  - makine:: desktop, laptop
  - gerek:: gpu
"""


class MakineGerekAlaniTesti(KasaTesti):
    """EKO-KSF-8: uzak yuva `makine::` ve `gerek::` okur; dogrula bunlara 'bilinmeyen alan' dememeli."""

    def test_makine_ve_gerek_bilinen_alan(self) -> None:
        self.not_yaz("alanlar/UI-UX/Makine.md", NOT)
        mesajlar = [b.mesaj for b in dogrula(self.ayar)]
        self.assertNotIn("bilinmeyen alan: makine", mesajlar)
        self.assertNotIn("bilinmeyen alan: gerek", mesajlar)


if __name__ == "__main__":
    unittest.main()
