"""MOT-BAS-71c: oturum kayıtlarından araç başına kullanım sayımı; takvim sınırı yok, kayıt yoksa ölçülemedi."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from yolharitasi import arac_kullanim as ak
from yolharitasi.arac_envanter import Kalem

K = Path("x")


def _arac(ad: str, **girdi: object) -> dict[str, object]:
    return {
        "type": "assistant",
        "timestamp": "2020-01-01T00:00:00Z",  # çok eski: takvim sınırı olsa sayılmazdı
        "message": {"content": [{"type": "tool_use", "name": ad, "input": girdi}]},
    }


def _kanca(komut: str, tuid: str, tur: str = "hook_success", olay: str = "UserPromptSubmit") -> dict[str, object]:
    ek = {"type": tur, "command": komut, "toolUseID": tuid, "hookEvent": olay, "content": "x"}
    return {"type": "attachment", "attachment": {a: d for a, d in ek.items() if d}}


class Test(unittest.TestCase):
    def setUp(self) -> None:
        self.gecici = tempfile.TemporaryDirectory()
        self.dizin = Path(self.gecici.name)

    def tearDown(self) -> None:
        self.gecici.cleanup()

    def _yaz(self, ad: str, kayitlar: list[dict[str, object]]) -> None:
        satirlar = [json.dumps(k) for k in kayitlar] + ["{bozuk"]
        (self.dizin / ad).write_text("\n".join(satirlar), encoding="utf-8")

    def test_kayit_yoksa_olculemedi(self) -> None:
        kalemler = [Kalem("mcp", "playwright", "proje", K), Kalem("skill", "yh", "proje", K)]
        sonuc = ak.kullanim(kalemler, [self.dizin])
        self.assertEqual([n for _, n in sonuc], [None, None])
        self.assertIn("ölçülemedi", ak.metin(sonuc)[0])
        self.assertEqual(ak.kullanim(kalemler, [])[0][1], None)

    def test_tur_basina_sayim_eski_kayit_dahil(self) -> None:
        self._yaz(
            "a.jsonl",
            [
                _arac("mcp__playwright__browser_click"),
                _arac("mcp__playwright__browser_navigate"),
                _arac("Skill", skill="yh"),
                _arac("Skill", skill="skill-creator:skill-creator"),
                _arac("Agent", subagent_type="denetci"),
                _arac("Task", subagent_type="denetci"),
                _arac("mcp__plugin_context-mode_context-mode__ctx_search"),
                _arac("Bash", command="ls"),
                _kanca("py -3.12 C:/a/beyin.py hatirlat", "t1"),
                _kanca("py -3.12 C:/a/beyin.py hatirlat", "t1", "hook_additional_context"),  # aynı çalışma
                _kanca("py -3.12 C:/a/beyin.py hatirlat", "t2"),
            ],
        )
        self._yaz("b.jsonl", [_arac("Skill", skill="yh")])
        kalemler = [
            Kalem("mcp", "playwright", "proje", K),
            Kalem("mcp", "github", "proje", K),
            Kalem("skill", "yh", "proje", K),
            Kalem("ajan", "denetci", "proje", K),
            Kalem("eklenti", "skill-creator@claude-plugins-official", "kullanici", K),
            Kalem("eklenti", "context-mode@x", "kullanici", K),
            Kalem("kanca", "beyin", "kullanici", K, "UserPromptSubmit: py -3.12 C:/a/beyin.py hatirlat"),
            Kalem("kanca", "baska", "proje", K, "Stop: node baska.js"),
        ]
        sonuc = dict((f"{k.tur} {k.ad}", n) for k, n in ak.kullanim(kalemler, [self.dizin]))
        self.assertEqual(
            sonuc,
            {
                "mcp playwright": 2,
                "mcp github": 0,
                "skill yh": 2,
                "ajan denetci": 2,
                "eklenti skill-creator@claude-plugins-official": 1,
                "eklenti context-mode@x": 1,
                "kanca beyin": 2,
                "kanca baska": 0,
            },
        )
        self.assertEqual(ak.say([self.dizin]).oturum, 2)

    def test_metin_sayi(self) -> None:
        satir = ak.metin([(Kalem("skill", "yh", "proje", K), 3)])
        self.assertEqual(satir, ["skill yh: 3 kullanım"])

    def test_dosya_yazmaz(self) -> None:
        self._yaz("a.jsonl", [_arac("Skill", skill="yh")])
        once = sorted(p.name for p in self.dizin.iterdir())
        ak.kullanim([Kalem("skill", "yh", "proje", K)], [self.dizin])
        self.assertEqual(sorted(p.name for p in self.dizin.iterdir()), once)


class KancaOlayTest(unittest.TestCase):
    """Aynı betik iki olayda: her kalem yalnız kendi olayını sayar; komutsuz ek varsa eşleşmeyen ölçülemedi."""

    def test_olay_ayrimi_ve_komutsuz(self) -> None:
        with tempfile.TemporaryDirectory() as g:
            d = Path(g)
            kayit = [
                _kanca('py "C:/h/yh_kanca.py" baslangic', "a", olay="SessionStart"),
                _kanca('py "C:/h/yh_kanca.py" bitis', "b", olay="Stop"),
                _kanca('py "C:/h/yh_kanca.py" bitis', "c", olay="Stop"),
                _kanca("", "d", "hook_additional_context", olay="UserPromptSubmit"),
            ]
            (d / "a.jsonl").write_text("\n".join(json.dumps(k) for k in kayit), encoding="utf-8")
            kalemler = [
                Kalem("kanca", "yh_kanca", "proje", K, 'SessionStart: py "C:/h/yh_kanca.py" baslangic'),
                Kalem("kanca", "yh_kanca", "proje", K, 'Stop: py "C:/h/yh_kanca.py" bitis'),
                Kalem("kanca", "beyin", "kullanici", K, "UserPromptSubmit: py beyin.py hatirlat"),
                Kalem("kanca", "rapor", "proje", K, "PostToolUse: py rapor.py"),
            ]
            self.assertEqual([n for _, n in ak.kullanim(kalemler, [d])], [1, 2, None, 0])


if __name__ == "__main__":
    unittest.main()
