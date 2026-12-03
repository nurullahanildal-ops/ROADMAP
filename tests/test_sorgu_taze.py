from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, sorgu_taze
from yolharitasi.hata import YhHata


class SorguTazeTesti(KasaTesti):
    def _yaz(self, goreli: str, metin: str) -> Path:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")
        return y

    def _kart(self, govde: str) -> Path:
        return self._yaz("yol-haritasi/fikirler/F-0900 Deneme kartı.md", f"# Deneme kartı\n\n{govde}\n")

    def test_paket_yalniz_kart_ve_atif_dosyalarini_tasir(self) -> None:
        self._yaz("src/motor.py", "def calis():\n    return 'MOTOR_ICERIGI'\n")
        self._yaz("src/atifsiz.py", "ATIFSIZ_ICERIK = 1\n")
        self._yaz("yol-haritasi/fikirler/F-0901 Komşu fikir.md", "# Komşu\n\nKOMSU_ICERIGI\n")
        self._yaz("yol-haritasi/_durum/sorgu.json", '{"bulgular": ["ONCEKI_CIKTI"]}\n')
        self._yaz("yol-haritasi/_durum/sorgu_ajan.md", "ONCEKI_AJAN_CIKTISI\n")
        self._kart(
            "Kabul: `src/motor.py` değişir. Bkz [[F-0901 Komşu fikir]].\n"
            "Önceki: `yol-haritasi/_durum/sorgu.json`, [ajan](yol-haritasi/_durum/sorgu_ajan.md)."
        )
        p = sorgu_taze.istem(self.ayar, "F-0900")
        self.assertIn("## Kart: yol-haritasi/fikirler/F-0900 Deneme kartı.md", p)
        self.assertIn("## Atıf: src/motor.py", p)
        self.assertIn("MOTOR_ICERIGI", p)
        self.assertIn("## Atıf: yol-haritasi/fikirler/F-0901 Komşu fikir.md", p)
        self.assertIn("KOMSU_ICERIGI", p)
        for yok in ("ATIFSIZ_ICERIK", "ONCEKI_CIKTI", "ONCEKI_AJAN_CIKTISI"):  # atıfsız dosya ve önceki çıktı girmez
            self.assertNotIn(yok, p)
        basliklar = [s for s in p.splitlines() if s.startswith("## ")]
        self.assertEqual(
            basliklar,
            [
                "## Rubrikler",
                "## Kart: yol-haritasi/fikirler/F-0900 Deneme kartı.md",
                "## Atıf: yol-haritasi/fikirler/F-0901 Komşu fikir.md",
                "## Atıf: src/motor.py",
            ],
        )

    def test_satir_numaralari_kanit_icin(self) -> None:
        self._yaz("src/motor.py", "a = 1\nb = 2\n")
        self._kart("`src/motor.py`")
        p = sorgu_taze.istem(self.ayar, "F-0900")
        self.assertIn("2| b = 2", p)
        self.assertIn('"kanit": "dosya:satır"', p)

    def test_uc_rubrik_dosyasi_var_ve_pakette(self) -> None:
        rub = sorgu_taze.rubrikler()
        self.assertEqual(set(rub), {"anlasilirlik", "varsayim", "hazirlik"})
        for ad in sorgu_taze.RUBRIKLER:
            self.assertTrue((sorgu_taze.RUBRIK_DIZINI / f"{ad}.md").is_file())
        self._kart("atıf yok")
        p = sorgu_taze.istem(self.ayar, "F-0900")
        for metin in rub.values():
            self.assertIn(metin, p)
        self.assertIn("(kart dosya atfı vermiyor)", p)

    def test_eksik_rubrik_hata(self) -> None:
        bos = self.kok / "bos_rubrik"
        bos.mkdir()
        with self.assertRaises(YhHata):
            sorgu_taze.rubrikler(bos)

    def test_kart_yolla_ya_da_kimlikle_bulunur(self) -> None:
        y = self._kart("x")
        self.assertEqual(sorgu_taze.kart_bul(self.ayar, "F-0900"), y.resolve())
        self.assertEqual(sorgu_taze.kart_bul(self.ayar, "yol-haritasi/fikirler/F-0900 Deneme kartı.md"), y.resolve())
        with self.assertRaises(YhHata):
            sorgu_taze.kart_bul(self.ayar, "F-9999")
        self._yaz("yol-haritasi/_durum/eski.md", "x\n")
        with self.assertRaises(YhHata):  # önceki çıktı kart olamaz
            sorgu_taze.kart_bul(self.ayar, "yol-haritasi/_durum/eski.md")

    def test_bag_blogu_kok_disi_ve_yinelenen_atif_girmez(self) -> None:
        self._yaz("src/a.py", "A\n")
        self._yaz("src/b.py", "B\n")
        dis = self.kok.parent / "dis.txt"  # kök dışı, yolunda boşluk yok: atıf olarak eşleşir ama girmemeli
        dis.write_text("DIS\n", encoding="utf-8")
        self.assertNotIn(" ", dis.as_posix())
        self._kart(
            f"`src/a.py` `src/a.py:3` [a](src/a.py#x) `{dis.as_posix()}` https://ornek.invalid/x.py\n"
            "<!-- yh:baglar -->\n`src/b.py`\n<!-- /yh:baglar -->"
        )
        kart = sorgu_taze.kart_bul(self.ayar, "F-0900")
        self.assertEqual(sorgu_taze.atiflar(self.ayar, kart), [(self.kok / "src/a.py").resolve()])

    def test_yolsuz_ad_tek_eslesmede_cozulur(self) -> None:
        self._yaz("src/derin/tekil_modul.py", "T\n")
        self._yaz("src/x/ikiz.py", "1\n")
        self._yaz("src/y/ikiz.py", "2\n")
        kart = self._kart("`tekil_modul.py` ve `ikiz.py`")
        self.assertEqual(sorgu_taze.atiflar(self.ayar, kart), [(self.kok / "src/derin/tekil_modul.py").resolve()])

    def test_cli_taze(self) -> None:
        self._yaz("src/motor.py", "MOTOR\n")
        self._kart("`src/motor.py`")
        out = io.StringIO()
        with redirect_stdout(out):
            kod = cli.main(["--kok", str(self.kok), "sorgula", "--taze", "F-0900"])
        self.assertEqual(kod, 0)
        self.assertIn("## Atıf: src/motor.py", out.getvalue())


if __name__ == "__main__":
    unittest.main()
