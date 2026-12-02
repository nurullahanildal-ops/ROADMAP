"""MOT-BAS-71a: sinyal tablosu dosya / bağımlılıktan (tür, ad, neden) çıkarır; kategori başına ≤2; kurulu olan atlanır."""

import json
import tempfile
import unittest
from pathlib import Path

from yolharitasi import arac_sinyal as s


def _yaz(kok: Path, yol: str, icerik: str = "") -> None:
    p = kok / yol
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(icerik, encoding="utf-8", newline="\n")


class SinyalTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self._gecici.name)

    def tearDown(self) -> None:
        self._gecici.cleanup()

    def test_tablo_turleri_tam(self) -> None:
        self.assertEqual({x.tur for x in s.TABLO}, set(s.TURLER))
        adlar = [(x.tur, x.ad) for x in s.TABLO]
        self.assertEqual(len(adlar), len(set(adlar)))

    def test_bos_proje_oneri_yok(self) -> None:
        self.assertEqual(s.tara(self.kok), [])

    def test_python_projesi(self) -> None:
        _yaz(self.kok, "pyproject.toml", '[project]\nname = "x"\ndependencies = ["psycopg>=3"]\n[tool.mypy]\nstrict = true\n')
        _yaz(self.kok, "paket/a.py", "x = 1\n")
        _yaz(self.kok, "tests/test_a.py", "")
        p = s.profil_cikar(self.kok)
        self.assertIn("python", p.diller)
        self.assertIn("psycopg", p.bagimlilik)
        oneriler = s.oner(p)
        cift = {(o.tur, o.ad) for o in oneriler}
        self.assertIn(("lsp", "pyright-lsp"), cift)
        self.assertIn(("mcp", "postgres"), cift)
        self.assertIn(("kanca", "ruff"), cift)
        self.assertIn(("kanca", "mypy"), cift)
        self.assertTrue(all(o.neden for o in oneriler))

    def test_web_projesi_ve_kategori_siniri(self) -> None:
        bag = {"react": "1", "vite": "1", "prettier": "1", "eslint": "1"}
        _yaz(self.kok, "package.json", json.dumps({"dependencies": bag}))
        for ad in (".env", "tsconfig.json", "package-lock.json", "Dockerfile", ".github/workflows/ci.yml", "src/a.ts"):
            _yaz(self.kok, ad)
        oneriler = s.tara(self.kok)
        say: dict[str, int] = {}
        for o in oneriler:
            say[o.tur] = say.get(o.tur, 0) + 1
        self.assertTrue(all(n <= s.KATEGORI_SINIR for n in say.values()), say)
        kanca = [o.ad for o in oneriler if o.tur == "kanca"]
        self.assertEqual(kanca, ["env-koruma", "prettier"])  # tablo sırası öncelik
        self.assertIn("playwright", [o.ad for o in oneriler if o.tur == "mcp"])
        self.assertIn("typescript-lsp", [o.ad for o in oneriler if o.tur == "lsp"])

    def test_kurulu_atlanir_yer_sonrakine_kalir(self) -> None:
        _yaz(self.kok, "package.json", json.dumps({"dependencies": {"react": "1", "prettier": "1"}}))
        _yaz(self.kok, ".env")
        _yaz(self.kok, ".github/x.yml")
        ilk = {(o.tur, o.ad) for o in s.tara(self.kok)}
        self.assertIn(("mcp", "playwright"), ilk)
        sonra = s.tara(self.kok, kurulu=["playwright@claude-plugins-official", "env-koruma"])
        adlar = {o.ad for o in sonra}
        self.assertNotIn("playwright", adlar)
        self.assertNotIn("env-koruma", adlar)
        self.assertIn("github", adlar)
        self.assertIn("prettier", adlar)

    def test_atlanan_dizin_sayilmaz(self) -> None:
        _yaz(self.kok, "node_modules/x/a.py")
        _yaz(self.kok, ".venv/b.rs")
        p = s.profil_cikar(self.kok)
        self.assertEqual(p.diller, set())
        self.assertEqual(p.kaynak_sayisi, 0)

    def test_requirements_ve_sinir_parametresi(self) -> None:
        _yaz(self.kok, "requirements.txt", "# yorum\nPyJWT==2\n-r diger.txt\nasyncpg>=0.1\n")
        p = s.profil_cikar(self.kok)
        self.assertEqual(p.bagimlilik, {"pyjwt", "asyncpg"})
        self.assertEqual(len(s.oner(p, sinir=1)), len({o.tur for o in s.oner(p)}))


if __name__ == "__main__":
    unittest.main()
