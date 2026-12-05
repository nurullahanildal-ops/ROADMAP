"""Dağınık yarım projede `yh yarim --hepsi` uçtan uca (MOT-BAS-58, 59, 60, 61; MOT-SRG-5).

Proje: bir commit, birleşmemiş yan dal, izlenen dosyada commit'lenmemiş değişiklik, kodda dize birleştirmeli SQL. Elle
denemede (2026-11-30) üç hata çıktı: toplama yh'nin `.yolharitasi.toml`'unu yan dala taşıdı (ana dalda ayar kalmadı),
onay turunda ayıklama "liste sorulduktan sonra değişti" ile hiç uygulanmadı (tur bitmedi), güvenlik taraması tırnaklı
SQL birleştirmesini görmedi. Kabul: zincir birkaç turda hattın sonuna varır, ayar yerinde, açık kayıtlı, amaç bir kez
sorulur.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import yavas
from yolharitasi import kurulum, onaytur, yarim
from yolharitasi.ayar import AYAR_ADI, yukle
from yolharitasi.cli import main
from yolharitasi.dosya import gecici_sil
from yolharitasi.harita import Harita

SQL_KOD = 'def ara(db, q):\n    return db.execute("SELECT * FROM notlar WHERE metin LIKE \'%" + q + "%\'").fetchall()\n'


@unittest.skipIf(shutil.which("git") is None, "git yok")
@yavas
class DaginikYarimTesti(unittest.TestCase):
    def git(self, *a: str) -> str:
        r = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
            cwd=self.kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return r.stdout

    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-daginik-"))
        self.addCleanup(gecici_sil, self.d)
        self.kok = self.d / "proje"
        (self.kok / "app" / "api").mkdir(parents=True)
        (self.kok / "README.md").write_text("# Not defteri\n\nKişi not yazar, etiketler, arar.\n", encoding="utf-8")
        (self.kok / "app" / "api" / "notlar.py").write_text(SQL_KOD, encoding="utf-8", newline="\n")
        (self.kok / "app" / "main.py").write_text("X = 1\n", encoding="utf-8", newline="\n")
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "ilk")
        self.git("checkout", "-q", "-b", "etiket")
        (self.kok / "app" / "etiket.py").write_text("def etiketle():\n    pass\n", encoding="utf-8", newline="\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "etiket yarım")
        self.git("checkout", "-q", "main")
        (self.kok / "app" / "main.py").write_text("X = 1\n# yarım değişiklik\n", encoding="utf-8", newline="\n")
        kurulum.init(self.kok, "Not defteri", "NOT")
        ev = self.d / "ev"
        for ad, deger in {"USERPROFILE": str(ev), "HOME": str(ev), "CLAUDE_CODE_SESSION_ID": "", "YH_KOS_SURUCU": ""}.items():
            y = mock.patch.dict(os.environ, {ad: deger})
            y.start()
            self.addCleanup(y.stop)

    def cli(self, *arg: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            kod = main(["--kok", str(self.kok), *arg])
        return kod, out.getvalue()

    def test_zincir_sona_varir_ayar_yerinde(self) -> None:
        kod, cikti = self.cli("yarim", "--hepsi", "--derinlik", "tam")
        self.assertEqual(kod, 1, cikti)
        self.assertIn("sorgu_ajan.md yok", cikti)
        ayar = yukle(self.kok)
        (ayar.durum_dizini / "sorgu_ajan.md").write_text("[]\n", encoding="utf-8")
        sorulan: list[str] = []
        for _ in range(5):
            kod, cikti = self.cli("yarim", "--hepsi")
            self.assertTrue((self.kok / AYAR_ADI).is_file(), f"ayar dosyası yerinde kalmalı:\n{cikti}")
            if kod == 0:
                break
            self.assertIn("onay turu (MOT-BAS-26c): kişi onayı bekliyor", cikti)
            tur = onaytur.tur_maddesi(Harita.yukle(ayar), yarim.kurulum_dugumu(ayar))
            sorulan.append(str(tur.deger("soru") or ""))
            self.assertEqual(self.cli("cevap", tur.kod, "hepsi")[0], 0)
        self.assertEqual(kod, 0, cikti)
        self.assertIn("hat bitti", cikti)
        self.assertLessEqual(len(sorulan), 3, "tur birkaç cevapta biter, döngüye girmez")
        self.assertEqual(onaytur.bekleyenler(ayar), [])
        amac = sum(s.count("amaç:") for s in sorulan)
        self.assertEqual(amac, 1, "amaç bir kez sorulur (sorgu bulgusu olarak ikinci kez değil)")
        # toplama commit'siz işi taşıdıysa ayar dosyası o commit'e girmedi
        for dal in self.git("branch", "--list", "yh-topla/*", "--format=%(refname:short)").split():
            self.assertNotIn(AYAR_ADI, self.git("show", "--name-only", "--format=", dal))
        # güvenlik taraması tırnaklı SQL birleştirmesini kaydetti
        sorunlar = "\n".join(p.read_text(encoding="utf-8") for p in (ayar.harita / "sorunlar").glob("*.md"))
        self.assertIn("SQL", sorunlar)


if __name__ == "__main__":
    unittest.main()
