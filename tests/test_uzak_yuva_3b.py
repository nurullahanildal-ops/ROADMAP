"""MOT-KOS-104b: uzak işçi. Sahte ikinci makine: yerel klasördeki git deposu + yerel PowerShell + sahte `claude`."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import esdongu, gizlilik, islem, kos, makine, olay, uzak_ssh, uzak_yuva
from yolharitasi.ayar import Ayar
from yolharitasi.makine import Makine

SAHTE_CLAUDE = """
import json, os, re, sys
from pathlib import Path
istem = sys.stdin.buffer.read().decode("utf-8")
dosya = re.search(r"motor/zz_\\w+\\.py", istem).group(0)
Path(dosya).parent.mkdir(parents=True, exist_ok=True)
Path(dosya).write_text(os.environ["CLAUDE_CODE_SESSION_ID"] + "\\n", encoding="utf-8")
durum = Path("yol-haritasi/_durum")
durum.mkdir(parents=True, exist_ok=True)
(durum / "uzak_iz.txt").write_text("uzakta yazıldı", encoding="utf-8")
print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Write", "input": {}}]}}))
bitir = "Uzak işçi" in istem and not os.environ.get("SAHTE_KANITSIZ")
sonuc = "kanit: test 1/1\\ndurum: bitti · yazıldı" if bitir else "durum: kapanmadı · deneme"
print(json.dumps({"type": "result", "result": sonuc}))
"""


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class BirimTesti(unittest.TestCase):
    M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti", hesap="ikinci")

    def test_kapali_ozellik_makine_dosyasini_okumaz(self) -> None:
        with mock.patch.object(makine, "oku", side_effect=AssertionError("okunmamalı")):
            self.assertEqual(uzak_yuva.dagit(mock.Mock(ham={})), {})

    def test_yuva_1_yerel_sonrakiler_makineye(self) -> None:
        ikisi = {"ikinci": Makine(ad="ikinci", ssh="a", kok="D:/p", cikti="D:/c", yuva=2),
                 "ciktisiz": Makine(ad="ciktisiz", ssh="b", kok="D:/p")}
        with mock.patch.object(makine, "yukle", return_value=ikisi):
            d = uzak_yuva.dagit(mock.Mock(ham={}))
        self.assertEqual({k: m.ad for k, m in d.items()}, {2: "ikinci", 3: "ikinci"})

    def test_betik_sinira_sigar_ve_hesap_makineden(self) -> None:
        komut = kos.oturum_komutu(["claude"], "sonnet", "medium", "auto", True)
        bt = uzak_yuva.betik(self.M, "mot-kos-104b-abc", "MOT-KOS-104b", komut, "ikinci-yuva-2",
                             ("Ad Soyad", "a@b.c"), "yol-haritasi/_durum")
        uzak_ssh.argv(self.M, bt, dizin=self.M.cikti)  # sınır aşılırsa YhHata
        self.assertIn("CLAUDE_CONFIG_DIR=(Join-Path $env:USERPROFILE '.claude-ikinci')", bt)
        self.assertIn("'ikinci-yuva-2'", bt)
        self.assertIn("'Yh-Makine: ikinci'", bt)
        self.assertNotIn("CLAUDE_CONFIG_DIR", uzak_yuva.betik(
            Makine(ad="m", ssh="a", kok="D:/p", cikti="D:/c"), "x", "X", komut, "m-yuva-2", ("a", "b"), "d"))

    def test_istem_kok_yolu_uzaga_cevrilir(self) -> None:
        s = uzak_yuva.istem_uyarla("kök: C:\\yerel\\depo ve C:/yerel/depo", [Path("C:/yerel/depo")], "D:/c/is-x")
        self.assertNotIn("depo", s.split("##")[0])
        self.assertIn("D:/c/is-x", s)
        self.assertIn("`yh` komutu yok", s)

    def test_kapanis_yalniz_bitti_ve_kanitla(self) -> None:
        self.assertEqual(uzak_yuva.kapanis("kanit: test 2/2\ndurum: bitti · tamam"), "test 2/2")
        self.assertEqual(uzak_yuva.kapanis("kanit: test 2/2\ndurum: kapanmadı"), "")
        self.assertEqual(uzak_yuva.kapanis("durum: bitti"), "")


@unittest.skipUnless(os.name == "nt" and shutil.which("powershell"), "Windows PowerShell gerekir")
class UzakKosuTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        self.a = self.ayar
        self.a.ham.setdefault("kos", {}).update({"paralel": 2, "makineler": ["ikinci"]})
        gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(gecici.cleanup)
        dis = Path(gecici.name).resolve()
        self.uzak, cikti, arac = dis / "uzak", dis / "cikti", dis / "arac"
        for d in (self.uzak, cikti, arac):
            d.mkdir()
        (arac / "sahte.py").write_text(SAHTE_CLAUDE, encoding="utf-8")
        (arac / "claude.cmd").write_text(f'@"{sys.executable}" "{arac / "sahte.py"}" %*\n', encoding="mbcs")
        toml = dis / "makineler.toml"
        toml.write_text(
            f'[[makine]]\nad="ikinci"\nssh="kul@ana"\nkok="{self.uzak.as_posix()}"\ncikti="{cikti.as_posix()}"\n',
            encoding="utf-8",
        )

        def yerel_ps(m: Makine, bt: str) -> list[str]:  # sahte ssh: aynı kodlu betik yerel süreçte
            kodlu = uzak_ssh.kodla(uzak_ssh.betik_hazirla(m, bt, m.cikti))
            return ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", kodlu]

        yamalar = [
            mock.patch.object(makine, "dosya_yolu", lambda ev=None: toml),
            mock.patch.object(uzak_yuva, "_ssh_argv", yerel_ps),
            mock.patch.object(gizlilik, "terimler", return_value=[]),  # örnek kasanın terimi kapıyı tutmasın
            mock.patch.dict(os.environ, {"PATH": f"{arac}{os.pathsep}{os.environ['PATH']}"}),
        ]
        for y in yamalar:
            y.start()
            self.addCleanup(y.stop)
        kok = self.a.kok
        subprocess.run(["git", "init", "-q", "-b", "main", str(kok)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.uzak)], check=True)
        g(kok, "config", "user.email", "ana@t")
        g(kok, "config", "user.name", "ana")
        g(kok, "remote", "add", "ikinci", str(self.uzak))
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        g(kok, "add", ".")
        g(kok, "commit", "-q", "-m", "ilk")
        self.yerel: list[int] = []

    def ekle(self, dosya: str) -> str:
        return islem.ekle(self.a, "BE-YUV", f"İş {dosya}", alanlar={"dosyalar": dosya})

    def yerel_isci(self, a: Ayar, istem: str, model: str, efor: str, yuva_no: int) -> tuple[int, str]:
        self.yerel.append(yuva_no)
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod}\n" in istem or f"PAKET {x.kod} " in istem)
        dosya = a.kod_kok / m.alanlar["dosyalar"][0]
        dosya.parent.mkdir(parents=True, exist_ok=True)
        dosya.write_text("yerel\n", encoding="utf-8")
        islem.bitti(a, m.id, "test 1/1")
        return 0, "durum: bitti"

    def sur(self, azami: int = 10) -> str:
        return esdongu.surdur(
            self.a, self.yerel_isci, azami, lambda s: None, lambda: 1_000_000.0, False, False, False, lambda: False,
            dosya_ajani=lambda a: None, saglik=lambda a, c: None,
        )

    def olaylar(self, ad: str) -> list[dict[str, object]]:
        return [x for x in olay.oku(self.a.durum_dizini) if x.get("olay") == ad]

    def test_bir_yerel_bir_uzak_is_birlesir(self) -> None:
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        son = self.sur()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], (son, self.olaylar("bitti_reddi")))
        self.assertEqual(self.yerel, [1])
        self.assertEqual(self.olaylar("uzak_yerele"), [])
        kok = self.a.kok
        self.assertEqual((kok / "motor" / "zz_b.py").read_text(encoding="utf-8").strip(), "ikinci-yuva-2")
        iz = g(kok, "log", "--all", "--grep", "Yh-Makine: ikinci", "--format=%an|%ae|%cn|%s")
        self.assertEqual(iz.splitlines()[0].split("|")[:3], ["ana", "ana@t", "ana"], iz)
        self.assertFalse((kok / "yol-haritasi" / "_durum" / "uzak_iz.txt").exists())
        self.assertEqual(g(kok, "log", "--all", "--format=%H", "--", "yol-haritasi/_durum/uzak_iz.txt"), "")
        self.assertEqual(len(g(self.uzak, "worktree", "list").splitlines()), 1)  # uzak çalışma ağacı kalktı

    def test_kanitsiz_uzak_is_kapanmaz(self) -> None:
        self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        with mock.patch.dict(os.environ, {"SAHTE_KANITSIZ": "1"}):
            self.sur(azami=2)
        self.assertNotEqual(self.harita().madde(y).kutu, "x")
        self.assertFalse((self.a.kok / "motor" / "zz_b.py").exists())  # yarım iş dalda, ana dalda değil

    def test_gizli_bilgi_uzaga_gitmez_is_yerelde_yurur(self) -> None:
        (self.a.kok / ".env").write_text("X=1\n", encoding="utf-8")
        g(self.a.kok, "add", "-f", ".env")
        g(self.a.kok, "commit", "-q", "-m", "env")
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        son = self.sur()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertEqual(sorted(self.yerel), [1, 2])
        self.assertTrue(self.olaylar("uzak_yerele"))
        self.assertEqual(g(self.uzak, "branch", "--list", "yh/uzak/*"), "")


if __name__ == "__main__":
    unittest.main()
