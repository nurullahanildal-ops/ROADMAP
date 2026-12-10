"""Ekip kipinde iki makinenin paneli aynı sayıyı ve aynı koşuyu gösterir (ekip_gorunum, haritaveri, ekip_uzak)."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import ekip_gorunum, ekip_uzak, gorunum, haritaveri
from yolharitasi.harita import Harita

MADDE = "ui-ajn-1b"


def _renk(v: dict, kod: str) -> int:
    return next(r["sayi"] for r in v["serit"]["renkler"] if r["kod"] == kod)


class EkipGorunumTesti(EkipKurulum):
    def _laptopta_bitir(self, dal: str = "yh/laptop/ui-ajn-1b") -> None:
        """Laptop maddeyi kendi dalında `[x]` yapar ve dalı iter (PR bekler, ana dala girmedi)."""
        git(self.laptop, "switch", "--quiet", "-c", dal)
        h = Harita.yukle(self.lap)
        yol = h.maddeler[MADDE].alan.yol
        metin = yol.read_text(encoding="utf-8")
        yeni = re.sub(r"- \[ \] (.*\[id:: " + MADDE + r"\])", r"- [x] \1", metin, count=1)
        self.assertNotEqual(metin, yeni)
        yol.write_text(yeni, encoding="utf-8", newline="\n")
        git(self.laptop, "commit", "--quiet", "-am", "bitti")
        git(self.laptop, "push", "--quiet", "origin", dal)
        git(self.kok, "fetch", "--quiet", "origin")

    def test_ekip_dalinda_biten_ana_panelde_de_biter(self) -> None:
        once = haritaveri.veri(self.ayar, Harita.yukle(self.ayar))
        self._laptopta_bitir()
        h = Harita.yukle(self.ayar)
        self.assertEqual(ekip_gorunum.kaplama(self.ayar, h), {MADDE: "origin/yh/laptop/ui-ajn-1b"})
        v = haritaveri.veri(self.ayar, h)
        self.assertEqual(_renk(v, "tamam"), _renk(once, "tamam") + 1)
        self.assertEqual(v["serit"]["ekip"]["ortak"], {"sayi": 1, "pr": 1, "dallar": ["yh/laptop/ui-ajn-1b"]})
        self.assertEqual(h.maddeler[MADDE].kutu, " ", "kaplama yalnız panel verisinde: harita geri alınır")
        lap = haritaveri.veri(self.lap, Harita.yukle(self.lap))
        self.assertEqual(_renk(lap, "tamam"), _renk(v, "tamam"), "iki makine aynı sayıyı gösterir")

    def test_birlesen_dal_sayilmaz_ana_dal_sayilir(self) -> None:
        self._laptopta_bitir()
        git(self.kok, "merge", "--quiet", "--no-ff", "-m", "al", "origin/yh/laptop/ui-ajn-1b")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.kok, "fetch", "--quiet", "origin")
        self.assertEqual(ekip_gorunum.kaynaklar(self.ayar), ["origin/main"])
        git(self.laptop, "fetch", "--quiet", "origin")
        git(self.laptop, "switch", "--quiet", "-c", "eski", "origin/main^1")  # birleşmeden önceki ana: madde açık
        self.assertEqual(ekip_gorunum.kaplama(self.lap, Harita.yukle(self.lap)), {MADDE: "origin/main"})

    def test_ekip_kapaliyken_kaplama_yok(self) -> None:
        self._laptopta_bitir()
        git(self.kok, "config", "--unset", "yh.ekip")
        self.assertEqual(ekip_gorunum.kaplama(self.ayar, Harita.yukle(self.ayar)), {})

    def _es_yaz(self, **e: object) -> None:
        yol = self.ayar.durum_dizini / ekip_uzak.ESLER
        yol.parent.mkdir(parents=True, exist_ok=True)
        zaman = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        zaman = zaman[:-2] + ":" + zaman[-2:]
        es = {"makine": "laptop", "zaman": zaman, "kip": "gece", "rol": "uye", **e}
        yol.write_text(json.dumps({"saat": time.time(), "esler": {"laptop": es}}), encoding="utf-8")

    def test_esin_kosusu_hapta_gorunur(self) -> None:
        self._es_yaz(kosu=True, madde="UI-AJN-1b", adim=9)
        v = haritaveri.veri(self.ayar, Harita.yukle(self.ayar))
        su = v["serit"]["surucu"]
        self.assertEqual((su["canli"], su["madde"], su["adim"], su["makine"]), (True, "UI-AJN-1b", 9, "laptop"))
        self.assertEqual(_renk(v, "devam"), 1, "eşte yürüyen madde bu ağaçta [ ] olsa da devam sayılır")
        self.assertIn("UI-AJN-1b", v["durum_cubugu"]["metin"])

    def test_kosmayan_es_hapi_degistirmez(self) -> None:
        self._es_yaz(kosu=False)
        su = haritaveri.veri(self.ayar, Harita.yukle(self.ayar))["serit"]["surucu"]
        self.assertFalse(su["canli"])
        self.assertNotIn("makine", su)

    def test_nabiz_yuruyen_maddeyi_tasir_ve_es_acik_kalir(self) -> None:
        from yolharitasi import kos

        self.lap.durum_dizini.mkdir(parents=True, exist_ok=True)
        kos._canli_kaydet(self.lap, {"madde": {"kod": "UI-AJN-1b", "adim": 4}}, time.time())
        self.assertEqual(ekip_uzak._nabiz(self.lap, True, "gece", time.time), "nabız")
        es = ekip_uzak._esleri_yaz(self.ayar, lambda: time.time() + ekip_uzak.NABIZ_SN - 1)
        self.assertEqual((es["laptop"]["madde"], es["laptop"]["adim"], es["laptop"]["acik"]), ("UI-AJN-1b", 4, True))
        self.assertGreater(ekip_uzak.CEVRIMICI_SN, ekip_uzak.NABIZ_SN, "nabız aralığında eş kapalı görünmez")

    def test_nabiz_aktifte_kisa_bostada_uzun_aralik(self) -> None:
        self.lap.durum_dizini.mkdir(parents=True, exist_ok=True)
        t = time.time()
        self.assertEqual(ekip_uzak._nabiz(self.lap, True, "gece", lambda: t), "nabız")
        self.assertEqual(ekip_uzak._nabiz(self.lap, True, "gece", lambda: t + ekip_uzak.NABIZ_AKTIF_SN - 5), "")
        self.assertEqual(ekip_uzak._nabiz(self.lap, True, "gece", lambda: t + ekip_uzak.NABIZ_AKTIF_SN + 1), "nabız")
        self.assertTrue(30 <= ekip_uzak.NABIZ_AKTIF_SN <= 60)
        self.assertLess(ekip_uzak.NABIZ_AKTIF_SN, ekip_uzak.NABIZ_SN)

    def test_dinle_uzak_degisince_paneli_tazeler(self) -> None:
        self._laptopta_bitir("yh/laptop/x")
        git(self.kok, "update-ref", "-d", "refs/remotes/origin/yh/laptop/x")  # ana henüz getirmedi
        haritaveri.yaz(self.ayar, Harita.yukle(self.ayar))
        cikti = ekip_uzak.dinle(self.ayar, canli=lambda _p: False)
        self.assertIn("panel tazelendi", cikti)
        v = json.loads(haritaveri.yol(self.ayar).read_text(encoding="utf-8"))
        self.assertEqual(v["serit"]["ekip"]["ortak"]["pr"], 1)
        self.assertNotIn("panel tazelendi", ekip_uzak.dinle(self.ayar, canli=lambda _p: False), "değişmeyince yazmaz")


class SimdiDamgaTesti(EkipKurulum):
    def test_yalniz_damga_degisince_simdi_yazilmaz(self) -> None:
        gorunum.uret(self.ayar)
        yol: Path = self.ayar.harita / "SIMDI.md"
        eski = yol.read_text(encoding="utf-8").replace("güncellendi ", "güncellendi 2000-01-01T00:00:00+03:00 eski", 1)
        eski = re.sub(r"güncellendi 2000-01-01T00:00:00\+03:00 eski\S+", "güncellendi 2000-01-01T00:00:00+03:00", eski)
        yol.write_text(eski, encoding="utf-8", newline="\n")
        gorunum.uret(self.ayar)
        self.assertEqual(yol.read_text(encoding="utf-8"), eski, "yalnız damga farkı: dosyaya dokunulmaz")
        yol.write_text(eski.replace("# Şimdi", "# Eski"), encoding="utf-8", newline="\n")
        gorunum.uret(self.ayar)
        self.assertIn("# Şimdi", yol.read_text(encoding="utf-8"), "içerik değişince yazılır")
