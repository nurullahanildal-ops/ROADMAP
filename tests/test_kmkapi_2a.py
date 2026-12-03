"""MOT-AG-2a (F-0043): sınama komutlu kilometre son maddede doğrulamaya geçer; kapı geç, koşullu ya da kal der."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, islem, kapanis, kmkapi
from yolharitasi.bicim import not_ayristir
from yolharitasi.hata import YhHata

AJ = "alanlar/UI-UX/Ajanlar ekranı.md"
# cmd çok tırnaklı satırda baştaki tırnağı soyar: yorumlayıcı yolu tırnaksız (boşluk yoksa) verilir
PY = sys.executable if " " not in sys.executable else "py -3.12"
GECER = f'{PY} -c "raise SystemExit(0)"'
KALIR = f'{PY} -c "print(\'eksik ekran\'); raise SystemExit(1)"'


class SafKapiTesti(unittest.TestCase):
    def test_degerlendir_uc_sonuc(self) -> None:
        E = kmkapi.Eksik
        self.assertEqual(kmkapi.degerlendir([]), ("gec", []))
        self.assertEqual(kmkapi.degerlendir([E("a", False), E("b", False)]), ("kosullu", ["a", "b"]))
        self.assertEqual(kmkapi.degerlendir([E("a", False), E("k", True)]), ("kal", ["k"]))

    def test_zincir_durumu(self) -> None:
        self.assertEqual(kmkapi.zincir_durumu("", True, False), "bitti", "komutsuz eskisi gibi")
        self.assertEqual(kmkapi.zincir_durumu("", True, True), "dogrulama")
        for sonuc in ("bitti", "kosullu", "kal"):
            self.assertIsNone(kmkapi.zincir_durumu(sonuc, False, True), "kapı sonucu korunur")
            self.assertEqual(kmkapi.zincir_durumu(sonuc, True, True), "dogrulama", "yeni iş bitince yeniden sınanır")


class KilometreKapisiTesti(KasaTesti):
    def _km(self, komut: str) -> Path:
        y = islem.kilometre_ac(self.ayar, "Deneme", "ekran hazır", "ajan listesi açılır", dogrulama=komut)
        self.not_yaz(AJ, self.not_metni(AJ).replace("^ui-ajn-2b\n", "^ui-ajn-2b\n    - kilometre:: Deneme\n"))
        return y

    def _on(self, y: Path, ad: str) -> str:
        return not_ayristir(y).on_str(ad)

    def _son_madde_bitsin(self) -> None:
        islem.bitti(self.ayar, "ui-ajn-2b", "test 1/1")
        kapanis.guncelle(self.ayar)

    def test_komut_alani_yazilir(self) -> None:
        y = self._km("  py  -m  unittest ")
        self.assertEqual(self._on(y, "dogrulama"), "py -m unittest")
        z = islem.kilometre_ac(self.ayar, "Komutsuz", "hedef", "")
        self.assertEqual(self._on(z, "dogrulama"), "", "komutsuz notta alan yok")

    def test_son_madde_dogrulamaya_gecer_bitti_degil(self) -> None:
        y = self._km(GECER)
        kapanis.guncelle(self.ayar)
        self.assertEqual((self._on(y, "ilerleme"), self._on(y, "durum")), ("0/1", ""))
        self._son_madde_bitsin()
        self.assertEqual((self._on(y, "ilerleme"), self._on(y, "durum")), ("1/1", "dogrulama"))
        self.assertEqual(kapanis.guncelle(self.ayar), 0, "tekrar aynı sonuç")
        self.assertEqual(kmkapi.bekleyenler(self.ayar), ["Deneme"])

    def test_gec(self) -> None:
        y = self._km(GECER)
        self._son_madde_bitsin()
        r = kmkapi.dogrula(self.ayar, "Deneme")
        self.assertEqual((r["sonuc"], r["eksik"], r["madde"]), ("gec", [], ""))
        self.assertEqual(self._on(y, "durum"), "bitti")
        kapanis.guncelle(self.ayar)
        self.assertEqual(self._on(y, "durum"), "bitti", "zincir geçen kapıyı geri almaz")
        self.assertEqual(kmkapi.bekleyenler(self.ayar), [])

    def test_kal_madde_acar_yeni_is_bitince_yeniden_sinanir(self) -> None:
        y = self._km(KALIR)
        self._son_madde_bitsin()
        r = kmkapi.dogrula(self.ayar, "Deneme")
        self.assertEqual(r["sonuc"], "kal")
        self.assertIn("eksik ekran", r["eksik"][0])
        self.assertEqual(self._on(y, "durum"), "kal")
        yeni = self.harita().madde(r["madde"])
        self.assertTrue(yeni.baslik.startswith(f"{kmkapi.KAL_ONEK}: Deneme"))
        self.assertEqual(self.harita().madde(str(yeni.deger("bulundu"))).id, "ui-ajn-2b")
        self.assertEqual(self.harita().kilometre(yeni), "Deneme", "açılan iş aynı kilometrede")
        with self.assertRaisesRegex(YhHata, r"bitmedi \(1/2\)"):  # kal işi açıkken yeniden sınama yok
            kmkapi.dogrula(self.ayar, "Deneme")
        kapanis.guncelle(self.ayar)
        self.assertEqual((self._on(y, "ilerleme"), self._on(y, "durum")), ("1/2", "kal"))
        islem.bitti(self.ayar, yeni.id, "test 1/1")
        kapanis.guncelle(self.ayar)
        self.assertEqual((self._on(y, "ilerleme"), self._on(y, "durum")), ("2/2", "dogrulama"))

    def test_kosullu_kritik_olmayan_sorun(self) -> None:
        y = self._km(GECER)
        self._son_madde_bitsin()
        islem.sorun(self.ayar, "ui-ajn-2b", "renk zıtlığı düşük", "guvenlik", ciddiyet="orta")
        r = kmkapi.dogrula(self.ayar, "Deneme")
        self.assertEqual(r["sonuc"], "kosullu")
        self.assertEqual(len(r["eksik"]), 1)
        self.assertIn("renk zıtlığı düşük", self._on(y, "kosul"))
        self.assertEqual(self._on(y, "durum"), "kosullu")
        self.assertEqual(r["madde"], "", "koşullu sonuç iş açmaz")

    def test_kritik_sorgu_kal(self) -> None:
        y = self._km(GECER)
        self._son_madde_bitsin()
        b = {"onem": "KRİTİK", "baslik": "veri kaybı", "kanit": "x.py:1"}
        (self.ayar.durum_dizini / "sorgu.json").write_text(json.dumps({"bulgular": [b]}), encoding="utf-8")
        r = kmkapi.dogrula(self.ayar, "Deneme")
        self.assertEqual(r["sonuc"], "kal")
        self.assertIn("KRİTİK", r["eksik"][0])
        self.assertEqual(self._on(y, "durum"), "kal")

    def test_bitmeden_ve_komutsuz_hata(self) -> None:
        self._km(GECER)
        with self.assertRaisesRegex(YhHata, "bitmedi"):
            kmkapi.dogrula(self.ayar, "Deneme")
        islem.kilometre_ac(self.ayar, "Komutsuz", "hedef", "")
        with self.assertRaisesRegex(YhHata, "sınama komutu yok"):
            kmkapi.dogrula(self.ayar, "Komutsuz")

    def test_cli(self) -> None:
        kok = str(self.kok)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(
                cli.main(["--kok", kok, "kilometre", "Deneme", "--hedef", "ekran hazır", "--dogrulama", GECER]), 0
            )
        self.not_yaz(AJ, self.not_metni(AJ).replace("^ui-ajn-2b\n", "^ui-ajn-2b\n    - kilometre:: Deneme\n"))
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", kok, "bitti", "ui-ajn-2b", "--kanit", "test 1/1"]), 0)
        self.assertIn("kilometre Deneme sınama bekliyor: yh kilometre dogrula Deneme", cikti.getvalue())
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", kok, "kilometre", "dogrula", "Deneme"]), 0)
        self.assertIn("kilometre Deneme: geç", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
