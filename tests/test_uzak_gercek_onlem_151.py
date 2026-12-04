"""MOT-BAS-151 önlemi: sahte ssh testleri gerçek uzak makine hatalarını yakalamaz.

Ders: 105a-d testleri yeşildi; gerçek iki makinede sekiz hata çıktı (ssh seçimi, CLIXML, PowerShell regex, argparse,
git adresi, gizli kapı). Önlem iki parça:
1. `yh bitti` kapısı: uzak / ssh modülüne dokunan özelliğin son maddesi gerçek makine kanıtı olmadan kapanmaz.
2. CLI ayrıştırma `parse_args` ile sınanır: hiçbir alt komut argümanı üst düzey `komut` alanını ezmez (105e hatası:
   `yh uzak` argümanı `komut` adlıydı, komut adı "uzak" yerine kullanıcı komutu oluyordu).
"""

from __future__ import annotations

import argparse
import unittest

from tests.ornek import KasaTesti
from yolharitasi import cli, islem
from yolharitasi.hata import YhHata

UZAK_NOT = """---
tur: alan
kategori: "[[Backend-Çekirdek]]"
kod: BE-UZK
efor: sonnet-medium
---
# Uzak makine

- [ ] **1** Uzak yuva [id:: be-uzk-1] ^be-uzk-1
  - [ ] **1a** Sahte ssh ile yuva [id:: be-uzk-1a] ^be-uzk-1a
    - dosyalar:: motor/yolharitasi/uzak_yuva.py
  - [ ] **1b** Uçtan uca deneme [id:: be-uzk-1b] ^be-uzk-1b
    - dosyalar:: motor/yolharitasi/uzak_ssh.py, tests/test_x.py
- [ ] **2** Uzaksız iş [id:: be-uzk-2] ^be-uzk-2
  - dosyalar:: motor/yolharitasi/cli.py
"""


class UzakKapisi(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz("alanlar/Backend-Çekirdek/Uzak makine.md", UZAK_NOT)

    def test_ara_madde_sahte_testle_kapanir(self) -> None:
        islem.bitti(self.ayar, "be-uzk-1a", "test 3/3")
        self.assertIn("[x] **1a**", self.not_metni("alanlar/Backend-Çekirdek/Uzak makine.md"))

    def test_son_madde_yalniz_testle_kapanmaz(self) -> None:
        islem.bitti(self.ayar, "be-uzk-1a", "test 3/3")
        with self.assertRaises(YhHata) as h:
            islem.bitti(self.ayar, "be-uzk-1b", "test 5/5")
        self.assertIn("gerçek makine", str(h.exception))
        self.assertIn("[ ] **1b**", self.not_metni("alanlar/Backend-Çekirdek/Uzak makine.md"))

    def test_son_madde_gercek_makine_kanitiyla_kapanir(self) -> None:
        islem.bitti(self.ayar, "be-uzk-1a", "test 3/3")
        islem.bitti(self.ayar, "be-uzk-1b", "test 5/5 · gerçek makine: denetle + uzak + uzak yuva koşusu geçti")
        self.assertIn("[x] **1b**", self.not_metni("alanlar/Backend-Çekirdek/Uzak makine.md"))

    def test_son_madde_kisi_kanitiyla_kapanir(self) -> None:
        islem.bitti(self.ayar, "be-uzk-1a", "test 3/3")
        islem.bitti(self.ayar, "be-uzk-1b", "kişi: iki makinede denedim, çalıştı")
        self.assertIn("[x] **1b**", self.not_metni("alanlar/Backend-Çekirdek/Uzak makine.md"))

    def test_uzaksiz_madde_etkilenmez(self) -> None:
        islem.bitti(self.ayar, "be-uzk-2", "test 2/2")
        self.assertIn("[x] **2**", self.not_metni("alanlar/Backend-Çekirdek/Uzak makine.md"))


def _alt_komutlar(p: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    for e in p._actions:
        if isinstance(e, argparse._SubParsersAction):
            return dict(e.choices)
    return {}


class CliAyristirma(unittest.TestCase):
    def test_alt_komut_ust_alani_ezmez(self) -> None:
        p = cli._ayristirici()
        ust = {e.dest for e in p._actions} - {"help"}
        ezen = []
        for ad, alt in _alt_komutlar(p).items():
            for e in alt._actions:
                if e.dest in ust and not isinstance(e, argparse._HelpAction):
                    ezen.append(f"{ad}:{e.dest}")
            for ad2, alt2 in _alt_komutlar(alt).items():
                ezen += [f"{ad} {ad2}:{e.dest}" for e in alt2._actions if e.dest in ust and e.dest != "help"]
        self.assertEqual(ezen, [], "alt komut argümanı üst düzey alanı eziyor; dest= ile ayrı ad ver")

    def test_uzak_komutu_gercek_ayristirma(self) -> None:
        a = cli._ayristirici().parse_args(["uzak", "dizustu", "--", "yh", "durum"])
        self.assertEqual(a.komut, "uzak")
        self.assertEqual(list(a.uzak_komut), ["yh", "durum"])


if __name__ == "__main__":
    unittest.main()
