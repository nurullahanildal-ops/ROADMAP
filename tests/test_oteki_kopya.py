"""EKO-KSF-62: ders "Commit'siz kod laptopta sanıldı, masaüstündeki ikinci klondaydı".

Teşhis paketi, aynı deponun bu makinedeki öteki kopyalarında (klon, iş ağacı) commit'lenmemiş kodu listeler. Gerçek git
deposuyla; oturum kaydı kökü sahte.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from yolharitasi import oteki_kopya, saglayici
from yolharitasi.dosya import gecici_sil


class OtekiKopya(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="yh-ksf62-")).resolve()
        self.addCleanup(gecici_sil, self.tmp)
        self.ana = self.tmp / "ana"
        (self.ana / "motor").mkdir(parents=True)
        (self.ana / "yol-haritasi").mkdir()
        self._yaz(self.ana, "motor/a.py", "X = 1\n")
        self._yaz(self.ana, "yol-haritasi/not.md", "not\n")
        self._git(self.ana, "init", "-q")
        self._git(self.ana, "add", "-A")
        self._git(self.ana, "commit", "-qm", "ilk")
        self.kayit = self.tmp / "projects"
        (self.kayit / "p").mkdir(parents=True)
        self.ayar = cast(Any, SimpleNamespace(kod_kok=self.ana, harita=self.ana / "yol-haritasi"))
        yama = mock.patch.object(saglayici, "kayit_tabanlari", return_value=[self.kayit])
        yama.start()
        self.addCleanup(yama.stop)

    def _yaz(self, kok: Path, y: str, metin: str) -> None:
        (kok / y).write_text(metin, encoding="utf-8", newline="\n")

    def _git(self, kok: Path, *a: str) -> None:
        subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=kok, check=True, capture_output=True)

    def _klon(self, ad: str) -> Path:
        self._git(self.tmp, "clone", "-q", str(self.ana), ad)
        return self.tmp / ad

    def _oturum(self, cwd: Path) -> None:
        with (self.kayit / "p" / "o.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"cwd": str(cwd)}, separators=(",", ":")) + "\n")

    def test_oturum_kaydindaki_ikinci_klonun_commitsiz_kodu_listelenir(self) -> None:
        klon = self._klon("ikinci")
        self._yaz(klon, "motor/a.py", "X = 2\n")
        self._yaz(klon, "motor/yeni.py", "Y = 1\n")
        self._yaz(klon, "yol-haritasi/not.md", "değişti\n")  # harita notu kod sayılmaz
        self._oturum(klon / "motor")  # oturum klonun alt dizinine cd etti
        metin = "\n".join(oteki_kopya.satirlar(self.ayar))
        self.assertIn(klon.as_posix(), metin)
        self.assertIn("motor/a.py", metin)
        self.assertIn("motor/yeni.py", metin)
        self.assertNotIn("not.md", metin)

    def test_is_agaci_oturum_kaydi_olmadan_bulunur(self) -> None:
        self._git(self.ana, "worktree", "add", "-q", str(self.tmp / "agac"), "-b", "is")
        self._yaz(self.tmp / "agac", "motor/a.py", "X = 3\n")
        self.assertIn((self.tmp / "agac").as_posix(), "\n".join(oteki_kopya.satirlar(self.ayar)))

    def test_ana_kok_temiz_klon_ve_baska_depo_listelenmez(self) -> None:
        self._yaz(self.ana, "motor/a.py", "X = 9\n")
        temiz = self._klon("temiz")
        baska = self.tmp / "baska"
        baska.mkdir()
        self._git(baska, "init", "-q")
        self._yaz(baska, "b.py", "1\n")
        self._git(baska, "add", "-A")
        self._git(baska, "commit", "-qm", "başka")
        self._yaz(baska, "b.py", "2\n")
        for d in (self.ana, temiz, baska, self.tmp / "yok"):
            self._oturum(d)
        self.assertEqual(oteki_kopya.satirlar(self.ayar), [])

    def test_yineleme_sinamasinin_gecici_kopyasi_sayilmaz(self) -> None:
        (self.tmp / "yh-yineleme").mkdir()
        klon = self._klon("yh-yineleme/EKO-1")
        self._yaz(klon, "motor/a.py", "X = 4\n")
        self._oturum(klon)
        with mock.patch.object(oteki_kopya.tempfile, "gettempdir", return_value=str(self.tmp)):
            self.assertEqual(oteki_kopya.satirlar(self.ayar), [])

    def test_git_deposu_olmayan_kok_bos_doner(self) -> None:
        self.ayar.kod_kok = self.kayit
        self.assertEqual(oteki_kopya.satirlar(self.ayar), [])


if __name__ == "__main__":
    unittest.main()
