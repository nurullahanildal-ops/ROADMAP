"""EKL-KUR-6f: uçtan uca. Örnek kasada sahte oturum kaydıyla ölçüm, uygunluk, öneri, yazım ve geri alma."""

import json
import os
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import arac_uygula as au
from yolharitasi import olcum, oneri, uygunluk

SIMDI = datetime.now(UTC)


def _arac(zaman: datetime, ad: str) -> str:
    blok = {"type": "tool_use", "name": ad, "input": {}}
    return json.dumps({"type": "assistant", "timestamp": zaman.isoformat(), "message": {"content": [blok]}})


def _kanca(zaman: datetime, metin: str) -> str:
    ek = {"type": "hook_success", "hookName": "SessionStart:startup", "content": metin}
    return json.dumps({"type": "attachment", "timestamp": zaman.isoformat(), "attachment": ek})


class AracUctanUcaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        (self.kok / "CLAUDE.md").write_text("# Örnek\n\nBlender eklentisi kullanılır.\n", encoding="utf-8", newline="\n")
        self.ilk = {"model": "sonnet", "enabledPlugins": {"blender@x": True, "gereksiz@y": True}}
        au.ayar_yolu(self.kok).parent.mkdir(parents=True, exist_ok=True)
        au.ayar_yolu(self.kok).write_text(json.dumps(self.ilk), encoding="utf-8")
        (self.kok / ".mcp.json").write_text(json.dumps({"mcpServers": {"kullanilan": {}, "unuttum": {}}}), encoding="utf-8")
        (self.kok / "package.json").write_text(json.dumps({"dependencies": {"react": "1"}}), encoding="utf-8")
        self.hesap = tempfile.TemporaryDirectory()
        self.addCleanup(self.hesap.cleanup)
        kayit = Path(self.hesap.name) / "projects" / olcum.re.sub(r"[^A-Za-z0-9]", "-", str(self.ayar.kok))
        kayit.mkdir(parents=True)
        dun, eski = SIMDI - timedelta(days=1), SIMDI - timedelta(days=90)
        satir = [
            _kanca(dun, "x" * 70),
            _arac(dun, "mcp__kullanilan__ara"),
            _arac(dun, "mcp__kullanilan__ara"),
            _arac(eski, "mcp__unuttum__ara"),  # pencere dışı: sayılmaz
            "bozuk satır {",
        ]
        (kayit / "o1.jsonl").write_text("\n".join(satir) + "\n", encoding="utf-8")

    def olc(self) -> dict:
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": self.hesap.name}):
            return olcum.olc(olcum.kayit_dizinleri(self.ayar), gun=30, simdi=SIMDI)

    def test_zincir_olcum_oneri_yazim_geri_alma(self) -> None:
        # 1) ölçüm
        o = self.olc()
        self.assertEqual(o["oturum"], 1)
        self.assertEqual(o["mcp"], {"kullanilan": 2})
        self.assertEqual(o["kanca"], {"SessionStart:startup": 70})
        self.assertEqual(o["kanca_token"]["SessionStart:startup"], 20)
        # 2) uygunluk: anılan ve çağrılan korunur, uzak ve kullanılmayan kapanır
        kararlar = {(k.tur, k.ad): k.karar for k in uygunluk.degerlendir(self.ayar, o)}
        self.assertEqual(
            kararlar,
            {
                ("eklenti", "blender@x"): uygunluk.KORU,
                ("eklenti", "gereksiz@y"): uygunluk.KAPAT,
                ("mcp", "kullanilan"): uygunluk.KORU,
                ("mcp", "unuttum"): uygunluk.KAPAT,
            },
        )
        adaylar = uygunluk.kapat_adaylari(uygunluk.degerlendir(self.ayar, o))
        self.assertEqual(sorted(a.ad for a in adaylar), ["gereksiz@y", "unuttum"])
        # 3) ekleme önerisi: yalnız metin, dosya yazılmaz
        once = au.ayar_yolu(self.kok).read_text(encoding="utf-8")
        self.assertIn("playwright", [x.ad for x in oneri.yapi_onerileri(self.ayar)] and oneri.metin(self.ayar))
        self.assertEqual(au.ayar_yolu(self.kok).read_text(encoding="utf-8"), once)
        self.assertEqual(au.yedekler(self.kok), [])
        # 4) yazım: seçim kişiden gelir, yedek alınır
        s = au.uygula(self.kok, adaylar, au.secim_coz("hepsi", len(adaylar)))
        self.assertEqual(len(s["yazilan"]), 2)
        yazilan = json.loads(once if False else au.ayar_yolu(self.kok).read_text(encoding="utf-8"))
        self.assertIs(yazilan["enabledPlugins"]["gereksiz@y"], False)
        self.assertIs(yazilan["enabledPlugins"]["blender@x"], True)
        self.assertEqual(yazilan["disabledMcpjsonServers"], ["unuttum"])
        self.assertEqual(yazilan["model"], "sonnet")
        self.assertEqual(len(au.yedekler(self.kok)), 1)
        # kapatılan araç artık aday değil
        self.assertEqual(uygunluk.kapat_adaylari(uygunluk.degerlendir(self.ayar, o)), [])
        # 5) geri alma: ayar baştaki hâline döner, yedek silinir
        self.assertIsNotNone(au.geri_al(self.kok))
        self.assertEqual(json.loads(au.ayar_yolu(self.kok).read_text(encoding="utf-8")), self.ilk)
        self.assertEqual(au.yedekler(self.kok), [])

    def test_kayit_yoksa_hicbir_sey_kapanmaz(self) -> None:
        o = olcum.olc([], gun=30, simdi=SIMDI)
        self.assertEqual(o["oturum"], 0)
        self.assertEqual(uygunluk.kapat_adaylari(uygunluk.degerlendir(self.ayar, o)), [])


if __name__ == "__main__":
    unittest.main()
