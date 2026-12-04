"""MOT-BAS-128: proje kuralı commit'i kişiye soruyorsa (`her_zaman_sor` ya da CLAUDE.md) oto commit kapalı; kurulum sorar."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import islem, koruma, kur_git, toplama_arac


def git(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", *a], cwd=kok, capture_output=True, check=True)
    return r.stdout.decode("utf-8", errors="replace").strip()


def depo_kur(kok: Path) -> None:
    git(kok, "init", "-q", "-b", "main")
    git(kok, "config", "user.name", "yh test")
    git(kok, "config", "user.email", "test@example.com")
    git(kok, "config", "commit.gpgsign", "false")
    git(kok, "add", "-A")
    git(kok, "commit", "-q", "-m", "ilk")


class CommitKuraliTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        depo_kur(self.kok)

    def toml_degistir(self, eski: str, yeni: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        metin = t.read_text(encoding="utf-8")
        self.assertIn(eski, metin)
        t.write_text(metin.replace(eski, yeni, 1), encoding="utf-8", newline="\n")

    def toml_ekle(self, ek: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")

    def her_zaman_sor_commit(self) -> None:
        self.toml_degistir("[kurallar]\n", '[kurallar]\nher_zaman_sor = ["push", "commit"]\n')

    def bitir(self, baslik: str) -> tuple[dict, str, str]:
        kimlik = islem.ekle(self.ayar, "BE-KOS", baslik, alanlar={"dosyalar": "src/"})
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "-q", "-m", "madde")
        once = git(self.kok, "rev-parse", "HEAD")
        (self.kok / "src").mkdir(exist_ok=True)
        (self.kok / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
        r = islem.bitti(self.ayar, kimlik, "test 1/1")
        return r, once, git(self.kok, "rev-parse", "HEAD")

    def test_kural_yokken_oto_commit_acik(self) -> None:
        self.assertTrue(koruma.acik_mi(self.ayar))
        r, once, sonra = self.bitir("Açık iş")
        self.assertIsNotNone(r["commit"])
        self.assertNotEqual(once, sonra)

    def test_her_zaman_sor_commit_iceriyorsa_commit_yok(self) -> None:
        self.her_zaman_sor_commit()
        self.assertFalse(koruma.acik_mi(self.ayar))
        self.assertIn("her_zaman_sor", koruma.kapali_nedeni(self.ayar) or "")
        r, once, sonra = self.bitir("Kurallı iş")
        self.assertIsNone(r["commit"])
        self.assertEqual(once, sonra, "izinsiz yerel commit atılmadı")

    def test_her_zaman_sor_acik_oto_true_ile_ezilmez(self) -> None:
        self.her_zaman_sor_commit()
        self.toml_ekle("\n[commit]\noto = true\n")
        self.assertFalse(koruma.acik_mi(self.ayar))

    def test_claude_md_commit_soruyorsa_kapali(self) -> None:
        (self.kok / "CLAUDE.md").write_text(
            "# kurallar\n\n- **Sınır:** commit ve push kişiye sorulur.\n", encoding="utf-8"
        )
        self.assertFalse(koruma.acik_mi(self.ayar))
        self.assertIn("CLAUDE.md", koruma.kapali_nedeni(self.ayar) or "")
        r, once, sonra = self.bitir("CLAUDE.md'li iş")
        self.assertIsNone(r["commit"])
        self.assertEqual(once, sonra)

    def test_claude_md_ingilizce_ve_kurulum_cevabi(self) -> None:
        (self.kok / "CLAUDE.md").write_text("Never commit without asking the user first.\n", encoding="utf-8")
        self.assertFalse(koruma.acik_mi(self.ayar))
        self.toml_ekle("\n[commit]\noto = true\n")
        self.assertTrue(koruma.acik_mi(self.ayar), "kurulumda kişi 'evet' dediyse CLAUDE.md işareti ezilir")

    def test_claude_md_commit_sorun_sozcugu_yanlis_alarm_degil(self) -> None:
        (self.kok / "CLAUDE.md").write_text(
            "Commit iletisi Türkçe yazılır.\nCommit sorunu çıkarsa günlüğe bak.\n", encoding="utf-8"
        )
        self.assertTrue(koruma.acik_mi(self.ayar))

    def test_oto_false_her_zaman_kapali(self) -> None:
        self.toml_ekle("\n[commit]\noto = false\n")
        self.assertEqual(koruma.kapali_nedeni(self.ayar), "[commit] oto = false")


class KurulumSorusuTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        depo_kur(self.kok)

    def sorular(self) -> dict[str, dict]:
        d = kur_git.git_durumu(self.kok)
        return {s["konu"]: s for s in kur_git.dugmeler(d, toplama_arac.denetle(lambda _ad: "/bin/x"))}

    def test_kural_yoksa_soru_yok(self) -> None:
        self.assertIsNone(koruma.kurulum_sorusu(self.kok))
        self.assertNotIn("oto_commit", self.sorular())

    def test_claude_md_commit_soruyorsa_kurulum_sorar(self) -> None:
        (self.kok / "CLAUDE.md").write_text("Commit ve push kişiye sorulur.\n", encoding="utf-8")
        s = self.sorular()["oto_commit"]
        self.assertIn("CLAUDE.md", s["soru"])
        self.assertEqual(len(s["secenekler"]), 2)
        self.assertIn(s["oneri"], s["secenekler"])
        self.assertIn("oto = false", s["oneri"])
        satirlar = "\n".join(kur_git.dugme_satirlari(list(self.sorular().values())))
        self.assertIn("commit'lesin mi", satirlar)

    def test_her_zaman_sor_commit_kurulum_sorar(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8").replace("[kurallar]\n", '[kurallar]\nher_zaman_sor = ["Commit"]\n', 1),
            encoding="utf-8",
            newline="\n",
        )
        self.assertIn("her_zaman_sor", koruma.kurulum_sorusu(self.kok) or "")

    def test_cevaplanmissa_yeniden_sormaz(self) -> None:
        (self.kok / "CLAUDE.md").write_text("Commit ve push kişiye sorulur.\n", encoding="utf-8")
        t = self.kok / ".yolharitasi.toml"
        for deger in ("false", "true"):
            t.write_text(
                re.sub(r"\n\[commit\]\noto = \w+\n", "", t.read_text(encoding="utf-8")) + f"\n[commit]\noto = {deger}\n",
                encoding="utf-8",
                newline="\n",
            )
            self.assertIsNone(koruma.kurulum_sorusu(self.kok), deger)
