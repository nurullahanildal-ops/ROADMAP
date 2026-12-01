"""MOT-VRM-8a (R-09): yarım hat bitişinde taban yeniden alınır; önce / sonra kıyası (kapanan / açık / yeni, test sonucu,
değişen dosyalar); gerekçesiz wont-fix reddedilir, bulgu açık kalır; kart taban bitişte yeniden alınmadan yazılmaz."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
from datetime import datetime, timedelta
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bitis, devir, git, islem, olay, taban, zincir
from yolharitasi.cli import main
from yolharitasi.harita import Harita

PY = sys.executable.replace("\\", "/")

TESTLER = """import unittest


class Deneme(unittest.TestCase):
    def test_gecer(self):
        self.assertTrue(True)

    def test_kirik(self):
        self.assertEqual(1, {kirik})

    def test_hatali(self):
        raise RuntimeError("bozuk")
{yeni}"""
YENI_TEST = """
    def test_yeni(self):
        self.assertIn("a", "b")
"""


def _ilk() -> dict[str, Any]:
    return {
        "zaman": olay.simdi(),
        "sonuc": {
            "build": {"komut": "b", "ok": True},
            "test": {
                "komut": "t",
                "ok": False,
                "kirmizi": ["tests.test_a.D.test_x", "tests.test_a.D.test_y"],
                "dosyalar": ["tests/test_a.py"],
                "ozet": "FAILED (failures=2)",
            },
            "lint": {"komut": "l", "ok": False, "kirmizi": ["pkg/a.py:1"], "dosyalar": ["pkg/a.py"], "ozet": "1 hata"},
        },
    }


def _zaman(saniye: int) -> str:
    return (datetime.now().astimezone() + timedelta(seconds=saniye)).isoformat(timespec="seconds")


class KiyasTesti(KasaTesti):
    def test_kapanan_acik_yeni(self) -> None:
        ilk = _ilk()
        son = {
            "sonuc": {
                "build": {"komut": "b", "ok": False},  # önce geçiyordu: ayrışmayan yeni kırık
                "test": {"komut": "t2", "ok": False, "kirmizi": ["tests.test_a.D.test_y", "tests.test_a.D.test_z"]},
                "lint": {"komut": "l", "ok": True, "ozet": "temiz"},
            }
        }
        k = taban.kiyas(ilk, son)
        self.assertEqual(k["kapanan"], ["test: tests.test_a.D.test_x", "lint: pkg/a.py:1"])
        self.assertEqual(k["acik"], ["test: tests.test_a.D.test_y"])
        self.assertEqual(k["yeni"], [f"build: {taban.BUTUN}", "test: tests.test_a.D.test_z"])
        self.assertEqual(k["acik_komut"], ["test"])
        self.assertEqual((k["komut"]["lint"]["once"], k["komut"]["lint"]["sonra"]), ("KIRIK", "geçti"))
        self.assertEqual((k["komut"]["build"]["once"], k["komut"]["build"]["sonra"]), ("geçti", "KIRIK"))
        self.assertTrue(k["komut"]["test"]["degisti"], "komut değişti işaretlenir")
        self.assertFalse(k["komut"]["lint"]["degisti"])

    def test_kapandigi_gosterilemeyen_acik_kalir(self) -> None:
        ilk = _ilk()
        son = {"sonuc": {"test": {"komut": "t", "ok": False, "ozet": "çöktü"}}}  # lint koşulmadı, test ayrışmadı
        k = taban.kiyas(ilk, son)
        self.assertEqual(k["kapanan"], [], "kanıtsız kapanış yok")
        self.assertEqual(k["acik"], ["test: tests.test_a.D.test_x", "test: tests.test_a.D.test_y", "lint: pkg/a.py:1"])
        self.assertEqual(k["yeni"], [])
        self.assertEqual(k["komut"]["lint"]["sonra"], "yok")
        ilk["sonuc"]["test"] = {"komut": "t", "ok": False}  # önce ayrışmadı, sonra ayrıştı: tek tek kıyaslanamaz
        k = taban.kiyas(ilk, {"sonuc": {"test": {"komut": "t", "ok": False, "kirmizi": ["a"]}}})
        self.assertEqual(k["acik"][0], "test: a")
        self.assertEqual(k["yeni"], [])

    def test_gerekce(self) -> None:
        for bos in ("", "yok", "Wontfix", "won't fix", "sonra", "gerek yok.", "düzeltilmeyecek", "kısa ama üç"):
            self.assertFalse(taban.gerekce_gecerli(bos), bos)
        self.assertFalse(taban.gerekce_gecerli("çözüm maddesi bitti: KSK-1 ve uzun bir açıklama"), "otomatik not")
        self.assertTrue(taban.gerekce_gecerli("lint kuralı üçüncü taraf kodda; o dosya bizim değil, dokunulmaz"))


class WontfixTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ilk = _ilk()
        taban.sorunlar_yaz(self.ayar, self.ilk, "be-ses-2")  # sorun kimliği ilk tabana yazılır
        self.ilk = taban.oku(self.ayar)
        self.son = {"zaman": olay.simdi(), "sonuc": dict(self.ilk["sonuc"]), "ilk": self.ilk}

    def cozum(self, ad: str) -> str:
        an = taban.anahtar(ad, self.ilk["sonuc"][ad]["komut"])
        return next(m.id for m in Harita.yukle(self.ayar).maddeler.values() if m.deger("ice") == an)

    def kapat(self, ad: str, not_: str) -> None:
        sid = self.ilk["sonuc"][ad]["sorun"]
        islem._on_ayarla(Harita.yukle(self.ayar).sorunlar[sid].yol, "durum", "kapali")
        olay.yaz(self.ayar.durum_dizini, "sorun_kapandi", sorun=sid, not_=not_)

    def test_acik_sorun_wontfix_degil(self) -> None:
        self.assertEqual(taban.wontfix(self.ayar, self.ilk, ["test", "lint"]), {"kabul": [], "red": []})

    def test_gerekcesiz_iptal_reddedilir(self) -> None:
        islem.iptal(self.ayar, self.cozum("lint"), "yok")
        wf = taban.wontfix(self.ayar, self.ilk, ["test", "lint"])
        self.assertEqual([w["komut"] for w in wf["red"]], ["lint"])
        self.assertEqual(wf["kabul"], [])
        satir = dict(taban.kiyas_satirlari(self.ayar, self.son))
        self.assertIn("wont-fix reddedildi", satir["Red"])
        self.assertIn("açık 3", satir["Taban"], "reddedilen wont-fix bulguyu kapatmaz")
        self.assertIn("kapanan 0", satir["Taban"])

    def test_gerekceli_iptal_kabul_bulgu_acik(self) -> None:
        neden = "lint kuralı üçüncü taraf kodda; o dosya bizim değil, dokunulmaz"
        islem.iptal(self.ayar, self.cozum("lint"), neden)
        wf = taban.wontfix(self.ayar, self.ilk, ["lint"])
        self.assertEqual(wf["red"], [])
        self.assertEqual(wf["kabul"][0]["gerekce"], neden)
        satir = dict(taban.kiyas_satirlari(self.ayar, self.son))
        self.assertIn(neden, satir["Wontfix"])
        self.assertIn("lint: pkg/a.py:1", satir["Açık"], "kabul edilen wont-fix de açık bulgudur")

    def test_kapanmis_sorun_bulgu_suruyorsa(self) -> None:
        self.kapat("test", "çözüm maddesi bitti: KSK-9")  # otomatik not gerekçe değil
        self.assertEqual([w["komut"] for w in taban.wontfix(self.ayar, self.ilk, ["test"])["red"]], ["test"])
        self.kapat("test", "flaky dış servis testi; CI dışında koşmaz, kişi bilerek bıraktı")
        wf = taban.wontfix(self.ayar, self.ilk, ["test"])
        self.assertEqual((len(wf["kabul"]), wf["red"]), (1, []))
        self.assertEqual(taban.wontfix(self.ayar, self.ilk, []), {"kabul": [], "red": []}, "bulgu kapandıysa bakılmaz")


class YenidenAlTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.yaz("tests/__init__.py", "")
        self.yaz("tests/test_a.py", TESTLER.format(kirik=2, yeni=""))
        self.yaz("pkg/a.py", "import os\n")
        self.yaz("lint.txt", "pkg/a.py:1:1: F401 os imported but unused\n")
        self.yaz(".gitignore", "__pycache__/\n")  # test koşusunun çıktısı değişen dosya sayılmaz
        lint = "import sys; t = open('lint.txt').read(); print(t); sys.exit(1 if t.strip() else 0)"
        ek = f"\n[tarif]\ntest = '''\"{PY}\" -m unittest discover -s tests -t .'''\nlint = '''\"{PY}\" -c \"{lint}\"'''\n"
        with (self.kok / ".yolharitasi.toml").open("a", encoding="utf-8", newline="\n") as f:
            f.write(ek)
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        for argv in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "ilk"]):
            subprocess.run([*g, *argv], cwd=self.kok, check=True, capture_output=True)

    def yh(self, *argv: str) -> str:
        c = io.StringIO()
        with contextlib.redirect_stdout(c), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), *argv]), 0)
        return c.getvalue()

    def test_ilk_korunur_onceden_sonraya_kiyas(self) -> None:
        taban.calistir(self.ayar, True, False, True, "be-ses-2", None)
        ilk = taban.oku(self.ayar)
        self.assertNotIn("ilk", ilk)
        self.assertEqual(ilk["sha"], git.son_commit(self.kok)["sha"], "taban commit'i saklanır")  # type: ignore[index]
        # iş: test_kirik onarıldı, lint temizlendi, test_yeni kırıldı; test_hatali duruyor
        self.yaz("tests/test_a.py", TESTLER.format(kirik=1, yeni=YENI_TEST))
        self.yaz("lint.txt", "")
        self.yaz("pkg/yeni.py", "Y = 1\n")
        cikti = self.yh("taban", "--onay", "--yeniden")
        v = taban.oku(self.ayar)
        self.assertEqual(v["ilk"]["zaman"], ilk["zaman"])
        self.assertEqual(v["ilk"]["sonuc"]["test"]["sorun"], ilk["sonuc"]["test"]["sorun"], "ilk sorun kimliği kalır")
        self.assertIn("## Önce / sonra", cikti)
        self.assertIn("kapanan 2 · açık 1 · yeni 1", cikti)
        self.assertIn("- Kapanan: test: tests.test_a.Deneme.test_kirik, lint: pkg/a.py:1", cikti)
        self.assertIn("- Açık: test: tests.test_a.Deneme.test_hatali", cikti)
        self.assertIn("- Yeni: test: tests.test_a.Deneme.test_yeni", cikti)
        self.assertIn("test KIRIK → KIRIK (FAILED", cikti)
        self.assertIn("lint KIRIK → geçti", cikti)
        self.assertIn("3 dosya değişti · kırık dosyalardan 1 / 2 değişti", cikti, "yh'nin kendi yolları sayılmaz")
        self.assertEqual(
            sorted(taban.degisen_dosyalar(self.ayar, v["ilk"]) or []), ["lint.txt", "pkg/yeni.py", "tests/test_a.py"]
        )
        self.assertNotIn("MOT-BAS-2c", zincir.oku(self.ayar)["adimlar"], "yeniden alma zincire adım yazmaz: bayat yok")
        self.yh("taban", "--onay", "--yeniden")
        self.assertEqual(taban.oku(self.ayar)["ilk"]["zaman"], ilk["zaman"], "kıyas hep başlangıca göre")

    def test_zincir_adimi_yeniden_alininca_bayatlamaz(self) -> None:
        self.yh("yarim", "taban", "--onay")
        once = zincir.oku(self.ayar)["adimlar"]["MOT-BAS-2c"]["imza"]
        cikti = self.yh("yarim", "taban", "--onay", "--yeniden")
        self.assertIn("ilk", taban.oku(self.ayar))
        self.assertNotIn("Önce / sonra", cikti, "kıyas bloğu zincir adım çıktısına girmez")
        self.assertEqual(zincir.oku(self.ayar)["adimlar"]["MOT-BAS-2c"]["imza"], once, "aynı sonuç: adım imzası aynı")

    def test_eski_kayitta_commit_zamandan_bulunur(self) -> None:
        ilk = {"zaman": _zaman(5), "sonuc": {"test": {"komut": "t", "ok": True}}}
        self.yaz("pkg/a.py", "import sys\n")
        self.assertEqual(taban.degisen_dosyalar(self.ayar, ilk), ["pkg/a.py"])
        self.assertIsNone(taban.degisen_dosyalar(self.ayar, {"sonuc": {}}), "zaman da commit de yoksa ölçülemedi")


class BitisKartiTabanTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self._gecici / "claude")})
        yama.start()
        self.addCleanup(yama.stop)
        for kod, oz in (
            ("MOT-BAS-2b", "amaç: yarım projeyi sürdürmek"),
            ("MOT-BAS-10d", "2 mimari bulgu"),
            ("MOT-BAS-26e", "araç: değişiklik yok"),
            ("MOT-BAS-2g", "yeni sıra: önce kırık"),
        ):
            zincir.kaydet(self.ayar, kod, kod, oz)

    def taban_yaz(self, v: dict[str, Any]) -> None:
        taban._yaz_json(taban._yol(self.ayar), v)

    def yeniden(self, saniye: int) -> None:
        ilk = _ilk()
        son = {k: dict(s) for k, s in ilk["sonuc"].items()}
        son["test"] = {"komut": "t", "ok": True, "ozet": "OK"}
        self.taban_yaz({"zaman": _zaman(saniye), "sonuc": son, "ilk": ilk})

    def test_taban_yoksa_kart_kiyassiz(self) -> None:
        metin = bitis.kart(self.ayar)
        assert metin is not None
        self.assertIn("Taban   hiç alınmadı: önce / sonra kıyası yok", metin)

    def test_yeniden_alinmadan_kart_yazilmaz(self) -> None:
        self.taban_yaz(_ilk())
        metin = bitis.kart(self.ayar)
        assert metin is not None
        self.assertIn(bitis.YENIDEN, metin)
        self.assertIn("bitişte yeniden alınmadı", metin)
        self.assertFalse((self.ayar.durum_dizini / bitis.DOSYA).exists(), "bekleme kart değil: yazılmaz")
        self.assertIn(bitis.YENIDEN, self.yh_bitis())
        self.assertIn(bitis.YENIDEN, bitis.kendiliginden(self.ayar) or "")
        self.assertIsNone(bitis.kendiliginden(self.ayar), "bekleme bir kez söylenir")
        self.yeniden(-3600)  # zincirin son adımından önce alınmış: bitiş tabanı sayılmaz
        self.assertIn(bitis.YENIDEN, bitis.kart(self.ayar) or "")

    def test_yeniden_alininca_kart_kiyasla(self) -> None:
        self.taban_yaz(_ilk())
        bitis.kendiliginden(self.ayar)
        self.yeniden(5)
        metin = bitis.kendiliginden(self.ayar)
        assert metin is not None
        self.assertIn("kapanan 2 · açık 1 · yeni 0", metin)
        self.assertIn("test KIRIK → geçti (OK)", metin)
        self.assertIn("lint KIRIK → KIRIK", metin)
        self.assertIn("Açık    lint: pkg/a.py:1", metin)
        self.assertIn("ölçülemedi", metin, "git yok: değişen dosya sayısı uydurulmaz")
        satirlar = metin.splitlines()
        self.assertEqual(satirlar[-1], devir.CIZGI)
        for s in satirlar[1:-1]:
            self.assertEqual(s[7], " ", s)
        self.assertLessEqual(len(metin.encode("utf-8")), bitis.SINIR)
        self.assertTrue((self.ayar.durum_dizini / bitis.DOSYA).exists())
        son = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "bitis_karti"][-1]
        self.assertEqual(son["taban"], taban.oku(self.ayar)["zaman"])
        self.assertIsNone(bitis.kendiliginden(self.ayar), "aynı taban için kart bir kez")

    def yh_bitis(self) -> str:
        c = io.StringIO()
        with contextlib.redirect_stdout(c), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), "yarim", "bitis"]), 0)
        return c.getvalue()
