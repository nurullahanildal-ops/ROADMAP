from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import gorunum, kurulum
from yolharitasi.ayar import yukle
from yolharitasi.dogrula import dogrula

KOK = Path(__file__).resolve().parent.parent


def hatalar(bulgular: list) -> list[str]:  # type: ignore[type-arg]
    return [b.mesaj for b in bulgular if b.seviye == "hata"]


class DogrulaTesti(KasaTesti):
    def test_ornek_kasa_temiz(self) -> None:
        self.assertEqual(hatalar(dogrula(self.ayar)), [])

    def test_hatalar_yakalanir(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/Bozuk.md",
            '---\ntur: alan\nkod: UI-BZK\nkategori: "[[UI-UX]]"\n---\n# Bozuk\n\n'
            "- [x] **1** kanıtsız [id:: ui-bzk-1] ^ui-bzk-1\n"
            "- [ ] **2** kimliksiz\n"
            "- [ ] **3** yabancı [id:: ui-ajn-1] ^ui-ajn-1\n"
            "- [ ] **4** bilinmeyen [id:: ui-bzk-4] [dependsOn:: yok-1] ^ui-bzk-4\n"
            "- [/] **5** ikinci yapılan [id:: ui-bzk-5] ^ui-bzk-5\n"
            "- [/] **6** üçüncü yapılan [id:: ui-bzk-6] ^ui-bzk-6\n"
            "- [ ] **7** a [id:: ui-bzk-7] [dependsOn:: ui-bzk-8] ^ui-bzk-7\n"
            "- [ ] **8** b [id:: ui-bzk-8] [dependsOn:: ui-bzk-7] ^ui-bzk-8\n",
        )
        h = " | ".join(hatalar(dogrula(self.ayar)))
        for parca in (
            "kanıtsız [x]",
            "`[id:: …]` yok",
            "kimlik alan koduyla başlamıyor",
            "bilinmeyen bağımlılık",
            "aynı anda tek [/]",
            "döngü: UI-BZK-7 -> UI-BZK-8",
            "kimlik iki kez",
        ):
            self.assertIn(parca, h)

    def test_bicim_surumu(self) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8").replace("bicim = 1", "bicim = 2"), encoding="utf-8")
        self.assertIn("biçim sürümü 2", " ".join(hatalar(dogrula(self.ayar))))

    def test_simdi_kisa(self) -> None:
        h = self.harita()
        s = gorunum.simdi(h)
        self.assertLessEqual(len(s.encode("utf-8")), 1024)
        self.assertIn("▶ BE-SES-2 Node yolunu kapat", s)
        g = gorunum.goster(h, h.madde("ui-ajn-1b"))
        self.assertLessEqual(len(g.encode("utf-8")), 2048)
        self.assertIn("bekliyor: BE-SES-2", g)

    def test_uret_simdi_md(self) -> None:
        yol = gorunum.uret(self.ayar)[0]
        metin = yol.read_text(encoding="utf-8")
        self.assertEqual(yol.name, "SIMDI.md")
        self.assertIn("▶ **[[Ses yolu#^be-ses-2|BE-SES-2]]**", metin)
        self.assertIn("## Kişi kararı bekliyor", metin)
        self.assertIn("kapı: korunan yol", metin)
        self.assertNotIn(b"\r\n", yol.read_bytes())


class InitTesti(unittest.TestCase):
    def test_init_iskelet_ve_ustune_yazmaz(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="yh-init-"))
        try:
            olusan = kurulum.init(d, ad="Deneme", kod="DN")
            self.assertTrue((d / ".yolharitasi.toml").is_file())
            self.assertTrue((d / "yol-haritasi" / "kategoriler" / "UI-UX.md").is_file())
            self.assertTrue((d / "yol-haritasi" / "kategoriler" / "Güvenlik ve onay.md").is_file())
            self.assertTrue((d / "yol-haritasi" / "_durum" / "olaylar.jsonl").is_file())
            self.assertGreater(len(olusan), 5)
            self.assertEqual(kurulum.init(d), [])
            self.assertEqual(hatalar(dogrula(yukle(d))), [])
        finally:
            shutil.rmtree(d, ignore_errors=True)


class CliTesti(KasaTesti):
    def yh(self, *a: str) -> subprocess.CompletedProcess[str]:
        ortam = dict(os.environ, PYTHONPATH=str(KOK / "motor"), PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, "-m", "yolharitasi", "--kok", str(self.kok), *a],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=ortam,
            check=False,
        )

    def test_akis(self) -> None:
        r = self.yh("simdi")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("▶ BE-SES-2", r.stdout)
        r = self.yh("basla")
        self.assertIn("[/] BE-SES-2", r.stdout)
        r = self.yh("bitti", "BE-SES-2", "--kanit", "oldu")
        self.assertEqual(r.returncode, 2)
        self.assertIn("kanıt tanınmadı", r.stderr)
        r = self.yh("bitti", "BE-SES-2", "--kanit", "test 9/9")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.yh("ekle", "UI-AJN", "Yeni iş", "--bulundu", "be-ses-2", "--boyut", "S")
        self.assertIn("+ UI-AJN-3 Yeni iş", r.stdout)
        r = self.yh("dogrula")
        self.assertEqual(r.returncode, 0, r.stdout)


class KendiHaritasiTesti(unittest.TestCase):
    """Motorun kendi haritası (C:\\Projeler\\yol-haritasi\\yol-haritasi) `yh dogrula` temiz olmalı."""

    def test_kendi_haritasi_temiz(self) -> None:
        if not (KOK / ".yolharitasi.toml").is_file():
            self.skipTest("kendi haritası henüz yok")
        self.assertEqual(hatalar(dogrula(yukle(KOK))), [])


if __name__ == "__main__":
    unittest.main()
