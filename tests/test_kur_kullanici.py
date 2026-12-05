"""MOT-DVR-17a: salt okuma denetçi ajanı kullanıcı düzeyine kurulur ve kaldırılır."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import kur_kullanici

DEPO = Path(__file__).resolve().parents[1]
AJAN = DEPO / ".claude" / "agents" / "yh-denetci.md"


class DenetciKurulumTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.depo = Path(gecici.name) / "depo"
        self.cl = Path(gecici.name) / "claude"
        surum = self.depo / "motor" / "yolharitasi" / "__init__.py"
        surum.parent.mkdir(parents=True)
        surum.write_bytes((DEPO / "motor" / "yolharitasi" / "__init__.py").read_bytes())

    def _ajan_yaz(self) -> str:
        metin = "---\nname: yh-denetci\ntools: Read, Grep, Glob\n---\n\ngövde <komut>\n"
        hedef = self.depo / ".claude" / "agents" / "yh-denetci.md"
        hedef.parent.mkdir(parents=True)
        hedef.write_text(metin, encoding="utf-8", newline="\n")
        return metin

    def test_ajan_yoksa_beklenmez(self) -> None:
        self.assertNotIn("agents/yh-denetci.md", kur_kullanici.beklenen(self.depo))

    def test_kurulur_ve_kaldirilir(self) -> None:
        metin = self._ajan_yaz()
        baska = self.cl / "agents" / "benim.md"
        baska.parent.mkdir(parents=True)
        baska.write_text("kişinin ajanı", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.kur(self.depo, self.cl, kancalar=False)
            hedef = self.cl / "agents" / "yh-denetci.md"
            self.assertEqual(hedef.read_text(encoding="utf-8"), metin)
            self.assertEqual(kur_kullanici.durum(self.depo, self.cl), ([], [], []))
            kur_kullanici.kaldir(self.depo, self.cl)
        self.assertFalse(hedef.exists())
        self.assertTrue(baska.is_file(), "başka ajana dokunulmaz")


@unittest.skipUnless(AJAN.is_file(), "ajan dosyası korunan yolda; kişi onayıyla eklenir")
class DenetciAraclariTesti(unittest.TestCase):
    def test_yalniz_okuma_araclari(self) -> None:
        on = AJAN.read_text(encoding="utf-8").split("---")[1]
        satir = next(s for s in on.splitlines() if s.startswith("tools:"))
        self.assertEqual({a.strip() for a in satir[6:].split(",")}, {"Read", "Grep", "Glob"})


if __name__ == "__main__":
    unittest.main()
