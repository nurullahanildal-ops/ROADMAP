"""`yh guncelle` (EKL-KUR-8a): pull --ff-only, kurulu skill / komut ve panel yenileme; kirli ağaç ve ayrık dalda durur."""

import contextlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import cli, surum

# kurulum betiği taklidi: aldığı argümanları yazar
KUR = """import sys
from pathlib import Path
Path(sys.argv[sys.argv.index("--hesap") + 1], "cagri.txt").write_text(" ".join(sys.argv[1:]), encoding="utf-8")
print("güncellendi: x")
"""


def _git(kok: Path, *argv: str) -> str:
    kimlik = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    r = subprocess.run(["git", "-C", str(kok), *kimlik, *argv], check=True, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip()


def _commit(kok: Path, ad: str, metin: str) -> None:
    yol = kok / ad
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8", newline="\n")
    _git(kok, "add", "-A")
    _git(kok, "commit", "-q", "-m", ad)


@unittest.skipIf(shutil.which("git") is None, "git yok")
class DepoKurulumu(unittest.TestCase):
    """Uzak + klon + sahte hesap / ev dizini; test içermez (alt sınıflar test yöntemlerini miras almasın)."""

    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.uzak, self.depo = kok / "uzak", kok / "depo"
        self.cl, self.ev = kok / "claude", kok / "ev"
        self.uzak.mkdir()
        self.cl.mkdir()
        self.ev.mkdir()
        _git(self.uzak, "init", "-q", "-b", "main")
        _commit(self.uzak, "kur_kullanici.py", KUR)
        _commit(self.uzak, "eklenti/yh-harita/package.json", '{"name": "yh-harita", "publisher": "yh", "version": "0.1.0"}')
        subprocess.run(["git", "clone", "-q", str(self.uzak), str(self.depo)], check=True, capture_output=True)
        # Klonun kendi kimliği: GitHub koşucusunda genel git kimliği yok, kodun attığı birleştirme commit'i düşüyordu.
        _git(self.depo, "config", "user.name", "t")
        _git(self.depo, "config", "user.email", "t@example.invalid")
        self.cagrilar: list[list[str]] = []

    def _calis(self, argv: list[str]) -> int:
        self.cagrilar.append(argv)
        return 0

    def _guncelle(self) -> list[dict[str, str]]:
        return surum.guncelle(self.depo, self.cl, self.ev, self._calis, "code")


@unittest.skipIf(shutil.which("git") is None, "git yok")
class GuncelleTesti(DepoKurulumu):
    def test_ceker_kurulu_olmayani_kurmaz(self) -> None:
        _commit(self.uzak, "yeni.txt", "a")
        adimlar = self._guncelle()
        self.assertEqual([a["durum"] for a in adimlar], ["tamam", "atlandi", "atlandi"])
        self.assertIn("→", adimlar[0]["ayrinti"])
        self.assertTrue((self.depo / "yeni.txt").is_file())
        self.assertFalse((self.cl / "cagri.txt").exists())
        self.assertEqual(self.cagrilar, [])

    def test_kurulu_skill_ve_eski_panel_yenilenir(self) -> None:
        (self.cl / "commands").mkdir()
        (self.cl / "commands" / "yh.md").write_text("x", encoding="utf-8")
        panel = self.ev / ".vscode" / "extensions" / "yh.yh-harita-0.1.0"
        panel.mkdir(parents=True)
        (panel / "kaynak.json").write_text(json.dumps({"ozet": "eski"}), encoding="utf-8")
        adimlar = self._guncelle()
        self.assertEqual([a["durum"] for a in adimlar], ["tamam", "tamam", "tamam"], adimlar)
        self.assertEqual(adimlar[0]["ayrinti"], "zaten güncel")
        self.assertIn("1 dosya değişti", adimlar[1]["ayrinti"])
        self.assertIn("--guncelle", (self.cl / "cagri.txt").read_text(encoding="utf-8"))
        self.assertEqual(self.cagrilar[0][:2], ["code", "--install-extension"])

    def test_panel_kurulamazsa_hata(self) -> None:
        panel = self.ev / ".vscode" / "extensions" / "yh.yh-harita-0.1.0"
        panel.mkdir(parents=True)
        adimlar = surum.guncelle(self.depo, self.cl, self.ev, lambda _: 1, "code")
        self.assertEqual(adimlar[-1]["durum"], "hata")

    def test_kirli_agac_durur(self) -> None:
        _commit(self.uzak, "yeni.txt", "a")
        (self.depo / "kur_kullanici.py").write_text("# yerel\n", encoding="utf-8")
        adimlar = self._guncelle()
        self.assertEqual([a["durum"] for a in adimlar], ["durdu"])
        self.assertIn("yerel değişiklik", adimlar[0]["ayrinti"])
        self.assertFalse((self.depo / "yeni.txt").exists())
        self.assertEqual((self.depo / "kur_kullanici.py").read_text(encoding="utf-8"), "# yerel\n")

    def test_not_klasoru_degisikligi_durdurmaz(self) -> None:
        """MOT-HRT-55: yh'nin ürettiği görünüm (SIMDI.md) ya da koşunun not düzenlemesi çekmeyi durdurmaz; yerel hâl kalır."""
        _commit(self.uzak, "yol-haritasi/SIMDI.md", "uzak\n")
        subprocess.run(["git", "-C", str(self.depo), "pull", "-q"], check=True, capture_output=True)
        _commit(self.uzak, "yeni.txt", "a")
        (self.depo / "yol-haritasi" / "SIMDI.md").write_text("yerel\n", encoding="utf-8")
        adimlar = self._guncelle()
        self.assertEqual(adimlar[0]["durum"], "tamam", adimlar)
        self.assertTrue((self.depo / "yeni.txt").is_file())
        self.assertEqual((self.depo / "yol-haritasi" / "SIMDI.md").read_text(encoding="utf-8"), "yerel\n")

    def test_ayrik_dal_durur(self) -> None:
        _commit(self.uzak, "uzak.txt", "a")
        _commit(self.depo, "yerel.txt", "b")
        once = _git(self.depo, "rev-parse", "HEAD")
        adimlar = self._guncelle()
        self.assertEqual([a["durum"] for a in adimlar], ["durdu"])
        self.assertIn("ayrık dal: önde 1 · geride 1", adimlar[0]["ayrinti"])
        self.assertEqual(_git(self.depo, "rev-parse", "HEAD"), once)

    def test_izlenmeyen_is_dali_ana_dali_birlestirir(self) -> None:
        """Ekip üyesi `yh/laptop/...` dalında: `pull` "set-upstream-to" der; origin/main bu dala birleşir (2026-12-08)."""
        _git(self.depo, "checkout", "-q", "-b", "yh/laptop/x")
        _commit(self.depo, "yerel.txt", "b")
        _commit(self.uzak, "uzak.txt", "a")
        adimlar = self._guncelle()
        self.assertEqual(adimlar[0]["durum"], "tamam", adimlar)
        self.assertIn("bu dala birleşti", adimlar[0]["ayrinti"])
        self.assertTrue((self.depo / "uzak.txt").is_file())
        self.assertTrue((self.depo / "yerel.txt").is_file())
        self.assertIn("zaten güncel", self._guncelle()[0]["ayrinti"])

    def test_metin_ve_cikis_kodu(self) -> None:
        _commit(self.uzak, "uzakta.txt", "a")  # depo eski: commit / çekme yolu
        (self.depo / "kur_kullanici.py").write_text("# yerel\n", encoding="utf-8")
        metin, kod = surum.guncelle_komutu(self.depo)
        self.assertEqual(kod, 1)
        self.assertIn("depo: durdu", metin)
        self.assertIn("güncelleme durdu", metin)


@unittest.skipIf(shutil.which("git") is None, "git yok")
class GuncelleCommitTesti(DepoKurulumu):
    """Güncelle = yerel değişikliklerle birlikte son hâl: yh projesinde commit'lenmemiş kod önce madde başına
    commit'lenir (`yh commit uygula --sahipsiz`), sonra çekilir ve push edilir; yürüyen işçinin yarım dosyası beklenir."""

    def setUp(self) -> None:
        super().setUp()
        _commit(self.uzak, ".yolharitasi.toml", "[proje]\n")
        _git(self.uzak, "config", "receive.denyCurrentBranch", "updateInstead")  # push sınanabilsin
        subprocess.run(["git", "-C", str(self.depo), "pull", "-q"], check=True, capture_output=True)
        self.commit_cagri: list[list[str]] = []
        gercek = surum._kos

        def kos(argv: list[str], cwd: Path) -> tuple[int, str]:
            if "commit" in argv and "uygula" in argv:  # `yh commit uygula` taklidi: değişeni tek commit'te kaydeder
                self.commit_cagri.append(argv)
                if getattr(self, "commit_bozuk", False):
                    return 1, "YhHata: commit olmadı"
                _git(cwd, "commit", "-q", "-am", "yh: A-1 iş")
                return 0, "Commit edildi: 1 commit.\n- A-1 iş: abc1234, 1 dosya\nPush yapılmadı."
            return gercek(argv, cwd)

        yama = mock.patch.object(surum, "_kos", side_effect=kos)
        yama.start()
        self.addCleanup(yama.stop)

    def _canli(self, veri: dict) -> None:
        d = self.depo / "yol-haritasi" / "_durum"
        d.mkdir(parents=True, exist_ok=True)
        (d / "kos_canli.json").write_text(json.dumps({"guncelleme": __import__("time").time(), **veri}), encoding="utf-8")

    def test_kirli_kod_commitlenir_cekilir_push_edilir(self) -> None:
        _commit(self.uzak, "yeni.txt", "a")
        (self.depo / "kur_kullanici.py").write_text(KUR + "# yerel\n", encoding="utf-8")
        adimlar = self._guncelle()
        self.assertEqual([a["ad"] for a in adimlar[:3]], ["commit", "depo", "push"], adimlar)
        self.assertEqual([a["durum"] for a in adimlar[:3]], ["tamam", "tamam", "tamam"], adimlar)
        self.assertIn("--sahipsiz", self.commit_cagri[0])
        self.assertIn("A-1 iş", adimlar[0]["ayrinti"])
        self.assertTrue((self.depo / "yeni.txt").is_file())  # ayrık dal olmadı: commit sonrası birleşti
        self.assertEqual(_git(self.depo, "status", "--porcelain", "--untracked-files=no"), "")
        self.assertEqual(_git(self.depo, "rev-parse", "HEAD"), _git(self.uzak, "rev-parse", "HEAD"))  # push gitti

    def test_temizse_commit_adimi_yok(self) -> None:
        adimlar = self._guncelle()
        self.assertEqual(adimlar[0]["ad"], "depo")
        self.assertEqual(self.commit_cagri, [])

    def test_isci_yururken_yarim_is_commitlenmez(self) -> None:
        _commit(self.uzak, "uzakta.txt", "a")  # depo eski: commit / çekme yolu
        (self.depo / "kur_kullanici.py").write_text("# yarım\n", encoding="utf-8")
        for veri in ({"madde": {"kod": "A-1", "id": "a-1"}}, {"yuvalar": {"1": {"kod": "B-2", "makine": "yerel"}}}):
            self._canli(veri)
            adimlar = self._guncelle()
            self.assertEqual([(a["ad"], a["durum"]) for a in adimlar], [("commit", "durdu")])
            self.assertIn("yürüyor", adimlar[0]["ayrinti"])
        self.assertEqual(self.commit_cagri, [])
        self.assertEqual((self.depo / "kur_kullanici.py").read_text(encoding="utf-8"), "# yarım\n")

    def test_kapanan_is_ve_laptop_yuvasi_engel_degil(self) -> None:
        (self.depo / "kur_kullanici.py").write_text(KUR + "# yerel\n", encoding="utf-8")
        self._canli({"madde": {"kod": "A-1", "kapandi": True}, "yuvalar": {"2": {"kod": "C-3", "makine": "laptop"}}})
        self.assertEqual(self._guncelle()[0]["durum"], "tamam")

    def test_otomatik_guncelleme_commit_atmaz(self) -> None:
        _commit(self.uzak, "uzakta.txt", "a")  # depo eski: commit / çekme yolu
        (self.depo / "kur_kullanici.py").write_text("# yerel\n", encoding="utf-8")
        with mock.patch.dict("os.environ", {surum.OTO_ORTAM: "1"}):
            adimlar = self._guncelle()
        self.assertEqual([(a["ad"], a["durum"]) for a in adimlar], [("commit", "durdu")])
        self.assertIn("Güncelle'ye bas", adimlar[0]["ayrinti"])
        self.assertEqual(self.commit_cagri, [])

    def test_commit_olmazsa_durur(self) -> None:
        _commit(self.uzak, "uzakta.txt", "a")  # depo eski: commit / çekme yolu
        self.commit_bozuk = True
        (self.depo / "kur_kullanici.py").write_text("# yerel\n", encoding="utf-8")
        adimlar = self._guncelle()
        self.assertEqual([(a["ad"], a["durum"]) for a in adimlar], [("commit", "durdu")])
        self.assertIn("commit olmadı", adimlar[0]["ayrinti"])
        metin, kod = surum.guncelle_komutu(self.depo)
        self.assertEqual(kod, 1)
        self.assertIn("güncelleme durdu", metin)


class CliTesti(unittest.TestCase):
    def test_proje_gerekmez(self) -> None:
        cikti = io.StringIO()
        sahte = mock.patch.object(surum, "guncelle_komutu", return_value=("depo: tamam", 0))
        with tempfile.TemporaryDirectory() as t, sahte, contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.calistir(["--kok", t, "guncelle"]), 0)
        self.assertIn("depo: tamam", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
