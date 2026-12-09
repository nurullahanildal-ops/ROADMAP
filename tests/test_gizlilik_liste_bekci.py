"""Öteki proje adı bekçisinin mantığı, kişinin gerçek listesinden bağımsız (sahte ev dizini, sahte adlar).

Laptopta `~/.yolharitasi/gizlilik.txt` yokken `test_bekci.test_obur_proje_adi_yok` boş listeyle geçiyordu; masaüstü aynı
içeriği düşürüyordu (K-0659, 2026-12-09). Burada: liste eksikliği görünür, tarama yol ve içerikte bulur, ileti adı yazmaz.
"""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from yolharitasi import cli, gizlilik

SAHTE = "zorvexadi"  # hiçbir gerçek projenin adı değil


class ListeBekciTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory()
        t = Path(self._gecici.name)
        self.ev = t / "ev" / ".yolharitasi"
        self.ev.mkdir(parents=True)
        self.kok = t / "depo"
        (self.kok / "notlar").mkdir(parents=True)
        # yalnız sahte ev: makinenin gerçek listesi ve YH_EV okunmaz
        self._yama = mock.patch.object(gizlilik, "_ev_dizinleri", return_value=[self.ev])
        self._yama.start()
        self._env = mock.patch.dict(os.environ)
        self._env.start()
        os.environ.pop("YH_EV", None)

    def tearDown(self) -> None:
        self._env.stop()
        self._yama.stop()
        self._gecici.cleanup()

    def _liste(self, *satir: str) -> None:
        (self.ev / "gizlilik.txt").write_text("\n".join(satir) + "\n", encoding="utf-8")

    def _dosyalar(self) -> list[Path]:
        return sorted(p for p in self.kok.rglob("*") if p.is_file())

    def test_liste_yoksa_eksik(self) -> None:
        d = gizlilik.liste_durumu(self.kok)
        self.assertTrue(d["eksik"])
        self.assertEqual((d["ad"], d["dosyalar"]), (0, []))

    def test_yorum_ve_kisa_satir_sayilmaz(self) -> None:
        self._liste("# yorum", "", "abc", SAHTE)
        d = gizlilik.liste_durumu(self.kok)
        self.assertEqual(d["ad"], 1)
        self.assertFalse(d["eksik"])
        self.assertEqual(d["dosyalar"], [str(self.ev / "gizlilik.txt")])

    def test_icerikte_ad_bulunur_buyuk_kucuk_harf(self) -> None:
        self._liste(SAHTE)
        (self.kok / "notlar" / "karar.md").write_text(f"Cevap: {SAHTE.upper()}-Workspace = X\n", encoding="utf-8")
        (self.kok / "notlar" / "temiz.md").write_text("adsız XR çalışma alanı\n", encoding="utf-8")
        ihlal = gizlilik.ad_ihlalleri(self.kok, self._dosyalar(), gizlilik.proje_adlari(self.kok, gecici_dahil=False))
        self.assertEqual(ihlal, ["içerik: notlar/karar.md (ad #1)"])

    def test_yolda_ad_maskelenir_ileti_adi_yazmaz(self) -> None:
        self._liste(SAHTE)
        (self.kok / "notlar" / f"{SAHTE} plan.md").write_text("boş\n", encoding="utf-8")
        ihlal = gizlilik.ad_ihlalleri(self.kok, self._dosyalar(), {SAHTE})
        self.assertEqual(ihlal, [f"yol: notlar/{gizlilik.MASKE} plan.md (ad #1)"])
        self.assertNotIn(SAHTE, "\n".join(ihlal).lower())

    def test_temiz_depo_bos(self) -> None:
        self._liste(SAHTE)
        (self.kok / "notlar" / "a.md").write_text("hiçbir öteki ad yok\n", encoding="utf-8")
        self.assertEqual(gizlilik.ad_ihlalleri(self.kok, self._dosyalar(), {SAHTE}), [])

    def test_cli_liste_eksikse_cikis_1_varsa_0_ad_yazmaz(self) -> None:
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "gizlilik", "--liste"])
        self.assertEqual(kod, 1)
        self.assertIn("YOK", cikti.getvalue())
        self._liste(SAHTE)
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "gizlilik", "--liste"])
        self.assertEqual(kod, 0)
        self.assertIn("1 ad", cikti.getvalue())
        self.assertNotIn(SAHTE, cikti.getvalue().lower())


if __name__ == "__main__":
    unittest.main()
