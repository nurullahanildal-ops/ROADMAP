"""MOT-SRG-10b: taze alt ajan sonucu dosyaya, sohbete özet + yol; tekilleştirme ve sorgu kaydına birleştirme."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, sorgu, sorgu_taze
from yolharitasi.sorgu_uygula import sorular


def _b(mercek: str, onem: str, ozet: str, kanit: str) -> dict[str, str]:
    return {"mercek": mercek, "onem": onem, "ozet": ozet, "kanit": kanit, "oneri": "kabulü yaz"}


class TazeKayitTesti(KasaTesti):
    def _yaz(self, goreli: str, metin: str) -> Path:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")
        return y

    def _kart(self, govde: str) -> Path:
        return self._yaz("yol-haritasi/fikirler/F-0900 Deneme kartı.md", f"# Deneme kartı\n\n{govde}\n")

    def setUp(self) -> None:
        super().setUp()
        self._yaz("src/motor.py", "def calis():\n    return 1\n")
        self._kart("Kabul: `src/motor.py` değişir.\nÖlçüt yok.")
        self.kart = "yol-haritasi/fikirler/F-0900 Deneme kartı.md"

    def _cikti(self, bulgular: list[dict[str, str]]) -> str:
        return "Sonuç:\n```json\n" + json.dumps(bulgular, ensure_ascii=False) + "\n```\n"

    def test_sonuc_dosyaya_ozet_ve_yol_sohbete(self) -> None:
        cikti = self._cikti(
            [
                _b("hazirlik", "YÜKSEK", "Kabul ölçütü sayı vermiyor", f"{self.kart}:4"),
                _b("anlasilirlik", "ORTA", "Hangi işlev değişir belli değil", "src/motor.py:1"),
                _b("amac", "ORTA", "rubrik dışı mercek", "src/motor.py:1"),
                _b("varsayim", "DÜŞÜK", "kanıtsız", ""),
                _b("varsayim", "DÜŞÜK", "önceki çıktı kanıt olmaz", "yol-haritasi/_durum/sorgu.json:1"),
            ]
        )
        self._yaz("yol-haritasi/_durum/sorgu.json", '{"bulgular": []}\n')
        metin = sorgu_taze.kaydet(self.ayar, "F-0900", cikti)
        dosya = self.ayar.durum_dizini / "taze" / "F-0900.json"
        self.assertTrue(dosya.is_file())
        kayit = json.loads(dosya.read_text(encoding="utf-8"))
        self.assertEqual(kayit["kart"], self.kart)
        self.assertEqual((kayit["ham"], len(kayit["kabul"]), len(kayit["dusen"]), kayit["yeni"]), (5, 2, 3, 2))
        self.assertIn("kabul 2 · düşen 3", metin)
        self.assertIn("dosya: yol-haritasi/_durum/taze/F-0900.json", metin)
        self.assertLess(metin.index("YÜKSEK"), metin.index("ORTA"))
        self.assertLessEqual(len(metin.splitlines()), sorgu_taze.OZET_SATIRI + 3)  # sohbete kısa özet

    def test_tekillestirme_ve_sorgu_kaydina_birlestirme(self) -> None:
        motor = {"gecis": "C", "mercek": "motor", "onem": "ORTA", "ozet": "eski motor bulgusu", "kanit": "src/motor.py:2"}
        self._yaz("yol-haritasi/_durum/sorgu.json", json.dumps({"bulgular": [motor]}, ensure_ascii=False))
        ayni = _b("hazirlik", "ORTA", "Kabul ölçütü sayı vermiyor", f"{self.kart}:4")
        yakin = _b("anlasilirlik", "YÜKSEK", "Kabul ölçütü hiç sayı vermiyor", f"{self.kart}:4")
        cikti = self._cikti([ayni, dict(ayni), yakin, _b("varsayim", "ORTA", "eski motor bulgusu", "src/motor.py:2")])
        metin = sorgu_taze.kaydet(self.ayar, "F-0900", cikti)
        self.assertIn("tekrar 2 · zaten kayıtlı 1 · sorgu kaydına yeni 1", metin)
        kayit = sorgu.oku(self.ayar)["bulgular"]
        self.assertEqual(len(kayit), 2)
        taze = [b for b in kayit if b.get("kaynak") == "taze"]
        self.assertEqual(len(taze), 1)
        self.assertEqual(taze[0]["onem"], "YÜKSEK")  # çakışan önemde yüksek kalır
        self.assertEqual(taze[0]["kart"], self.kart)
        self.assertTrue(any("Kabul ölçütü" in s["soru"] for s in sorular(kayit)))  # uygula biçimine girdi
        # ikinci kez aynı çıktı: kayıt büyümez
        metin = sorgu_taze.kaydet(self.ayar, "F-0900", cikti)
        self.assertIn("sorgu kaydına yeni 0", metin)
        self.assertEqual(len(sorgu.oku(self.ayar)["bulgular"]), 2)

    def test_cli_bulgu_taze(self) -> None:
        girdi = self.kok / "ajan.md"
        girdi.write_text(self._cikti([_b("hazirlik", "ORTA", "Ölçüt yok", f"{self.kart}:4")]), encoding="utf-8")
        tampon = io.StringIO()
        with redirect_stdout(tampon):
            kod = cli.main(["--kok", str(self.kok), "sorgula", "bulgu", "--taze", "F-0900", "--dosya", str(girdi)])
        self.assertEqual(kod, 0)
        self.assertIn("sorgu kaydına yeni 1", tampon.getvalue())
        self.assertTrue((self.ayar.durum_dizini / "taze" / "F-0900.json").is_file())


if __name__ == "__main__":
    unittest.main()
