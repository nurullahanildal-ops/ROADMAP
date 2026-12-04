"""`yh fikir yerlestir`: kartın alanı haritada yoksa açılır ya da tam `yh alan` komutu önerilir; `yh ekle --sade` zorunlu."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from tests.test_fikir import IKI_DEPO, kart_doldur, sahte_github
from tests.test_fikir_taslak_110 import taslak_koy
from yolharitasi import fikir
from yolharitasi.hata import YhHata


def taslak(alan: str) -> str:
    return f"## Yapı taslağı\n\nalan: {alan}\n- 4 Kartta canlı durum\n  - 4a Durum rengi\n"


class YeniAlanTesti(KasaTesti):
    def hazirla(self, alan: str) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + '\n[arastirma]\nag = "izinli"\n', encoding="utf-8", newline="\n")
        k = fikir.ac(self.ayar, "Ajan kartlarına canlı durum", boyut="S")
        kart_doldur(k.yol, IKI_DEPO)
        taslak_koy(k.yol, taslak(alan))
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertEqual(r["durum"], "kanitli", r["eksik"])

    def test_bilinen_kategoride_alan_acilir(self) -> None:
        self.hazirla("UI-YENI")
        r = fikir.yerlestir(self.ayar, "F-0001")
        self.assertEqual((r["alan"], r["alan_acildi"]), ("UI-YENI", "UI-YENI"))
        h = self.harita()
        n = h.alan_bul("UI-YENI")
        self.assertEqual(n.baslik, "Ajan kartlarına canlı durum")
        self.assertEqual(h.not_kategori_kodu(n), "UI")
        self.assertEqual(len([m for m in h.maddeler.values() if m.alan.kod == "UI-YENI"]), 2)

    def test_var_olan_alanda_acilmaz(self) -> None:
        self.hazirla("UI-AJN")
        self.assertEqual(fikir.yerlestir(self.ayar, "F-0001")["alan_acildi"], "")

    def test_bilinmeyen_kategoride_tam_komut_onerilir(self) -> None:
        self.hazirla("ALT-YENI")
        with self.assertRaises(YhHata) as h:
            fikir.yerlestir(self.ayar, "F-0001")
        mesaj = str(h.exception)
        self.assertIn('yh alan ALT-YENI "Ajan kartlarına canlı durum" --kategori <', mesaj)
        self.assertIn("UI", mesaj)
        self.assertIn("yh fikir yerlestir F-0001", mesaj)
        with self.assertRaises(YhHata):
            self.harita().alan_bul("ALT-YENI")
        self.assertEqual(fikir.kart_bul(self.ayar, "F-0001").durum, "kanitli", "yarım yerleşme yok")


class EkleSadeZorunluTesti(KasaTesti):
    def test_yardimda_zorunlu_ve_eksikse_turkce_hata(self) -> None:
        from yolharitasi.cli import main

        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), self.assertRaises(SystemExit):
            main(["--kok", str(self.kok), "ekle", "--help"])
        self.assertIn("ZORUNLU", cikti.getvalue())
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata):
            kod = main(["--kok", str(self.kok), "ekle", "BE-SES", "iş"])
        self.assertNotEqual(kod, 0)
        self.assertIn('--sade "', hata.getvalue())
