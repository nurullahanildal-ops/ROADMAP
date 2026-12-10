"""EKO-BYN-2a: yetenek envanteri kaydı."""

from __future__ import annotations

import json
import tempfile
import tomllib
import unittest
from pathlib import Path

from yolharitasi.eko import sema, yetenek


def _yaz(yol: Path, metin: str) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8")


class YetenekKaydi(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.proje, self.ev, self.dizin = kok / "proje", kok / "ev", kok / "harita" / "eko"

    def _kaydet(self) -> tuple[yetenek.Dokum, str]:
        dokum = yetenek.kaydet(self.proje, self.dizin, self.ev)
        return dokum, (self.dizin / yetenek.DOSYA).read_bytes().decode("utf-8")

    def test_dort_tur_semaya_uygun_yazilir(self) -> None:
        kanca = {"hooks": [{"type": "command", "command": "py C:/gizli/yer/bekci.py"}]}
        _yaz(
            self.proje / ".claude" / "settings.json",
            json.dumps({"hooks": {"PreToolUse": [kanca], "Stop": [kanca]}, "enabledPlugins": {"x@y": True}}),
        )
        _yaz(self.proje / ".mcp.json", json.dumps({"mcpServers": {"ara": {}}}))
        _yaz(self.proje / ".claude" / "skills" / "plan" / "SKILL.md", "---\nname: plan\n---\n")
        _yaz(self.ev / ".claude" / "skills" / "plan" / "SKILL.md", "---\nname: plan\n---\n")
        _yaz(self.ev / ".claude" / "agents" / "usta.md", "---\nname: usta\n---\n")

        dokum, metin = self._kaydet()

        belge = tomllib.loads(metin)
        self.assertEqual(sema.dogrula(belge), [])
        self.assertEqual(belge["skill"], [{"ad": "plan", "kapsam": "kullanici, proje"}])
        self.assertEqual(belge["mcp"], [{"ad": "ara", "aciklama": "proje"}])
        self.assertEqual(belge["ajan"], [{"ad": "usta", "aciklama": "kullanici"}])
        self.assertEqual([(h["ad"], h["olay"]) for h in belge["hook"]], [("bekci", "PreToolUse"), ("bekci", "Stop")])
        self.assertNotIn("gizli", metin)
        self.assertNotIn("x@y", metin)
        self.assertNotIn("\r", metin)
        self.assertEqual(dokum.atlanan, ())

    def test_semaya_uymayan_ad_atlanir_ve_bildirilir(self) -> None:
        _yaz(self.proje / ".mcp.json", json.dumps({"mcpServers": {"a/b": {}, "iyi": {}}}))

        dokum, metin = self._kaydet()

        self.assertEqual([k["ad"] for _, k in dokum.kayitlar], ["iyi"])
        self.assertEqual(len(dokum.atlanan), 1)
        self.assertEqual(sema.dogrula(tomllib.loads(metin)), [])

    def test_bos_envanter_gecerli_belge(self) -> None:
        _, metin = self._kaydet()

        self.assertEqual(sema.dogrula(tomllib.loads(metin)), [])


if __name__ == "__main__":
    unittest.main()
