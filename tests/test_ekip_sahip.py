"""MOT-EKP-1a / 1b: uzak ref sahipliği — al / bırak / listele / devral, çakışma kuralı; çıplak depo + iki klon."""

from __future__ import annotations

import io
import subprocess
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, ekip, islem, sahiplik
from yolharitasi.hata import YhHata


def git(kok: Path, *argv: str) -> str:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", check=True,
        stdin=subprocess.DEVNULL,
    )
    return r.stdout.strip()


class EkipSahipTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._gecici.cleanup)
        kok = Path(self._gecici.name)
        self.uzak = kok / "uzak.git"
        git(kok, "init", "--quiet", "--bare", str(self.uzak))
        self.ana = self._klon(kok, "ana")
        self.laptop = self._klon(kok, "laptop")

    def _klon(self, kok: Path, ad: str) -> Path:
        git(kok, "clone", "--quiet", str(self.uzak), str(kok / ad))
        git(kok / ad, "config", "yh.makine", ad)
        return kok / ad

    def test_al_ref_olusturur_ve_oteki_klon_icerigi_gorur(self) -> None:
        s = ekip.al(self.ana, "MOT-EKP-1a")
        self.assertEqual(git(self.uzak, "rev-parse", "refs/yh/sahip/mot-ekp-1a"), s.sha)
        self.assertEqual(git(self.uzak, "rev-list", "--count", s.sha), "1", "kök commit")
        self.assertEqual((s.id, s.makine, s.dal), ("mot-ekp-1a", "ana", "yh/ana/mot-ekp-1a"))
        self.assertTrue(s.zaman)
        self.assertEqual(ekip.liste(self.laptop), [s])

    def test_sahipli_madde_red(self) -> None:
        ilk = ekip.al(self.ana, "mot-ekp-1a")
        for klon in (self.laptop, self.ana):
            with self.assertRaisesRegex(ekip.SahipVar, "MOT-EKP-1A zaten sahipli: makine ana"):
                ekip.al(klon, "MOT-EKP-1A")
        self.assertEqual(ekip.liste(self.ana), [ilk])

    def test_yaris_tek_kazanan(self) -> None:
        def dene(klon: Path, kimlik: str) -> ekip.Sahiplik | None:
            try:
                return ekip.al(klon, kimlik)
            except ekip.SahipVar:
                return None

        for i in range(5):
            kimlik = f"mot-yar-{i}"
            with ThreadPoolExecutor(2) as h:
                sonuc = list(h.map(dene, (self.ana, self.laptop), (kimlik, kimlik)))
            kazanan = [s for s in sonuc if s]
            self.assertEqual(len(kazanan), 1, sonuc)
            self.assertEqual(git(self.uzak, "rev-parse", ekip.ONEK + kimlik), kazanan[0].sha)

    def test_birak_siler_ve_yeniden_alinir(self) -> None:
        ekip.al(self.ana, "mot-ekp-1a")
        ekip.al(self.ana, "mot-ekp-1b", dal="yh/ozel")
        self.assertTrue(ekip.birak(self.ana, "MOT-EKP-1a"))
        self.assertEqual([(s.id, s.dal) for s in ekip.liste(self.laptop)], [("mot-ekp-1b", "yh/ozel")])
        self.assertFalse(ekip.birak(self.ana, "mot-ekp-1a"))
        self.assertEqual(ekip.al(self.laptop, "mot-ekp-1a").makine, "laptop")

    def test_baskasinin_sahipligi_yalniz_zorla_birakilir(self) -> None:
        ekip.al(self.ana, "mot-ekp-1a")
        with self.assertRaisesRegex(ekip.SahipVar, "başka makinenin: ana"):
            ekip.birak(self.laptop, "mot-ekp-1a")
        self.assertEqual(len(ekip.liste(self.ana)), 1)
        self.assertTrue(ekip.birak(self.laptop, "mot-ekp-1a", zorla=True))
        self.assertEqual(ekip.liste(self.ana), [])

    def test_bayat_olmayan_baskasinindan_devralinmaz(self) -> None:
        ilk = ekip.al(self.ana, "mot-ekp-1a")
        self.assertFalse(ekip.bayat(ilk))
        with self.assertRaisesRegex(ekip.SahipVar, "başka makinenin: ana.*bayat değil"):
            ekip.devral(self.laptop, "mot-ekp-1a")
        self.assertEqual(ekip.liste(self.ana), [ilk])
        zorla = ekip.devral(self.laptop, "mot-ekp-1a", zorla=True)
        self.assertEqual((zorla.makine, zorla.dal), ("laptop", "yh/laptop/mot-ekp-1a"))
        self.assertEqual(ekip.liste(self.ana), [zorla])

    def test_kendi_sahipligi_tazelenir_dal_korunur(self) -> None:
        ilk = ekip.al(self.ana, "mot-ekp-1a", dal="yh/ozel")
        yeni = ekip.devral(self.ana, "mot-ekp-1a")
        self.assertEqual((yeni.makine, yeni.dal), ("ana", "yh/ozel"))
        self.assertNotEqual(yeni.sha, ilk.sha)
        self.assertEqual(ekip.liste(self.laptop), [yeni])

    def test_bayat_sahiplik_devralinir(self) -> None:
        eski = '{"makine": "ana", "zaman": "2020-01-01T00:00:00+00:00", "dal": "yh/ana/mot-x"}'
        git(self.ana, "config", "user.name", "t")
        git(self.ana, "config", "user.email", "t@localhost")
        sha = git(self.ana, "commit-tree", git(self.ana, "hash-object", "-t", "tree", "-w", "--stdin"), "-m", eski)
        git(self.ana, "push", "--quiet", "origin", f"{sha}:{ekip.ONEK}mot-x")
        self.assertTrue(ekip.bayat(ekip.liste(self.laptop)[0]))
        self.assertEqual(ekip.devral(self.laptop, "MOT-X").makine, "laptop")

    def test_sahipsiz_madde_devralinmaz(self) -> None:
        with self.assertRaisesRegex(YhHata, "sahipli değil"):
            ekip.devral(self.ana, "mot-yok")

    def test_ulasilamayan_uzak_sahipli_sayilmaz(self) -> None:
        git(self.ana, "remote", "set-url", "origin", str(self.uzak) + "-yok")
        with self.assertRaises(YhHata) as c:
            ekip.al(self.ana, "mot-ekp-1a")
        self.assertNotIsInstance(c.exception, ekip.SahipVar)
        with self.assertRaises(YhHata):
            ekip.liste(self.ana)

    def _komut(self, klon: Path, *argv: str) -> tuple[int, str]:
        (klon / ".yolharitasi.toml").write_text('[proje]\nad = "p"\nkod = "P"\n', encoding="utf-8")
        cikti = io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(cikti):
            kod = cli.main(["--kok", str(klon), "ekip", "devral", *argv])
        return kod, cikti.getvalue()

    def test_komut_bayat_sahipligi_devralir(self) -> None:
        with mock.patch.object(ekip, "datetime") as d:
            d.now.return_value = datetime.fromtimestamp(time.time() - ekip.BAYAT_SN - 60)
            ekip.al(self.ana, "mot-ekp-1a")
        kod, cikti = self._komut(self.laptop, "MOT-EKP-1a")
        self.assertEqual(kod, 0, cikti)
        self.assertIn("devralındı: MOT-EKP-1A · makine laptop · dal yh/laptop/mot-ekp-1a", cikti)
        self.assertEqual([s.makine for s in ekip.liste(self.ana)], ["laptop"])

    def test_komut_taze_sahipligi_yalniz_zorla_alir(self) -> None:
        ilk = ekip.al(self.ana, "mot-ekp-1a")
        kod, cikti = self._komut(self.laptop, "mot-ekp-1a")
        self.assertNotEqual(kod, 0)
        self.assertIn("bayat değil", cikti)
        self.assertEqual(ekip.liste(self.ana), [ilk])
        kod, cikti = self._komut(self.laptop, "mot-ekp-1a", "--zorla", "--dal", "yh/ozel")
        self.assertEqual(kod, 0, cikti)
        self.assertEqual([(s.makine, s.dal) for s in ekip.liste(self.ana)], [("laptop", "yh/ozel")])

    def test_gecersiz_kimlik_red(self) -> None:
        for kotu in ("", "a/b", "../x", "a b", "*"):
            with self.assertRaisesRegex(YhHata, "geçersiz madde kimliği"):
                ekip.al(self.ana, kotu)


class MakineKimlikTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._gecici.cleanup)
        kok = Path(self._gecici.name)
        self.uzak = kok / "uzak.git"
        git(kok, "init", "--quiet", "--bare", str(self.uzak))
        self.desktop = kok / "desktop"
        git(kok, "clone", "--quiet", str(self.uzak), str(self.desktop))
        git(self.desktop, "config", "yh.makine", "desktop")
        git(self.desktop, "config", "yh.ekip", "ana")
        self.laptop = kok / "laptop"
        git(kok, "clone", "--quiet", str(self.uzak), str(self.laptop))
        git(self.laptop, "config", "yh.makine", "laptop")
        git(self.laptop, "config", "yh.ekip", "uye")

    def test_makine_adi_config_okunur(self) -> None:
        self.assertEqual(ekip.makine_adi(self.desktop), "desktop")
        self.assertEqual(ekip.makine_adi(self.laptop), "laptop")

    def test_makine_rolu_ana_uye(self) -> None:
        self.assertEqual(ekip.makine_rolu(self.desktop), "ana")
        self.assertEqual(ekip.makine_rolu(self.laptop), "uye")

    def test_makine_rolu_ayarsiz_bos(self) -> None:
        kok = Path(self._gecici.name) / "yeni"
        git(Path(self._gecici.name), "clone", "--quiet", str(self.uzak), str(kok))
        self.assertEqual(ekip.makine_rolu(kok), "")

    def test_makine_rolu_gecersiz_deger_bos(self) -> None:
        git(self.desktop, "config", "yh.ekip", "bilinmeyen")
        self.assertEqual(ekip.makine_rolu(self.desktop), "")

    def test_desktop_ana_makinedir(self) -> None:
        self.assertEqual(ekip.makine_rolu(self.desktop), "ana")
        self.assertIn(ekip.makine_rolu(self.desktop), ekip.EKIP_ROLLER)


class UzakCakismaTesti(KasaTesti):
    def uzak(self, id_: str, makine: str = "baska-makine", yas: float = 0) -> list[ekip.Sahiplik]:
        zaman = datetime.fromtimestamp(time.time() - yas).astimezone().isoformat(timespec="seconds")
        return [ekip.Sahiplik(id_, makine, zaman, "yh/d", "0" * 40)]

    def engel(self, kod: str, uzak: list[ekip.Sahiplik], **kw: bool) -> str | None:
        h = self.harita()
        return sahiplik.engel(self.ayar, h, h.madde(kod), "A", uzak=uzak, **kw)

    def test_uzakta_sahipli_madde_devral_bayragiyla_da_acilmaz(self) -> None:
        u = self.uzak("be-ses-2")
        for kw in ({}, {"devral": True}, {"cakisma_onayli": True}):
            self.assertRegex(self.engel("be-ses-2", u, **kw) or "", "BE-SES-2 başka makinede sahipli.*baska-makine")

    def test_ayni_alan_cakisir_farkli_alan_serbest(self) -> None:
        u = self.uzak("be-ses-2")
        self.assertRegex(self.engel("be-ses-3", u) or "", "BE-SES-2 ile aynı alan.*başka makinede sahipli")
        self.assertIsNone(self.engel("ui-ajn-2b", u))
        self.assertIsNone(self.engel("be-ses-3", u, cakisma_onayli=True))

    def test_bolunmus_ust_sahipligi_alt_maddeyi_ve_alani_kilitlemez(self) -> None:
        h = self.harita()
        ust = h.madde("ui-ajn-2b").ust
        assert ust is not None
        u = self.uzak(ust.id)
        for m in h.maddeler.values():
            if m.alan is ust.alan and m.yaprak:
                self.assertNotIn("başka makinede", self.engel(m.id, u) or "", m.id)
        # kardeş yaprak sahipliği kilidi sürdürür
        self.assertRegex(self.engel("ui-ajn-2a", self.uzak("ui-ajn-2b")) or "", "başka makinede")

    def test_ortak_dosya_cakisir(self) -> None:
        yeni = islem.ekle(self.ayar, "GUV-ONY", "Ses ayarını okur", alanlar={"dosyalar": "çekirdek/"})
        self.assertRegex(self.engel(yeni, self.uzak("be-ses-3")) or "", "aynı dosya")

    def test_kendi_makinesi_ve_haritada_olmayan_sayilmaz(self) -> None:
        self.assertIsNone(self.engel("be-ses-2", self.uzak("be-ses-2", ekip.makine_adi(self.ayar.kok))))
        self.assertIsNone(self.engel("be-ses-2", self.uzak("yok-yok-1")))

    def test_bayat_sahiplik_engeller_ve_devral_onerir(self) -> None:
        taze = self.engel("be-ses-2", self.uzak("be-ses-2", yas=ekip.BAYAT_SN - 60))
        self.assertNotIn("yh ekip devral", taze or "")
        bayat = self.engel("be-ses-2", self.uzak("be-ses-2", yas=ekip.BAYAT_SN + 60))
        self.assertIn("yh ekip devral be-ses-2", bayat or "")

    def test_sec_uzakta_sahipli_isi_gecer(self) -> None:
        h = self.harita()
        ilk, _ = sahiplik.sec(self.ayar, h, oturum="A")
        assert ilk is not None
        sonra, neden = sahiplik.sec(self.ayar, h, oturum="A", uzak=self.uzak(ilk.id))
        self.assertTrue(sonra is None and neden or sonra is not None and sonra.id != ilk.id)


if __name__ == "__main__":
    unittest.main()
