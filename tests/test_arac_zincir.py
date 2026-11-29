"""MOT-BAS-26e: araç denetimi yarım zincirde sorgudan sonra çalışır; kapat / koru / ekle önerisi tek onay turuna girer."""

import contextlib
import io
import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import arac, arac_uygula, olay, onaytur, yarim, zincir
from yolharitasi.cli import main


class AracZinciriTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        olay.yaz(self.ayar.durum_dizini, "yarim_agac", dal=1, yeni_alan=0, madde=0, karar=0)
        self.kurulum = yarim.kurulum_dugumu(self.ayar)
        (self.kok / "CLAUDE.md").write_text("# Örnek\n\nBlender eklentisi kullanılır.\n", encoding="utf-8", newline="\n")
        ayar = arac_uygula.ayar_yolu(self.kok)
        ayar.parent.mkdir(parents=True, exist_ok=True)
        ayar.write_text(json.dumps({"enabledPlugins": {"blender@x": True, "gereksiz@y": True}}), encoding="utf-8")
        (self.kok / "package.json").write_text(json.dumps({"dependencies": {"react": "1"}}), encoding="utf-8")

    def yh(self, *arg: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(io.StringIO()):
            kod = main(["--kok", str(self.kok), *arg])
        self.assertEqual(kod, 0, cikti.getvalue())
        return cikti.getvalue()

    def tur(self):  # type: ignore[no-untyped-def]
        k = self.harita().madde(self.kurulum)
        return next(c for c in k.cocuklar if c.deger("asama") == onaytur.ASAMA)

    def test_adim_sorgudan_sonra_gelir(self) -> None:
        kodlar = [k for k, _, _ in yarim.SIRA]
        self.assertEqual(kodlar.index("MOT-BAS-26e"), kodlar.index("MOT-SRG-1e") + 1)
        self.assertEqual(zincir.adim_kodu("arac"), "MOT-BAS-26e")

    def test_skill_asamasi_arac_asamasina_genisler(self) -> None:
        from yolharitasi import hat

        cikti = hat.skill_tara(self.ayar, "blender eklentisi", [self.kok / "yok"])
        self.assertIn("araç aşaması: 1 kapat", cikti)
        self.assertIn("yh arac denetle", cikti)

    def test_saglik_arac_hatirlatir(self) -> None:
        from yolharitasi import saglik

        self.assertTrue(any(x.startswith("araç denetimi: 1 kapatma adayı") for x in saglik.saglik(self.ayar)))
        arac_uygula.ayar_yolu(self.kok).write_text("{}", encoding="utf-8")
        self.assertFalse(any(x.startswith("araç denetimi") for x in saglik.saglik(self.ayar)))

    def test_tarama_kapat_koru_ekle(self) -> None:
        r = arac.tara(self.ayar)
        self.assertEqual([a.ad for a in r["kapat"]], ["gereksiz@y"])
        self.assertEqual(r["koru"], [("eklenti", "blender@x")])
        self.assertEqual([x[1] for x in r["ekle"]], ["playwright"])

    def test_oneriler_tek_onay_turunda_ve_zincir_kaydinda(self) -> None:
        cikti = self.yh("arac", "denetle", "--tur")
        self.assertIn("1 kapat, 1 koru, 1 ekle", cikti)
        self.assertEqual([k["konu"] for _, k in onaytur.bekleyenler(self.ayar)], ["arac"])
        self.assertEqual(self.tur().deger("bekleyen"), "1")
        self.assertIn("MOT-BAS-26e", zincir.oku(self.ayar)["adimlar"])
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), ["MOT-BAS-26e"])
        soru = self.yh("yarim", "tur")
        self.assertIn("araç önerileri", soru)
        soru = str(self.tur().deger("soru"))
        for parca in ("gereksiz@y", "Korunur: eklenti blender@x", "playwright"):
            self.assertIn(parca, soru)

    def test_onaysiz_ayara_yazilmaz_onayla_yazilir_yedekli(self) -> None:
        self.yh("arac", "denetle", "--tur")
        yol = arac_uygula.ayar_yolu(self.kok)
        self.assertTrue(json.loads(yol.read_text(encoding="utf-8"))["enabledPlugins"]["gereksiz@y"])
        self.yh("yarim", "tur")
        self.yh("cevap", self.tur().kod, "hepsi")
        veri = json.loads(yol.read_text(encoding="utf-8"))
        self.assertIs(veri["enabledPlugins"]["gereksiz@y"], False)
        self.assertIs(veri["enabledPlugins"]["blender@x"], True, "korunan dokunulmadı")
        self.assertEqual(len(arac_uygula.yedekler(self.kok)), 1)
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), [])

    def test_kapat_yoksa_kisiye_sorulmaz(self) -> None:
        (self.kok / "CLAUDE.md").write_text("blender ve gereksiz kullanılır\n", encoding="utf-8", newline="\n")
        cikti = self.yh("arac", "denetle", "--tur")
        self.assertIn("kişi onayı gerekmez", cikti)
        self.assertEqual(onaytur.bekleyenler(self.ayar), [])


if __name__ == "__main__":
    unittest.main()
