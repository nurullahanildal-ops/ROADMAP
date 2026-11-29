"""Yarım hatta toplama (MOT-BAS-36a): envanter + öneri + tek soru; ayıklama toplamanın gördüğü dalı sormaz."""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ayikla, onaytur, suzgec, toplama, yarim, yarim_topla, zincir
from yolharitasi.cli import main
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata

DUGUM = "be-ses-2"


def _sahte_uygula(ayar: Any, onay: bool, dugum: str | None = None, dene: bool = False) -> dict[str, Any]:
    return {"dene": False, "plan": [], "adimlar": [], "durdu": "", "taban": {}, "cagri": (onay, dugum)}


@unittest.skipIf(shutil.which("git") is None, "git yok")
class YarimToplaTesti(KasaTesti):
    def git(self, *a: str) -> str:
        r = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
            cwd=self.kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return r.stdout

    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.yaz("motor/ana.py", "X = 1\n")
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "ilk")
        for ad, dosya in (("yeni-is", "motor/yeni.py"), ("birlesecek", "motor/b.py")):
            self.git("checkout", "-q", "-b", ad)
            self.yaz(dosya, f"# {ad}\n")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", f"{ad} dalı")
            self.git("checkout", "-q", "main")
        yarim.uygula(self.ayar)  # dallar ağaca yarım yaprak olur (yarim:gitdal:)
        self.git("merge", "-q", "--no-edit", "birlesecek")

    def yh(self, *arg: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            kod = main(["--kok", str(self.kok), *arg])
        return kod, out.getvalue()

    def dal_kalemleri(self) -> dict[str, dict[str, Any]]:
        p = toplama.panel(self.ayar) or {"kalemler": []}
        return {k["ad"]: k for k in p["kalemler"] if k["tur"] == "dal"}

    def ayiklama_dallari(self) -> list[str]:
        return [x.baslik for x in ayikla.isler(self.ayar, Harita.yukle(self.ayar), DUGUM) if x.tur == "dal"]

    def test_sira_ayiklamadan_once(self) -> None:
        kodlar = [k for k, _, _ in yarim.SIRA]
        self.assertLess(kodlar.index("MOT-BAS-2e"), kodlar.index("MOT-BAS-36a"))
        self.assertEqual(kodlar.index("MOT-BAS-36a") + 1, kodlar.index("MOT-BAS-2f"), "toplama ayıklamadan hemen önce")
        self.assertEqual(zincir.ESLEME["topla"], "MOT-BAS-36a")
        self.assertIn("topla", onaytur.KONU_ADI)
        self.assertIn("toplama (MOT-BAS-36a)", yarim.sonraki_adim("MOT-BAS-2e"))

    def test_envanter_ve_tek_soru(self) -> None:
        dallar_once = self.git("branch", "--list")
        c = yarim_topla.calistir(self.ayar, DUGUM, True, False, False)
        self.assertIn("[?] tek soru kişiye", c)
        self.assertIn("toplama-olu", c, "ölü / kopya kod kendiliğinden koşmaz, kişi isteği yazılır")
        k = self.dal_kalemleri()
        self.assertEqual(set(k), {"yeni-is", "birlesecek"})
        self.assertEqual((k["birlesecek"]["oneri"], k["yeni-is"]["oneri"]), ("arsivle_sil", "birlestir"))
        km = yarim_topla.karar_maddesi(Harita.yukle(self.ayar), DUGUM)
        self.assertEqual((km.kutu, km.deger("kisi")), ("?", "karar"))
        self.assertIn("Dağınık işi toplama", km.deger("soru") or "")
        self.assertIn("zaten soruldu", yarim_topla.calistir(self.ayar, DUGUM, True, False, False), "ikinci koşu yeni soru açmaz")
        self.assertEqual(self.git("branch", "--list"), dallar_once, "envanter ve soru git'e dokunmaz")

    def test_ayiklama_dali_sormaz(self) -> None:
        self.assertEqual(len(self.ayiklama_dallari()), 2, "toplama yokken dallar ayıklamada")
        yarim_topla.calistir(self.ayar, DUGUM, True, False, False)
        self.assertEqual(self.ayiklama_dallari(), [], "toplama envanterindeki dal ayıklamaya düşmez")

    def test_cevap_onay_uygular(self) -> None:
        yarim_topla.calistir(self.ayar, DUGUM, True, False, False)
        km = yarim_topla.karar_maddesi(Harita.yukle(self.ayar), DUGUM)
        with self.assertRaises(YhHata):
            yarim_topla.onay(self.ayar, DUGUM)  # cevap yok
        kalem = self.dal_kalemleri()["yeni-is"]["id"]
        suzgec.cevap(self.ayar, km.id, f"Öneri; {kalem} ret")
        with mock.patch("yolharitasi.toplama_uygula.uygula", side_effect=_sahte_uygula) as u:
            sonuc = yarim_topla.onay(self.ayar, DUGUM)
        self.assertIn("kapandı", sonuc)
        self.assertEqual(u.call_args.kwargs, {"onay": True, "dugum": Harita.yukle(self.ayar).madde(DUGUM).kod})
        on = toplama.onaylar(self.ayar)
        self.assertEqual(on[kalem]["karar"], "ret", "kişinin değişikliği öneriyi ezer")
        self.assertEqual(on[self.dal_kalemleri()["birlesecek"]["id"]]["karar"], "onay")
        h = Harita.yukle(self.ayar)
        self.assertEqual(h.madde(km.id).kutu, "x")
        notlar = [str(m.deger("not")) for m in h.maddeler.values() if str(m.deger("ice") or "").startswith("yarim:gitdal:")]
        self.assertEqual(len(notlar), 2)
        self.assertTrue(all(n.startswith("toplama:") for n in notlar), notlar)
        self.assertEqual(yarim_topla.sorulacak(self.ayar), [], "karar verilen yeniden sorulmaz")
        os.remove(toplama.veri_yolu(self.ayar))
        self.assertEqual(self.ayiklama_dallari(), [], "envanter silinse de karar notlu dal ayıklamada sorulmaz")

    def test_cevap_bicimleri(self) -> None:
        liste = [{"id": "dal.a", "oneri": "birlestir"}, {"id": "stash.b1", "oneri": "tasi"}]
        self.assertEqual(yarim_topla.secimler(liste, "öneri"), {"dal.a": "onay", "stash.b1": "onay"})
        self.assertEqual(yarim_topla.secimler(liste, "Hiçbiri"), {"dal.a": "ret", "stash.b1": "ret"})
        self.assertEqual(yarim_topla.secimler(liste, "dal.a ret"), {"dal.a": "ret", "stash.b1": "onay"})
        self.assertEqual(yarim_topla.secimler(liste, "ret: dal.a stash.b1"), {"dal.a": "ret", "stash.b1": "ret"})
        with self.assertRaises(YhHata):
            yarim_topla.secimler(liste, "belki")

    def test_zincirde_onay_turuna_ertelenir(self) -> None:
        dugum = yarim.kurulum_dugumu(self.ayar)
        kod, cikti = self.yh("yarim", "topla", "--uygula", "--tur", "--dugum", dugum)
        self.assertEqual(kod, 0, cikti)
        self.assertIn("MOT-BAS-36a", zincir.oku(self.ayar)["adimlar"], "adım zincire kaydolur")
        bekleyen = [k for _, k in onaytur.bekleyenler(self.ayar) if k["konu"] == "topla"]
        self.assertEqual(len(bekleyen), 1, "soru maddeye düşmez, onay turunda")
        km = yarim_topla.karar_maddesi(Harita.yukle(self.ayar), dugum)
        self.assertNotEqual(km.kutu, "?")
        self.assertEqual(self.yh("yarim", "tur", "--dugum", dugum)[0], 0)
        tur = onaytur.tur_maddesi(Harita.yukle(self.ayar), dugum)
        with mock.patch("yolharitasi.toplama_uygula.uygula", side_effect=_sahte_uygula) as u:
            kod, cikti = self.yh("cevap", tur.kod, "hepsi")
        self.assertEqual(kod, 0, cikti)
        self.assertTrue(u.called, "onay turu cevabı onaylı kalemleri uygular")
        self.assertEqual({v["karar"] for v in toplama.onaylar(self.ayar).values()}, {"onay"})
        self.assertEqual([k for _, k in onaytur.bekleyenler(self.ayar) if k["konu"] == "topla"], [])


class GitDegilTesti(KasaTesti):
    def test_git_deposu_degilse_bos_gecer(self) -> None:
        self.assertFalse((Path(self.kok) / ".git").exists())
        c = yarim_topla.calistir(self.ayar, DUGUM, True, False, False)
        self.assertIn("git kalemi yok", c)
        self.assertIn("Kişiye soru yok", c)


if __name__ == "__main__":
    unittest.main()
