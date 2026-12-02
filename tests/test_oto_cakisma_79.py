"""MOT-KOS-79: oto kipte çakışma kuralı etkin yuva sayısına bağlı (paralel = "oto" tamsayı değil)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import sahiplik
from yolharitasi.ayar import yukle


class OtoCakismaTesti(unittest.TestCase):
    def ayar(self, kos: str):  # type: ignore[no-untyped-def]
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        k = Path(t.name)
        (k / ".yolharitasi.toml").write_text(f'[proje]\nad = "t"\nkod = "T"\n[kos]\n{kos}\n', encoding="utf-8")
        return yukle(k)

    def test_oto_sinama_gecti_dosya_kurali(self) -> None:
        a = self.ayar('paralel = "oto"')
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(True, "ok")):
            self.assertTrue(sahiplik.paralel_acik(a), "oto + sınama: üç ajan, dosya kuralı")
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(False, "yok")):
            self.assertFalse(sahiplik.paralel_acik(a), "sınama yok: tek ajan, eski kural")

    def test_tamsayi_davranisi_ayni(self) -> None:
        self.assertTrue(sahiplik.paralel_acik(self.ayar("paralel = 3")))
        self.assertFalse(sahiplik.paralel_acik(self.ayar("paralel = 1")))
        self.assertFalse(sahiplik.paralel_acik(self.ayar('paralel = "bozuk"')))
        self.assertFalse(sahiplik.paralel_acik(None))

    def test_oto_dosyasiz_is_herkesle_cakisir(self) -> None:
        """Eski kuralda farklı alandaki iki dosyasız iş birlikte koşardı; oto kipte (yeni kural) koşmaz."""
        from yolharitasi.bicim import Madde

        def madde(kod: str, alan: str) -> Madde:
            m = mock.Mock(spec=Madde)
            m.kod, m.alanlar = kod, {}
            m.alan = mock.Mock(kod=alan)
            return m

        x, y = madde("A-B-1", "A-B"), madde("C-D-1", "C-D")
        self.assertIsNone(sahiplik.cakisma(x, y, [], paralel=False))
        self.assertIn("dosya bilgisi yok", sahiplik.cakisma(x, y, [], paralel=True) or "")


if __name__ == "__main__":
    unittest.main()
