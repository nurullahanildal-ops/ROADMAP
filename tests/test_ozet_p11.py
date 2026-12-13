"""P11: `yh ozet sabah [--json]` — ilk satır doğru sayı, en acil önce, en çok 5 madde, 80 kelime aşılmaz; `yh ozet kur`
her gün 08:30 rutini ekler (P10)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import gecici_sil, kur
from yolharitasi import cli, islem, kutu, ozet, rutin
from yolharitasi.ayar import yukle


class SabahOzeti(unittest.TestCase):
    def setUp(self) -> None:
        self._g = Path(tempfile.mkdtemp(prefix="yh-p11-")).resolve()
        self.addCleanup(gecici_sil, self._g)
        ev = self._g / ".home"
        ev.mkdir()
        for yama in (mock.patch.object(Path, "home", return_value=ev),
                     mock.patch.dict(os.environ, {"YH_EV": str(self._g / "yh-ev"), "CLAUDE_CODE_SESSION_ID": "",
                                                  "YH_KOS_SURUCU": ""}),
                     mock.patch("yolharitasi.kanca._limit_tazele_baslat")):
            yama.start()
            self.addCleanup(yama.stop)
        self.a = kur(self._g / "projeler" / "a")
        self.b = kur(self._g / "projeler" / "b")
        for kok in (self.a, self.b):
            ayar = yukle(kok)
            shutil.rmtree(ayar.harita / "alanlar")
            islem.alan_ac(ayar, "BE-KOS", "Yürütücü", "BE")

    def ekle(self, kok: Path, baslik: str, **alan: str) -> str:
        return islem.ekle(yukle(kok), "BE-KOS", baslik, alanlar={"kabul": "x", **alan})

    def test_bekleyen_yoksa(self) -> None:
        v = ozet.topla(yukle(self.a))
        self.assertEqual((v["bekleyen_sayi"], v["ilk_satir"]), (0, "Seni bekleyen bir şey yok"))
        self.assertEqual(v["metin"].splitlines()[0], "Seni bekleyen bir şey yok")
        self.assertIn("Son 24 saatte", v["metin"])

    def test_ilk_satir_dogru_sayi_ve_en_acil_once(self) -> None:
        soru = self.ekle(self.a, "Sorulu iş")
        islem._kutu(yukle(self.a), soru, "?")
        self.ekle(self.b, "Kartı tak", kisi="el")
        engel = self.ekle(self.b, "Engelli iş")
        islem.sorun(yukle(self.b), engel, "Disk dolu", "engel", belirti="x")
        kutu.ekle("fikir", self._g / "baska", "Fikir adı ne olsun?", ["A", "B"], "A", madde="FS-0001")  # kayıtsız proje
        v = ozet.topla(yukle(self.a))
        self.assertEqual((v["bekleyen_sayi"], v["ilk_satir"]), (3, "3 şey seni bekliyor"))
        self.assertEqual(v["metin"].splitlines()[0], "3 şey seni bekliyor")
        self.assertEqual([m["tur"] for m in v["maddeler"]], ["soru", "soru", "onay", "durdu"])  # en acil önce
        self.assertEqual(v["sozlesme"], "v1")
        self.assertLessEqual(v["kelime"], ozet.KELIME_SINIRI)

    def test_80_kelime_ve_5_madde_asilmaz(self) -> None:
        uzun = " ".join(["çok"] * 30)
        for i in range(12):
            kutu.ekle(f"p{i}", self._g / f"p{i}", f"Soru {i}: {uzun}?", ["A", "B"], "A", madde=f"FS-{i:04d}")
        v = ozet.topla(yukle(self.a))
        self.assertEqual(v["ilk_satir"], "12 şey seni bekliyor")
        self.assertLessEqual(len(v["metin"].split()), ozet.KELIME_SINIRI)
        self.assertEqual(v["kelime"], len(v["metin"].split()))
        self.assertLessEqual(len(v["maddeler"]), ozet.EN_COK)
        self.assertGreaterEqual(len(v["maddeler"]), 1)
        self.assertTrue(all(len(m["metin"].split()) <= ozet.MADDE_KELIME for m in v["maddeler"]))

    def test_komut_ve_rutin_kurulumu(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.a), "ozet", "sabah", "--json"]), 0)
            self.assertEqual(cli.main(["--kok", str(self.a), "ozet", "sabah"]), 0)
        satirlar = cikti.getvalue().splitlines()
        self.assertEqual(json.loads(satirlar[0])["ilk_satir"], "Seni bekleyen bir şey yok")
        self.assertEqual(satirlar[1], "Seni bekleyen bir şey yok")
        self.assertIn("rutin eklendi: sabah-ozeti · her gun 08:30 · yh ozet sabah · kanal ntfy", ozet.rutin_kur(yukle(self.a)))
        self.assertIn("zaten var", ozet.rutin_kur(yukle(self.a)))
        r = rutin.listele(yukle(self.a))
        self.assertEqual([(x.ad, x.zaman, x.is_) for x in r], [("sabah-ozeti", "her gun 08:30", "yh ozet sabah")])
