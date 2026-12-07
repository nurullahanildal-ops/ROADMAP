"""Laptop katılım devir kartı şablonu (EKO-GIT-7b)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi.eko.katilim import BASLIK, KatilimDegerleri, degerler_oku, katilim_karti
from yolharitasi.hata import YhHata

KOK = Path(__file__).resolve().parents[1]


class KatilimKartiTest(unittest.TestCase):
    def test_ilk_satir_kesin_baslik(self) -> None:
        self.assertEqual(
            katilim_karti().splitlines()[0],
            "LAPTOP KATILIMI HAZIR — İKİNCİ WINDOWS 11 BİLGİSAYARDA `/yh-kos` BAŞLAT.",
        )

    def test_gereken_icerik_var(self) -> None:
        kart = katilim_karti(KatilimDegerleri(makine="laptop", ssh_port="2222", ilk_gorevler=("EKO-KTL-2a",)))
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

    def test_kisiye_ozel_sabit_yok(self) -> None:
        kart = katilim_karti()
        for parca in ("<klon klasörü>", "<yh deposunun adresi>", "<ilk görevler>", "yeniden klonlama ve taşıma"):
            self.assertIn(parca, kart)
        for parca in ("VAREZ", "github.com", "EKO-KTL"):
            self.assertNotIn(parca, kart)

    def test_degerler_ayardan_okunur(self) -> None:
        with tempfile.TemporaryDirectory() as gecici:
            kok = Path(gecici)
            self.assertEqual(degerler_oku(kok), KatilimDegerleri())
            (kok / ".yolharitasi.toml").write_text(
                "[eko]\ngitea_adres = 'http://localhost:3000'\nssh_port = 2222\nkatilim_makine = 'laptop'\n"
                "lan_ip = '192.0.2.10'\nklon_klasoru = 'D:\\Projeler\\depo'\n"
                "yh_adres = 'https://example.com/yh'\nilk_gorevler = ['AAA-1']\n", encoding="utf-8")
            self.assertEqual(degerler_oku(kok), KatilimDegerleri(
                gitea_ip="192.0.2.10", klasor=r"D:\Projeler\depo", yh_adres="https://example.com/yh",
                makine="laptop", web_port="3000", ssh_port="2222", ilk_gorevler=("AAA-1",),
            ))

    def test_bicimsiz_ayar_reddedilir(self) -> None:
        for satir in ('klon_klasoru = \'D:\\a"; calc\'', "yh_adres = 'https://x/$(calc)'",
                      "lan_ip = 'a b'", "ilk_gorevler = 'AAA-1'", "ilk_gorevler = []"):
            with self.subTest(satir), tempfile.TemporaryDirectory() as gecici:
                (Path(gecici) / ".yolharitasi.toml").write_text(f"[eko]\n{satir}\n", encoding="utf-8")
                with self.assertRaises(YhHata):
                    degerler_oku(Path(gecici))

    def test_bos_degerler_yer_tutucu_kalir(self) -> None:
        kart = katilim_karti()
        self.assertIn("HostName <masaüstü LAN IP>", kart)
        self.assertIn("<Gitea kullanıcısı>/yol-haritasi.git", kart)

    def test_gercek_degerler_yerine_gecer(self) -> None:
        kart = katilim_karti(KatilimDegerleri(
            gitea_ip="192.0.2.10", kullanici="ornek", git_ad="Örnek Kişi", git_eposta="ornek@example.com",
            ilk_gorevler=("AAA-1", "AAA-2"), makine="laptop", web_port="3000", ssh_port="2222",
            klasor=r"D:\depo", yh_adres="https://example.com/yh",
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
