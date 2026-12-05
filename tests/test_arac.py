"""MOT-DVR-1b: hedef metninde anılan araç gerekli değil adaydır; kanıt (profil) ya da kişi onayıyla gerekliye geçer."""

import json
import os
import re
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import arac, arac_uygula


class AracAdayTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = self._gecici / "ev"
        ev.mkdir()
        kayit = self._gecici / "cfg" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.kok))
        kayit.mkdir(parents=True)
        blok = {"type": "tool_use", "name": "Read", "input": {}}
        satir = {"type": "assistant", "timestamp": "2026-01-01T00:00:00Z", "message": {"content": [blok]}}
        (kayit / "s1.jsonl").write_text(json.dumps(satir) + "\n", encoding="utf-8")
        for yama in (
            mock.patch.object(Path, "home", return_value=ev),
            mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self._gecici / "cfg")}),
        ):
            yama.start()
            self.addCleanup(yama.stop)
        (self.kok / "CLAUDE.md").write_text("postgres eklentisi şart, asla kapatma\n", encoding="utf-8", newline="\n")
        self.yol = arac_uygula.ayar_yolu(self.kok)
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        self.yol.write_text(json.dumps({"enabledPlugins": {"postgres@y": True}}), encoding="utf-8")

    def hedef(self) -> str:
        return json.dumps([asdict(a) for a in arac.tara(self.ayar)["kapat"]])

    def test_anilan_arac_gerekli_degil_aday(self) -> None:
        r = arac.tara(self.ayar)
        self.assertEqual(r["aday"], [("eklenti", "postgres@y")])
        self.assertIs(r["kararlar"][0].gerekli, False)
        self.assertEqual([a.ad for a in r["kapat"]], ["postgres@y"])
        self.assertIn(arac.ADAY_NOTU, r["kapat"][0].neden)
        self.assertIn("seçmezsen onayınla gerekli sayılır", arac.metin(r))

    def test_profil_kaniti_gerekli_yapar(self) -> None:
        (self.kok / "package.json").write_text(json.dumps({"dependencies": {"pg": "1"}}), encoding="utf-8")
        r = arac.tara(self.ayar)
        self.assertIs(r["kararlar"][0].gerekli, True)
        self.assertEqual((r["aday"], r["kapat"]), ([], []))

    def test_kisi_kapatmazsa_gerekliye_gecer(self) -> None:
        cikti = arac.cevapla(self.ayar, self.hedef(), "yok")
        self.assertIn("Gerekli sayıldı", cikti)
        r = arac.tara(self.ayar)
        self.assertIs(r["kararlar"][0].gerekli, True)
        self.assertIn("kişi onayıyla", r["kararlar"][0].neden)
        self.assertEqual((r["aday"], r["kapat"]), ([], []))

    def test_kisi_kapatirsa_gerekliye_gecmez(self) -> None:
        cikti = arac.cevapla(self.ayar, self.hedef(), "hepsi")
        self.assertNotIn("Gerekli sayıldı", cikti)
        self.assertIs(json.loads(self.yol.read_text(encoding="utf-8"))["enabledPlugins"]["postgres@y"], False)
        self.assertEqual(arac._onayli(self.ayar), set())


if __name__ == "__main__":
    unittest.main()
