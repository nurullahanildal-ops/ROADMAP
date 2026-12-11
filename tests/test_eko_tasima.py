"""EKO-DSK-1a / 1b / 1c / 7b: taşıma manifesti, doğrulamalı kopya, bağlantı kapısı ve karantina."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from yolharitasi.eko import tasima
from yolharitasi.hata import YhHata


def _yaz(yol: Path, veri: bytes) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(veri)


def _bagla(bag: Path, asil: Path) -> None:
    """Windows'ta yetki istemeyen junction, başka yerde symlink."""
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(bag), str(asil)], capture_output=True, check=True)
    else:
        bag.symlink_to(asil, target_is_directory=True)


def _coz(bag: Path) -> None:
    if os.name == "nt":
        os.rmdir(bag)
    else:
        bag.unlink()


class _Gecici(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(gecici.cleanup)
        self.ust = Path(gecici.name).resolve()
        self.kaynak = self.ust / "proje"
        self.hedef = self.ust / "yeni" / "proje"
        _yaz(self.kaynak / "a.txt", b"bir\n")
        _yaz(self.kaynak / "alt" / "b.bin", b"\0\1\2")


class ManifestTestleri(_Gecici):
    @unittest.skipUnless(os.name == "nt", "260 karakter sınırı Windows'a özgü")
    def test_uzun_git_yolu_riski(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.kaynak)], capture_output=True, check=True)
        git = ["git", "-C", str(self.kaynak), "config", "core.longpaths"]
        subprocess.run([*git, "false"], check=True)
        ref = ".git/refs/codex/" + "r" * 40
        _yaz(self.kaynak / ref, b"x\n")
        derin = self.ust / ("h" * max(1, 260 - len(str(self.ust / "p" / ref))))

        def uzun(hedef: Path) -> list[str]:
            return [r for r in tasima.cikar(self.kaynak, hedef).riskler if "core.longpaths" in r]

        self.assertEqual(uzun(self.hedef), [])
        self.assertEqual(len(uzun(derin / "p")), 1)
        subprocess.run([*git, "true"], check=True)
        self.assertEqual(uzun(derin / "p"), [])

    def test_alanlar(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef, zaman="2026-01-01T00:00:00+00:00")
        self.assertEqual((m.proje, m.kaynak, m.hedef), ("proje", str(self.kaynak), str(self.hedef)))
        self.assertEqual((m.dosya_sayisi, m.boyut), (2, 7))
        self.assertEqual([d.yol for d in m.dosyalar], ["a.txt", "alt/b.bin"])
        self.assertEqual(m.dosyalar[0].sha256, hashlib.sha256(b"bir\n").hexdigest())
        self.assertFalse(m.git.depo)
        self.assertEqual(m.riskler, ())
        self.assertIn(m.agac_sha256, " ".join(m.geri_alma))
        self.assertFalse(self.hedef.exists())

    def test_agac_ozeti_kopyada_esit_degisiklikte_farkli(self) -> None:
        (self.kaynak / "bos").mkdir()
        ilk = tasima.agac(self.kaynak)
        kopya = self.ust / "kopya"
        shutil.copytree(self.kaynak, kopya)
        self.assertEqual(tasima.agac(kopya).sha256, ilk.sha256)
        (kopya / "bos").rmdir()
        self.assertNotEqual(tasima.agac(kopya).sha256, ilk.sha256)
        _yaz(self.kaynak / "a.txt", b"iki\n")
        self.assertNotEqual(tasima.agac(self.kaynak).sha256, ilk.sha256)

    def test_r104_satirlari(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef, zaman="z")
        eski, yeni, sha, boyut, zaman = m.tasima_satirlari()[0]
        self.assertEqual((Path(eski), Path(yeni)), (self.kaynak / "a.txt", self.hedef / "a.txt"))
        self.assertEqual((sha, boyut, zaman), (m.dosyalar[0].sha256, 4, "z"))

    def test_mutlak_yol_referanslari(self) -> None:
        duz = str(self.kaynak)
        egik = self.kaynak.as_posix()
        json_hali = duz.replace("\\", "\\\\")
        _yaz(self.kaynak / "ayar.txt", f"yok\nyol={duz}\n{egik}/x\n\"{json_hali}\"\n{duz}-eski\n".encode())
        _yaz(self.kaynak / "node_modules" / "m.js", duz.encode())
        disari = self.ust / "settings.json"
        _yaz(disari, f"{egik}\n".encode())
        m = tasima.cikar(self.kaynak, self.hedef, ek=[disari, self.ust / "olmayan"])
        self.assertEqual(
            [(r.dosya, r.satir) for r in m.referanslar],
            [("ayar.txt", 2), ("ayar.txt", 3), ("ayar.txt", 4), (str(disari), 1)],
        )
        self.assertTrue(any("4 mutlak yol referansı" in r for r in m.riskler))

    def test_surum_kapisi_riski(self) -> None:
        def riskli() -> bool:
            return any("sürüm kapısı izi" in r for r in tasima.cikar(self.kaynak, self.hedef).riskler)

        _yaz(self.kaynak / "node_modules" / "m.py", b"config_digest = 1\n")
        _yaz(self.kaynak / "not.txt", b"release gate\n")
        self.assertFalse(riskli())
        _yaz(self.kaynak / "ops.py", b"x = 'release gate unevaluated'\n")
        self.assertTrue(riskli())

    def test_dolu_hedef_risk(self) -> None:
        _yaz(self.hedef / "var.txt", b"x")
        self.assertIn("hedef boş değil", tasima.cikar(self.kaynak, self.hedef).riskler)

    def test_gecersiz_yollar(self) -> None:
        for kaynak, hedef in (
            (self.ust / "yok", self.hedef),
            (self.kaynak, self.kaynak),
            (self.kaynak, self.kaynak / "ic"),
            (self.kaynak, self.ust),
        ):
            with self.subTest(hedef=hedef), self.assertRaises(YhHata):
                tasima.cikar(kaynak, hedef)

    def test_baglanti_izlenmez(self) -> None:
        disari = self.ust / "disari"
        _yaz(disari / "gizli.txt", b"x")
        bag = self.kaynak / "bag"
        _bagla(bag, disari)
        self.addCleanup(_coz, bag)
        m = tasima.cikar(self.kaynak, self.hedef)
        self.assertEqual(m.baglantilar, ("bag",))
        self.assertEqual(m.dosya_sayisi, 2)
        self.assertTrue(any("bağlantı" in r for r in m.riskler))
        with self.assertRaises(YhHata):
            tasima.cikar(bag, self.hedef)

    def test_yaz_oku(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        yol = self.ust / "kayit" / "m.json"
        tasima.yaz(m, yol)
        self.assertEqual(tasima.oku(yol), m)
        self.assertNotIn(b"\r", yol.read_bytes())
        with self.assertRaises(YhHata):
            tasima.yaz(m, yol)
        with self.assertRaises(YhHata):
            tasima.yaz(m, self.kaynak / "m.json")

    def test_bozuk_manifest(self) -> None:
        for veri in (b"{", b"[]", b'{"bicim": 99}', b'{"bicim": 1}'):
            yol = self.ust / "m.json"
            _yaz(yol, veri)
            with self.subTest(veri=veri), self.assertRaises(YhHata):
                tasima.oku(yol)


class KopyaTestleri(_Gecici):
    def setUp(self) -> None:
        super().setUp()
        self.yedek = self.ust / "yedek" / "proje"

    def test_yedek_ve_hedef_esit_kaynak_durur(self) -> None:
        (self.kaynak / "bos").mkdir()
        _yaz(self.kaynak / "ayar.txt", f"yol={self.kaynak}\n".encode())
        os.utime(self.kaynak / "a.txt", (1_000_000_000, 1_000_000_000))
        disari = self.ust / "settings.json"
        _yaz(disari, f"{self.kaynak.as_posix()}\n".encode())
        m = tasima.cikar(self.kaynak, self.hedef, ek=[disari])
        k = tasima.kopyala(m, self.yedek)
        for kok in (self.kaynak, self.hedef, self.yedek):
            self.assertEqual(tasima.agac(kok).sha256, m.agac_sha256)
        self.assertEqual(int((self.hedef / "a.txt").stat().st_mtime), 1_000_000_000)
        self.assertEqual(
            k.yol_onerileri,
            (
                f"{self.hedef / 'ayar.txt'}:1: {self.kaynak} yerine {self.hedef}",
                f"{disari}:1: {self.kaynak} yerine {self.hedef}",
            ),
        )
        self.assertEqual(k.geri_alma, m.geri_alma)
        self.assertEqual((self.hedef / "ayar.txt").read_bytes(), (self.kaynak / "ayar.txt").read_bytes())

    def test_uzun_yol(self) -> None:
        goreli = "/".join(["k" * 60] * 5) + "/u.txt"
        uzun = Path(tasima._uzun(self.kaynak / goreli))
        _yaz(uzun, b"uzun")
        self.addCleanup(lambda: [shutil.rmtree(tasima._uzun(p), ignore_errors=True) for p in self.ust.iterdir()])
        m = tasima.cikar(self.kaynak, self.hedef)
        tasima.kopyala(m, self.yedek)
        self.assertIn(goreli, [d.yol for d in tasima.agac(self.hedef).dosyalar])

    def test_manifestten_sonra_degisen_kaynak_kopyalanmaz(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        _yaz(self.kaynak / "a.txt", b"iki\n")
        with self.assertRaisesRegex(YhHata, "farklı: a.txt"):
            tasima.kopyala(m, self.yedek)
        self.assertFalse(self.hedef.exists())
        self.assertFalse(self.yedek.exists())

    def test_dolu_hedef_ya_da_yedek_ezilmez(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        for dolu in (self.hedef, self.yedek):
            _yaz(dolu / "var.txt", b"x")
            with self.subTest(dolu=dolu), self.assertRaisesRegex(YhHata, "boş değil"):
                tasima.kopyala(m, self.yedek)
            self.assertEqual([p.name for p in dolu.iterdir()], ["var.txt"])
            shutil.rmtree(dolu)

    def test_ic_ice_yedek(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        for yedek in (self.kaynak / "y", self.hedef, self.hedef / "y", self.ust):
            with self.subTest(yedek=yedek), self.assertRaisesRegex(YhHata, "iç içe"):
                tasima.kopyala(m, yedek)

    def test_bozuk_kopya_yakalanir(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        asil = tasima._robocopy

        def bozan(kaynak: Path, hedef: Path) -> None:
            asil(kaynak, hedef)
            if hedef == self.hedef:
                _yaz(hedef / "a.txt", b"boz\n")

        with mock.patch.object(tasima, "_robocopy", bozan), self.assertRaisesRegex(YhHata, "hedef manifestle"):
            tasima.kopyala(m, self.yedek)
        self.assertEqual(tasima.agac(self.kaynak).sha256, m.agac_sha256)

    def test_baglantili_manifest_kopyalanmaz(self) -> None:
        m = replace(tasima.cikar(self.kaynak, self.hedef), baglantilar=("bag",))
        with self.assertRaisesRegex(YhHata, "bağlantı"):
            tasima.kopyala(m, self.yedek)
        self.assertFalse(self.yedek.exists())


class BaglantiKapisiTestleri(_Gecici):
    def setUp(self) -> None:
        super().setUp()
        self.yedek = self.ust / "yedek" / "proje"
        self.disari = self.ust / "disari"
        _yaz(self.disari / "gizli.txt", b"x")

    def _bag(self, bag: Path, asil: Path) -> None:
        bag.parent.mkdir(parents=True, exist_ok=True)
        _bagla(bag, asil)
        self.addCleanup(_coz, bag)

    def _durur(self, m: tasima.Manifest, bag: Path) -> tasima.BaglantiBulundu:
        with self.assertRaises(tasima.BaglantiBulundu) as c:
            tasima.kopyala(m, self.yedek)
        self.assertEqual([y for y, _ in c.exception.baglantilar], [str(bag)])
        self.assertEqual([p.name for p in self.disari.iterdir()], ["gizli.txt"])
        return c.exception

    def test_manifestteki_baglanti_durdurur_ve_sorar(self) -> None:
        bag = self.kaynak / "alt" / "bag"
        self._bag(bag, self.disari)
        e = self._durur(tasima.cikar(self.kaynak, self.hedef), bag)
        self.assertEqual(Path(e.baglantilar[0][1]), self.disari)
        self.assertIn(str(bag), e.soru)
        self.assertTrue(e.soru.endswith("?"))
        self.assertFalse(self.yedek.exists())
        self.assertFalse(self.hedef.exists())

    def test_manifestten_sonra_eklenen_baglanti(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        self._bag(self.kaynak / "bag", self.disari)
        self._durur(m, self.kaynak / "bag")
        self.assertFalse(self.yedek.exists())
        self.assertFalse(self.hedef.exists())

    def test_hedefin_ust_klasoru_baglanti(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        self._bag(self.hedef.parent, self.disari)
        self._durur(m, self.hedef.parent)
        self.assertFalse(self.yedek.exists())

    def test_yedek_baglanti(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        bos = self.ust / "bos"
        bos.mkdir()
        self._bag(self.yedek, bos)
        self._durur(m, self.yedek)
        self.assertEqual(list(bos.iterdir()), [])
        self.assertFalse(self.hedef.exists())

    def _onayli_kur(self) -> tuple[Path, Path]:
        _yaz(self.kaynak / "skills" / "x" / "s.md", b"s\n")
        ic, dis = self.kaynak / ".claude" / "x", self.kaynak / "cache"
        self._bag(ic, self.kaynak / "skills" / "x")
        self._bag(dis, self.disari)
        return ic, dis

    def test_onayli_baglanti_yeniden_kurulur(self) -> None:
        self._onayli_kur()
        m = tasima.cikar(self.kaynak, self.hedef)
        self.assertEqual(m.baglantilar, (".claude/x", "cache"))
        k = tasima.kopyala(m, self.yedek, baglanti_onayi=True)
        for kok in (self.hedef, self.yedek):
            for y in m.baglantilar:
                self.addCleanup(_coz, kok / y)
            self.assertEqual(Path(tasima._nereye(kok / ".claude" / "x")), kok / "skills" / "x")
            self.assertEqual(Path(tasima._nereye(kok / "cache")), self.disari)
            self.assertEqual((kok / ".claude" / "x" / "s.md").read_bytes(), b"s\n")
        self.assertEqual(dict(k.baglantilar), {".claude/x": str(self.hedef / "skills" / "x"), "cache": str(self.disari)})
        self.assertEqual(Path(tasima._nereye(self.kaynak / ".claude" / "x")), self.kaynak / "skills" / "x")
        self.assertEqual(tasima.agac(self.kaynak).sha256, m.agac_sha256)
        self.assertEqual([p.name for p in self.disari.iterdir()], ["gizli.txt"])

    def test_onayli_baglantili_kaynak_karantinaya_gider_ve_geri_gelir(self) -> None:
        ic, dis = self._onayli_kur()
        m = tasima.cikar(self.kaynak, self.hedef)
        tasima.kopyala(m, self.yedek, baglanti_onayi=True)
        for kok in (self.hedef, self.yedek):
            for y in m.baglantilar:
                self.addCleanup(_coz, kok / y)
        with self.assertRaises(tasima.BaglantiBulundu):
            tasima.karantinaya_al(m, self.hedef, self.ust / "karantina")
        k = tasima.karantinaya_al(m, self.hedef, self.ust / "karantina", baglanti_onayi=True)
        self.assertFalse(self.kaynak.exists())
        self.assertEqual(tasima.agac(Path(k.yer)).baglantilar, m.baglantilar)
        tasima.karantinadan_geri_al(m, k, baglanti_onayi=True)
        self.assertEqual(Path(tasima._nereye(ic)), self.kaynak / "skills" / "x")
        self.assertEqual(Path(tasima._nereye(dis)), self.disari)
        self.assertEqual(tasima.agac(self.kaynak).sha256, m.agac_sha256)

    def test_hedefte_bilerek_degisen_dosya_karantinayi_durdurmaz(self) -> None:
        m = tasima.cikar(self.kaynak, self.hedef)
        tasima.kopyala(m, self.yedek)
        _yaz(self.hedef / "a.txt", b"yol duzeltildi\n")
        with self.assertRaisesRegex(YhHata, "hedef kopya manifestle"):
            tasima.karantinaya_al(m, self.hedef, self.ust / "karantina")
        _yaz(self.hedef / "fazla.txt", b"x")
        with self.assertRaisesRegex(YhHata, "fazla"):
            tasima.karantinaya_al(m, self.hedef, self.ust / "karantina", hedefte_degisen=["a.txt"])
        (self.hedef / "fazla.txt").unlink()
        k = tasima.karantinaya_al(m, self.hedef, self.ust / "karantina", hedefte_degisen=["a.txt"])
        self.assertFalse(self.kaynak.exists())
        self.assertEqual(tasima.agac(Path(k.yer)).sha256, m.agac_sha256)

    def test_onay_yalniz_manifestteki_baglantiyi_serbest_birakir(self) -> None:
        self._onayli_kur()
        m = tasima.cikar(self.kaynak, self.hedef)
        self._bag(self.kaynak / "yeni", self.disari)
        with self.assertRaises(tasima.BaglantiBulundu):
            tasima.kopyala(m, self.yedek, baglanti_onayi=True)
        self.assertFalse(self.hedef.exists())

    def test_kaynak_baglanti(self) -> None:
        bag = self.ust / "kisayol"
        self._bag(bag, self.kaynak)
        with self.assertRaises(tasima.BaglantiBulundu):
            tasima.cikar(bag, self.hedef)


@unittest.skipIf(shutil.which("git") is None, "git yok")
class GitDurumuTestleri(_Gecici):
    def _git(self, *argv: str) -> None:
        kimlik = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(self.kaynak), *kimlik, *argv], capture_output=True, check=True)

    def test_temiz_itilmemis_ve_degisen(self) -> None:
        self._git("init", "-q")
        self.assertEqual(tasima.git_durumu(self.kaynak).itilmemis, 0)
        self._git("add", "-A")
        self._git("commit", "-qm", "ilk")
        g = tasima.git_durumu(self.kaynak)
        self.assertEqual((g.depo, g.temiz, g.itilmemis, g.uzak), (True, True, 1, False))
        self.assertEqual(len(g.head), 40)
        _yaz(self.kaynak / "yeni.txt", b"x")
        m = tasima.cikar(self.kaynak, self.hedef)
        self.assertEqual((m.git.temiz, m.git.degisen), (False, 1))
        self.assertIn("1 commit'lenmemiş değişiklik", m.riskler)
        self.assertIn("1 itilmemiş commit (uzak depo yok)", m.riskler)
        self.assertTrue(any(d.yol.startswith(".git/") for d in m.dosyalar))

    def test_manifest_kaynagi_degistirmez(self) -> None:
        self._git("init", "-q")
        self._git("add", "-A")
        self._git("commit", "-qm", "ilk")
        os.utime(self.kaynak / "a.txt", (1, 1))  # `status` dizini tazelemek istesin
        once = tasima.agac(self.kaynak).sha256
        self.assertEqual(tasima.cikar(self.kaynak, self.hedef).agac_sha256, once)
        self.assertEqual(tasima.agac(self.kaynak).sha256, once)

    def test_ust_klasorun_deposu_sayilmaz(self) -> None:
        self._git("init", "-q")
        self.assertFalse(tasima.git_durumu(self.kaynak / "alt").depo)



class KarantinaTestleri(_Gecici):
    def setUp(self) -> None:
        super().setUp()
        self.yedek = self.ust / "yedek"
        self.kar = self.ust / "karantina"
        self.m = tasima.cikar(self.kaynak, self.hedef, zaman="2026-01-02T03:04:05+00:00")
        tasima.kopyala(self.m, self.yedek)

    def test_tasir_ve_siler_degil(self) -> None:
        k = tasima.karantinaya_al(self.m, self.hedef, self.kar)
        self.assertFalse(self.kaynak.exists())
        self.assertEqual(Path(k.yer), self.kar / "proje-20260102030405")
        self.assertEqual(tasima.agac(Path(k.yer)).sha256, self.m.agac_sha256)
        self.assertEqual(k.agac_sha256, self.m.agac_sha256)
        self.assertIn("kişi onayıyla", k.geri_alma[1])
        self.assertTrue((self.hedef / "a.txt").exists())

    def test_geri_al(self) -> None:
        k = tasima.karantinaya_al(self.m, self.hedef, self.kar)
        tasima.karantinadan_geri_al(self.m, k)
        self.assertFalse(Path(k.yer).exists())
        self.assertEqual(tasima.agac(self.kaynak).sha256, self.m.agac_sha256)

    def test_kopya_yok_ya_da_bozuksa_dokunmaz(self) -> None:
        _yaz(self.hedef / "a.txt", b"bozuk")
        with self.assertRaisesRegex(YhHata, "hedef kopya manifestle uyuşmuyor"):
            tasima.karantinaya_al(self.m, self.hedef, self.kar)
        shutil.rmtree(self.hedef)
        with self.assertRaises(YhHata):
            tasima.karantinaya_al(self.m, self.hedef, self.kar)
        self.assertEqual(tasima.agac(self.kaynak).sha256, self.m.agac_sha256)
        self.assertFalse(self.kar.exists())

    def test_degisen_kaynak_alinmaz(self) -> None:
        _yaz(self.kaynak / "a.txt", b"iki\n")
        with self.assertRaisesRegex(YhHata, "kaynak manifestle uyuşmuyor"):
            tasima.karantinaya_al(self.m, self.hedef, self.kar)
        self.assertTrue((self.kaynak / "a.txt").exists())

    def test_ic_ice_ve_dolu_yer(self) -> None:
        for kar in (self.kaynak / "k", self.ust):
            with self.subTest(kar=kar), self.assertRaisesRegex(YhHata, "iç içe"):
                tasima.karantinaya_al(self.m, self.hedef, kar)
        _yaz(self.kar / "proje-20260102030405" / "x", b"x")
        with self.assertRaisesRegex(YhHata, "karantina yeri dolu"):
            tasima.karantinaya_al(self.m, self.hedef, self.kar)
        self.assertTrue(self.kaynak.is_dir())

    def test_baglanti_durdurur(self) -> None:
        gercek = self.ust / "gercek"
        gercek.mkdir()
        bag = self.ust / "bag"
        _bagla(bag, gercek)
        self.addCleanup(_coz, bag)
        with self.assertRaises(tasima.BaglantiBulundu):
            tasima.karantinaya_al(self.m, self.hedef, bag / "kar")
        self.assertTrue(self.kaynak.is_dir())

    def test_geri_alma_dolu_yer_ve_degisen_klasor(self) -> None:
        k = tasima.karantinaya_al(self.m, self.hedef, self.kar)
        self.kaynak.mkdir()
        with self.assertRaisesRegex(YhHata, "eski yer dolu"):
            tasima.karantinadan_geri_al(self.m, k)
        self.kaynak.rmdir()
        _yaz(Path(k.yer) / "a.txt", b"degisti")
        with self.assertRaisesRegex(YhHata, "karantina manifestle uyuşmuyor"):
            tasima.karantinadan_geri_al(self.m, k)
        self.assertFalse(self.kaynak.exists())

    def test_klasor_izleme_tanitici_ipucu(self) -> None:
        # Ders: WinError 5, Gezgin izleme tanıtıcısı; "aynı disk" yanıltmasın.
        hata = PermissionError(13, "Erişim engellendi")
        with mock.patch("os.rename", side_effect=hata), self.assertRaisesRegex(YhHata, "Gezgin") as h:
            tasima.karantinaya_al(self.m, self.hedef, self.kar)
        self.assertNotIn("aynı diskte", str(h.exception))
        self.assertTrue(self.kaynak.is_dir())

    def test_tasima_hatasi_yhhata(self) -> None:
        with mock.patch("os.rename", side_effect=OSError("başka disk")), self.assertRaisesRegex(YhHata, "taşınamadı"):
            tasima.karantinaya_al(self.m, self.hedef, self.kar)
        self.assertTrue(self.kaynak.is_dir())


class KorumaKuraliTestleri(_Gecici):
    """Ders «Klasör taşınınca mutlak yollu korumalar boşa düşer»: yeni yolu tanımayan koruma taşımayı durdurur."""

    def setUp(self) -> None:
        super().setUp()
        self.eski = self.kaynak.as_posix()
        self.ayar = f'{{"deny": ["Edit({self.eski}/**)"]}}\n'
        _yaz(self.kaynak / ".claude" / "settings.json", self.ayar.encode())
        _yaz(self.kaynak / "tools" / "guard.mjs", f'const KOK = "{self.eski}";\n'.encode())
        self.m = tasima.cikar(self.kaynak, self.hedef, zaman="2026-01-02T03:04:05+00:00")
        tasima.kopyala(self.m, self.ust / "yedek")
        self.degisen = [".claude/settings.json", "tools/guard.mjs"]

    def _al(self) -> None:
        tasima.karantinaya_al(self.m, self.hedef, self.ust / "karantina", hedefte_degisen=self.degisen)

    def test_manifest_riski_koruma_dosyalarini_adlandirir(self) -> None:
        risk = [r for r in self.m.riskler if "koruma kuralı eski mutlak yolu" in r]
        self.assertEqual(len(risk), 1)
        self.assertIn(".claude/settings.json, tools/guard.mjs", risk[0])

    def test_yeni_yol_eklenmeden_karantina_yok(self) -> None:
        with self.assertRaisesRegex(YhHata, r"yeni yol yok .*\.claude/settings\.json, tools/guard\.mjs"):
            self._al()
        self.assertTrue(self.kaynak.is_dir())

    def test_yeni_yol_eklenince_gecer(self) -> None:
        yeni = self.hedef.as_posix()
        for ad in self.degisen:
            yol = self.hedef / ad
            metin = yol.read_text(encoding="utf-8")
            _yaz(yol, (metin + metin.replace(self.eski, yeni)).encode())
        self._al()
        self.assertFalse(self.kaynak.exists())

    def test_proje_disi_ayar_da_denetlenir(self) -> None:
        disari = self.ust / "ev" / ".claude" / "settings.json"
        _yaz(disari, self.ayar.encode())
        self.m = tasima.cikar(self.kaynak, self.hedef, zaman="2026-01-02T03:04:05+00:00", ek=[disari])
        for ad in self.degisen:
            _yaz(self.hedef / ad, b"temiz\n")
        with self.assertRaisesRegex(YhHata, "yeni yol yok"):
            self._al()
        _yaz(disari, f"{self.ayar}{self.hedef.as_posix()}\n".encode())
        self._al()


class ArtikTestleri(_Gecici):
    def setUp(self) -> None:
        super().setUp()
        self.kar = self.ust / "karantina"
        self.zaman = "2026-01-02T03:04:05+00:00"

    def test_klasor_kopyasiz_gider_ve_geri_gelir(self) -> None:
        (self.kaynak / "bos").mkdir()
        once = tasima.agac(self.kaynak).sha256
        with mock.patch.object(tasima, "_robocopy", side_effect=AssertionError("kopya yok")):
            kayit = tasima.artik_karantinaya_al(self.kaynak, self.kar, zaman=self.zaman)
        k = tasima.artik_oku(kayit)
        self.assertEqual(kayit, self.kar / "proje-20260102030405.json")
        self.assertEqual(Path(k.yer), self.kar / "proje-20260102030405" / "proje")
        self.assertEqual((k.tek_dosya, k.boyut, k.agac_sha256), (False, 7, once))
        self.assertFalse(self.kaynak.exists())
        self.assertEqual(tasima.artik_geri_al(kayit), self.kaynak)
        self.assertEqual(tasima.agac(self.kaynak).sha256, once)
        self.assertTrue(kayit.exists())

    def test_tek_dosya(self) -> None:
        dosya = self.ust / "mylog.log"
        _yaz(dosya, b"gunluk\n")
        kayit = tasima.artik_karantinaya_al(dosya, self.kar)
        k = tasima.artik_oku(kayit)
        self.assertTrue(k.tek_dosya)
        self.assertEqual(k.dosyalar[0].sha256, hashlib.sha256(b"gunluk\n").hexdigest())
        self.assertFalse(dosya.exists())
        tasima.artik_geri_al(kayit)
        self.assertEqual(dosya.read_bytes(), b"gunluk\n")

    def test_geri_alma_dolu_yer_ve_degisen_icerik(self) -> None:
        kayit = tasima.artik_karantinaya_al(self.kaynak, self.kar)
        self.kaynak.mkdir()
        with self.assertRaisesRegex(YhHata, "eski yer dolu"):
            tasima.artik_geri_al(kayit)
        self.kaynak.rmdir()
        _yaz(Path(tasima.artik_oku(kayit).yer) / "a.txt", b"degisti")
        with self.assertRaisesRegex(YhHata, "karantina manifestle uyuşmuyor"):
            tasima.artik_geri_al(kayit)
        self.assertFalse(self.kaynak.exists())

    def test_reddedilenler(self) -> None:
        for yol, kar, ileti in (
            (self.ust / "yok", self.kar, "kaynak yok"),
            (self.kaynak, self.kaynak / "k", "iç içe"),
            (self.kaynak, self.ust, "iç içe"),
            (Path(self.ust.anchor), self.kar, "sürücü kökü"),
        ):
            with self.subTest(ileti=ileti), self.assertRaisesRegex(YhHata, ileti):
                tasima.artik_karantinaya_al(yol, kar)
        self.assertTrue((self.kaynak / "a.txt").exists())
        self.assertFalse(self.kar.exists())

    def test_tasima_hatasinda_kayit_kalmaz(self) -> None:
        with mock.patch("os.rename", side_effect=OSError("başka disk")), self.assertRaisesRegex(YhHata, "taşınamadı"):
            tasima.artik_karantinaya_al(self.kaynak, self.kar, zaman=self.zaman)
        self.assertEqual(list(self.kar.glob("*.json")), [])
        self.assertTrue(self.kaynak.is_dir())

    def test_baglanti_onaysiz_durur(self) -> None:
        disari = self.ust / "disari"
        _yaz(disari / "gizli.txt", b"x")
        bag = self.kaynak / "bag"
        _bagla(bag, disari)
        with self.assertRaises(tasima.BaglantiBulundu):
            tasima.artik_karantinaya_al(self.kaynak, self.kar)
        self.assertTrue(self.kaynak.is_dir())
        kayit = tasima.artik_karantinaya_al(self.kaynak, self.kar, baglanti_onayi=True)
        tasima.artik_geri_al(kayit)
        self.addCleanup(_coz, bag)
        self.assertEqual(Path(tasima._nereye(bag)), disari)
        self.assertEqual([p.name for p in disari.iterdir()], ["gizli.txt"])



if __name__ == "__main__":
    unittest.main()
