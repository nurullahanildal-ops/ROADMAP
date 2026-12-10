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


class YinelemeRaporu(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.proje, self.ev, self.dizin = kok / "proje", kok / "ev", kok / "harita" / "eko"

    def _skill(self, kok: Path, klasor: str, ad: str, aciklama: str, govde: str = "") -> Path:
        yol = kok / ".claude" / "skills" / klasor / "SKILL.md"
        _yaz(yol, f"---\nname: {ad}\ndescription: {aciklama}\n---\n{govde}")
        return yol

    def _bulgular(self) -> list[tuple[str, tuple[str, ...], tuple[str, ...]]]:
        dokum = yetenek.kaydet(self.proje, self.dizin, self.ev)
        return [(y.tur, y.olcutler, y.kopyalar) for y in dokum.yinelenen]

    def test_ayni_skill_iki_kapsamda_tek_bulgu_ve_silinmez(self) -> None:
        yollar = [self._skill(k, "plan", "plan", "Plan yapar") for k in (self.proje, self.ev)]

        dokum = yetenek.kaydet(self.proje, self.dizin, self.ev)

        (bulgu,) = dokum.yinelenen
        self.assertEqual(bulgu.olcutler, ("ad", "içerik", "işlev"))
        self.assertEqual(bulgu.kopyalar, ("plan (kullanici)", "plan (proje)"))
        self.assertIn("kullanıcı düzeyi", bulgu.oneri)
        self.assertTrue(all(y.is_file() for y in yollar))
        metin = (self.dizin / yetenek.RAPOR).read_bytes().decode("utf-8")
        self.assertIn("plan (proje)", metin)
        self.assertNotIn(str(self.proje.parent), metin)
        self.assertNotIn("\r", metin)

    def test_ayni_ad_farkli_icerik_elle_karsilastirilir(self) -> None:
        self._skill(self.proje, "plan", "plan", "Proje planı", "a")
        self._skill(self.ev, "plan", "plan", "Genel plan", "b")

        (bulgu,) = yetenek.kaydet(self.proje, self.dizin, self.ev).yinelenen

        self.assertEqual(bulgu.olcutler, ("ad",))
        self.assertIn("elle", bulgu.oneri)

    def test_farkli_adda_ayni_islev(self) -> None:
        self._skill(self.proje, "plan", "plan", ">\n  Plan\n  yapar")
        self._skill(self.ev, "tasarla", "tasarla", "plan yapar")

        self.assertEqual(self._bulgular(), [("skill", ("işlev",), ("plan (proje)", "tasarla (kullanici)"))])

    def test_mcp_ve_kanca_icerikten_yakalanir(self) -> None:
        sunucu = {"command": "node", "args": ["sunucu.js"]}
        _yaz(self.proje / ".mcp.json", json.dumps({"mcpServers": {"ara": sunucu}}))
        _yaz(self.ev / ".claude.json", json.dumps({"mcpServers": {"bul": sunucu}}))
        uzun = "py -m arac kanca " + "x" * 100
        for kok, ek in ((self.proje, "bir"), (self.ev, "iki")):
            kancalar = [{"hooks": [{"type": "command", "command": k} for k in (uzun + ek, "py bekci.py")]}]
            _yaz(kok / ".claude" / "settings.json", json.dumps({"hooks": {"Stop": kancalar}}))

        self.assertEqual(
            self._bulgular(),
            [
                ("hook", ("içerik",), ("bekci (kullanici, Stop)", "bekci (proje, Stop)")),
                ("mcp", ("içerik",), ("ara (proje)", "bul (kullanici)")),
            ],
        )

    def test_ev_ile_proje_ayni_dizinse_yineleme_yok(self) -> None:
        self._skill(self.proje, "plan", "plan", "Plan yapar")

        dokum = yetenek.kaydet(self.proje, self.dizin, self.proje)

        self.assertEqual(dokum.yinelenen, ())
        self.assertIn("Yineleme yok.", (self.dizin / yetenek.RAPOR).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
