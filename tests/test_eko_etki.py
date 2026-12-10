"""EKO-DSK-7a: yol etkisi sorgusu."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi.eko import etki


def _yaz(yol: Path, metin: str) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8", newline="\n")


def _git(kok: Path, *a: str) -> None:
    subprocess.run(["git", "-C", str(kok), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, check=True)


class YolEtkisi(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.k = Path(self._t.name).resolve()

    def test_olmayan_yol_guvenli(self) -> None:
        e = etki.sorgula(self.k / "yok")
        self.assertFalse(e.var)
        self.assertEqual(e.karar, "guvenli")

    def test_git_olmayan_klasor_sayilir(self) -> None:
        _yaz(self.k / "a" / "x.txt", "abc")
        _yaz(self.k / "a" / "alt" / "y.txt", "de")
        e = etki.sorgula(self.k / "a")
        self.assertTrue(e.var)
        self.assertEqual((e.dosya, e.boyut), (2, 5))
        self.assertEqual(e.karar, "guvenli")

    def test_baska_projedeki_mutlak_yol_dikkat(self) -> None:
        hedef = self.k / "eski"
        _yaz(hedef / "x.txt", "1")
        _yaz(self.k / "dis" / "ayar.json", '{"yol": "' + str(hedef).replace("\\", "\\\\") + '"}')
        e = etki.sorgula(hedef, taranacak=[self.k / "dis"])
        self.assertEqual(e.karar, "dikkat")
        self.assertEqual(len(e.referanslar), 1)
        self.assertEqual(e.referanslar[0].satir, 1)
        self.assertNotIn("yol", vars(e.referanslar[0]).get("icerik", ""))

    def test_komsu_uzun_adli_klasor_eslesmez(self) -> None:
        hedef = self.k / "eski"
        _yaz(hedef / "x.txt", "1")
        _yaz(self.k / "dis" / "n.txt", f"{self.k}/eski-yeni/a\n")
        e = etki.sorgula(hedef, taranacak=[self.k / "dis"])
        self.assertEqual(e.referanslar, ())

    def test_kendi_icindeki_anma_dis_sayilmaz(self) -> None:
        hedef = self.k / "eski"
        _yaz(hedef / "not.md", f"yol {hedef}\n")
        e = etki.sorgula(hedef, taranacak=[hedef], ek=[hedef / "not.md"])
        self.assertEqual(e.referanslar, ())

    def test_ek_dosya_taranir(self) -> None:
        hedef = self.k / "eski"
        _yaz(hedef / "x.txt", "1")
        _yaz(self.k / "hook.sh", f"cd {hedef}\n")
        e = etki.sorgula(hedef, ek=[self.k / "hook.sh"])
        self.assertEqual(len(e.referanslar), 1)

    def test_kaydedilmemis_git_isi_dur(self) -> None:
        p = self.k / "p"
        _yaz(p / "a.txt", "1")
        _git(p, "init", "-q")
        _git(p, "add", ".")
        _git(p, "commit", "-qm", "ilk")
        self.assertFalse(any("kaydedilmemiş" in r for r in etki.sorgula(p).riskler))
        _yaz(p / "b.txt", "2")
        e = etki.sorgula(p)
        self.assertEqual(e.karar, "dur")
        self.assertTrue(any("kaydedilmemiş" in r for r in e.riskler))

    def test_tek_dosya(self) -> None:
        _yaz(self.k / "f.txt", "xyz")
        e = etki.sorgula(self.k / "f.txt")
        self.assertEqual((e.dosya, e.boyut, e.karar), (1, 3, "guvenli"))


if __name__ == "__main__":
    unittest.main()
