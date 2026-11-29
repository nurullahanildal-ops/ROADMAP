"""MOT-BAS-36c: kurulum sonrası ve ilk koşu sonunda koşu sonu özeti bir kez gösterilir."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, kanca, kur_git, olay


class BirKezTesti(KasaTesti):
    def _olay(self, ad: str, **veri: object) -> None:
        olay.yaz(self.ayar.durum_dizini, ad, **veri)

    def test_ozet_bir_kez(self) -> None:
        self._olay("kos_sur_basla")
        self._olay("sorun", neden="deneme sorunu")
        st = kur_git.sonu_ozeti_bir_kez(self.ayar, "kurulum")
        self.assertTrue(st[0].startswith("# Kurulum sonrası özet"))
        self.assertIn("## Yolda çıkanlar", st)
        self.assertTrue(any("deneme sorunu" in s for s in st))
        self.assertEqual(kur_git.sonu_ozeti_bir_kez(self.ayar, "kurulum"), [], "ikinci kez gösterilmez")
        self.assertTrue(kur_git.sonu_ozeti_bir_kez(self.ayar, "ilk_kosu"), "başka an kendi bir kezini alır")

    def test_bos_ozet_de_isaretlenir(self) -> None:
        self.assertEqual(kur_git.sonu_ozeti_bir_kez(self.ayar, "kurulum"), [])
        self._olay("kos_sur_basla")
        self._olay("sorun", neden="sonradan")
        self.assertEqual(kur_git.sonu_ozeti_bir_kez(self.ayar, "kurulum"), [], "an bir kez işaretlendi")

    def test_ilk_kosu_mu(self) -> None:
        self.assertFalse(kur_git.ilk_kosu_mu(self.ayar), "koşu bitmedi")
        self._olay("kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor")
        self.assertFalse(kur_git.ilk_kosu_mu(self.ayar), "yeniden başlama koşu sonu sayılmaz")
        self._olay("kos_sur_bitti", neden="sıra boş")
        self.assertTrue(kur_git.ilk_kosu_mu(self.ayar))
        self._olay("kos_sur_bitti", neden="sıra boş")
        self.assertFalse(kur_git.ilk_kosu_mu(self.ayar), "ikinci koşu ilk değil")

    def _baslangic(self) -> dict:
        girdi = io.TextIOWrapper(io.BytesIO(json.dumps({"cwd": str(self.kok), "source": "resume"}).encode()))
        cikti = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "stdout", cikti):
            self.assertEqual(kanca.main(["baslangic"]), 0)
        cikti.flush()
        return json.loads(cikti.buffer.getvalue().decode("utf-8") or "{}")

    def test_ilk_kosu_sonu_oturum_basinda_bir_kez(self) -> None:
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name}):
            self.assertNotIn("İlk koşu sonu", self._baslangic().get("systemMessage", ""), "koşu bitmeden yok")
            self._olay("kos_sur_basla")
            self._olay("sorun", neden="gece sorunu")
            self._olay("kos_sur_bitti", neden="sıra boş")
            c = self._baslangic()
            self.assertIn("İlk koşu sonu özeti", c["systemMessage"])
            self.assertIn("gece sorunu", c["systemMessage"])
            self.assertTrue(c["systemMessage"].startswith("yh: "), "imleç satırı kalır")
            self.assertNotIn("İlk koşu sonu", c["hookSpecificOutput"]["additionalContext"], "bağlam 3 satır kalır")
            self.assertNotIn("İlk koşu sonu", self._baslangic().get("systemMessage", ""), "bir kez")


@unittest.skipIf(shutil.which("git") is None, "git yok")
class KurulumSonrasiTesti(unittest.TestCase):
    def test_init_sonrasi_kaydedilmemis_is_bir_kez(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        kok = Path(tmp.name) / "proje"
        kok.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=kok, check=True, capture_output=True)
        (kok / "yarim.py").write_text("x = 1\n", encoding="utf-8")

        def init() -> str:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(cli.main(["--kok", str(kok), "init", "--ad", "Deneme", "--kod", "DEN"]), 0)
            return out.getvalue()

        ilk = init()
        self.assertIn("# Kurulum sonrası özet", ilk)
        self.assertIn("## Commit'lenmemiş değişiklikler", ilk)
        self.assertIn("commit'lenmemiş", ilk)
        self.assertNotIn("Kurulum sonrası özet", init(), "ikinci kurulumda gösterilmez")


if __name__ == "__main__":
    unittest.main()
