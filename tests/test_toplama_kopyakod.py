"""MOT-BAS-31d: kopya kod envanteri: jscpd kümeleri; araç yoksa kurulum adımı, kurmaz."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import toplama, toplama_kopyakod
from yolharitasi.hata import YhHata

RAPOR = json.dumps(
    {
        "duplicates": [
            {
                "format": "python",
                "lines": 12,
                "tokens": 90,
                "fragment": "def  a():\n  pass",
                "firstFile": {"name": "motor/a.py", "start": 10, "end": 22},
                "secondFile": {"name": "motor/b.py", "start": 3, "end": 15},
            },
            {
                "format": "python",
                "lines": 12,
                "tokens": 90,
                "fragment": "def a(): pass",
                "firstFile": {"name": "motor/a.py", "start": 10, "end": 22},
                "secondFile": {"name": "tests/c.py", "start": 40, "end": 52},
            },
            {
                "format": "typescript",
                "lines": 9,
                "tokens": 75,
                "fragment": "const x = 1",
                "firstFile": {"name": "src/x.ts", "startLoc": {"line": 5}, "endLoc": {"line": 14}},
                "secondFile": {"name": "src/y.ts", "start": 1, "end": 10},
            },
        ]
    }
)


class OkumaTesti(unittest.TestCase):
    def test_ayni_parca_tek_kume(self) -> None:
        k = toplama_kopyakod.rapor_oku(RAPOR, Path("."))
        self.assertEqual(len(k), 2)
        buyuk = k[0]
        yerler = [(y["dosya"], y["bas"]) for y in buyuk["yerler"]]
        self.assertEqual(yerler, [("motor/a.py", 10), ("motor/b.py", 3), ("tests/c.py", 40)])

    def test_baslangic_startloc_den(self) -> None:
        k = toplama_kopyakod.rapor_oku(RAPOR, Path("."))
        ts = next(x for x in k if x["bicim"] == "typescript")
        self.assertEqual(ts["yerler"][0], {"dosya": "src/x.ts", "bas": 5, "son": 14})

    def test_bozuk_rapor(self) -> None:
        self.assertEqual(toplama_kopyakod.rapor_oku("bozuk {", Path(".")), [])
        self.assertEqual(toplama_kopyakod.rapor_oku("[]", Path(".")), [])


class KopyaKodEnvanterTesti(KasaTesti):
    def dosya(self, yol: str, icerik: str = "x\n") -> None:
        p = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")

    def sahte(self, rc: int = 0, yaz: bool = True):  # type: ignore[no-untyped-def]
        cagrilar: list[list[str]] = []

        def calistir(argv: list[str], cwd: Path) -> tuple[int, str]:
            cagrilar.append(argv)
            if yaz:
                cikti = Path(argv[argv.index("--output") + 1])
                (cikti / "jscpd-report.json").write_text(RAPOR, encoding="utf-8")
            return rc, ""

        return calistir, cagrilar

    def test_calisir(self) -> None:
        self.dosya("motor/a.py")
        c, cagri = self.sahte()
        env = toplama_kopyakod.envanter(self.ayar, c, lambda k: "/x/" + k)
        self.assertEqual(env["araclar"][0]["durum"], "calisti")
        self.assertEqual(len(env["kumeler"]), 2)
        self.assertEqual(cagri[0][:3], ["npx", "jscpd", "."])
        self.assertIn("--silent", cagri[0])

    def test_rapor_proje_disina_yazilir(self) -> None:
        self.dosya("a.py")
        c, cagri = self.sahte()
        toplama_kopyakod.envanter(self.ayar, c, lambda k: "/x")
        cikti = Path(cagri[0][cagri[0].index("--output") + 1]).resolve()
        self.assertNotIn(self.kok.resolve(), cikti.parents)

    def test_arac_yoksa_calismaz_kurulum_adimi(self) -> None:
        self.dosya("a.py")
        c, cagri = self.sahte()
        env = toplama_kopyakod.envanter(self.ayar, c, lambda k: None)
        self.assertEqual(cagri, [])
        self.assertEqual(env["araclar"][0]["durum"], "yok")
        m = toplama_kopyakod.metin(env)
        self.assertIn("winget install OpenJS.NodeJS.LTS", m)
        self.assertIn("kurmadım", m)

    def test_kod_yoksa_gerekmez(self) -> None:
        self.dosya("notlar.md")
        c, cagri = self.sahte()
        env = toplama_kopyakod.envanter(self.ayar, c, lambda k: "/x")
        self.assertEqual(cagri, [])
        self.assertEqual(env["araclar"][0]["durum"], "gerekmez")

    def test_node_modules_sayilmaz(self) -> None:
        self.dosya("node_modules/x/a.js")
        c, cagri = self.sahte()
        toplama_kopyakod.envanter(self.ayar, c, lambda k: "/x")
        self.assertEqual(cagri, [])

    def test_arac_hatasi_kume_sayilmaz(self) -> None:
        self.dosya("a.py")
        c, _ = self.sahte(rc=2, yaz=False)
        env = toplama_kopyakod.envanter(self.ayar, c, lambda k: "/x")
        self.assertEqual(env["araclar"][0]["durum"], "hata")
        self.assertEqual(env["kumeler"], [])

    def test_kalem_kume_basina(self) -> None:
        self.dosya("a.py")
        c, _ = self.sahte()
        k = toplama_kopyakod.kalemler(toplama_kopyakod.envanter(self.ayar, c, lambda x: "/x"))
        self.assertEqual(len(k), 2)
        self.assertTrue(all(x["tur"] == "kopya_kod" and x["id"].startswith("kk.") for x in k))
        self.assertEqual(k[0]["ad"], "motor/a.py:10")
        self.assertIn("12 satırlık parça 3 yerde, 3 dosyada", k[0]["ozet"])

    def test_salt_okuma_dosya_degismez(self) -> None:
        self.dosya("a.py")
        once = sorted(p.relative_to(self.kok).as_posix() for p in self.kok.rglob("*") if p.is_file())
        c, _ = self.sahte()
        toplama_kopyakod.envanter(self.ayar, c, lambda k: "/x")
        sonra = sorted(p.relative_to(self.kok).as_posix() for p in self.kok.rglob("*") if p.is_file())
        self.assertEqual(once, sonra)

    def test_yaz_ote_turleri_korur_ve_panelde(self) -> None:
        self.dosya("a.py")
        yol = toplama.veri_yolu(self.ayar)
        yol.parent.mkdir(parents=True, exist_ok=True)
        eski = {"envanter": {"dal": 2}, "kalemler": [{"id": "dal.x", "tur": "dal", "ad": "x"}]}
        yol.write_text(json.dumps(eski), encoding="utf-8")
        c, _ = self.sahte()
        env = toplama_kopyakod.envanter(self.ayar, c, lambda k: "/x")
        toplama_kopyakod.yaz(self.ayar, env, "t1")
        toplama_kopyakod.yaz(self.ayar, env, "t2")
        v = json.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual(v["envanter"], {"dal": 2, "kopya_kod": 2})
        self.assertEqual([k["tur"] for k in v["kalemler"]].count("kopya_kod"), 2)
        p = toplama.panel(self.ayar)
        assert p is not None
        self.assertEqual(next(s["sayi"] for s in p["sayilar"] if s["tur"] == "kopya_kod"), 2)

    def test_salt_okuma_kipinde_yazma_yok(self) -> None:
        a = self.ayar
        a.salt_okuma = True
        with self.assertRaises(YhHata):
            toplama_kopyakod.yaz(a, {"kumeler": [], "araclar": []}, "t")


if __name__ == "__main__":
    unittest.main()
