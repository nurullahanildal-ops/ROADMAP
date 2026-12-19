"""P37: işçi yalıtımı. Windows'ta gerçek düzenek (Job Object + Düşük bütünlük düzeyi), başka sistemde bekçi; hiçbir test
atlanmaz: Windows dışında aynı kabul sahte / gerçek bekçiyle koşar."""

from __future__ import annotations

import dataclasses
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, olay, yalitim
from yolharitasi.hata import YhHata

YAZ_VE_BEKLE = (
    "import sys, pathlib, time\n"
    "pathlib.Path(sys.argv[1], 'agac.txt').write_text('x')\n"
    "try:\n"
    "    pathlib.Path(sys.argv[2], 'disari.txt').write_text('x')\n"
    "    print('SIZDI', flush=True)\n"
    "except OSError:\n"
    "    print('ENGEL', flush=True)\n"
    "time.sleep(30)\n"
)
TORUNLU = (
    "import subprocess, sys, time\n"
    "c = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
    "print(c.pid, flush=True)\n"
    "time.sleep(60)\n"
)


def _bekle_olsun(kosul, sure: float = 15.0) -> bool:  # type: ignore[no-untyped-def]
    son = time.monotonic() + sure
    while time.monotonic() < son:
        if kosul():
            return True
        time.sleep(0.1)
    return False


class Taban(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        kok = Path(self._t.name).resolve()
        self.agac, self.gecici, self.korunan = kok / "agac", kok / "gecici", kok / "korunan"
        self.korunan.mkdir()
        self.isciler: list[yalitim.Isci] = []

    def tearDown(self) -> None:
        for i in self.isciler:
            i.sonlandir("test bitti")
            i.kapat()

    def baslat(self, arka, kod: str, *arg: str, sure: float = 60):  # type: ignore[no-untyped-def]
        s = yalitim.Sinirlar(sure, yazilabilir=(self.agac, self.gecici), korunan=(self.korunan,))
        isci = arka.baslat([sys.executable, "-c", kod, *arg], s, dict(os.environ), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True)
        self.isciler.append(isci)
        return isci


class YazmaSiniri(Taban):
    def test_is_agaci_disina_yazma_engellenir_ya_da_is_durur(self) -> None:
        """Kabul: iş ağacına yazar; dışarı yazma Windows'ta engellenir (gerçek deneme), başka sistemde bekçi işi durdurur."""
        arka = yalitim.arka()
        if isinstance(arka, yalitim.BekciArka):
            arka.aralik = 0.1
        isci = self.baslat(arka, YAZ_VE_BEKLE, str(self.agac), str(self.korunan))
        self.assertTrue(_bekle_olsun(lambda: (self.agac / "agac.txt").is_file()), "iş ağacına yazamadı")
        if isinstance(arka, yalitim.WindowsArka):
            assert isci.surec.stdout is not None
            self.assertEqual(isci.surec.stdout.readline().strip(), "ENGEL")
            self.assertFalse((self.korunan / "disari.txt").exists())
        else:
            self.assertTrue(_bekle_olsun(lambda: isci.surec.poll() is not None), "bekçi işi durdurmadı")
            self.assertTrue(isci.neden.startswith("iş ağacı dışına yazdı: "), isci.neden)

    def test_sahte_bekci_isi_durdurur(self) -> None:
        """Her sistemde: bekçi değişiklik bildirince bütün iş durur (sahte denetim)."""
        cagri = {"n": 0}

        def denetle() -> list[str]:
            cagri["n"] += 1
            return ["/depo/README.md"] if cagri["n"] >= 2 else []

        isci = self.baslat(yalitim.BekciArka(aralik=0.05, denetle=denetle), "import time; time.sleep(30)")
        self.assertTrue(_bekle_olsun(lambda: isci.surec.poll() is not None))
        self.assertEqual(isci.neden, "iş ağacı dışına yazdı: /depo/README.md")

    def test_anlik_fark_yazilabiliri_ve_gurultuyu_saymaz(self) -> None:
        ic = self.korunan / "isagaci"
        (self.korunan / ".git").mkdir()
        ic.mkdir()
        once = yalitim.anlik([self.korunan], [ic])
        (ic / "serbest.txt").write_text("x", encoding="utf-8")
        (self.korunan / ".git" / "index").write_text("x", encoding="utf-8")
        self.assertEqual(yalitim.fark(once, yalitim.anlik([self.korunan], [ic])), [])
        (self.korunan / "README.md").write_text("x", encoding="utf-8")
        self.assertEqual([Path(x).name for x in yalitim.fark(once, yalitim.anlik([self.korunan], [ic]))], ["README.md"])


class SureSiniri(Taban):
    def test_sure_asilan_isci_ve_torunu_sonlandirilir(self) -> None:
        """Kabul: süre aşımında bütün ağaç kapanır (Windows: Job Object; başka sistemde süreç grubu)."""
        for arka in (yalitim.arka(), yalitim.BekciArka(aralik=5)):
            with self.subTest(arka=arka.ad):
                isci = self.baslat(arka, TORUNLU)
                assert isci.surec.stdout is not None
                torun = int(isci.surec.stdout.readline().strip())
                self.assertTrue(olay.pid_canli(torun))
                isci.sonlandir("zaman aşımı (1 sn)")
                isci.surec.wait(timeout=20)  # kapanmazsa TimeoutExpired: süre ölçmeye gerek yok
                self.assertTrue(_bekle_olsun(lambda t=torun: not olay.pid_canli(t)), "torun yaşıyor")
                self.assertEqual(isci.neden, "zaman aşımı (1 sn)")


class SurecSiniri(Taban):
    def test_surec_sayisi_siniri(self) -> None:
        arka = yalitim.arka()
        s = yalitim.Sinirlar(60, surec=1, yazilabilir=(self.agac, self.gecici))
        kod = ("import subprocess, sys\n"
               "try:\n subprocess.Popen([sys.executable, '-c', 'pass']).wait(); print('ACILDI')\n"
               "except OSError:\n print('ENGEL')\n")
        if isinstance(arka, yalitim.WindowsArka):
            # ara süreç (yalıtım başlatıcısı) da bir süreçtir: sınır 2 = başlatıcı + işçi, torun açılamaz
            s = dataclasses.replace(s, surec=2)
            isci = arka.baslat([sys.executable, "-c", kod], s, dict(os.environ), stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
            self.isciler.append(isci)
            cikti, _ = isci.surec.communicate(timeout=60)
            self.assertIn("ENGEL", cikti)
        else:  # bekçi süreç sayısını sınırlamaz: yalıtım sayılmaz
            self.assertFalse(yalitim.yalitim_var())


class YalitimVar(KasaTesti):
    def ayar_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + metin, encoding="utf-8", newline="\n")

    def test_ayar_kapaliysa_false_acik_ve_duzenek_varsa_true(self) -> None:
        self.assertFalse(yalitim.yalitim_var(self.ayar))
        self.ayar_ekle("\n[kos.yalitim]\nacik = true\n")
        self.assertEqual(yalitim.yalitim_var(self.ayar), os.name == "nt" and yalitim._windows_sinamasi()[0])
        d = yalitim.yalitim_durumu(self.ayar)
        self.assertEqual((d["acik"], d["ag"]), (True, False))
        self.ayar_ekle('bellek_mb = 1024\nsurec = 8\nyazilabilir_ek = ["~/.claude-isci"]\nag = ["127.0.0.1:20128"]\n')
        s = yalitim.sinirlar(self.ayar, self.kok / ".yh-is" / "x", Path(tempfile.gettempdir()) / "g", 30)
        self.assertEqual((s.bellek_mb, s.surec, s.ag, s.korunan), (1024, 8, ("127.0.0.1:20128",), (self.ayar.kok,)))
        self.assertEqual(s.yazilabilir[2], Path("~/.claude-isci").expanduser())
        with mock.patch.object(yalitim, "_windows_sinamasi", return_value=(False, "yok")):
            self.assertFalse(yalitim.yalitim_var(self.ayar))
            self.assertIsInstance(yalitim.arka(), yalitim.BekciArka)

    def test_windowsta_gercek_sinama(self) -> None:
        ok, neden = yalitim._windows_sinamasi()
        if os.name == "nt":
            self.assertTrue(ok, neden)  # bu makinede (Windows 11 Home) yönetici olmadan çalışır
        else:
            self.assertEqual((ok, neden), (False, "Windows değil"))


class SahteMotor:
    ad = "claude"
    istem_stdin = False

    def __init__(self, kod: str) -> None:
        self.kod = kod

    def komut(self, ayar, istem, model, efor):  # type: ignore[no-untyped-def]
        return [sys.executable, "-c", self.kod]

    def cikti_ayikla(self, ham: str) -> str:
        return ham


class KosBaglantisi(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[kos]\noturum_sn = 2\n\n[kos.yalitim]\nacik = true\n",
                     encoding="utf-8", newline="\n")
        self.agac = self.kok / ".yh-is" / "be-1"
        self.agac.mkdir(parents=True)

    def calistir(self, kod: str, is_agaci: bool = True) -> tuple[int, str]:
        ayar = dataclasses.replace(self.ayar, is_agaci=self.agac) if is_agaci else self.ayar
        with mock.patch("yolharitasi.ajan_motoru.motor_sec_ayrinti", return_value=(SahteMotor(kod), "", "")), \
                mock.patch.object(kos, "isci_nabzi"), mock.patch.object(kos, "duraklat_bekcisi"):
            return kos.claude_calistir(ayar, "istem", "sonnet", "low")

    def test_is_agaci_yoksa_isci_baslamaz(self) -> None:
        kod, metin = self.calistir("print('x')", is_agaci=False)
        self.assertEqual(kod, 2)
        self.assertIn("yalıtım açık ama iş ağacı yok", metin)

    def test_is_agacinda_calisir_ve_sure_asiminda_sonlanir(self) -> None:
        kod, metin = self.calistir("import pathlib; pathlib.Path('ok.txt').write_text('x'); print('bitti')")
        self.assertEqual((kod, metin.strip()), (0, "bitti"))
        self.assertTrue((self.agac / "ok.txt").is_file())  # işçi iş ağacında koştu ve yazabildi
        bas = time.monotonic()
        kod, metin = self.calistir("import time; time.sleep(60)")
        self.assertEqual((kod, metin), (124, "zaman aşımı (2 sn)"))
        self.assertLess(time.monotonic() - bas, 30)  # süre-sınırı: işçi 60 sn uyur; sınır içinde dönmesi kesildiğini gösterir

    def test_yalitim_kurulamazsa_isci_baslamaz(self) -> None:
        with mock.patch.object(yalitim, "baslat", side_effect=YhHata("yalıtım: Job Object açılamadı (hata 5)")):
            kod, metin = self.calistir("print('x')")
        self.assertEqual(kod, 2)
        self.assertIn("Job Object açılamadı", metin)


class AraSurec(unittest.TestCase):
    def test_kullanim_hatasi(self) -> None:
        self.assertEqual(yalitim.main(["yanlis"]), 2)
