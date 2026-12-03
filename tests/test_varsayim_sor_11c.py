"""MOT-SRG-11c (F-0047): `yh sor varsayimlar` niyeti; açık varsayımlar en eski önce, çıktı ≤ 1 KB."""

from __future__ import annotations

import io
import json
import os
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import beyin, cli, varsayim


class VarsayimSorTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        for ad in ("YH_KOS_SURUCU", "YH_KUYRUK_UYGULA"):
            os.environ.pop(ad, None)

    def yh(self, *argv: str) -> tuple[int, str]:
        cikti, hata = io.StringIO(), io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), *argv])
        return kod, cikti.getvalue() + hata.getvalue()

    def zaman_yaz(self, zamanlar: dict[str, str]) -> None:
        p = self.ayar.durum_dizini / varsayim.DOSYA
        ham = json.loads(p.read_text(encoding="utf-8"))
        for g in ham["varsayimlar"]:
            g["zaman"] = zamanlar.get(g["id"], g["zaman"])
        p.write_text(json.dumps(ham, ensure_ascii=False), encoding="utf-8")

    def test_niyet_listede_ve_serbest_metin_eslenir(self) -> None:
        self.assertIn("varsayimlar", beyin.NIYETLER)
        self.assertEqual(beyin.niyet_bul("Açık varsayımlar neler?"), "varsayimlar")
        self.assertEqual(beyin.niyet_bul("Kararın dayandığı varsayım ne?"), "varsayimlar")

    def test_bos_kayit_kisa_cevap(self) -> None:
        s = beyin.sor(self.ayar, "varsayimlar")
        self.assertIn("Varsayım kaydı boş", s)

    def test_yalniz_acik_en_eski_once(self) -> None:
        a, _ = varsayim.ekle(self.ayar, "birinci varsayım", "test a")
        b, _ = varsayim.ekle(self.ayar, "ikinci varsayım", "test b", ["K-0012"])
        c, _ = varsayim.ekle(self.ayar, "üçüncü varsayım", "test c")
        varsayim.sonuc(self.ayar, c.id, "curudu", "ölçüm: 3 makinede düştü")
        self.zaman_yaz({a.id: "2026-12-03T10:00:00", b.id: "2026-11-01T10:00:00"})
        s = beyin.sor(self.ayar, "varsayimlar")
        self.assertIn("Açık varsayım 2", s)
        self.assertIn("çürüdü 1", s)
        self.assertNotIn("üçüncü", s, "kapanan varsayım listede yok")
        self.assertLess(s.index(b.id), s.index(a.id), "en eski önce")
        self.assertIn("2026-11-01", s)
        self.assertIn("dayanan K-0012", s)

    def test_hepsi_kapali(self) -> None:
        v, _ = varsayim.ekle(self.ayar, "tek varsayım", "test")
        varsayim.sonuc(self.ayar, v.id, "dogrulandi", "test geçti 5/5")
        s = beyin.sor(self.ayar, "varsayimlar")
        self.assertTrue(s.startswith("Açık varsayım yok"), s)
        self.assertIn("doğrulandı 1", s)

    def test_cikti_1kb_asmaz_sigmayan_sayilir(self) -> None:
        for i in range(40):
            varsayim.ekle(self.ayar, f"uzun varsayım {i:02d} " + "ğüşıöç " * 40, "pahalı olmayan test " * 10)
        s = beyin.sor(self.ayar, "varsayimlar")
        self.assertLessEqual(len(s.encode("utf-8")), 1024)
        self.assertIn("Açık varsayım 40", s)
        self.assertRegex(s, r"… \+\d+ daha: yh varsayim liste$")
        gosterilen = s.count("\n- ")
        self.assertGreater(gosterilen, 0)
        self.assertIn(f"+{40 - gosterilen} daha", s)
        self.assertIn("V-0001", s, "en eski (ilk eklenen) görünür")

    def test_cli_sor_niyeti(self) -> None:
        varsayim.ekle(self.ayar, "komut varsayımı", "dene")
        kod, cikti = self.yh("sor", "varsayimlar")
        self.assertEqual(kod, 0, cikti)
        self.assertIn("komut varsayımı", cikti)

