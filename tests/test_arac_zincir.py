"""MOT-BAS-26e + MOT-BAS-71e: araç denetimi v2 yarım zincirde sorgudan sonra çalışır; yeni hatta skill aşaması aynı yolu
kullanır. Çıktı: proje profili + kategori başına ekle / koru / kapat + neden + nereye yazılır; kapat tek onay turuna girer.

Uçtan uca: örnek kasa, izole ev dizini, sahte oturum kaydı (kullanım ölçülür) ile profil → envanter → kullanım → karar →
onay turu → yedekli yazım."""

import contextlib
import io
import json
import os
import re
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import arac, arac_uygula, olay, onaytur, yarim, zincir
from yolharitasi.cli import main


def _arac_kaydi(ad: str) -> str:
    blok = {"type": "tool_use", "name": ad, "input": {}}
    return json.dumps({"type": "assistant", "timestamp": "2026-01-01T00:00:00Z", "message": {"content": [blok]}})


class AracZinciriTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        # izole ev: gerçek kullanıcının araçları ve oturum kayıtları teste girmesin
        self.ev = self._gecici / "ev"
        self.ev.mkdir()
        yama = mock.patch.object(Path, "home", return_value=self.ev)
        yama.start()
        self.addCleanup(yama.stop)
        self.kayit = self._gecici / "cfg" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.kok))
        self.kayit.mkdir(parents=True)
        cfg = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self._gecici / "cfg")})
        cfg.start()
        self.addCleanup(cfg.stop)
        self.oturum(_arac_kaydi("Read"))

        olay.yaz(self.ayar.durum_dizini, "yarim_agac", dal=1, yeni_alan=0, madde=0, karar=0)
        self.kurulum = yarim.kurulum_dugumu(self.ayar)
        (self.kok / "CLAUDE.md").write_text("# Örnek\n\nBlender eklentisi kullanılır.\n", encoding="utf-8", newline="\n")
        ayar = arac_uygula.ayar_yolu(self.kok)
        ayar.parent.mkdir(parents=True, exist_ok=True)
        # blender: yazıda anılıyor → yalnız aday (MOT-DVR-1b); postgres: tablo tanır, profil gerektirmez, kullanılmamış → kapat;
        # bilinmez: tablo tanımıyor → belirsiz → koru
        eklenti = {"blender@x": True, "postgres@y": True, "bilinmez@z": True}
        ayar.write_text(json.dumps({"enabledPlugins": eklenti}), encoding="utf-8")
        (self.kok / "package.json").write_text(json.dumps({"dependencies": {"react": "1"}}), encoding="utf-8")

    def oturum(self, *satir: str, ad: str = "s1") -> None:
        (self.kayit / f"{ad}.jsonl").write_text("\n".join(satir) + "\n", encoding="utf-8")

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

    def test_tarama_v2_karar(self) -> None:
        r = arac.tara(self.ayar)
        self.assertEqual([a.ad for a in r["kapat"]], ["postgres@y"])
        self.assertEqual(r["koru"], [("eklenti", "blender@x"), ("eklenti", "bilinmez@z")])
        nedenler = {k.kalem.ad: k.neden for k in r["kararlar"]}
        self.assertIn(arac.ADAY_NOTU, nedenler["blender@x"])
        self.assertEqual(r["aday"], [("eklenti", "blender@x")])
        self.assertIn("belirsiz", nedenler["bilinmez@z"])
        ekle = [(t, a) for t, a, _ in r["ekle"]]
        self.assertIn(("mcp", "playwright"), ekle)
        self.assertIn(("skill", "frontend-design"), ekle)

    def test_kullanilan_kapatilmaz(self) -> None:
        self.oturum(_arac_kaydi("mcp__plugin_postgres_db__sorgu"), ad="s2")
        r = arac.tara(self.ayar)
        self.assertEqual(r["kapat"], [])

    def test_kayit_yoksa_kapat_yok(self) -> None:
        for y in self.kayit.glob("*.jsonl"):
            y.unlink()
        r = arac.tara(self.ayar)
        self.assertEqual(r["kapat"], [], "kullanım ölçülemedi: kapat önerilmez")
        self.assertIn(("eklenti", "postgres@y"), r["koru"])

    def test_cikti_profil_kategori_nereye(self) -> None:
        m = arac.metin(arac.tara(self.ayar))
        satir = m.splitlines()
        self.assertTrue(satir[0].startswith("profil: dil "), m)
        self.assertIn("altyapı react", satir[0])
        self.assertIn("- mcp: ekle playwright", m)
        self.assertIn(".mcp.json", m)
        self.assertIn(".claude/skills/<ad>/SKILL.md", m)
        eklenti = next(s for s in satir if s.startswith("- eklenti:"))
        self.assertIn("2 belirsiz", eklenti)
        self.assertIn("gerekli sayılmaz): eklenti blender@x", m)
        self.assertIn("kapat eklenti postgres@y (proje gerektirmiyor ve hiç kullanılmamış)", eklenti)
        self.assertIn("1. eklenti postgres@y", m)

    def test_kullanici_duzeyi_salt_okunur_oneri(self) -> None:
        skill = self.ev / ".claude" / "skills" / "dagitim"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: dagitim\ndescription: x\n---\n", encoding="utf-8")
        r = arac.tara(self.ayar)
        k = next(a for a in r["kapat"] if a.ad == "dagitim")
        self.assertEqual(k.kapsam, "kullanici")
        self.assertIn("yh yazmaz", arac.metin(r))

    def test_yeni_hat_ayni_yolu_kullanir(self) -> None:
        from yolharitasi import hat

        cikti = hat.skill_tara(self.ayar, "blender eklentisi", [self.kok / "yok"])
        self.assertIn("araç aşaması: 1 kapat, 2 koru", cikti)
        self.assertIn("yh arac denetle", cikti)
        self.assertIn("profil: dil ", cikti)
        self.assertIn("mcp playwright", cikti)
        with mock.patch.object(arac, "tara", wraps=arac.tara) as casus:
            hat.skill_tara(self.ayar, "blender eklentisi", [self.kok / "yok"])
            self.yh("arac", "denetle", "--tur")
        self.assertEqual(casus.call_count, 2, "yeni hat ve yarım zincir aynı arac.tara")

    def test_saglik_arac_hatirlatir(self) -> None:
        from yolharitasi import saglik

        self.assertTrue(any(x.startswith("araç denetimi: 1 kapatma adayı") for x in saglik.saglik(self.ayar)))
        arac_uygula.ayar_yolu(self.kok).write_text("{}", encoding="utf-8")
        self.assertFalse(any(x.startswith("araç denetimi") for x in saglik.saglik(self.ayar)))

    def test_oneriler_tek_onay_turunda_ve_zincir_kaydinda(self) -> None:
        cikti = self.yh("arac", "denetle", "--tur")
        self.assertIn("1 kapat, 2 koru", cikti)
        self.assertEqual([k["konu"] for _, k in onaytur.bekleyenler(self.ayar)], ["arac"])
        self.assertEqual(self.tur().deger("bekleyen"), "1")
        self.assertIn("MOT-BAS-26e", zincir.oku(self.ayar)["adimlar"])
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), ["MOT-BAS-26e"])
        soru = self.yh("yarim", "tur")
        self.assertIn("araç önerileri", soru)
        soru = str(self.tur().deger("soru"))
        for parca in ("postgres@y", "profil: dil", "playwright", "gerekli sayılmaz): eklenti blender@x"):
            self.assertIn(parca, soru)

    def test_onaysiz_ayara_yazilmaz_onayla_yazilir_yedekli(self) -> None:
        self.yh("arac", "denetle", "--tur")
        yol = arac_uygula.ayar_yolu(self.kok)
        self.assertTrue(json.loads(yol.read_text(encoding="utf-8"))["enabledPlugins"]["postgres@y"])
        self.yh("yarim", "tur")
        self.yh("cevap", self.tur().kod, "hepsi")
        veri = json.loads(yol.read_text(encoding="utf-8"))
        self.assertIs(veri["enabledPlugins"]["postgres@y"], False)
        self.assertIs(veri["enabledPlugins"]["blender@x"], True, "korunan dokunulmadı")
        self.assertIs(veri["enabledPlugins"]["bilinmez@z"], True, "belirsiz dokunulmadı")
        self.assertEqual(len(arac_uygula.yedekler(self.kok)), 1)
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), [])

    def test_kapat_yoksa_kisiye_sorulmaz(self) -> None:
        ayar = arac_uygula.ayar_yolu(self.kok)
        ayar.write_text(json.dumps({"enabledPlugins": {"bilinmez@z": True}}), encoding="utf-8")
        cikti = self.yh("arac", "denetle", "--tur")
        self.assertIn("kişi onayı gerekmez", cikti)
        self.assertIn("profil: dil", cikti)
        self.assertEqual(onaytur.bekleyenler(self.ayar), [])


if __name__ == "__main__":
    unittest.main()
