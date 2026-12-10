"""2026-12-11 (test_esdongu_71c kararsızlığı): `git worktree add` yarıda düşünce iş ağacı klasörü yarım kalıyordu; sonraki
her deneme "zaten var" diye düştü ve iş, seriye alınmadan ve sessizce ana kökte yürüdü (iki deneme kapanmadı, `[!]`).

Şimdi: yarım ağaç (yalnız bu çağrının yarattığı) zorlamasız kaldırılıp yeniden denenir; yine açılmazsa iş seriye alınır
ve sebep olay günlüğüne (`agac_ac_hata`) yazılır."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import esdongu, is_agaci, olay


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class YarimAgacTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.kok = Path(self._t.name)
        g(self.kok, "init", "-q", "-b", "main")
        g(self.kok, "config", "user.email", "t@t")
        g(self.kok, "config", "user.name", "t")
        (self.kok / "a.txt").write_text("a\n", encoding="utf-8")
        (self.kok / ".gitignore").write_text(".yh-is/\n", encoding="utf-8")
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-q", "-m", "ilk")
        uyku = mock.patch("yolharitasi.is_agaci.time.sleep")
        uyku.start()
        self.addCleanup(uyku.stop)

    def bozuk_add(self, kac: int, yarim: str) -> mock._patch[object]:
        """İlk `kac` `worktree add` çağrısı düşer. `yarim`: "kayitli" (git ağacı açtı, çıkış hatalı), "klasor" (kayıtsız
        yarım klasör), "yok" (hiçbir şey bırakmadı)."""
        gercek = is_agaci._g  # noqa: SLF001
        sayac = {"n": 0}

        def sahte(kok: Path, *argv: str) -> tuple[int, str]:
            if argv[:2] == ("worktree", "add") and sayac["n"] < kac:
                sayac["n"] += 1
                wt = Path(argv[-2])
                if yarim == "kayitli":
                    gercek(kok, *argv)
                elif yarim == "klasor":
                    wt.mkdir(parents=True, exist_ok=True)
                    (wt / "a.txt").write_text("yarım\n", encoding="utf-8")
                return 128, "fatal: could not open index.lock (yapay)"
            return gercek(kok, *argv)

        return mock.patch.object(is_agaci, "_g", sahte)

    def test_kayitli_yarim_agac_kalkar_yeniden_acilir(self) -> None:
        with self.bozuk_add(1, "kayitli"):
            wt = is_agaci.ac(self.kok, "X-1")
        self.assertEqual(is_agaci.isaret_oku(wt)["kod"], "X-1")  # type: ignore[index]
        self.assertEqual(g(wt, "rev-parse", "--abbrev-ref", "HEAD"), "yh/is/X-1")

    def test_kayitsiz_yarim_klasor_kalkar_yeniden_acilir(self) -> None:
        with self.bozuk_add(2, "klasor"):
            wt = is_agaci.ac(self.kok, "X-2")
        self.assertIsNotNone(is_agaci.isaret_oku(wt))
        self.assertEqual((wt / "a.txt").read_text(encoding="utf-8"), "a\n")

    def test_hep_duserse_hata_ve_artik_kalmaz(self) -> None:
        with self.bozuk_add(9, "kayitli"), self.assertRaisesRegex(is_agaci.IsAgaciHata, "worktree açılamadı"):
            is_agaci.ac(self.kok, "X-3")
        self.assertFalse(is_agaci.yol(self.kok, "X-3").exists())
        self.assertEqual(g(self.kok, "branch", "--list", "yh/is/X-3"), "")
        is_agaci.ac(self.kok, "X-3")  # sonraki tur temiz başlar

    def test_onceden_var_olan_klasore_dokunulmaz(self) -> None:
        wt = is_agaci.yol(self.kok, "X-4")
        wt.mkdir(parents=True)
        (wt / "kisinin.txt").write_text("iş\n", encoding="utf-8")
        with self.assertRaisesRegex(is_agaci.IsAgaciHata, "zaten var"):
            is_agaci.ac(self.kok, "X-4")
        self.assertTrue((wt / "kisinin.txt").exists())


class AgacHazirlaTesti(KasaTesti):
    def test_acilmazsa_seri_ve_sebep(self) -> None:
        seri: set[str] = set()
        with mock.patch.object(is_agaci, "ac", side_effect=is_agaci.IsAgaciHata("worktree açılamadı: yapay")):
            wt, _ = esdongu._agac_hazirla(self.ayar, "BE-SES-2", seri)  # noqa: SLF001
        self.assertIsNone(wt)
        self.assertEqual(seri, {"BE-SES-2"}, "ağaçsız iş öbür yuvayla aynı anda ana kökte yürümez")
        kayit = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "agac_ac_hata"]
        self.assertEqual([(k["id"], k["neden"]) for k in kayit], [("BE-SES-2", "worktree açılamadı: yapay")])


if __name__ == "__main__":
    unittest.main()
