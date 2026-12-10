"""EKO-KPT-19: yeni dal açılışı git'in kendi kaydından olay olur ve panel akışında iki makine için görünür."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from yolharitasi import kos, olay, operasyon

KOKPIT = Path(__file__).resolve().parent.parent / "harita" / "kokpit.js"


class DalOlayi(unittest.TestCase):
    def setUp(self) -> None:
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        self.kok = Path(d.name)
        self.ayar: Any = SimpleNamespace(kok=self.kok, kod_kok=self.kok, durum_dizini=self.kok / ".yolharitasi")
        self._git("init", "-q", "-b", "main")
        self._git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "ilk")

    def _git(self, *a: str) -> None:
        subprocess.run(["git", *a], cwd=self.kok, check=True, capture_output=True)

    def _dallar(self) -> list[str]:
        return [o["dal"] for o in olay.oku(self.ayar.durum_dizini) if o["olay"] == "dal_acildi"]

    def test_gercek_dal_bir_kez_yazilir(self) -> None:
        self._git("switch", "-q", "-c", "yh/laptop/eko-ckr-21")
        self._git("branch", "yh-sina/gecici")
        kos.dal_kaydet(self.ayar)
        kos.dal_kaydet(self.ayar)
        self.assertEqual(sorted(self._dallar()), ["main", "yh/laptop/eko-ckr-21"])

    def test_dal_degistirmek_olay_degil(self) -> None:
        kos.dal_kaydet(self.ayar)
        self._git("switch", "-q", "-C", "main")
        kos.dal_kaydet(self.ayar)
        self.assertEqual(self._dallar(), ["main"])

    def test_pencereden_eski_dal_yazilmaz(self) -> None:
        kos.dal_kaydet(self.ayar, saat=lambda: time.time() + kos.DAL_PENCERE + 60)
        self.assertEqual(self._dallar(), [])

    def test_git_yoksa_sessiz(self) -> None:
        shutil.rmtree(self.kok / ".git", ignore_errors=True)
        if (self.kok / ".git").exists():
            self.skipTest(".git silinemedi")
        kos.dal_kaydet(self.ayar)
        self.assertEqual(self._dallar(), [])

    def test_gece_dali_olay_yazar(self) -> None:
        self.ayar.ham = {}
        ad = kos.gece_dali(self.ayar)
        if ad is None:
            self.skipTest("gece dalı bu ortamda açılmadı")
        self.assertIn(ad, self._dallar())

    def test_satir_ve_panel_iki_makine(self) -> None:
        ham = {"zaman": "2026-12-10T10:00:00+03:00", "olay": "dal_acildi", "dal": "yh/is/EKO-KPT-19",
               "acildi": "2026-12-10T09:59:00+03:00"}
        satirlar = [operasyon.olay_satiri(ham, m) for m in ("masaustu", "laptop")]
        s = satirlar[0]
        assert s is not None
        self.assertEqual((s["tur"], s["ek"], s["kod"], s["zaman"]),
                         ("git", "yh/is/EKO-KPT-19", "EKO-KPT-19", "2026-12-10T09:59:00+03:00"))
        elle = operasyon.olay_satiri({**ham, "dal": "yh/elle/al-12b"}, "laptop")
        assert elle is not None
        self.assertEqual(elle["kod"], "")
        node = shutil.which("node")
        if not node:
            self.skipTest("node yok")
        betik = (f"var k=require({json.dumps(str(KOKPIT))});"
                 f"process.stdout.write(k.opGunluk({json.dumps(satirlar)},[{{makine:'masaustu'}},{{makine:'laptop'}}]))")
        r = subprocess.run([node, "-e", betik], capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.count("yeni dal açıldı"), 2)
        self.assertIn("yh/is/EKO-KPT-19", r.stdout)


if __name__ == "__main__":
    unittest.main()
