"""MOT-EKP-4a: ana makinede `yh ekip al` — laptopun ekip dalı listelenir, birleşik hâliyle geçici ağaçta sınanır,
kişi onayıyla ana dala birleşir; üretilen notlar yeniden yazılır, ana kök sınamada değişmez."""

from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.test_ekip_kos import EkipKurulum, git, paket_kodu
from yolharitasi import cli, ekip_kos, islem, kos
from yolharitasi.hata import YhHata


class EkipAlTesti(EkipKurulum):
    def laptop_isi(self) -> tuple[str, str]:
        k = paket_kodu(kos.sonraki(self.lap)).lower()
        (self.laptop / "laptop.txt").write_text("laptop\n", encoding="utf-8")
        islem._kutu(self.lap, k, "x")
        ekip_kos.kapat(self.lap, k, k.upper(), "laptop işi", "x")
        return k, f"yh/laptop/{k}"

    def test_liste_temiz_dal(self) -> None:
        _, dal = self.laptop_isi()
        liste = ekip_kos.dallar(self.ayar)
        self.assertEqual([(d.dal, d.cakisma) for d in liste], [(dal, [])])
        self.assertIn(f"- {dal} · 1 commit", ekip_kos.dallar_metni(liste))

    def test_sina_ana_koke_dokunmaz(self) -> None:
        _, dal = self.laptop_isi()
        once = git(self.kok, "rev-parse", "HEAD")
        gorulen: list[Path] = []

        def calistir(komut: str, dizin: Path) -> tuple[int, str]:
            gorulen.append(dizin)
            self.assertTrue((dizin / "laptop.txt").is_file())  # birleşik hâl
            self.assertTrue(git(dizin, "branch", "--show-current").startswith("yh-sina/"), "dalsız HEAD değil")
            return 0, "Ran 3 tests in 0.1s\n\nOK\n"

        with mock.patch("yolharitasi.kos._test_komutu", return_value="py -m unittest"):
            metin = ekip_kos.sina(self.ayar, dal, calistir)
        self.assertIn("test geçti · 3 test, 0 başarısız", metin)
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)
        self.assertFalse((self.kok / "laptop.txt").exists())
        self.assertFalse(gorulen[0].exists(), "geçici ağaç silindi")
        self.assertEqual(git(self.kok, "branch", "--list", "yh-sina/*"), "", "geçici dal silindi")

    def test_birlestir_ana_dala_alir_notlari_uretir(self) -> None:
        k, dal = self.laptop_isi()
        metin = ekip_kos.birlestir(self.ayar, dal)
        self.assertIn(f"ekip al: {dal} → main birleşti", metin)
        self.assertTrue((self.kok / "laptop.txt").is_file())
        self.assertEqual(self.harita().madde(k).kutu, "x")
        self.assertEqual(git(self.kok, "status", "--porcelain"), "")
        self.assertEqual(ekip_kos.dallar(self.ayar), [])

    def test_birlestir_kirli_agacta_reddeder(self) -> None:
        _, dal = self.laptop_isi()
        (self.kok / "yarim.txt").write_text("x\n", encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "çalışma ağacı temiz değil"):
            ekip_kos.birlestir(self.ayar, dal)

    def test_cli_al(self) -> None:
        _, dal = self.laptop_isi()
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "ekip", "al"]), 0)
        self.assertIn(dal, cikti.getvalue())
