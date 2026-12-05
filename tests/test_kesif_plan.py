"""Plan dosyaları (MOT-DVR-6b): plan aracı klasörleri ve 2. derinlikteki ROADMAP / TODO."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi import amac, kesif


def _yaz(kok: Path, yol: str, metin: str = "# x\n") -> None:
    p = kok / yol
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(metin, encoding="utf-8", newline="\n")


class PlanDosyalari(unittest.TestCase):
    def setUp(self) -> None:
        self.gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self.gecici.name).resolve()

    def tearDown(self) -> None:
        self.gecici.cleanup()

    def _goreli(self) -> list[str]:
        return [p.relative_to(self.kok).as_posix() for p in kesif.plan_dosyalari(self.kok)]

    def test_kok_ve_ikinci_derinlik(self) -> None:
        for yol in ("ROADMAP.md", "CHANGELOG.md", "docs/ROADMAP.md", "app/TODO.txt"):
            _yaz(self.kok, yol)
        for yol in ("app/plan.py", "app/CHANGELOG.md", "a/b/TODO.md", "node_modules/TODO.md"):
            _yaz(self.kok, yol)
        self.assertEqual(sorted(self._goreli()), ["CHANGELOG.md", "ROADMAP.md", "app/TODO.txt", "docs/ROADMAP.md"])

    def test_arac_klasorleri(self) -> None:
        for yol in (".planning/STATE.md", "openspec/changes/a/tasks.md", ".kiro/specs/a/tasks.md", "web/specs/a.md"):
            _yaz(self.kok, yol)
        _yaz(self.kok, "specs/a.spec.js", "")  # test klasörü: .md yok, plan değil
        bulunan = {k.relative_to(self.kok).as_posix(): len(md) for k, md in kesif.plan_klasorleri(self.kok)}
        self.assertEqual(bulunan, {".planning": 1, "openspec": 1, ".kiro": 1, "web/specs": 1})

    def test_kesif_ozeti_ve_istekler(self) -> None:
        _yaz(self.kok, "docs/TODO.md", "- [ ] giriş ekranı\n")
        _yaz(self.kok, "openspec/changes/a/tasks.md", "- [ ] ödeme akışı\n- açıklama maddesi\n")
        ozet = kesif.kesif(self.kok)
        self.assertIn("docs/TODO.md", ozet)
        self.assertIn("openspec/ (1)", ozet)
        kaynaklar = [i.kaynak for i in amac.istekler(self.kok)]
        self.assertEqual(sorted(kaynaklar), ["docs/TODO.md:1", "openspec/changes/a/tasks.md:1"])


if __name__ == "__main__":
    unittest.main()
