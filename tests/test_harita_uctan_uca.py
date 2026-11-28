"""Harita uçtan uca: boş projede kurulum, karşılama, harita; madde bitince panel ve yedek yenilenir (MOT-HRT-5b)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import cli, kanca
from yolharitasi.ayar import yukle


def _yh(kok: Path, *arg: str) -> str:
    cikti = io.StringIO()
    with contextlib.redirect_stdout(cikti):
        kod = cli.calistir(["--kok", str(kok), *arg])
    assert kod == 0, (arg, cikti.getvalue())
    return cikti.getvalue()


def _kanca(cwd: Path) -> dict:
    girdi = io.TextIOWrapper(io.BytesIO(json.dumps({"cwd": str(cwd), "source": "startup"}).encode()))
    cikti = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "stdout", cikti):
        assert kanca.main(["baslangic"]) == 0
    cikti.flush()
    ham = cikti.buffer.getvalue().decode("utf-8")
    return json.loads(ham) if ham else {}


class UctanUcaTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory(prefix="yh-hrt5b-")
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name) / "boş örnek"
        self.kok.mkdir()
        ev = tempfile.TemporaryDirectory(prefix="yh-ev-")
        self.addCleanup(ev.cleanup)
        for yama in (
            mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name, "YH_KOS_SURUCU": "", "YH_TARAYICI": "0"}),
            mock.patch("yolharitasi.kanca._limit_tazele_baslat"),
        ):
            yama.start()
            self.addCleanup(yama.stop)

    def test_kurulumdan_ilk_biten_ise(self) -> None:
        # 1) kurulu olmayan boş klasör: bir kez kur önerisi
        self.assertIn("/yh-kur", _kanca(self.kok)["hookSpecificOutput"]["additionalContext"])
        # 2) kurulum + ilk iş
        _yh(self.kok, "init")
        _yh(self.kok, "alan", "BE-ORN", "Örnek alan", "--kategori", "BE")
        _yh(self.kok, "ekle", "BE-ORN", "İlk iş", "--sade", "İlk iş kısaca")
        ayar = yukle(self.kok)
        durum = ayar.durum_dizini
        # 3) karşılama: ilk oturumda tanıtım + yeni proje adımı, harita sayfası yazılır; ikinci oturum sessiz
        ilk = _kanca(self.kok)["systemMessage"]
        self.assertIn("Sonraki adım: yeni proje", ilk)
        self.assertIn("Harita tarayıcıda açıldı", ilk)
        self.assertTrue((durum / "Harita.html").is_file())
        self.assertNotIn("Sonraki adım", _kanca(self.kok)["systemMessage"])
        # 4) harita: veri gömülü sayfa, madde açık
        _yh(self.kok, "uret")
        veri = json.loads((durum / "harita.json").read_text(encoding="utf-8"))
        self.assertEqual([m["durum"] for m in veri["yol"]], [" "])
        self.assertIn("BE-ORN-1", (durum / "Harita.html").read_text(encoding="utf-8"))
        self.assertIn("file:///", _yh(self.kok, "harita", "--yalniz-adres"))
        self.assertIn("file:///", _yh(self.kok, "ac", "--yalniz-adres"), "MOT-HRT-23c: yh ac sayfayı açar, Obsidian değil")
        # 5) madde bitince panel verisi de yedek sayfa da kendiliğinden yenilenir
        _yh(self.kok, "basla", "BE-ORN-1")
        _yh(self.kok, "bitti", "BE-ORN-1", "--kanit", "kişi: elle denendi")
        veri = json.loads((durum / "harita.json").read_text(encoding="utf-8"))
        self.assertEqual([m["durum"] for m in veri["yol"]], ["x"])
        self.assertEqual(veri["pano"]["kaldigimiz_yer"]["durum"], "x")
        sayfa = (durum / "Harita.html").read_text(encoding="utf-8")
        self.assertIn("elle denendi", sayfa)
        # 6) denetim temiz
        self.assertIn("dogrula: temiz", _yh(self.kok, "dogrula"))

    def test_yedek_sayfa_hic_acilmadiysa_olusturulmaz(self) -> None:
        _yh(self.kok, "init")
        _yh(self.kok, "alan", "BE-ORN", "Örnek alan", "--kategori", "BE")
        _yh(self.kok, "ekle", "BE-ORN", "İlk iş", "--sade", "İlk iş kısaca")
        _yh(self.kok, "uret")
        self.assertTrue((yukle(self.kok).durum_dizini / "harita.json").is_file())
        self.assertFalse((yukle(self.kok).durum_dizini / "Harita.html").exists())


if __name__ == "__main__":
    unittest.main()
