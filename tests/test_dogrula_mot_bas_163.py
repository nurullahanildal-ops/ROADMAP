from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi.dogrula import dogrula


def hatalar(bulgular: list) -> list[str]:  # type: ignore[type-arg]
    return [b.mesaj for b in bulgular if b.seviye == "hata"]


class UstKapaliAcikCocukTesti(KasaTesti):
    """MOT-BAS-163: üst [x] ama açık çocuğu var — dogrula bu durumu hata yakalamalı.

    Belirti: motor alt maddeyi bitirince üstü kapatır; canlı çakışmayla alt yeniden açılınca
    üst [x] kalır. dogrula bu geçici durumu hata olarak raporlamalı ve test bunu sabitlemeli.
    """

    def _gec_not_yaz(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/GeçiciDurum.md",
            '---\ntur: alan\nkod: UI-GEC\nkategori: "[[UI-UX]]"\n---\n# Geçici Durum\n\n'
            "- [x] **1** üst madde [id:: ui-gec-1] ^ui-gec-1\n"
            "  - [ ] **1a** açık çocuk [id:: ui-gec-1a] ^ui-gec-1a\n"
            "    - efor:: dusuk\n"
            "    - sade:: açık alt madde\n",
        )

    def test_ust_x_acik_cocuk_hata_verir(self) -> None:
        """Üst madde [x] iken açık çocuğu varsa dogrula hata verir."""
        self._gec_not_yaz()
        h = hatalar(dogrula(self.ayar))
        self.assertTrue(
            any("üst madde [x] ama açık çocuğu var" in m for m in h),
            f"beklenen hata bulunamadı; hatalar: {h}",
        )

    def test_ust_x_tum_cocuklar_kapali_hata_vermez(self) -> None:
        """Üst madde [x] ve tüm çocukları da kapalıysa bu hata oluşmaz."""
        self.not_yaz(
            "alanlar/UI-UX/GeçiciDurum.md",
            '---\ntur: alan\nkod: UI-GEC\nkategori: "[[UI-UX]]"\n---\n# Geçici Durum\n\n'
            "- [x] **1** üst madde [id:: ui-gec-1] ^ui-gec-1\n"
            "  - [x] **1a** kapalı çocuk [id:: ui-gec-1a] ^ui-gec-1a\n"
            "    - efor:: dusuk\n"
            "    - sade:: kapalı alt madde\n"
            "    - kanit:: test 1/1\n",
        )
        h = hatalar(dogrula(self.ayar))
        self.assertFalse(
            any("üst madde [x] ama açık çocuğu var" in m for m in h),
            f"beklenmeyen hata var; hatalar: {h}",
        )


if __name__ == "__main__":
    unittest.main()
