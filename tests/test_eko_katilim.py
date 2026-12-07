"""Laptop katılım devir kartı şablonu (EKO-GIT-7b)."""

from __future__ import annotations

import unittest
from pathlib import Path

from yolharitasi.eko.katilim import BASLIK, KatilimDegerleri, katilim_karti

KOK = Path(__file__).resolve().parents[1]


class KatilimKartiTest(unittest.TestCase):
    def test_ilk_satir_kesin_baslik(self) -> None:
        self.assertEqual(
            katilim_karti().splitlines()[0],
            "LAPTOP KATILIMI HAZIR — İKİNCİ WINDOWS 11 BİLGİSAYARDA `/yh-kos` BAŞLAT.",
        )

    def test_gereken_icerik_var(self) -> None:
        kart = katilim_karti()
        for parca in (
            "Gitea adresi",
            "Makine adı: `laptop`",
            "Git kimliği",
            "ssh-keygen -t ed25519",
            "id_gitea_laptop",
            "Port 2222",
            "--eksikleri-kur",
            "git clone git@gitea:",
            "git config yh.makine laptop",
            "ekip kip uye",
            "kur_kullanici.py --katilim",
            "unittest discover -s tests -t .",
            "uvx ruff check .",
            "mypy motor",
            "EKO-KTL-2a",
        ):
            self.assertIn(parca, kart)

    def test_bos_degerler_yer_tutucu_kalir(self) -> None:
        kart = katilim_karti()
        self.assertIn("HostName <masaüstü LAN IP>", kart)
        self.assertIn("<Gitea kullanıcısı>/yol-haritasi.git", kart)

    def test_gercek_degerler_yerine_gecer(self) -> None:
        kart = katilim_karti(KatilimDegerleri(
            gitea_ip="192.0.2.10", kullanici="ornek", git_ad="Örnek Kişi", git_eposta="ornek@example.com",
            ilk_gorevler=("AAA-1", "AAA-2"),
        ))
        self.assertEqual(kart.splitlines()[0], BASLIK)
        self.assertIn("HostName 192.0.2.10", kart)
        self.assertIn("git@gitea:ornek/yol-haritasi.git", kart)
        self.assertIn('git config user.email "ornek@example.com"', kart)
        self.assertIn("İlk görevler: AAA-1, AAA-2.", kart)
        self.assertNotIn("<", kart)

    def test_readme_karti_anlatir(self) -> None:
        metin = (KOK / "README.md").read_text(encoding="utf-8")
        self.assertIn("motor/yolharitasi/eko/katilim.py", metin)


if __name__ == "__main__":
    unittest.main()
