"""MOT-DVR-19a: L / XL madde kapanmadan salt okuma denetçi diff'i inceler."""

from __future__ import annotations

import json
import subprocess
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay
from yolharitasi.hata import YhHata


def _cevap(guven: int = 90, kanit: str = "a.py:1") -> str:
    return "inceledim\n" + json.dumps([{"ozet": "sıfıra bölme", "kanit": kanit, "oneri": "denetle", "guven": guven}])


class KapanisDenetimiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "ilk")
        self.buyuk = islem.ekle(self.ayar, "BE-SES", "büyük", alanlar={"boyut": "L", "dosyalar": "a.py"})
        (self.ayar.kod_kok / "a.py").write_text("x = 1 / 0\n", encoding="utf-8")

    def git(self, *argv: str) -> None:
        subprocess.run(["git", "-C", str(self.ayar.kod_kok), *argv], check=True, capture_output=True)

    def bitti(self, cevap: str, rc: int = 0, kimlik: str = "") -> mock.MagicMock:
        with mock.patch.object(kos, "denetci_calistir", return_value=(rc, cevap)) as d:
            islem.bitti(self.ayar, kimlik or self.buyuk, "test 1/1")
        return d

    def kutu(self) -> str:
        return self.harita().madde(self.buyuk).kutu

    def sorunlar(self) -> list[str]:
        return [s.durum for s in self.harita().sorunlar.values() if islem.DENETIM_ETIKETI in s.baslik]

    def test_guvenli_bulgu_kapatmaz_sorun_acar(self) -> None:
        for _ in range(2):  # yeniden denemede ikinci sorun açılmaz
            with self.assertRaisesRegex(YhHata, "a.py:1"):
                self.bitti(_cevap())
        self.assertEqual(self.kutu(), " ")
        self.assertEqual(self.sorunlar(), ["acik"])

    def test_temiz_denetim_kapatir_ve_sorunu_kapatir(self) -> None:
        with self.assertRaises(YhHata):
            self.bitti(_cevap())
        d = self.bitti("[]")
        self.assertEqual(self.kutu(), "x")
        self.assertNotIn("acik", self.sorunlar())
        self.assertIn("+x = 1 / 0", d.call_args.args[1])

    def test_dusuk_guven_ve_kanitsiz_bulgu_tutmaz(self) -> None:
        for cevap in (_cevap(guven=79), _cevap(kanit="yok.py:3"), _cevap(kanit="a.py:99")):
            self.assertEqual(kos.denetim_bulgulari(cevap, self.ayar.kod_kok), [])
        self.bitti(_cevap(guven=79))
        self.assertEqual(self.kutu(), "x")

    def test_denetci_kosamazsa_kapanmaz(self) -> None:
        for rc, cevap in ((127, "claude yok"), (0, "bir şey diyemem")):
            with self.assertRaisesRegex(YhHata, "denetçi sonuç vermedi"):
                self.bitti(cevap, rc=rc)
        self.assertEqual(self.kutu(), " ")

    def test_kucuk_is_ve_farksiz_is_denetlenmez(self) -> None:
        kucuk = islem.ekle(self.ayar, "BE-SES", "küçük", alanlar={"boyut": "S", "dosyalar": "a.py"})
        self.bitti("[]", kimlik=kucuk).assert_not_called()
        farksiz = islem.ekle(self.ayar, "BE-SES", "farksız", alanlar={"boyut": "L", "dosyalar": "b.py"})
        self.bitti("[]", kimlik=farksiz).assert_not_called()
        self.assertTrue(any(k["olay"] == "denetim_atlandi" for k in olay.oku(self.ayar.durum_dizini)))

    def test_ayar_kapatir_ve_ust_boyutu_sayilir(self) -> None:
        ayar, m = self.ayar, self.harita().madde(self.buyuk)
        yaprak = mock.Mock(ust=m, deger=lambda _ad: None)
        self.assertTrue(kos.denetim_gerekli(ayar, yaprak))
        ayar.ham.setdefault("kos", {})["kapanis_denetimi"] = False
        self.assertFalse(kos.denetim_gerekli(ayar, m))

    def test_denetci_salt_okuma_ajaniyla_acilir(self) -> None:
        with mock.patch.object(kos.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="[]")) as r:
            kos.denetci_calistir(self.ayar, "istem", self.ayar.kod_kok)
        komut = r.call_args.args[0]
        self.assertEqual(komut[komut.index("--agent") + 1], "yh-denetci")
        self.assertEqual(komut[komut.index("--tools") + 1], "Read,Grep,Glob")


if __name__ == "__main__":
    unittest.main()
