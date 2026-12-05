"""MOT-BAS-31c: ölü kod envanteri: Python için vulture, JS / TS için knip; araç yoksa kurulum adımı, kurmaz."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import toplama, toplama_olu
from yolharitasi.hata import YhHata

VULTURE = (
    "motor/a.py:10: unused function 'eski' (60% confidence)\n"
    "motor/a.py:20: unused import 'os' (90% confidence)\n"
    "tests/b.py:3: unused variable 'x' (60% confidence)\n"
    "gurultu satiri\n"
)
KNIP = json.dumps(
    {
        "files": ["src/olu.ts"],
        "issues": [
            {"file": "src/a.ts", "exports": [{"name": "kullanilmaz", "line": 4}], "types": [{"name": "T", "line": 9}]},
            {"file": "package.json", "dependencies": [{"name": "lodash"}]},
        ],
    }
)


class OkumaTesti(unittest.TestCase):
    def test_vulture_satirlari(self) -> None:
        b = toplama_olu.vulture_oku(VULTURE, Path("."))
        self.assertEqual(len(b), 3)
        ilk = (b[0]["dosya"], b[0]["satir"], b[0]["ad"], b[0]["tur"])
        self.assertEqual(ilk, ("motor/a.py", 10, "eski", "kullanılmayan işlev"))
        self.assertEqual(b[1]["guven"], 90)

    def test_knip_json(self) -> None:
        b = toplama_olu.knip_oku(KNIP)
        turler = sorted(x["tur"] for x in b)
        self.assertEqual(
            turler, ["kullanılmayan bağımlılık", "kullanılmayan dosya", "kullanılmayan dışa aktarım", "kullanılmayan tür"]
        )

    def test_knip_bozuk_cikti(self) -> None:
        self.assertEqual(toplama_olu.knip_oku("bozuk {"), [])
        self.assertEqual(toplama_olu.knip_oku("[]"), [])


class OluEnvanterTesti(KasaTesti):
    def dosya(self, yol: str, icerik: str = "x\n") -> None:
        p = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")

    def sahte(self, rc_v: int = 3, rc_k: int = 1):  # type: ignore[no-untyped-def]
        cagrilar: list[list[str]] = []

        def calistir(argv: list[str], cwd: Path) -> tuple[int, str]:
            cagrilar.append(argv)
            return (rc_v, VULTURE) if argv[0] == "uvx" else (rc_k, KNIP)

        return calistir, cagrilar

    def test_iki_arac_calisir(self) -> None:
        self.dosya("motor/a.py")
        self.dosya("package.json", "{}")
        c, cagri = self.sahte()
        env = toplama_olu.envanter(self.ayar, c, lambda k: "/x/" + k)
        self.assertEqual([a["durum"] for a in env["araclar"]], ["calisti", "calisti"])
        self.assertEqual(len(env["bulgular"]), 7)
        self.assertEqual(cagri[0][:3], ["uvx", "vulture", "."])
        self.assertEqual(cagri[1][:2], ["npx", "knip"])

    def test_arac_yoksa_calismaz_kurulum_adimi(self) -> None:
        self.dosya("a.py")
        self.dosya("package.json", "{}")
        c, cagri = self.sahte()
        env = toplama_olu.envanter(self.ayar, c, lambda k: None)
        self.assertEqual(cagri, [])
        self.assertEqual([a["durum"] for a in env["araclar"]], ["yok", "yok"])
        m = toplama_olu.metin(env)
        self.assertIn("winget install astral-sh.uv", m)
        self.assertIn("kurmadım", m)

    def test_dil_yoksa_gerekmez(self) -> None:
        self.dosya("notlar.md")
        c, cagri = self.sahte()
        env = toplama_olu.envanter(self.ayar, c, lambda k: "/x")
        self.assertEqual(cagri, [])
        self.assertEqual([a["durum"] for a in env["araclar"]], ["gerekmez", "gerekmez"])

    def test_node_modules_py_sayilmaz(self) -> None:
        self.dosya("node_modules/x/a.py")
        c, cagri = self.sahte()
        toplama_olu.envanter(self.ayar, c, lambda k: "/x")
        self.assertEqual(cagri, [])

    def test_arac_hatasi_bulgu_sayilmaz(self) -> None:
        self.dosya("a.py")
        c, _ = self.sahte(rc_v=2)
        env = toplama_olu.envanter(self.ayar, c, lambda k: "/x")
        self.assertEqual(env["araclar"][0]["durum"], "hata")
        self.assertEqual(env["bulgular"], [])

    def test_kalem_dosya_basina(self) -> None:
        self.dosya("a.py")
        c, _ = self.sahte()
        k = toplama_olu.kalemler(toplama_olu.envanter(self.ayar, c, lambda x: "/x"))
        self.assertEqual([x["ad"] for x in k], ["motor/a.py", "tests/b.py"])
        self.assertIn("2 ölü kod bulgusu", k[0]["ozet"])
        self.assertTrue(all(x["tur"] == "olu_kod" for x in k))

    def test_salt_okuma_dosya_degismez(self) -> None:
        self.dosya("a.py")
        once = sorted(p.relative_to(self.kok).as_posix() for p in self.kok.rglob("*") if p.is_file())
        c, _ = self.sahte()
        toplama_olu.envanter(self.ayar, c, lambda k: "/x")
        sonra = sorted(p.relative_to(self.kok).as_posix() for p in self.kok.rglob("*") if p.is_file())
        self.assertEqual(once, sonra)

    def test_yaz_ote_turleri_korur_ve_panelde(self) -> None:
        self.dosya("a.py")
        yol = toplama.veri_yolu(self.ayar)
        yol.parent.mkdir(parents=True, exist_ok=True)
        eski = {"envanter": {"dal": 2}, "kalemler": [{"id": "dal.x", "tur": "dal", "ad": "x"}]}
        yol.write_text(json.dumps(eski), encoding="utf-8")
        c, _ = self.sahte()
        env = toplama_olu.envanter(self.ayar, c, lambda k: "/x")
        toplama_olu.yaz(self.ayar, env, "t1")
        toplama_olu.yaz(self.ayar, env, "t2")
        v = json.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual(v["envanter"], {"dal": 2, "olu_kod": 2})
        self.assertEqual([k["tur"] for k in v["kalemler"]].count("olu_kod"), 2)
        p = toplama.panel(self.ayar)
        assert p is not None
        self.assertEqual(next(s["sayi"] for s in p["sayilar"] if s["tur"] == "olu_kod"), 2)

    def test_dinamik_iz_guveni_dusurur(self) -> None:
        self.dosya("motor/a.py", "def eski(): pass\nimport os\n")
        self.dosya("motor/c.py", 'getattr(m, "eski")()\nos.getcwd()\n')
        self.dosya("sablon/s.html", "{{ baska }}\n")
        self.dosya("pyproject.toml", '[project.scripts]\nk = "tests.b:x"\n')
        c, _ = self.sahte()
        env = toplama_olu.envanter(self.ayar, c, lambda k: "/x")
        b = {x["ad"]: x for x in env["bulgular"]}
        self.assertEqual(b["eski"]["iz"], ["motor/c.py:1"])
        self.assertEqual(b["eski"]["guven"], 20)
        self.assertEqual(b["x"]["iz"], ["pyproject.toml:2"])
        self.assertNotIn("iz", b["os"])  # dizge dışı düz kullanım iz değil
        self.assertEqual(b["os"]["guven"], 90)
        self.assertIn("1 tanesinin adı metin olarak", toplama_olu.kalemler(env)[0]["ozet"])

    def test_dinamik_iz_dosya_ve_atlananlar(self) -> None:
        def bulgu(tur: str, dosya: str, ad: str) -> dict[str, object]:
            return {"dosya": dosya, "satir": 0, "tur": tur, "ad": ad, "guven": 100, "arac": "knip"}

        self.dosya("src/olu.ts", 'const ad = "olu"\n')
        self.dosya("manifest.json", '{"eklenti": "./src/olu"}\n')
        self.dosya("package.json", '{"dependencies": {"lodash": "1"}}\n')
        self.dosya("yol-haritasi/_durum/toplama.json", '{"ad": "yalniz"}\n')
        self.dosya("NOTLAR.md", "yalniz\n")
        b = [
            bulgu("kullanılmayan dosya", "src/olu.ts", "src/olu.ts"),
            bulgu("kullanılmayan bağımlılık", "package.json", "lodash"),
            bulgu("kullanılmayan dışa aktarım", "src/a.ts", "yalniz"),
        ]
        toplama_olu.dinamik_iz(self.kok, b)
        self.assertEqual(b[0]["iz"], ["manifest.json:1"])
        self.assertEqual(b[0]["guven"], 60)
        self.assertNotIn("iz", b[1])
        self.assertNotIn("iz", b[2])

    def test_salt_okuma_kipinde_yazma_yok(self) -> None:
        a = self.ayar
        a.salt_okuma = True
        with self.assertRaises(YhHata):
            toplama_olu.yaz(a, {"bulgular": [], "araclar": []}, "t")


if __name__ == "__main__":
    unittest.main()
