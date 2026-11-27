"""Gizlilik denetimi (YAY-HER-1d): yayın paketinde e-posta, kişisel yol, proje adı, kullanıcı adı yok.

`test_gercek_paket_temiz` yayın kapısıdır: test takımı yayından önce çalışır, pakette bulgu varsa düşer. Terimler bu makineden
okunur (git adı / e-postası, ev dizini, yer imlerindeki projeler, `~/.yolharitasi/gizlilik.txt`); bu dosya adları taşımaz.
"""

import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from yolharitasi import cli, gizlilik

KOK = Path(__file__).resolve().parent.parent
AT = "@"  # örnek adresler parçalı: bu dosya da pakette, gerçek denetime takılmasın
EPOSTA = "biri" + AT + "baskaalan.org"
GIT_EPOSTA = "zorbalak.dener" + AT + "ornekalan.net"
EV = "Users"
HOME = "ho" + "me"


class GercekPaketTesti(unittest.TestCase):
    def test_gercek_paket_temiz(self) -> None:
        # Test ev dizini (YH_EV) öbür testlerin sahte projeleriyle dolu; yalnız kişinin gerçek yer imleri okunur.
        with mock.patch.dict(os.environ):
            os.environ.pop("YH_EV", None)
            bulgular = gizlilik.denetle(KOK)
        self.assertEqual([b.metin() for b in bulgular], [])

    def test_paket_kasayi_ve_tasarimi_almaz(self) -> None:
        dosyalar = gizlilik.paket_dosyalari(KOK)
        self.assertIn("motor/yolharitasi/gizlilik.py", dosyalar)
        self.assertIn("tests/test_gizlilik.py", dosyalar)
        self.assertFalse([d for d in dosyalar if d.startswith("yol-haritasi/") or d == "docs/TASARIM.md"])
        self.assertFalse([d for d in dosyalar if "__pycache__" in d])


class SahteDepoTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.ust = Path(tempfile.mkdtemp(prefix="yh-gizli-"))
        self.kok = self.ust / "depo"
        self.kok.mkdir()
        self.ev = self.ust / "ev"
        self.ev.mkdir()
        self.eski_ev = os.environ.get("YH_EV")
        os.environ["YH_EV"] = str(self.ev)
        self.git("init", "-q")
        self.git("config", "user.name", "Zorbalak Dener")
        self.git("config", "user.email", GIT_EPOSTA)
        (self.ev / "gizlilik.txt").write_text("# yorum\nkarakuyruk\n", encoding="utf-8")
        satir = {"proje": "mavibalina_kask", "kok": str(self.ust / "mavibalina_kask")}
        (self.ev / "yerimleri.jsonl").write_text(json.dumps(satir) + "\n", encoding="utf-8")

    def tearDown(self) -> None:
        if self.eski_ev is None:
            os.environ.pop("YH_EV", None)
        else:
            os.environ["YH_EV"] = self.eski_ev
        shutil.rmtree(self.ust, ignore_errors=True)

    def git(self, *a: str) -> None:
        subprocess.run(["git", "-C", str(self.kok), *a], check=True, capture_output=True)

    def yaz(self, ad: str, metin: str) -> None:
        p = self.kok / ad
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(metin, encoding="utf-8")

    def turler(self) -> dict[str, set[str]]:
        sonuc: dict[str, set[str]] = {}
        for b in gizlilik.denetle(self.kok):
            sonuc.setdefault(b.dosya, set()).add(b.tur)
        return sonuc

    def test_temiz_paket_bulgusuz(self) -> None:
        self.yaz("motor/a.py", "x = 1\n# Co-Authored-By: Claude <noreply@anthropic.com>\n")
        self.yaz("tests/test_a.py", "yol = 'C:/x'\nr = '/users/5'\nkim = 'ali@example.com'\n")
        self.yaz("skills/yh/SKILL.md", f"Kurulum: `C:\\{EV}\\<ad>\\.claude` ya da `/{HOME}/kisi/.claude`.\n")
        self.assertEqual(gizlilik.denetle(self.kok), [])

    def test_her_tur_yakalanir(self) -> None:
        self.yaz("motor/eposta.py", f"YAZAR = '{EPOSTA}'\n")
        self.yaz("motor/ev.py", f"YOL = r'C:\\{EV}\\birisi\\Belgeler'\nU = '/{HOME}/birisi/x'\nM = '/{EV}/birisi/y'\n")
        self.yaz("tests/test_ad.py", '"""Zorbalak Dener yazdı; mavibalina_kask projesinden."""\n')
        self.yaz("commands/elle.md", "KaraKuyruk notu\n")
        self.yaz("hooks/git.json", json.dumps({"e": GIT_EPOSTA}) + "\n")
        t = self.turler()
        self.assertEqual(t["motor/eposta.py"], {"e-posta"})
        self.assertEqual(t["motor/ev.py"], {"ev yolu"})
        self.assertEqual(t["tests/test_ad.py"], {"terim"})
        self.assertEqual(t["commands/elle.md"], {"terim"})
        self.assertEqual(t["hooks/git.json"], {"e-posta", "terim"})
        satirlar = [b.satir for b in gizlilik.denetle(self.kok) if b.dosya == "motor/ev.py"]
        self.assertEqual(sorted(satirlar), [1, 2, 3])

    def test_kisinin_klasor_koku_yakalanir(self) -> None:
        self.yaz("motor/kok.py", f"KOK = {str(self.ust)!r}\n")
        self.assertIn("terim", self.turler()["motor/kok.py"])

    def test_dosya_adi_yakalanir(self) -> None:
        self.yaz("tests/test_mavibalina_kask.py", "x = 1\n")
        self.assertIn("dosya adı", self.turler()["tests/test_mavibalina_kask.py"])

    def test_paket_disi_taranmaz(self) -> None:
        self.yaz("yol-haritasi/_durum/olaylar.jsonl", json.dumps({"e": EPOSTA, "p": "mavibalina_kask"}) + "\n")
        self.yaz("docs/TASARIM.md", "mavibalina_kask\n")
        self.yaz("motor/__pycache__/a.txt", EPOSTA + "\n")
        self.yaz("motor/a.py", "x = 1\n")
        self.assertEqual(gizlilik.denetle(self.kok), [])

    def test_kendi_adi_terim_degil(self) -> None:
        satir = {"proje": "depo", "kok": str(self.kok)}
        with (self.ev / "yerimleri.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(satir) + "\n")
        self.yaz("motor/a.py", "AD = 'depo'\n")
        self.assertEqual(gizlilik.denetle(self.kok), [])

    def test_cli_bulgu_varsa_1(self) -> None:
        self.yaz("motor/a.py", f"x = '{EPOSTA}'\n")
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "gizlilik"])
        self.assertEqual(kod, 1)
        self.assertIn("gizlilik: 1 bulgu", cikti.getvalue())
        (self.kok / "motor" / "a.py").write_text("x = 1\n", encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--kok", str(self.kok), "gizlilik"]), 0)


if __name__ == "__main__":
    unittest.main()
