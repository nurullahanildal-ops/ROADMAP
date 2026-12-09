"""EKO-CKR-2a / 2b: ekosistem grafiği ve etki sorgusu."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, gorunum
from yolharitasi.eko import grafik
from yolharitasi.eko.grafik import Kenar

BELGE = {
    "bicim": 2,
    "proje": [
        {"ad": "ana", "gorunen": "Ana Proje", "modul": {"cekirdek": "src/cekirdek"}},
        {"ad": "alt", "ust": "ana"},
    ],
    "makine": [{"ad": "kutu"}],
    "ajan": [{"ad": "isci", "model": "m1", "skiller": ["s1"]}],
    "skill": [{"ad": "s1"}],
    "mcp": [{"ad": "arac"}],
    "sorun": [{"id": "S-1", "baslik": "Bozuk", "proje": "alt"}],
    "varlik": [{"ad": "logo", "proje": "ana"}],
}


class GrafikTesti(unittest.TestCase):
    def test_dugumler_ve_kenarlar(self) -> None:
        g = grafik.kur([("a.toml", BELGE)])
        self.assertEqual(g.hatalar, [])
        self.assertEqual(g.dugumler["proje:ana"].ad, "Ana Proje")
        self.assertEqual(g.dugumler["sorun:S-1"].ad, "Bozuk")
        for no in ("bilgisayar:kutu", "mcp:arac", "model:m1", "varlık:logo", "modül:ana/cekirdek"):
            self.assertIn(no, g.dugumler)
        self.assertEqual(
            g.kenarlar,
            {
                Kenar("ekosistem:ekosistem", "sahiptir", "proje:ana"),
                Kenar("proje:ana", "sahiptir", "proje:alt"),
                Kenar("proje:ana", "sahiptir", "modül:ana/cekirdek"),
                Kenar("proje:ana", "sahiptir", "varlık:logo"),
                Kenar("ajan:isci", "çağırır", "skill:s1"),
                Kenar("ajan:isci", "bağımlıdır", "model:m1"),
                Kenar("sorun:S-1", "etkiler", "proje:alt"),
            },
        )

    def test_dosya_sirasi_onemsiz(self) -> None:
        a = ("a.toml", {"bicim": 1, "sorun": [{"id": "S-1", "baslik": "x", "proje": "p"}]})
        b = ("b.toml", {"bicim": 1, "proje": [{"ad": "p"}]})
        self.assertEqual(grafik.kur([a, b]).sozluk(), grafik.kur([b, a]).sozluk())

    def test_bozuk_kayit_yalniz_kendini_dusurur(self) -> None:
        g = grafik.kur(
            [
                ("a.toml", {"bicim": 1, "proje": [{"tur": "x"}, {"ad": "p"}, {"ad": "p"}]}),
                ("b.toml", {"bicim": 9}),
                ("c.toml", {"bicim": 1, "varlik": [{"ad": "v", "proje": "yok"}]}),
            ]
        )
        self.assertIn("proje:p", g.dugumler)
        self.assertIn("varlık:v", g.dugumler)
        metin = "\n".join(g.hatalar)
        for parca in ("zorunlu alan eksik", "yinelenen ad", "b.toml", "kayıtsız proje: yok"):
            self.assertIn(parca, metin)

    def test_bilinmeyen_tur_ve_iliski(self) -> None:
        g = grafik.Grafik()
        no = g.dugum_ekle("sunucu", "s")
        with self.assertRaises(ValueError):
            g.dugum_ekle("uydurma", "x")
        with self.assertRaises(ValueError):
            g.kenar_ekle(no, "uydurma", no)
        with self.assertRaises(ValueError):
            g.kenar_ekle(no, "etkiler", "sunucu:yok")
        self.assertEqual(len(grafik.DUGUM_TURLERI), 14)
        self.assertEqual(len(grafik.ILISKILER), 10)

    def test_yaz(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            dizin = Path(t) / "eko"
            self.assertIsNone(grafik.yaz(dizin))
            self.assertFalse(dizin.exists())
            dizin.mkdir()
            self.assertIsNone(grafik.yaz(dizin))
            (dizin / "projeler.toml").write_bytes(b'bicim = 1\n[[proje]]\nad = "p"\n')
            (dizin / "kirik.toml").write_bytes(b"[[")
            yol = grafik.yaz(dizin)
            assert yol is not None
            ham = yol.read_bytes()
            self.assertNotIn(b"\r", ham)
            veri = json.loads(ham)
            self.assertEqual([d["id"] for d in veri["dugumler"]], ["ekosistem:ekosistem", "proje:p"])
            self.assertIn("kirik.toml", veri["hatalar"][0])
            damga = yol.stat().st_mtime_ns
            grafik.yaz(dizin)
            self.assertEqual(yol.stat().st_mtime_ns, damga)


class EtkiTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.g = grafik.kur([("a.toml", BELGE)])

    def _etki(self, no: str) -> dict[str, int]:
        return {e.id: e.uzaklik for e in grafik.etki(self.g, no)}

    def test_gecisli_ve_yonlu(self) -> None:
        self.assertEqual(self._etki("skill:s1"), {"ajan:isci": 1})
        self.assertEqual(self._etki("ajan:isci"), {})
        self.assertEqual(self._etki("sorun:S-1"), {"proje:alt": 1, "proje:ana": 2})
        self.assertEqual(self._etki("modül:ana/cekirdek"), {"proje:ana": 1})

    def test_ileri_iki_yon_ve_dongu(self) -> None:
        g = grafik.Grafik()
        a, b, c = (g.dugum_ekle("sunucu", ad) for ad in "abc")
        g.kenar_ekle(a, "üretir", b)
        g.kenar_ekle(b, "çakışabilir", c)
        g.kenar_ekle(c, "yapılandırır", a)
        self.assertEqual([(e.id, e.uzaklik) for e in grafik.etki(g, a)], [(b, 1), (c, 2)])
        self.assertEqual([e.id for e in grafik.etki(g, c)], [a, b])

    def test_bul(self) -> None:
        self.assertEqual(grafik.bul(self.g, "isci"), "ajan:isci")
        with self.assertRaisesRegex(ValueError, "bilinmeyen"):
            grafik.bul(self.g, "yok")
        self.g.dugum_ekle("sunucu", "isci")
        with self.assertRaisesRegex(ValueError, "birden çok"):
            grafik.bul(self.g, "isci")

    def test_sorun_oteki_projeye_tek_kimlikle_gorev(self) -> None:
        veri = grafik.etki_verisi(self.g, "S-1")
        self.assertEqual(
            veri["gorevler"], [{"sorun": "S-1", "proje": "ana", "komut": 'yh fikir "[S-1] Bozuk" --motor "ana"'}]
        )
        self.assertIn('--motor "ana"', grafik.etki_metni(veri))
        self.assertEqual(grafik.etki_verisi(self.g, "s1")["gorevler"], [])


class EtkiKomutTesti(KasaTesti):
    def _calistir(self, *argv: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", "etki", *argv])
        return kod, cikti.getvalue()

    def test_komut(self) -> None:
        dizin = self.ayar.harita / "eko"
        dizin.mkdir()
        (dizin / "k.toml").write_bytes(
            b'bicim = 2\n[[proje]]\nad = "p"\n[[proje]]\nad = "q"\nust = "p"\n'
        )
        kod, cikti = self._calistir("q", "--json")
        self.assertEqual(kod, 0)
        self.assertEqual([e["id"] for e in json.loads(cikti)["etkilenen"]], ["proje:p"])
        kod, cikti = self._calistir("q")
        self.assertIn("1 düğüm etkilenir", cikti)
        self.assertFalse((dizin / grafik.DOSYA).exists())
        self.assertNotEqual(self._calistir("yok")[0], 0)
        self.assertNotEqual(self._calistir()[0], 0)


class UretTesti(KasaTesti):
    def test_uret_grafigi_yazar(self) -> None:
        dizin = self.ayar.harita / "eko"
        self.assertNotIn(dizin / grafik.DOSYA, gorunum.uret(self.ayar))
        self.assertFalse(dizin.exists())
        dizin.mkdir()
        (dizin / "projeler.toml").write_bytes(b'bicim = 1\n[[proje]]\nad = "p"\n')
        self.assertIn(dizin / grafik.DOSYA, gorunum.uret(self.ayar))
        self.assertTrue((dizin / grafik.DOSYA).is_file())


if __name__ == "__main__":
    unittest.main()
