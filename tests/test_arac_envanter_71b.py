"""MOT-BAS-71b: araç envanteri (proje kancaları, skill'ler, ajanlar; kullanıcı düzeyi salt okunur)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from yolharitasi import arac_envanter as ae
from yolharitasi import arac_sinyal, arac_uygula


def _yaz(yol: Path, metin: str) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8")


def _kanca(olay: str, komut: str) -> dict[str, object]:
    return {olay: [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": komut}]}]}


class EnvanterTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        t = Path(self._td.name)
        self.kok = t / "proje"
        self.ev = t / "ev"
        self.kok.mkdir()
        self.ev.mkdir()

    def tearDown(self) -> None:
        self._td.cleanup()

    def _proje_kur(self) -> None:
        c = self.kok / ".claude"
        _yaz(
            c / "settings.json",
            json.dumps(
                {
                    "hooks": _kanca("PostToolUse", "uvx ruff format $FILE"),
                    "enabledPlugins": {"pyright-lsp@resmi": True, "eski@pazar": False},
                    "disabledMcpjsonServers": ["kapali"],
                }
            ),
        )
        _yaz(c / "settings.local.json", json.dumps({"hooks": _kanca("PreToolUse", 'py -3 "C:/a b/env_koru.py"')}))
        _yaz(self.kok / ".mcp.json", json.dumps({"mcpServers": {"github": {}, "kapali": {}}}))
        _yaz(c / "skills" / "yh" / "SKILL.md", "---\nname: yol-haritasi\ndescription: x\n---\n# yh\n")
        _yaz(c / "skills" / "adsiz" / "SKILL.md", "# ön bilgisiz\n")
        (c / "skills" / "bos").mkdir(parents=True)
        _yaz(c / "agents" / "inceleyici.md", "---\nname: kod-inceleyici\n---\n")
        _yaz(c / "agents" / "testci.md", "gövde\n")

    def _kullanici_kur(self) -> None:
        c = self.ev / ".claude"
        _yaz(c / "settings.json", json.dumps({"hooks": _kanca("UserPromptSubmit", "py -3.12 beyin.py hatirlat")}))
        _yaz(self.ev / ".claude.json", json.dumps({"mcpServers": {"context7": {}}}))
        _yaz(c / "skills" / "genel" / "SKILL.md", "---\nname: genel\n---\n")
        _yaz(c / "agents" / "gezgin.md", "---\nname: gezgin\n---\n")

    def test_proje_envanteri_tum_turler(self) -> None:
        self._proje_kur()
        k = ae.proje(self.kok)
        cift = {(x.tur, x.ad) for x in k}
        self.assertEqual(
            cift,
            {
                ("kanca", "ruff"),
                ("kanca", "env_koru"),
                ("eklenti", "pyright-lsp@resmi"),
                ("mcp", "github"),
                ("skill", "yol-haritasi"),
                ("skill", "adsiz"),
                ("ajan", "kod-inceleyici"),
                ("ajan", "testci"),
            },
        )
        self.assertTrue(all(x.kapsam == "proje" and not x.salt_okunur for x in k))
        ruff = next(x for x in k if x.ad == "ruff")
        self.assertIn("PostToolUse", ruff.ayrinti)

    def test_kullanici_duzeyi_salt_okunur(self) -> None:
        self._proje_kur()
        self._kullanici_kur()
        once = {p: p.read_bytes() for p in self.ev.rglob("*") if p.is_file()}
        k = ae.envanter(self.kok, self.ev)
        kul = [x for x in k if x.kapsam == "kullanici"]
        beklenen = {("kanca", "beyin"), ("mcp", "context7"), ("skill", "genel"), ("ajan", "gezgin")}
        self.assertEqual({(x.tur, x.ad) for x in kul}, beklenen)
        self.assertTrue(all(x.salt_okunur for x in kul))
        sonra = {p: p.read_bytes() for p in self.ev.rglob("*") if p.is_file()}
        self.assertEqual(once, sonra)

    def test_kullanici_adayi_yazilmaz_yalniz_oneri(self) -> None:
        self._kullanici_kur()
        ayar = self.ev / ".claude" / "settings.json"
        once = ayar.read_bytes()
        kanca = next(x for x in ae.kullanici(self.ev) if x.tur == "kanca")
        a = ae.aday(kanca, "kullanılmıyor")
        assert a is not None
        self.assertEqual(a.kapsam, "kullanici")
        sonuc = arac_uygula.uygula(self.kok, [a], [0])
        self.assertEqual(sonuc["oneri"], [a])
        self.assertEqual(ayar.read_bytes(), once)
        self.assertIn("yh yazmaz", ae.oneri_metni(kanca, "kullanılmıyor"))
        self.assertIn(str(ayar), ae.oneri_metni(kanca, "kullanılmıyor"))

    def test_ajan_kapat_adayi_olmaz(self) -> None:
        self._proje_kur()
        ajan = next(x for x in ae.proje(self.kok) if x.tur == "ajan")
        self.assertIsNone(ae.aday(ajan, "x"))
        skill = next(x for x in ae.proje(self.kok) if x.tur == "skill")
        a = ae.aday(skill, "x")
        assert a is not None
        self.assertEqual((a.tur, a.kapsam), ("skill", "proje"))

    def test_kurulu_olan_sinyalde_onerilmez(self) -> None:
        self._proje_kur()
        _yaz(self.kok / "pyproject.toml", "[tool.ruff]\n[tool.mypy]\n")
        _yaz(self.kok / "a.py", "x = 1\n")
        _yaz(self.kok / ".env", "")
        profil = arac_sinyal.profil_cikar(self.kok)
        bos = {(o.tur, o.ad) for o in arac_sinyal.oner(profil)}
        self.assertIn(("kanca", "ruff"), bos)
        self.assertIn(("lsp", "pyright-lsp"), bos)
        kurulu = ae.kurulu_adlar(ae.proje(self.kok))
        dolu = {(o.tur, o.ad) for o in arac_sinyal.oner(profil, kurulu)}
        self.assertNotIn(("kanca", "ruff"), dolu)
        self.assertNotIn(("lsp", "pyright-lsp"), dolu)
        self.assertNotIn(("ajan", "kod-inceleyici"), dolu)

    def test_dosya_yoksa_ya_da_bozuksa_bos(self) -> None:
        self.assertEqual(ae.envanter(self.kok, self.ev), [])
        _yaz(self.kok / ".claude" / "settings.json", "{bozuk")
        _yaz(self.kok / ".mcp.json", "[]")
        _yaz(self.kok / ".claude" / "settings.local.json", json.dumps({"hooks": {"Stop": "yanlış"}}))
        self.assertEqual(ae.proje(self.kok), [])

    def test_kanca_adi(self) -> None:
        self.assertEqual(ae.kanca_adi("npx prettier --write"), "prettier")
        self.assertEqual(ae.kanca_adi('py -3.12 "C:/x y/beyin.py" hatirlat'), "beyin")
        self.assertEqual(ae.kanca_adi("/usr/bin/gofmt -w"), "gofmt")
        self.assertEqual(ae.kanca_adi("bash"), "bash")


if __name__ == "__main__":
    unittest.main()
