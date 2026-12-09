import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from yolharitasi import olcum

SIMDI = datetime(2026, 11, 29, tzinfo=UTC)


def _ek(zaman, tur, ad, icerik):
    return {"type": "attachment", "timestamp": zaman.isoformat(), "attachment": {"type": tur, "hookName": ad, "content": icerik}}


def _arac(zaman, ad, girdi=None):
    return {
        "type": "assistant",
        "timestamp": zaman.isoformat(),
        "message": {"content": [{"type": "tool_use", "name": ad, "input": girdi or {}}]},
    }


class OlcumTest(unittest.TestCase):
    def _kur(self, kayitlar):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        yol = Path(d.name) / "o1.jsonl"
        satir = [k if isinstance(k, str) else json.dumps(k) for k in kayitlar]
        yol.write_text("\n".join(satir) + "\n", encoding="utf-8")
        return Path(d.name)

    def test_kanca_bayt_mcp_skill(self):
        s = SIMDI - timedelta(days=1)
        d = self._kur(
            [
                _ek(s, "hook_success", "SessionStart:startup", "çç"),  # 4 bayt (utf-8)
                _ek(s, "hook_additional_context", "SessionStart:startup", ["çç", "abc"]),  # aynı metin tekrar sayılmaz
                _ek(s, "hook_system_message", "UserPromptSubmit", "xy"),
                _arac(s, "mcp__plugin_ctx_ctx__ctx_search"),
                _arac(s, "mcp__plugin_ctx_ctx__ctx_execute"),
                _arac(s, "mcp__baska__x"),
                _arac(s, "Skill", {"skill": "yh"}),
                _arac(s, "Bash"),
                "bozuk satır {",
            ]
        )
        r = olcum.olc([d], 30, SIMDI)
        self.assertEqual(r["kanca"], {"SessionStart:startup": 7, "UserPromptSubmit": 2})
        self.assertEqual(r["mcp"], {"plugin_ctx_ctx": 2, "baska": 1})
        self.assertEqual(r["skill"], {"yh": 1})
        self.assertEqual(r["oturum"], 1)

    def test_eski_kayit_sayilmaz(self):
        eski = SIMDI - timedelta(days=40)
        d = self._kur([_ek(eski, "hook_success", "A", "abc"), _arac(eski, "Skill", {"skill": "x"})])
        r = olcum.olc([d], 30, SIMDI)
        self.assertEqual((r["kanca"], r["skill"], r["oturum"]), ({}, {}, 0))

    def test_token_tahmini(self):
        self.assertEqual(olcum.tahmin_token(350), 100)
        s = SIMDI - timedelta(days=2)
        d = self._kur([_ek(s, "hook_success", "A", "a" * 700)])
        r = olcum.olc([d], 30, SIMDI)
        self.assertEqual(r["kanca_token"], {"A": 200})
        self.assertIn("A 700 bayt (~200 token)", olcum.metin(r))

    def test_duzey_notu_oturum_toplami_degil(self):
        s = SIMDI - timedelta(days=2)
        d = self._kur([_ek(s, "hook_success", "A", "a" * 70)])
        self.assertIn(olcum.DUZEY_NOTU, olcum.metin(olcum.olc([d], 30, SIMDI)))
        self.assertIn("oturum toplamı değil", olcum.DUZEY_NOTU)
        self.assertNotIn(olcum.DUZEY_NOTU, olcum.metin(olcum.olc([], 30, SIMDI)))

    def test_kayit_yok(self):
        r = olcum.olc([], 30, SIMDI)
        self.assertEqual(r["oturum"], 0)
        self.assertEqual(olcum.metin(r), "son 30 gün, 0 oturum")


class ProfilTest(unittest.TestCase):
    def _ayar(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        return type("A", (), {"durum_dizini": Path(d.name) / "durum"})()

    def test_yaz_oku_ozet(self):
        a = self._ayar()
        for isci, sure, gun in [(8, 389, 1), (4, 590, 2), (8, 400, 3)]:
            olcum.profil_yaz(a, olcum.profil_kaydi(isci, sure, 3852, "abc", makine="m1", simdi=SIMDI + timedelta(days=gun)))
        olcum.profil_yaz(a, olcum.profil_kaydi(8, 991, makine="m2", simdi=SIMDI))
        k = olcum.profil_oku(a)
        self.assertEqual(len(k), 4)
        self.assertEqual(olcum.profil_ozeti(k), {"m1": {8: 400.0, 4: 590.0}, "m2": {8: 991.0}})
        self.assertEqual(olcum.en_iyi_isci(k, "m1"), 8)
        self.assertIsNone(olcum.en_iyi_isci(k, "yok"))
        self.assertIn("m1 (", olcum.profil_metni(k))
        self.assertIn("8 işçi 400 sn, 4 işçi 590 sn", olcum.profil_metni(k))

    def test_bos_ve_bozuk(self):
        a = self._ayar()
        self.assertEqual(olcum.profil_metni(olcum.profil_oku(a)), "makine profili yok")
        a.durum_dizini.mkdir(parents=True)
        (a.durum_dizini / olcum.PROFIL_DOSYASI).write_text("{bozuk" + chr(10) + "[1]" + chr(10), encoding="utf-8")
        self.assertEqual(olcum.profil_oku(a), [])

    def test_kayit_alanlari(self):
        k = olcum.profil_kaydi(6, 461.04, makine="x", simdi=SIMDI)
        self.assertEqual((k["makine"], k["isci"], k["sure_sn"]), ("x", 6, 461.0))
        self.assertIn("cpu", k)


if __name__ == "__main__":
    unittest.main()
