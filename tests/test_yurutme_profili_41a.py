from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))

from yolharitasi.eko import model_degerlendirme, yurutme


class YurutmeProfiliTesti(unittest.TestCase):
    def profil(self, **degisiklikler):
        degerler = {
            "model": "lm-studio/gemma-4-12b-it-qat",
            "rol": "yazilim",
            "motor": "claude-code-cli",
            "motor_surumu": "2.0.0",
            "saglayici_rotasi": "omniroute/local",
            "arac_protokolu": "claude-cli-jsonl",
            "adapter_surumu": "1",
            "izin_profili": "yh-default-v1",
            "yetenekler": {"filesystem_read": "documented", "mcp": "unknown"},
            "izinler": {"read": True, "write": True, "paid_api": False},
        }
        degerler.update(degisiklikler)
        return yurutme.YurutmeProfili(**degerler)

    def test_model_rol_motor_ve_surumu_bagimsiz_kimlige_girer(self):
        p = self.profil()
        self.assertEqual(p.model, "lm-studio/gemma-4-12b-it-qat")
        self.assertEqual(p.rol, "yazilim")
        self.assertEqual(p.motor, "claude-code-cli")
        self.assertEqual(len(p.kimlik), 64)
        self.assertEqual(p.kimlik, self.profil().kimlik)
        self.assertNotEqual(p.kimlik, self.profil(motor="opencode").kimlik)
        self.assertNotEqual(p.kimlik, self.profil(model="cfp/model-x").kimlik)
        self.assertNotEqual(p.kimlik, self.profil(rol="arastirma").kimlik)
        self.assertNotEqual(p.kimlik, self.profil(izinler={"read": True}).kimlik)

    def test_bilinmeyen_yetenek_ve_izin_varsayilan_kapali(self):
        p = self.profil(yetenekler={"mcp": "unknown"}, izinler={})
        self.assertFalse(p.izinli("read"))
        self.assertFalse(p.izinli("paid_api"))
        self.assertFalse(p.yetenek_dogrulandi("mcp"))
        self.assertFalse(p.izinli("delete"))

    def test_yetenek_dogrulanmadan_acik_izin_de_uygulanmaz(self):
        p = self.profil(izinler={"read": True, "mcp": True}, yetenekler={"mcp": "documented"})
        self.assertFalse(p.izinli("read"))
        self.assertFalse(p.izinli("mcp"))

    def test_ucretli_api_icin_hem_acik_izin_hem_kullanici_onayi_gerekir(self):
        p = self.profil(izinler={"paid_api": True})
        self.assertFalse(p.izinli("paid_api"))
        p = self.profil(izinler={"paid_api": True}, ucretli_api_onayi=True)
        self.assertTrue(p.izinli("paid_api"))

    def test_izin_icin_acik_izin_ve_gecmis_yetenek_gerekir(self):
        p = self.profil(yetenekler={"filesystem_read": "unknown"}, izinler={"read": True})
        self.assertFalse(p.izinli("read", yetenek="filesystem_read"))
        kanit = yurutme.yetenek_kaydi(p, "filesystem_read", "passed", kanit_referanslari=("ev-read-1",))
        defter = yurutme.YetenekDefteri.kayitlardan([kanit])
        self.assertTrue(p.izinli("read", yetenek="filesystem_read", defter=defter))

    def test_durumlar_sinirli(self):
        for durum in ("unknown", "documented", "failed", "blocked"):
            self.profil(yetenekler={"mcp": durum})
        for durum in ("available", "passed"):  # passed yalnız kanıtlı kayıttan gelir
            with self.assertRaises(ValueError):
                self.profil(yetenekler={"mcp": durum})

    def test_alt_ajan_izin_profili_acikca_verilmeden_kabul_edilmez(self):
        p = self.profil(alt_ajan_izin_profilleri=())
        self.assertFalse(p.alt_ajan_izinli("researcher"))
        p = self.profil(alt_ajan_izin_profilleri=("researcher:readonly-v1",))
        self.assertTrue(p.alt_ajan_izinli("researcher:readonly-v1"))

    def test_jsonl_degerlendirmesi_birlesik_kombinasyonu_kayit_eder_gizli_degerleri_yazmaz(self):
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp)
            ayar = type("Ayar", (), {"durum_dizini": kok, "kok": kok})()
            profil = self.profil()
            kayit = yurutme.yetenek_kaydi(
                profil, kategori="mcp", durum="blocked", hata=RuntimeError("Bearer VERY_SECRET"),
                kanit_referanslari=("mcp-probe-17",),
            )
            yurutme.kaydet_yetenek(ayar, kayit)
            yol = kok / "eko" / "model-degerlendirme.jsonl"
            ham = yol.read_text(encoding="utf-8")
            self.assertNotIn("VERY_SECRET", ham)
            self.assertNotIn("Bearer", ham)
            sonuc = json.loads(ham)
            self.assertEqual(sonuc["profil"]["kimlik"], profil.kimlik)
            self.assertEqual(sonuc["profil"]["motor"], "claude-code-cli")
            self.assertEqual(sonuc["durum"], "blocked")
            self.assertEqual(sonuc["hata_sinifi"], "RuntimeError")
            self.assertEqual(sonuc["kanit_referanslari"], ["mcp-probe-17"])
            self.assertEqual(model_degerlendirme.sonuclar(ayar), [sonuc])
            self.assertEqual(model_degerlendirme.ozet(ayar)["modeller"], {})

    def test_eski_model_jsonl_kaydi_ayni_sekilde_ozetlenir(self):
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp)
            ayar = type("Ayar", (), {"durum_dizini": kok, "kok": kok})()
            yol = kok / "eko" / "model-degerlendirme.jsonl"
            yol.parent.mkdir(parents=True)
            eski = {"model": "ornek-model", "kategori": "turkce", "durum": "passed", "zaman": "2026-12-12T00:00:00+00:00"}
            yol.write_text(json.dumps(eski) + "\n", encoding="utf-8")
            self.assertEqual(model_degerlendirme.ozet(ayar)["modeller"]["ornek-model"]["kategori"]["turkce"]["durum"], "passed")

    def test_hassas_ve_serbest_metin_kanit_referansi_reddedilir(self):
        with self.assertRaises(ValueError):
            yurutme.yetenek_kaydi(self.profil(), "mcp", "passed", kanit_referanslari=("token=abc",))

    def test_claude_adapter_mevcut_calistiricinin_arguman_ve_sonucunu_korur(self):
        cagri = []

        def mevcut(*args):
            cagri.append(args)
            return 0, "ayni cikti"

        sonuc = yurutme.claude_adapter(mevcut, "ayar", "istem", "sonnet", "high", 2)
        self.assertEqual(sonuc, (0, "ayni cikti"))
        self.assertEqual(cagri, [("ayar", "istem", "sonnet", "high", 2)])


if __name__ == "__main__":
    unittest.main()
