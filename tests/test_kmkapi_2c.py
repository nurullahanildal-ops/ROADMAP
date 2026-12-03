"""MOT-AG-2c (F-0043): koşullu kilometre sonucu kişiye tek soru; bulgu bayraklı kapanış bütünsel yeniden sınama ister."""

from __future__ import annotations

import sys
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import islem, kapanis, kmkapi, suzgec
from yolharitasi.bicim import not_ayristir
from yolharitasi.harita import Harita

AJ = "alanlar/UI-UX/Ajanlar ekranı.md"
PY = sys.executable if " " not in sys.executable else "py -3.12"
GECER = f'{PY} -c "raise SystemExit(0)"'


class KosulluSoruTesti(KasaTesti):
    def _km(self, komut: str = GECER) -> Path:
        y = islem.kilometre_ac(self.ayar, "Deneme", "ekran hazır", "ajan listesi açılır", dogrulama=komut)
        self.not_yaz(AJ, self.not_metni(AJ).replace("^ui-ajn-2b\n", "^ui-ajn-2b\n    - kilometre:: Deneme\n"))
        return y

    def _kosullu(self) -> tuple[Path, dict]:
        y = self._km()
        islem.bitti(self.ayar, "ui-ajn-2b", "test 1/1")
        kapanis.guncelle(self.ayar)
        islem.sorun(self.ayar, "ui-ajn-2b", "renk zıtlığı düşük", "guvenlik", ciddiyet="orta")
        return y, kmkapi.dogrula(self.ayar, "Deneme")

    def test_kosullu_tek_soru(self) -> None:
        y, r = self._kosullu()
        self.assertEqual(r["sonuc"], "kosullu")
        self.assertTrue(r["soru"], "koşullu sonuç kişiye soru açar")
        m = Harita.yukle(self.ayar).madde(r["soru"])
        self.assertEqual(m.kutu, "?")
        self.assertIn("renk zıtlığı düşük", m.baslik)
        self.assertEqual(m.alanlar.get("secenek"), [kmkapi.GIDER, kmkapi.KABUL])
        r2 = kmkapi.dogrula(self.ayar, "Deneme")
        self.assertEqual(r2["soru"], r["soru"], "ikinci sınama ikinci soru açmaz")
        soru = [x for x in Harita.yukle(self.ayar).maddeler.values() if x.baslik.startswith(kmkapi.SORU_ONEK)]
        self.assertEqual(len(soru), 1)
        self.assertEqual(not_ayristir(y).on_str("durum"), "kosullu")

    def test_kabul_kilometreyi_bitirir(self) -> None:
        y, r = self._kosullu()
        suzgec.cevap(self.ayar, r["soru"], kmkapi.KABUL)
        r2 = kmkapi.dogrula(self.ayar, "Deneme")
        self.assertEqual((r2["sonuc"], r2["kabul"], r2["soru"]), ("kosullu", r["soru"], ""))
        self.assertEqual(not_ayristir(y).on_str("durum"), "bitti")
        self.assertIn("renk zıtlığı", not_ayristir(y).on_str("kosul"), "kabul edilen koşul kayıtta kalır")
        self.assertEqual(Harita.yukle(self.ayar).madde(r["soru"]).kutu, "x", "soru maddesi kabulle kapanır")

    def test_gider_kosullu_kalir(self) -> None:
        y, r = self._kosullu()
        suzgec.cevap(self.ayar, r["soru"], kmkapi.GIDER)
        r2 = kmkapi.dogrula(self.ayar, "Deneme")
        self.assertEqual(r2["kabul"], "")
        self.assertEqual(not_ayristir(y).on_str("durum"), "kosullu")


class BayrakSinamaTesti(KasaTesti):
    def _bitmis_km(self, komut: str) -> Path:
        y = islem.kilometre_ac(self.ayar, "Deneme", "ekran hazır", "ajan listesi açılır", dogrulama=komut)
        self.not_yaz(AJ, self.not_metni(AJ).replace("^ui-ajn-2b\n", "^ui-ajn-2b\n    - kilometre:: Deneme\n"))
        islem.bitti(self.ayar, "ui-ajn-2b", "test 1/1")
        kapanis.guncelle(self.ayar)
        return y

    def test_bulgu_bayragi_yeniden_sinar(self) -> None:
        y = self._bitmis_km(GECER)
        kmkapi.dogrula(self.ayar, "Deneme")
        self.assertEqual(not_ayristir(y).on_str("durum"), "bitti")
        mid = Harita.yukle(self.ayar).madde("ui-ajn-2b").id
        self.assertEqual(kmkapi.bayrak_sinamasi(self.ayar, mid, "uyum"), "", "uyum bayrağı sınamaz")
        u = kmkapi.bayrak_sinamasi(self.ayar, mid, "bulgu")
        self.assertIn("yh kilometre dogrula Deneme", u)
        self.assertEqual(not_ayristir(y).on_str("durum"), "dogrulama")
        self.assertEqual(kmkapi.bekleyenler(self.ayar), ["Deneme"])

    def test_sinanmamis_kilometreye_dokunmaz(self) -> None:
        y = self._bitmis_km(GECER)
        mid = Harita.yukle(self.ayar).madde("ui-ajn-2b").id
        self.assertEqual(kmkapi.bayrak_sinamasi(self.ayar, mid, "bulgu"), "", "zaten dogrulama bekliyor")
        self.assertEqual(not_ayristir(y).on_str("durum"), "dogrulama")

    def test_komutsuz_oneri(self) -> None:
        y = self._bitmis_km("")
        mid = Harita.yukle(self.ayar).madde("ui-ajn-2b").id
        u = kmkapi.bayrak_sinamasi(self.ayar, mid, "bulgu")
        self.assertIn("bütünsel sınanmalı", u)
        self.assertEqual(not_ayristir(y).on_str("durum"), "bitti", "komutsuz kilometrenin durumu değişmez")
