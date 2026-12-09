"""kur.py: repodan tek komut kurulum (YAY-HER-1a). Ağ yok: kaynak yerel git klonu, ev klasörü geçici."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from yolharitasi import cli
from yolharitasi.ayar import yukle

KOK = Path(__file__).resolve().parent.parent
KUR = KOK / "kur.py"


def _sil(yol: Path) -> None:
    """Geçici klasörü tamamen siler. git nesne dosyaları salt okunur yazılır; Windows'ta rmtree(ignore_errors=True)
    onları sessizce bırakır ve her koşuda ~50 MB TEMP'te birikir (12.884 klasör / ~140 GB bulundu, 2026-12-04)."""

    def yazilabilir_yap(islev, p, _hata) -> None:  # type: ignore[no-untyped-def]
        os.chmod(p, 0o700)
        islev(p)

    if sys.version_info >= (3, 12):
        shutil.rmtree(yol, onexc=yazilabilir_yap)
    else:
        shutil.rmtree(yol, onerror=yazilabilir_yap)


def _git(*arg: str, cwd: Path) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *arg], cwd=cwd, check=True, capture_output=True
    )


class KaydolAkisiTesti(unittest.TestCase):
    """EKO-CKR-7b: yh-kur skill'indeki kayıt adımları uçtan uca; projeye hiçbir komut dosya yazmaz."""

    def test_skill_adimlari_projeye_yazmaz(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            ana = Path(t).resolve()
            depo, proje = ana / "depo", ana / "uygulama"
            h = depo / "projeler" / "uygulama"
            h.mkdir(parents=True)
            proje.mkdir()
            (proje / "main.py").write_text("x = 1\n", encoding="utf-8")
            (depo / ".yolharitasi.toml").write_text('[proje]\nad = "depo"\nkod = "D"\n', encoding="utf-8")

            def yh(*arg: str) -> None:
                with contextlib.redirect_stdout(io.StringIO()) as cikti:
                    self.assertEqual(cli.main(list(arg)), 0, cikti.getvalue())

            yh("--kok", str(h), "init", "--ad", "uygulama", "--sablon", "yazilim")
            ayar_dosyasi = h / ".yolharitasi.toml"
            metin = ayar_dosyasi.read_text(encoding="utf-8")
            self.assertIn("[proje]\n", metin)
            ayar_dosyasi.write_text(
                metin.replace("[proje]\n", '[proje]\nkod_dizini = "../../../uygulama"\n', 1), encoding="utf-8"
            )
            yh("--kok", str(depo), "proje", "ekle", str(h), "--ad", "uygulama")
            yh("--kok", str(depo), "proje", "kaydol", str(proje), "--ad", "uygulama", "--tur", "yazilim")

            self.assertEqual(yukle(h).kod_kok, proje)
            self.assertTrue((h / "yol-haritasi" / "hafiza").is_dir())
            self.assertIn("[[motor]]", (depo / ".yolharitasi.toml").read_text(encoding="utf-8"))
            kayit = (depo / "yol-haritasi" / "eko" / "projeler.toml").read_text(encoding="utf-8")
            self.assertIn("uygulama", kayit)
            self.assertEqual([p.name for p in proje.iterdir()], ["main.py"])


@unittest.skipUnless(shutil.which("git"), "git yok")
class KurTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.ev = self.tmp / "ev"
        self.ev.mkdir()
        # PYTHONIOENCODING: çocuk çıktısı utf-8 okunur; yoksa Windows'ta cp1254 basar, stdout None olur (YAY-HER-9)
        self.env = {**os.environ, "HOME": str(self.ev), "USERPROFILE": str(self.ev), "PYTHONIOENCODING": "utf-8"}
        # kaynak: depo HEAD'inin yerel klonu + çalışan kur.py (commit'lenmemiş olabilir)
        self.kaynak = self.tmp / "kaynak"
        subprocess.run(["git", "clone", "-q", str(KOK), str(self.kaynak)], check=True, capture_output=True)
        _git("remote", "remove", "origin", cwd=self.kaynak)  # kişinin klonu gibi: kaynak = bu klon
        # Tam takım ayrık HEAD'li çalışma ağacında koşar; sürücü araya commit atınca HEAD'e denk dal kalmaz, klon dalsız
        # açılır ve `git pull --ff-only` "not on a branch" ile düşerdi (9 kez aralıklı kırık). Klon hep `main` dalında.
        _git("switch", "-q", "-C", "main", cwd=self.kaynak)
        shutil.copy2(KUR, self.kaynak / "kur.py")
        _git("add", "kur.py", cwd=self.kaynak)
        _git("commit", "-q", "--allow-empty", "-m", "kur.py", cwd=self.kaynak)

    def tearDown(self) -> None:
        _sil(self.tmp)

    def calistir(self, betik: Path, *arg: str, girdi: str | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(betik) if girdi is None else "-", *arg],
            env=self.env,
            input=girdi if girdi is not None else "",
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
        )

    def test_klondan_tek_komut_sabit_yere_kurar_ikinci_kez_bir_sey_yazmaz(self) -> None:
        hedef = self.ev / ".yol-haritasi"
        r = self.calistir(self.kaynak / "kur.py", "--hedef", str(hedef))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((hedef / ".git").is_dir() and (hedef / "yh.py").is_file(), "sabit yere klonlandı")
        komut = (self.ev / ".claude" / "commands" / "yh.md").read_text(encoding="utf-8")
        self.assertIn(f"{hedef.resolve().as_posix()}/yh.py", komut, "komut sabit kurulumu gösterir")
        self.assertNotIn(self.kaynak.as_posix(), komut, "geçici klon yolu kuruluma girmez")
        ayar = json.loads((self.ev / ".claude" / "settings.json").read_text(encoding="utf-8"))
        kancalar = [h["command"] for g in ayar["hooks"]["SessionStart"] for h in g["hooks"]]
        self.assertTrue(any(f"{hedef.resolve().as_posix()}/hooks/yh_kanca.py" in k for k in kancalar), kancalar)
        # ikinci çalıştırma (bu kez kurulum klasöründen): yerinde, yeni dosya ve çift kanca yok
        r2 = self.calistir(hedef / "kur.py")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertIn("yerinde kurulum", r2.stdout)
        self.assertNotIn("yazıldı:", r2.stdout)
        ayar2 = json.loads((self.ev / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(len(ayar2["hooks"]["SessionStart"]), len(ayar["hooks"]["SessionStart"]), "kanca çiftlenmez")

    def test_guncelle_kurulumu_kaynaktan_ceker(self) -> None:
        hedef = self.ev / ".yol-haritasi"
        self.assertEqual(self.calistir(self.kaynak / "kur.py", "--hedef", str(hedef)).returncode, 0)
        (self.kaynak / "YENI.txt").write_text("x\n", encoding="utf-8")
        _git("add", "YENI.txt", cwd=self.kaynak)
        _git("commit", "-q", "-m", "yeni", cwd=self.kaynak)
        r = self.calistir(hedef / "kur.py", "--guncelle")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((hedef / "YENI.txt").is_file(), "git pull --ff-only çekti")

    def test_dolu_ve_klon_olmayan_hedefe_dokunmaz(self) -> None:
        hedef = self.tmp / "dolu"
        hedef.mkdir()
        (hedef / "kisinin.txt").write_text("dokunma\n", encoding="utf-8")
        r = self.calistir(self.kaynak / "kur.py", "--hedef", str(hedef))
        self.assertEqual(r.returncode, 2)
        self.assertIn("dokunulmadı", r.stderr)
        self.assertEqual(sorted(p.name for p in hedef.iterdir()), ["kisinin.txt"])
        self.assertFalse((self.ev / ".claude").exists(), "hata olunca kullanıcı düzeyine bir şey yazılmaz")

    def test_stdinden_kaynaksiz_calisinca_sorar_ve_yazmaz(self) -> None:
        r = self.calistir(KUR, "--hedef", str(self.tmp / "yok"), girdi=KUR.read_text(encoding="utf-8"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("kaynak yok", r.stderr)
        self.assertFalse((self.tmp / "yok").exists())

    def test_stdinden_kaynakla_kurar(self) -> None:
        hedef = self.tmp / "yh"
        r = self.calistir(
            KUR, "--kaynak", str(self.kaynak), "--hedef", str(hedef), girdi=KUR.read_text(encoding="utf-8")
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.ev / ".claude" / "commands" / "yh.md").is_file())

    def test_kaynak_sirasi_arguman_origin_klon_yolu(self) -> None:
        import kur

        self.assertEqual(kur.kaynak_bul("u", self.kaynak), "u")
        self.assertEqual(kur.kaynak_bul(None, self.kaynak), self.kaynak.as_posix(), "origin yoksa klonun yolu")
        _git("remote", "add", "origin", "https://ornek.invalid/yh.git", cwd=self.kaynak)
        self.assertEqual(kur.kaynak_bul(None, self.kaynak), "https://ornek.invalid/yh.git")
        self.assertIsNone(kur.kaynak_bul(None, None))


if __name__ == "__main__":
    unittest.main()
