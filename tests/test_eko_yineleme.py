"""EKO-IDX-9: taban görevlerini eski kopyada yeni oturum olarak başlatan sürücü."""

from __future__ import annotations

import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from yolharitasi import cli
from yolharitasi.ayar import yukle
from yolharitasi.eko import yineleme
from yolharitasi.hata import YhHata

ESKI = r"C:\Eski\proje"
METIN = (
    "[ctx:atla]\nPAKET X-1\nmodel: sonnet · efor: low (madde efor)\n"
    f"kök: {ESKI} · tüm komutlar bu dizinde (cd); yh = py -3 -m yolharitasi --kok C:/Eski/proje\n"
    f"ders: {ESKI}\\notlar\\a.md · komşu: C:/Eski/proje-2\n"
)


def _git(kok: Path, *a: str) -> str:
    ortak = ["git", "-C", str(kok), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    return subprocess.run([*ortak, *a], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=True).stdout.strip()


class YinelemeTest(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.dizin = Path(gecici.name).resolve()
        self.kok = self.dizin / "depo"
        self.kok.mkdir()
        (self.kok / ".yolharitasi.toml").write_text('[proje]\nad = "x"\nkod = "X"\n[eko]\n', encoding="utf-8")
        (self.kok / "a.txt").write_text("eski", encoding="utf-8")
        _git(self.kok, "init", "-q")
        _git(self.kok, "add", "-A")
        _git(self.kok, "commit", "-qm", "ilk")
        self.commit = _git(self.kok, "rev-parse", "--short=8", "HEAD")
        (self.kok / "a.txt").write_text("yeni", encoding="utf-8")
        _git(self.kok, "commit", "-qam", "iki")
        self.taban = self.dizin / "taban.json"
        self.taban.write_text(
            json.dumps([{"gorev": "X-1", "oturum": "o-1", "model": ["m-1"]}]), encoding="utf-8"
        )
        self.tablo = self.dizin / "tablo.md"
        self.tablo.write_text(f"| görev | commit |\n|---|---|\n| X-1 | `{self.commit}` | 9 |\n", encoding="utf-8")
        ayar_dizini = self.dizin / "claude"
        (ayar_dizini / "projects" / "p").mkdir(parents=True)
        self.kayit = ayar_dizini / "projects" / "p" / "o-1.jsonl"
        self._kayit(METIN)
        ortam = mock.patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": str(ayar_dizini), "YH_CLAUDE": "sahte-claude"})
        ortam.start()
        self.addCleanup(ortam.stop)
        self.cagrilar: list[tuple[list[str], str, Path, dict[str, str]]] = []
        self.addCleanup(self._kopyalari_sil)
        self.kopya_koku = self.dizin / "kopyalar"

    def _kayit(self, metin: str) -> None:
        satirlar = [{"type": "summary"}, {"type": "user", "message": {"content": [{"type": "text", "text": metin}]}}]
        self.kayit.write_text("".join(json.dumps(s) + "\n" for s in satirlar), encoding="utf-8")

    def _kopyalari_sil(self) -> None:
        for k in (self.dizin / "kopyalar").glob("*"):
            subprocess.run(["git", "-C", str(self.kok), "worktree", "remove", "--force", str(k)], capture_output=True)

    def _calistir(self, komut: list[str], istem: str, cwd: Path, ortam: dict[str, str], sn: int) -> tuple[int, str]:
        self.cagrilar.append((komut, istem, cwd, ortam))
        blok = {"type": "tool_use", "name": "Bash", "input": {"command": "py -m yolharitasi eko ara kayit"}}
        olaylar = [
            {"type": "system", "session_id": "yeni-1"},
            {"type": "assistant", "message": {"content": [blok]}},
        ]
        return 0, "".join(json.dumps(o) + "\n" for o in olaylar)

    def _yinele(self, **k: object) -> list[dict[str, object]]:
        return yineleme.yinele(
            yukle(self.kok), self.taban, self.tablo, kopya_koku=self.kopya_koku, calistir=self._calistir, **k
        )

    def test_eski_kopyada_yeni_oturum(self) -> None:
        (s,) = self._yinele()
        ((komut, istem, cwd, ortam),) = self.cagrilar
        self.assertEqual((cwd / "a.txt").read_text(encoding="utf-8"), "eski")
        self.assertEqual((self.kok / "a.txt").read_text(encoding="utf-8"), "yeni")
        self.assertEqual(komut[komut.index("--model") + 1], "m-1")
        self.assertEqual(komut[komut.index("--effort") + 1], "low")
        self.assertIn(f"kök: {cwd.as_posix()} ·", istem)
        self.assertIn(f"--kok {cwd.as_posix()}\n", istem)
        self.assertIn(f"{cwd.as_posix()}\\notlar", istem)
        self.assertIn("C:/Eski/proje-2", istem)  # komşu klasör eski kök değildir
        self.assertIn("eko ara <sembol>", istem)
        self.assertEqual(ortam["PYTHONPATH"], str(cwd / "motor"))
        self.assertEqual((ortam["GIT_CONFIG_KEY_0"], ortam["GIT_CONFIG_VALUE_0"]), ("protocol.allow", "never"))
        self.assertEqual((s["oturum"], s["donus"], s["indeks_cagrisi"]), ("yeni-1", 0, 1))
        kayit = yukle(self.kok).durum_dizini / "eko" / "yineleme.jsonl"
        self.assertEqual(json.loads(kayit.read_text(encoding="utf-8"))["gorev"], "X-1")

    def test_kuru_kosu_oturum_ve_kopya_acmaz(self) -> None:
        (s,) = self._yinele(kuru=True)
        self.assertEqual((s["gorev"], s["commit"]), ("X-1", self.commit))
        self.assertEqual(self.cagrilar, [])
        self.assertFalse(self.kopya_koku.exists())

    def test_eksik_girdide_hicbir_oturum_baslamaz(self) -> None:
        for bozuk, beklenen in (
            (lambda: self._kayit("kökü olmayan metin"), "kök"),
            (lambda: self.tablo.write_text("boş", encoding="utf-8"), "commit"),
            (self.kayit.unlink, "oturum kaydı"),
        ):
            with self.subTest(beklenen):
                self._kayit(METIN)
                self.tablo.write_text(f"| X-1 | `{self.commit}` |\n", encoding="utf-8")
                bozuk()
                with self.assertRaisesRegex(YhHata, beklenen):
                    self._yinele()
                self.assertEqual(self.cagrilar, [])

    def test_bilinmeyen_gorev(self) -> None:
        with self.assertRaisesRegex(YhHata, "X-9"):
            self._yinele(gorevler=["X-9"])

    def test_komut_satiri_kuru(self) -> None:
        cikti, hata = io.StringIO(), io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(hata):
            donus = cli.main(["--kok", str(self.kok), "eko", "yinele", str(self.taban), str(self.tablo), "--kuru"])
        self.assertEqual((donus, hata.getvalue()), (0, ""))
        self.assertIn("X-1", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
