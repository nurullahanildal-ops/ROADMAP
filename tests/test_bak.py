"""Önce bak, dokunma (MOT-BAS-2a): keşif + yarım iş + anlık görüntü, projeye yazmaz."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import bak
from yolharitasi.dosya import gecici_sil


def agac(kok: Path) -> dict[str, int]:
    return {p.relative_to(kok).as_posix(): p.stat().st_size for p in kok.rglob("*") if p.is_file()}


@unittest.skipIf(shutil.which("git") is None, "git yok")
class BakTesti(unittest.TestCase):
    def git(self, *a: str) -> str:
        r = subprocess.run(
            ["git", "-C", str(self.proje), "-c", "user.name=t", "-c", "user.email=t@t", *a],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return r.stdout

    def yaz(self, goreli: str, metin: str) -> None:
        p = self.proje / goreli
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-bak-"))
        self.ev = self.d / "ev"
        self.proje = self.d / "kask"
        self.proje.mkdir()
        self.git("init", "-q", "-b", "main")
        self.yaz("src/govde.py", "X = 1\n")
        self.yaz("STATE.md", "# Durum\n\n## Kesinleşmiş kararlar\n- ölçek 1.0\n\n## Açık\n- ped yuvası yarım\n")
        self.yaz("docs/JOURNAL.md", "# Günlük\n\n## 2026-11-20\nilk kayıt\n\n## 2026-11-26\nped denemesi bozuk\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "ilk: gövde")
        self.git("checkout", "-q", "-b", "ozellik/ped")
        self.yaz("src/ped.py", "P = 2\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "ped yarım")
        self.git("checkout", "-q", "main")
        self.git("branch", "eski")  # main ile aynı: açık değil
        self.yaz("src/govde.py", "X = 2\n")
        self.yaz("src/şapka.py", "S = 1\n")
        self.yaz(".env", "GIZLI=1\n")
        self.ortam = mock.patch.dict(os.environ, {"USERPROFILE": str(self.ev), "HOME": str(self.ev)})
        self.ortam.start()

    def tearDown(self) -> None:
        self.ortam.stop()
        gecici_sil(self.d)

    def test_bak_projeye_yazmaz_yarim_isi_gosterir(self) -> None:
        once = agac(self.proje)
        durum = self.git("status", "--porcelain")
        ozet = bak.bak(self.proje)
        self.assertEqual(agac(self.proje), once, "projeye hiçbir dosya yazılmadı")
        self.assertEqual(self.git("status", "--porcelain"), durum)
        self.assertIn("**Kimlik:**", ozet, "keşif özeti başta")
        bolum = ozet.split("## Yarım iş", 1)[1]
        self.assertLessEqual(len(bolum.encode("utf-8")), bak.YARIM_SINIR)
        self.assertIn("ilk: gövde", bolum, "son commit konusu")
        self.assertIn("dal main", bolum)
        self.assertIn("ozellik/ped (+1/−0", bolum, "açık dal önde commit ile")
        self.assertIn("birleşmiş/boş 1", bolum, "main ile aynı dal açık sayılmaz")
        self.assertIn("**Commit'lenmemiş:** 3 (??:2 M:1)", bolum)
        self.assertIn("src/şapka.py", bolum, "Türkçe yol kaçışsız")
        self.assertIn("STATE.md (7 satır)", bolum)
        self.assertIn("Kesinleşmiş kararlar", bolum, "defter başlıkları")
        self.assertIn("son: 2026-11-26: ped denemesi bozuk", bolum, "günlüğün son kaydı")
        self.assertNotIn("GIZLI=1", ozet, "gizli dosyanın içeriği okunmaz")
        self.assertIn("anlık alındı", bolum)
        onbellek = self.ev / ".yolharitasi" / "onbellek" / "kask"
        veri = json.loads((onbellek / bak.ANLIK).read_text(encoding="utf-8"))
        self.assertEqual(veri["dal"], "main")
        self.assertEqual(veri["head"], self.git("rev-parse", "HEAD").strip())
        self.assertEqual(set(veri["dallar"]), {"ozellik/ped", "eski"})
        self.assertEqual(veri["degisen"][".env"][1], "boyut:8", "gizli dosya karmalanmaz, yalnız boyut")
        self.assertEqual(set(veri["defterler"]), {"STATE.md", "docs/JOURNAL.md"})

    def test_ilk_anlik_korunur_sonra_fark_soylenir(self) -> None:
        bak.bak(self.proje)
        onbellek = self.ev / ".yolharitasi" / "onbellek" / "kask"
        ilk = (onbellek / bak.ANLIK).read_text(encoding="utf-8")
        self.assertIn("o zamandan beri: 0 değişiklik", bak.bak(self.proje))
        self.yaz("src/yeni.py", "Y = 1\n")
        self.yaz("src/govde.py", "X = 3\n")
        self.yaz("STATE.md", "# Durum\n\n## Açık\n- ped bitti\n")
        self.git("checkout", "-q", "-b", "deneme")
        ikinci = bak.bak(self.proje)
        self.assertEqual((onbellek / bak.ANLIK).read_text(encoding="utf-8"), ilk, "ilk anlık üzerine yazılmaz")
        for parca in ("dal main → deneme", "+dal main", "commit'lenmemiş +2 −0 ~1", "defter değişti: STATE.md"):
            self.assertIn(parca, ikinci)

    def test_git_yoksa_kirilmaz(self) -> None:
        gitsiz = self.d / "gitsiz"
        gitsiz.mkdir()
        (gitsiz / "STATE.md").write_text("# Durum\n", encoding="utf-8")
        (gitsiz / "a.py").write_text("A = 1\n", encoding="utf-8")
        bolum = bak.bak(gitsiz).split("## Yarım iş", 1)[1]
        self.assertIn("**Son commit:** yok", bolum)
        self.assertIn("**Commit'lenmemiş:** —", bolum)
        self.assertIn("STATE.md", bolum, "defterler git olmadan da bulunur")

    def test_ad_ortasinda_defter_sozcugu(self) -> None:
        d = self.d / "ortada"
        d.mkdir()
        for ad in ("WORK_STATE.md", "v2_gunluk.md", "V2_DEVAM.md", "release-notes.md", "readme.md"):
            (d / ad).write_text("# x\n", encoding="utf-8")
        adlar = {p.name for p in bak.defterler(d)}
        self.assertEqual(adlar, {"WORK_STATE.md", "v2_gunluk.md", "V2_DEVAM.md"})


if __name__ == "__main__":
    unittest.main()
