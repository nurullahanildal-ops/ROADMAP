import json
import tempfile
import unittest
from pathlib import Path

from yolharitasi import arac_uygula as au
from yolharitasi.hata import YhHata


def _ayar(kok: Path) -> dict:
    return json.loads(au.ayar_yolu(kok).read_text(encoding="utf-8"))


class AracUygulaTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.kok = Path(self._t.name)
        self.addCleanup(self._t.cleanup)

    def _baslangic(self, veri: dict) -> None:
        au.ayar_yolu(self.kok).parent.mkdir(parents=True)
        au.ayar_yolu(self.kok).write_text(json.dumps(veri), encoding="utf-8")

    def test_soru_tek_tur_ve_kapsam_etiketi(self) -> None:
        m = au.soru([au.Aday("mcp", "x", "kullanılmıyor"), au.Aday("kanca", "k", kapsam="kullanici")])
        self.assertIn("1. mcp x — kullanılmıyor", m)
        self.assertIn("yalnız öneri", m)

    def test_secim_coz(self) -> None:
        self.assertEqual(au.secim_coz("hepsi", 3), [0, 1, 2])
        self.assertEqual(au.secim_coz("yok", 3), [])
        self.assertEqual(au.secim_coz("3, 1 3", 3), [2, 0])
        with self.assertRaises(YhHata):
            au.secim_coz("5", 3)
        with self.assertRaises(YhHata):
            au.secim_coz("belki", 3)

    def test_yazar_yedek_alir_geri_alir(self) -> None:
        ilk = {"model": "sonnet", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "py eski_kanca.py"}]}]}}
        self._baslangic(ilk)
        adaylar = [
            au.Aday("kanca", "eski_kanca"),
            au.Aday("eklenti", "foo@bar"),
            au.Aday("mcp", "sunucu"),
            au.Aday("skill", "gereksiz"),
        ]
        s = au.uygula(self.kok, adaylar, [0, 1, 2, 3])
        self.assertEqual(len(s["yazilan"]), 4)
        v = _ayar(self.kok)
        self.assertEqual(v["model"], "sonnet")
        self.assertNotIn("hooks", v)
        self.assertIs(v["enabledPlugins"]["foo@bar"], False)
        self.assertEqual(v["disabledMcpjsonServers"], ["sunucu"])
        self.assertEqual(v["permissions"]["deny"], ["Skill(gereksiz)"])
        self.assertEqual(len(au.yedekler(self.kok)), 1)
        self.assertIsNotNone(au.geri_al(self.kok))
        self.assertEqual(_ayar(self.kok), ilk)
        self.assertEqual(au.yedekler(self.kok), [])

    def test_dosya_yokken_geri_al_siler(self) -> None:
        au.uygula(self.kok, [au.Aday("mcp", "m")], [0])
        self.assertTrue(au.ayar_yolu(self.kok).exists())
        au.geri_al(self.kok)
        self.assertFalse(au.ayar_yolu(self.kok).exists())

    def test_kullanici_duzeyi_dosyaya_dokunmaz(self) -> None:
        a = au.Aday("eklenti", "u@v", kapsam="kullanici")
        s = au.uygula(self.kok, [a], [0])
        self.assertEqual(s["oneri"], [a])
        self.assertFalse(au.ayar_yolu(self.kok).exists())
        self.assertIsNone(s["yedek"])
        self.assertIn("elle kapat", au.ozet(s))

    def test_secilmeyen_yazilmaz_ve_tekrar_degismez(self) -> None:
        adaylar = [au.Aday("mcp", "a"), au.Aday("mcp", "b")]
        au.uygula(self.kok, adaylar, [1])
        self.assertEqual(_ayar(self.kok)["disabledMcpjsonServers"], ["b"])
        s = au.uygula(self.kok, adaylar, [1])
        self.assertEqual(s["degismedi"], [adaylar[1]])
        self.assertIsNone(s["yedek"])
        self.assertEqual(len(au.yedekler(self.kok)), 1)

    def test_bozuk_ayar_dokunulmaz(self) -> None:
        au.ayar_yolu(self.kok).parent.mkdir(parents=True)
        au.ayar_yolu(self.kok).write_text("{bozuk", encoding="utf-8")
        with self.assertRaises(YhHata):
            au.uygula(self.kok, [au.Aday("mcp", "m")], [0])
        self.assertEqual(au.ayar_yolu(self.kok).read_text(encoding="utf-8"), "{bozuk")
        self.assertEqual(au.yedekler(self.kok), [])

    def test_kanca_projede_yoksa_degismedi(self) -> None:
        self._baslangic({"model": "x"})
        s = au.uygula(self.kok, [au.Aday("kanca", "yok_boyle")], [0])
        self.assertEqual(len(s["degismedi"]), 1)
        self.assertEqual(_ayar(self.kok), {"model": "x"})

    def test_gecersiz_aday(self) -> None:
        with self.assertRaises(YhHata):
            au.Aday("bilinmez", "x")
        with self.assertRaises(YhHata):
            au.Aday("mcp", " ")


if __name__ == "__main__":
    unittest.main()
