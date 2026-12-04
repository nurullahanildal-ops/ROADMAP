"""Sürücü oturumundan motor koşusu: `yh --kok <motor> kos` hedef kökte çalışır, sürücüye karışmaz (MOT-PRJ-5a)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import cli, kos
from yolharitasi.ayar import yukle

MOTOR_KODU = str(Path(kos.__file__).resolve().parents[1])
SAHTE = (
    "import json,os,sys\nsys.stdin.read()\n"
    "v={'cwd':os.getcwd(),'ortam':{k:os.environ.get(k) for k in ('YH_KOK','CLAUDE_PROJECT_DIR','PYTHONPATH')}}\n"
    "print(json.dumps({'type':'result','result':json.dumps(v)}))\n"
)


def _dokum(kok: Path) -> dict[str, bytes]:
    return {p.relative_to(kok).as_posix(): p.read_bytes() for p in sorted(kok.rglob("*")) if p.is_file()}


class KosHedefTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.hedef = ornek.kur(self._gecici / "modelleyici").resolve()

    def test_isci_hedef_kokte_surucu_degiskeni_tasimaz(self) -> None:
        betik = self._gecici / "sahte.py"
        betik.write_text(SAHTE, encoding="utf-8")
        ortam = {"YH_CLAUDE": f'"{sys.executable}" "{betik}"', "YH_KOK": str(self.kok), "CLAUDE_PROJECT_DIR": str(self.kok)}
        with mock.patch.dict(os.environ, ortam):
            hedef = yukle(self.hedef)
            once = _dokum(self.kok)
            rc, cikti = kos.claude_calistir(hedef, "istem", "sonnet", "medium")
            self.assertEqual(os.environ["YH_KOK"], str(self.kok), "çağıranın ortamı değişmez")
        self.assertEqual(rc, 0, cikti)
        v = json.loads(json.loads(cikti.strip().splitlines()[-1])["result"])
        self.assertEqual(Path(v["cwd"]).resolve(), self.hedef)
        self.assertIsNone(v["ortam"]["YH_KOK"])
        self.assertIsNone(v["ortam"]["CLAUDE_PROJECT_DIR"])
        self.assertIn(MOTOR_KODU, v["ortam"]["PYTHONPATH"].split(os.pathsep))
        self.assertEqual(_dokum(self.kok), once, "sürücü köküne yazılmaz")

    def test_hedef_ortami_hedefin_yollari_once_tekrar_eklemez(self) -> None:
        bir = kos.hedef_ortami({"PYTHONPATH": "motor", "PATH": "x"})
        self.assertEqual(bir["PYTHONPATH"].split(os.pathsep), ["motor", MOTOR_KODU])
        self.assertEqual(kos.hedef_ortami(bir), bir)
        self.assertEqual(kos.hedef_ortami({})["PYTHONPATH"], MOTOR_KODU)

    def test_ayri_surucu_sureci_hedef_kokte_baslar(self) -> None:
        komut = ["-m", "yolharitasi", "--kok", str(self.hedef), "kos", "sur"]
        with mock.patch.dict(os.environ, {"YH_KOK": str(self.kok)}), mock.patch.object(kos.subprocess, "Popen") as popen:
            popen.return_value.pid = 7
            self.assertEqual(kos._surucu_baslat(komut, self._gecici / "g.log"), 7)
        arg, kw = popen.call_args
        self.assertEqual(arg[0], [sys.executable, "-P", *komut])
        self.assertEqual(kw["cwd"], str(self.hedef))
        self.assertNotIn("YH_KOK", kw["env"])
        self.assertEqual(kw["env"]["YH_KOS_SURUCU"], "1")

    def test_surucunun_kilidi_hedefi_durdurmaz(self) -> None:
        surucu, hedef = self.ayar, yukle(self.hedef)
        kos.canli_surucu(surucu, os.getpid() + 1, time.time)
        self.assertIsNotNone(kos.baska_zincir(surucu, canli=lambda _p: True))
        self.assertIsNone(kos.baska_zincir(hedef, canli=lambda _p: True))
        once = _dokum(self.kok)
        with contextlib.redirect_stdout(io.StringIO()) as o:
            self.assertEqual(cli.main(["--kok", str(self.hedef), "kos", "sonraki"]), 0)
        self.assertIn(f"kök: {self.hedef}", o.getvalue())
        self.assertEqual(_dokum(self.kok), once, "sürücünün haritası ve kilidi değişmez")

    def test_kurulu_olmayan_hedefe_yazilmaz(self) -> None:
        bos = self._gecici / "kurulu degil"
        bos.mkdir()
        (bos / "CLAUDE.md").write_text("# x\n", encoding="utf-8")
        once = _dokum(bos)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertNotEqual(cli.main(["--kok", str(bos), "kos", "sonraki"]), 0)
        self.assertEqual(_dokum(bos), once)


if __name__ == "__main__":
    unittest.main()
