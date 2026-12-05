"""Kaldırma ve güncelleme (YAY-HER-1i): kur sonra kaldır, kullanıcı klasörü kurulum öncesiyle aynı; biçim göçü."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import kur_kullanici

from yolharitasi import BICIM, goc
from yolharitasi.dosya import gecici_sil
from yolharitasi.hata import YhHata

KOK = Path(__file__).resolve().parent.parent


def anlik(kok: Path) -> dict[str, bytes | None]:
    """Klasörün tam hâli: her dosyanın baytları, her klasör (None)."""
    if not kok.exists():
        return {}
    return {
        p.relative_to(kok).as_posix(): (p.read_bytes() if p.is_file() else None) for p in sorted(kok.rglob("*"))
    }


KULLANICI_AYARI = (
    '{\r\n  "model": "opus",\r\n  "hooks": {\r\n    "Stop": [\r\n      {"hooks": [{"type": "command", '
    '"command": "baska-kanca"}]}\r\n    ]\r\n  },\r\n  "statusLine": {"type": "command", "command": "benim"}\r\n}\r\n'
)


class KaldirTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-kaldir-"))
        self.addCleanup(gecici_sil, self.d)
        self.cl = self.d / ".claude"

    def _kur_kaldir(self, sor: object = None) -> tuple[dict[str, bytes | None], dict[str, bytes | None]]:
        once = anlik(self.cl)
        kur_kullanici.kur(KOK, self.cl, sor=sor, py="python3")  # type: ignore[arg-type]
        self.assertNotEqual(anlik(self.cl), once, "kurulum bir şey yazmalı")
        self.assertTrue((self.cl / kur_kullanici.KAYIT).is_file())
        kur_kullanici.kaldir(KOK, self.cl)
        return once, anlik(self.cl)

    def test_bos_klasor_kur_kaldir_ayni(self) -> None:
        once, sonra = self._kur_kaldir(sor=lambda s: True)  # durum satırı da eklenir
        self.assertEqual(sonra, once)
        self.assertFalse(self.cl.exists(), "kurulumun yarattığı ~/.claude da gider")

    def test_dolu_klasor_kur_kaldir_bayt_bayt_ayni(self) -> None:
        (self.cl / "skills" / "baska").mkdir(parents=True)
        (self.cl / "skills" / "baska" / "SKILL.md").write_text("benim skill'im\n", encoding="utf-8")
        (self.cl / "commands").mkdir()
        (self.cl / "commands" / "benim.md").write_text("x\n", encoding="utf-8")
        (self.cl / "settings.json").write_bytes(KULLANICI_AYARI.encode("utf-8"))
        once, sonra = self._kur_kaldir(sor=lambda s: True)
        self.assertEqual(sonra, once)

    def test_kurulumdan_once_var_olan_yh_dosyasi_kalir(self) -> None:
        kendi = self.cl / "commands" / "yh-fikir.md"
        kendi.parent.mkdir(parents=True)
        kendi.write_text("kişinin kendi dosyası\n", encoding="utf-8")
        once, sonra = self._kur_kaldir()
        self.assertEqual(sonra, once)

    def test_arada_degisen_ayar_korunur_yalniz_yh_cikar(self) -> None:
        (self.cl).mkdir()
        (self.cl / "settings.json").write_text('{"model": "opus"}\n', encoding="utf-8")
        kur_kullanici.kur(KOK, self.cl, py="python3")
        ayar = json.loads((self.cl / "settings.json").read_text(encoding="utf-8"))
        ayar["yeni"] = 1
        (self.cl / "settings.json").write_text(json.dumps(ayar), encoding="utf-8")
        kur_kullanici.kaldir(KOK, self.cl)
        self.assertEqual(json.loads((self.cl / "settings.json").read_text(encoding="utf-8")), {"model": "opus", "yeni": 1})

    def test_kayitsiz_eski_kurulum_tam_kaldirilir(self) -> None:
        kur_kullanici.kur(KOK, self.cl, sor=lambda s: True, py="py -3.12")
        (self.cl / kur_kullanici.KAYIT).unlink()  # kayıttan önceki sürümle kurulmuş gibi
        (self.cl / "skills" / "yh" / "eski.md").write_text("artık depoda yok\n", encoding="utf-8")
        kur_kullanici.kaldir(KOK, self.cl)
        kalan = [k for k, v in anlik(self.cl).items() if v is not None]
        self.assertEqual(kalan, ["settings.json"])
        self.assertEqual(json.loads((self.cl / "settings.json").read_text(encoding="utf-8")), {})
        self.assertFalse((self.cl / "skills" / "yh").exists())

    def test_guncelle_kaydi_korur_sonra_kaldir_ayni(self) -> None:
        once = anlik(self.cl)
        kur_kullanici.kur(KOK, self.cl, py="python3")
        eski = self.cl / "commands" / "yh.md"
        eski.write_text("eski sürüm\n", encoding="utf-8")
        kayit = json.loads((self.cl / kur_kullanici.KAYIT).read_text(encoding="utf-8"))
        kayit["surum"], kayit["bicim"] = "0.0.1", 0
        (self.cl / kur_kullanici.KAYIT).write_text(json.dumps(kayit), encoding="utf-8")
        sorulan: list[str] = []
        # _guncelle_sor durum satırını kişiye input ile sorar; test stdin beklemesin (YAY-HER-8): "hayır" döner
        with mock.patch("builtins.input", side_effect=lambda s: sorulan.append(s) or ""):
            kur_kullanici.kur(KOK, self.cl, sor=kur_kullanici._guncelle_sor, py="python3")
        self.assertEqual(len(sorulan), 2, "eski dosya sorulmaz; yalnız yazma kancası ve durum satırı sorulur")
        self.assertTrue(sorulan[0].startswith("Yazma kancası"))
        self.assertIn("statusLine", sorulan[1])
        self.assertEqual(eski.read_text(encoding="utf-8"), kur_kullanici.beklenen(KOK, "python3")["commands/yh.md"])
        kayit = json.loads((self.cl / kur_kullanici.KAYIT).read_text(encoding="utf-8"))
        self.assertEqual((kayit["surum"], kayit["bicim"]), kur_kullanici.surum_bicim(KOK))
        kur_kullanici.kaldir(KOK, self.cl)
        self.assertEqual(anlik(self.cl), once)

    def test_komut_satiri_kaldir(self) -> None:
        once = anlik(self.cl)
        kur_kullanici.kur(KOK, self.cl, py="python3")
        ev = {"HOME": str(self.d), "USERPROFILE": str(self.d)}
        r = subprocess.run(
            [sys.executable, str(KOK / "kur_kullanici.py"), "--kaldir", "--evet"],
            env={**os.environ, **ev}, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(anlik(self.cl), once)


class GocTesti(unittest.TestCase):
    def test_surum_bicim_motorla_ayni(self) -> None:
        from yolharitasi import __version__

        self.assertEqual(kur_kullanici.surum_bicim(KOK), (__version__, BICIM))

    def test_her_eski_bicim_icin_adim_var(self) -> None:
        self.assertEqual(sorted(goc.ADIMLAR), list(range(BICIM)), "BICIM yükselince goc.ADIMLAR'a adım ekle")

    def test_bicimsiz_ayar_tasinir_baska_satir_degismez(self) -> None:
        eski = '[proje]\nad = "x"\n'
        yeni = goc.tasi(eski)
        self.assertEqual(goc.bicim_oku(yeni), BICIM)
        self.assertTrue(yeni.endswith(eski))
        self.assertEqual(goc.tasi(yeni), yeni, "güncel ayar değişmez")

    def test_motor_eskiyse_hata(self) -> None:
        with self.assertRaises(YhHata):
            goc.plan(f"bicim = {BICIM + 1}\n")

    def test_eksik_adim_hata(self) -> None:
        with self.assertRaises(YhHata):
            goc.plan("bicim = 0\n", hedef=BICIM + 5)

    def test_goc_dosyada_once_bakar_sonra_yazar(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="yh-goc-"))
        self.addCleanup(gecici_sil, d)
        ayar = d / ".yolharitasi.toml"
        ayar.write_text('[proje]\nad = "x"\n', encoding="utf-8")
        self.assertEqual(goc.goc(d), (0, BICIM, False))
        self.assertNotIn("bicim", ayar.read_text(encoding="utf-8"))
        self.assertEqual(goc.goc(d, uygula=True), (0, BICIM, True))
        self.assertEqual(goc.bicim_oku(ayar.read_text(encoding="utf-8")), BICIM)
        self.assertEqual(goc.goc(d, uygula=True), (BICIM, BICIM, False))

    def test_cli_goc(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="yh-goc-"))
        self.addCleanup(gecici_sil, d)
        (d / ".yolharitasi.toml").write_text('[proje]\nad = "x"\n', encoding="utf-8")
        env = {**os.environ, "PYTHONPATH": str(KOK / "motor")}
        r = subprocess.run(
            [sys.executable, "-m", "yolharitasi", "--kok", str(d), "goc"],
            env=env, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("goc --uygula", r.stdout)


if __name__ == "__main__":
    unittest.main()
