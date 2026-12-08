"""MOT-KOS-119: sürücünün tam takımı uzak makinede (sahte uzak çalıştırıcı ve sahte git; gerçek ağ yok)."""

from __future__ import annotations

import contextlib
import io
import json
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, kos, makine, olay, uzak, uzak_ssh
from yolharitasi.hata import YhHata

PY = sys.executable
M = makine.Makine(ad="laptop", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti", python="py -3.14")
OZET = "FAIL: test_x (tests.test_a.A.test_x)\nRan 7 tests in 3.1s\nFAILED (failures=1, skipped=2)"


class PythonAyari(unittest.TestCase):
    def test_ontanim_ve_ayar(self) -> None:
        taban = {"ad": "a", "ssh": "k@h", "kok": "D:/p"}
        self.assertEqual(makine._makine(taban, 1).python, "py -3")
        self.assertEqual(makine._makine({**taban, "python": "py -3.14"}, 1).python, "py -3.14")

    def test_bozuk_deger_reddedilir(self) -> None:
        for v in ("", 'py "x"', "py\n-3", 3):
            with self.assertRaises(YhHata):
                makine._makine({"ad": "a", "ssh": "k@h", "kok": "D:/p", "python": v}, 1)


def _sahte_git(kok: Path, argv: list[str]) -> tuple[int, str]:
    return 0, ""


class SahteUzak:
    """Hem `uzak.calistir`ın uzak betiğini hem günlük süzme sorgusunu yanıtlar."""

    def __init__(self, kod: int = 0, ozet: str = OZET) -> None:
        self.kod, self.ozet = kod, ozet
        self.betikler: list[str] = []

    def kos(self, m: makine.Makine, bt: str, zaman: float) -> uzak_ssh.Sonuc:
        self.betikler.append(bt)
        return uzak_ssh.Sonuc(0, f"YH|kod|{self.kod}\nYH|log|D:/cikti/a.log", "")

    def sorgu(self, m: makine.Makine, bt: str, **kw: Any) -> uzak_ssh.Sonuc:
        self.betikler.append(bt)
        return uzak_ssh.Sonuc(0, self.ozet, "")


class UzakKomut(KasaTesti):
    def test_python_ayari_ve_ortam(self) -> None:
        k = kos.uzak_tam_takim_komutu(self.ayar, M, self.kok, gece=True)
        self.assertIn("py -3.14 -m unittest discover", k)
        self.assertIn("YH_YAVAS_TEST='1'", k)
        self.assertIn("YH_TARAYICI='0'", k)
        self.assertNotIn("py -3.12", k)

    def test_motor_deposunda_surec_havuzu(self) -> None:
        d = self.kok / "motor" / "yolharitasi"
        d.mkdir(parents=True)
        (d / "kos.py").write_text("", encoding="utf-8")
        with mock.patch.object(kos, "_test_komutu", lambda a: "py -3.12 -m unittest discover -s tests -t ."):
            k = kos.uzak_tam_takim_komutu(self.ayar, M, self.kok, gece=False)
        self.assertIn("py -3.14 -c ", k)
        self.assertIn("kos.uzak_havuz(0, 'tests', '.')", k)  # ayarsız: uzak makine kendi sayısını seçer
        self.assertLess(len(k), 1000)

    def test_ozet_gunlukten_suzulur(self) -> None:
        u = SahteUzak()
        c = kos.uzak_tam_takim_ciktisi(M, self.kok, "x", git=_sahte_git, uzakta=u.kos, sorgu=u.sorgu)
        oz = kos.tam_takim_ozeti(c)
        self.assertEqual((oz["test"], oz["basarisiz"], oz["atlanan"]), (7, 1, 2))
        self.assertEqual(oz["dusen"], ["test_x (tests.test_a.A.test_x)"])
        self.assertIn("D:/cikti/a.log", u.betikler[-1])

    def test_sonucsuz_uzak_kosu_hata(self) -> None:
        for u in (SahteUzak(kod=1, ozet=""), SahteUzak(ozet="")):
            with self.assertRaises(YhHata):
                kos.uzak_tam_takim_ciktisi(M, self.kok, "x", git=_sahte_git, uzakta=u.kos, sorgu=u.sorgu)


class MakineSecimi(KasaTesti):
    def _sec(self, sorgu: Any, makineler: dict[str, makine.Makine] | None = None) -> tuple[Any, str]:
        a = self.ayar
        a.ham.setdefault("kos", {})["tam_takim_makine"] = "laptop"
        with mock.patch.object(makine, "yukle", lambda ham: {"laptop": M} if makineler is None else makineler):
            return kos.tam_takim_makinesi(a, sorgu=sorgu)

    def test_ayar_yoksa_uzaga_sorulmaz(self) -> None:
        def patla(*a: Any, **k: Any) -> Any:
            raise AssertionError("sorulmamalı")

        self.assertEqual(kos.tam_takim_makinesi(self.ayar, sorgu=patla), (None, ""))

    def test_ulasilan_makine_secilir(self) -> None:
        self.assertEqual(self._sec(lambda *a, **k: uzak_ssh.Sonuc(0, "YH|son|ok", "")), (M, ""))

    def test_ulasilamayan_makine_nedenle_yerel(self) -> None:
        m, neden = self._sec(lambda *a, **k: uzak_ssh.Sonuc(255, "", "baglanti reddedildi"))
        self.assertIsNone(m)
        self.assertIn("ulaşılamadı", neden)
        self.assertIn("baglanti reddedildi", neden)

    def test_yuk_esigi_asilmissa_yerel(self) -> None:
        yuklu = makine.Makine(ad="laptop", ssh="k@h", kok="D:/p", cikti="D:/c", yuk=makine.YukEsigi(pil_alti=50))
        m, neden = self._sec(lambda *a, **k: uzak_ssh.Sonuc(0, "YH|pil|10\nYH|son|ok", ""), {"laptop": yuklu})
        self.assertIsNone(m)
        self.assertIn("pil", neden)

    def test_acik_olmayan_makine_nedenle_yerel(self) -> None:
        m, neden = self._sec(lambda *a, **k: uzak_ssh.Sonuc(0, "", ""), {})
        self.assertIsNone(m)
        self.assertIn("laptop", neden)


class SurucuAkisi(KasaTesti):
    """Gerçek git deposu; arka plan koşucusu ya sahte betik ya da gerçek koşucu (makine tanımsız: yerele düşer)."""

    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + f"\n[tarif]\ntest = '\"{PY}\" -m unittest discover -s tests -t .'\n\n"
            "[kos]\ntam_takim_paralel = 1\ntam_takim_makine = \"laptop\"\n",
            encoding="utf-8",
            newline="\n",
        )
        d = self.kok / "tests"
        d.mkdir()
        (d / "__init__.py").write_text("", encoding="utf-8")
        (d / "test_bir.py").write_text(
            "import unittest\n\nclass B(unittest.TestCase):\n    def test_bir(self):\n        pass\n", encoding="utf-8"
        )
        for a in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "x"]):
            subprocess.run(["git", *a], cwd=self.kok, check=True, capture_output=True)

    def _bitir(self) -> dict[str, Any]:
        son = time.time() + 120
        while time.time() < son:
            if r := kos.tam_takim_denetle(self.ayar):
                return r
            time.sleep(0.2)
        self.fail("tam takım bitmedi")

    def _olay(self) -> dict[str, Any]:
        return next(o for o in reversed(olay.oku(self.ayar.durum_dizini)) if o.get("olay") == "kos_tam_takim")

    def test_uzak_sonuc_ayni_bicimde_olaya_yazilir(self) -> None:
        def sahte(is_dosyasi: Path) -> list[str]:
            veri = json.loads(is_dosyasi.read_text(encoding="utf-8"))
            self.assertEqual(veri["makine"], "laptop")
            betik = (
                "import json, sys\n"
                f"print({OZET!r})\n"
                "open(sys.argv[1], 'w', encoding='utf-8').write(json.dumps({'makine': 'laptop'}))\n"
            )
            return [PY, "-c", betik, veri["sonuc"]]

        with mock.patch.object(kos, "tam_takim_makinesi", lambda a: (M, "")), \
                mock.patch.object(kos, "uzak_kosucu_komutu", sahte):
            self.assertIsNotNone(kos.tam_takim_baslat(self.ayar, gece=False))
        r = self._bitir()
        self.assertEqual((r["sonuc"], r["test"], r["basarisiz"], r["makine"]), ("kırık", 7, 1, "laptop"))
        o = self._olay()
        self.assertEqual(o["dusen"], ["test_x (tests.test_a.A.test_x)"])
        self.assertIn("sure", o)
        self.assertIn("makine laptop", kos.tam_takim_satiri(self.ayar) or "")

    def test_baslarken_ulasilamazsa_yerelde_ve_neden_olayda(self) -> None:
        with mock.patch.object(kos, "tam_takim_makinesi", lambda a: (None, "laptop ulaşılamadı: x")):
            kos.tam_takim_baslat(self.ayar, gece=False)
        r = self._bitir()
        self.assertEqual((r["sonuc"], r["test"], r["makine"]), ("geçti", 1, "yerel"))
        self.assertEqual(self._olay()["uzak_neden"], "laptop ulaşılamadı: x")

    def test_kosu_sirasinda_uzak_duserse_gercek_kosucu_yerele_doner(self) -> None:
        with mock.patch.object(kos, "tam_takim_makinesi", lambda a: (M, "")):  # projede `makineler` kapalı
            kos.tam_takim_baslat(self.ayar, gece=False)
        r = self._bitir()
        self.assertEqual((r["sonuc"], r["test"], r["makine"]), ("geçti", 1, "yerel"))
        self.assertIn("laptop", r["uzak_neden"])


class GorevYolu(unittest.TestCase):
    """MOT-KOS-119d: uzak betik kişi oturumundaki zamanlanmış görevle; SSH yalnız tetikler (sahte ssh)."""

    BT = "Say kod 0\nreturn\n"

    @staticmethod
    def _is(betik: str) -> str:
        import base64
        import gzip
        import re

        paket = re.search(r"FromBase64String\('([^']+)'\)", betik)
        assert paket
        return gzip.decompress(base64.b64decode(paket.group(1))).decode("utf-8")

    def test_eylem_kisa_tirnaksiz_ve_guvenlik_gevsemez(self) -> None:
        e = uzak.gorev_eylemi(M)
        self.assertLessEqual(len(e), 261)
        self.assertNotIn('"', e)
        self.assertIn("D:/cikti/yh-gorev/is.ps1", e)
        k = uzak.gorev_kayit_betigi(M)
        self.assertIn("/IT", k)
        self.assertIn("/RL LIMITED", k)
        for yasak in ("Bypass", "HIGHEST", "/RP", "Set-ExecutionPolicy"):
            self.assertNotIn(yasak, k + e)

    def test_kayit_kisi_onayi_ister(self) -> None:
        def patla(*a: Any, **k: Any) -> Any:
            raise AssertionError("onaysız uzağa gidildi")

        with self.assertRaises(YhHata):
            uzak.gorev_kur(M, sorgu=patla)
        giden: list[str] = []

        def sorgu(m: makine.Makine, bt: str, **kw: Any) -> uzak_ssh.Sonuc:
            giden.append(bt)
            return uzak_ssh.Sonuc(0, "YH|kayit|tamam", "")

        self.assertIn("kayıtlı", uzak.gorev_kur(M, onay=True, sorgu=sorgu))
        self.assertIn("schtasks /Create", giden[0])
        with self.assertRaises(YhHata):
            uzak.gorev_kur(M, onay=True, sorgu=lambda *a, **k: uzak_ssh.Sonuc(1, "", "ERROR: erisim"))

    def test_is_dosyasi_betigi_tasir_ve_mesgulse_yazmaz(self) -> None:
        y = uzak.gorev_yaz_betigi(M, "n1", self.BT)
        ic = self._is(y)
        self.assertIn(self.BT.strip(), ic)
        self.assertIn("sonuc-", ic)
        self.assertIn("kosuyor", ic)
        self.assertLess(y.index("if ($mesgul)"), y.index("Set-Content"))
        self.assertIn("Say kod 126", y)

    def test_tam_takim_isi_kodlu_sinira_sigar(self) -> None:
        k = "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; " + "x" * 220
        bt = uzak.betik(M, "uzak-20261208-120000", k)
        uzak_ssh.argv(M, uzak.gorev_yaz_betigi(M, "20261208120000-abcd", bt), M.cikti)  # YhHata yok
        uzak_ssh.argv(M, uzak.gorev_tetik_betigi(M, "20261208120000-abcd", 2340), M.cikti)

    def test_tetik_bekler_zaman_asimi_ve_baslamama(self) -> None:
        t = uzak.gorev_tetik_betigi(M, "n1", 2340)
        self.assertIn("schtasks /Run /TN 'yh-uzak-takim'", t)
        self.assertIn("-gt 2340", t)
        self.assertIn(f"-gt {uzak.GOREV_BASLAMA}", t)
        self.assertIn("Say kod 124", t)
        self.assertIn("Say kod 127", t)

    def test_iki_adim_yaz_sonra_tetik(self) -> None:
        cagri: list[tuple[str, dict[str, Any]]] = []

        def sorgu(m: makine.Makine, bt: str, **kw: Any) -> uzak_ssh.Sonuc:
            cagri.append((bt, kw))
            if "schtasks /Run" in bt:
                return uzak_ssh.Sonuc(0, "YH|kod|0\nYH|log|D:/cikti/a.log", "")
            return uzak_ssh.Sonuc(0, "YH|yazildi|1", "")

        s = uzak.gorevle_calistir(M, self.BT, 600, sorgu=sorgu)
        self.assertEqual(len(cagri), 2)
        self.assertNotIn("schtasks /Run", cagri[0][0])
        self.assertEqual(cagri[1][1]["zaman_asimi"], 600)
        no = re.search(r"\$no='([^']+)'", cagri[1][0])
        assert no
        self.assertIn(no.group(1), self._is(cagri[0][0]))
        self.assertEqual(uzak.ayristir(s.cikti)[:2], (0, "D:/cikti/a.log"))

    def test_mesgulse_ikinci_kez_baslatmaz(self) -> None:
        cagri: list[str] = []

        def sorgu(m: makine.Makine, bt: str, **kw: Any) -> uzak_ssh.Sonuc:
            cagri.append(bt)
            return uzak_ssh.Sonuc(0, "YH|kod|126\nYH|hata|gorev zaten kosuyor", "")

        def uzakta(m: makine.Makine, bt: str, zaman: float) -> Any:
            return uzak.gorevle_calistir(m, bt, zaman, sorgu=sorgu)

        s = uzak.calistir(M, Path("."), "x", ad="a1", git=_sahte_git, uzakta=uzakta)
        self.assertEqual(len(cagri), 1)
        self.assertEqual(s.kod, 126)
        self.assertIn("zaten kosuyor", " ".join(s.uyari))

    def test_tam_takim_varsayilan_gorev_yolu(self) -> None:
        with mock.patch.object(uzak, "calistir", return_value=uzak.Sonuc("a", "d", 1)) as c, \
                self.assertRaises(YhHata):
            kos.uzak_tam_takim_ciktisi(M, Path("."), "x", git=_sahte_git)
        self.assertIs(c.call_args.kwargs["uzakta"], uzak.gorevle_calistir)

    @unittest.skipUnless(sys.platform == "win32", "Windows PowerShell gerekir")
    def test_gercek_powershell_is_ve_eylem(self) -> None:
        import os
        import tempfile

        with tempfile.TemporaryDirectory(prefix="yh-gorev-") as d:
            m = makine.Makine(ad="laptop", ssh="k@h", kok=d, cikti=d.replace("\\", "/"))

            def ps(bt: str) -> str:
                kodlu = uzak_ssh.kodla(uzak_ssh.betik_hazirla(m, bt, m.cikti))
                p = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", kodlu],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                )
                return uzak_ssh.clixml_suz(p.stdout)

            bt = "function Say($a,$s){ Write-Output ('YH|{0}|{1}' -f $a,$s) }\nSay kod 3\nreturn\nSay kod 9\n"
            self.assertIn("YH|yazildi|1", ps(uzak.gorev_yaz_betigi(m, "n1", bt)))
            subprocess.run(uzak.gorev_eylemi(m), shell=True, capture_output=True, timeout=120, check=True)
            g = Path(d) / "yh-gorev"
            self.assertEqual(uzak.ayristir((g / "sonuc-n1.txt").read_text(encoding="utf-8-sig"))[0], 3)
            self.assertFalse((g / "kosuyor").exists())
            (g / "kosuyor").write_text(str(os.getpid()), encoding="utf-8")
            self.assertIn("YH|kod|126", ps(uzak.gorev_yaz_betigi(m, "n2", bt)))
            (g / "kosuyor").write_text("999999", encoding="utf-8")
            self.assertIn("YH|yazildi|1", ps(uzak.gorev_yaz_betigi(m, "n3", bt)))


class GorevKurKomutu(KasaTesti):
    """MOT-KOS-119e: `yh makine gorev-kur <ad> [--onay]` (gerçek ssh yok)."""

    def _kos(self, *ek: str) -> tuple[int, str, list[str]]:
        giden: list[str] = []

        def sorgu(m: makine.Makine, bt: str, **kw: Any) -> uzak_ssh.Sonuc:
            giden.append(bt)
            return uzak_ssh.Sonuc(0, "YH|kayit|tamam", "")

        cikti = io.StringIO()
        with (
            mock.patch.object(makine, "oku", return_value={"laptop": M}),
            mock.patch.object(uzak_ssh, "calistir", sorgu),
            contextlib.redirect_stdout(cikti),
        ):
            kod = cli.main(["--kok", str(self.kok), "makine", "gorev-kur", "laptop", *ek])
        return kod, cikti.getvalue(), giden

    def test_onaysiz_yalniz_plan(self) -> None:
        kod, cikti, giden = self._kos()
        self.assertEqual((kod, giden), (0, []))
        self.assertIn("--onay", cikti)
        self.assertIn(uzak.GOREV_ADI, cikti)

    def test_onayla_bir_kez_kaydeder(self) -> None:
        kod, cikti, giden = self._kos("--onay")
        self.assertEqual((kod, len(giden)), (0, 1))
        self.assertIn("schtasks /Create", giden[0])
        self.assertIn("kayıtlı", cikti)


if __name__ == "__main__":
    unittest.main()
