from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, haritaveri, islem, istek, kos, olay


class IstekUctanUcaTesti(KasaTesti):
    """MOT-KOS-37f: hata satırından istek, sürücü alır, madde kapanır, panel durumu (tek döngü)."""

    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        for ad in ("YH_KOS_SURUCU", "YH_KUYRUK_UYGULA"):
            os.environ.pop(ad, None)

    def yh(self, *argv: str) -> tuple[int, str]:
        cikti, hata = io.StringIO(), io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), *argv])
        return kod, cikti.getvalue() + hata.getvalue()

    def test_hata_satirindan_istek_surucu_alir_madde_kapanir_panel_durumu(self) -> None:
        # 1) panel hata satırındaki düğme `yh iste hata <hedef>` çağırır: istek kuyrukta
        kod, c = self.yh("iste", "hata", "BE-SES-1", "--metin", "ret: kanıt dosyası yok")
        self.assertEqual(kod, 0, c)
        self.assertEqual(haritaveri.istekler(self.ayar)[0]["durum"], "kuyrukta")

        # 2) sürücü madde arasında isteği alır: ilgili alanda P0 madde, sıranın önünde, istek yapılıyor
        kos._istek_uygula(self.ayar)
        (satir,) = haritaveri.istekler(self.ayar)
        self.assertEqual((satir["id"], satir["tur"], satir["hedef"], satir["durum"]), ("I-0001", "hata", "BE-SES-1", "yapılıyor"))
        madde = satir["madde"]
        self.assertTrue(madde.startswith("be-ses-"), madde)
        self.assertEqual(self.harita().madde(madde).deger("oncelik"), "P0")

        # 3) sürücü sıradaki paketi ister: istek maddesi gelir, istek bağlamı pakette
        paket = kos.sonraki(self.ayar)
        self.assertTrue(paket.startswith(f"PAKET {madde.upper()}"), paket)
        self.assertIn("istek I-0001: hata BE-SES-1 — ret: kanıt dosyası yok", paket)

        # 4) alt ajan kanıtla kapatır; sürücü kaydı TAMAM der
        islem.bitti(self.ayar, madde, "test 1/1")
        self.assertIn("TAMAM", kos.kaydet(self.ayar, madde, "durum: bitti"))
        self.assertEqual(self.harita().madde(madde).kutu, "x")

        # 5) panel durumu: istek çözüldü, kanıt isteğe geçti, olay günlüğünde izi var
        (satir,) = haritaveri.istekler(self.ayar)
        self.assertEqual((satir["durum"], satir["madde"]), ("çözüldü", madde))
        self.assertEqual(istek.liste(self.ayar)[0].kanit, "test 1/1")
        adlar = [o.get("olay") for o in olay.oku(self.ayar.durum_dizini)]
        for beklenen in ("istek_ekle", "istek_madde", "istek_durum"):
            self.assertIn(beklenen, adlar)

        # 6) aynı hedefe yeni tıklama yeni istek açar (çözülen istek yer açar)
        kod, _ = self.yh("iste", "hata", "BE-SES-1")
        self.assertEqual(kod, 0)
        self.assertEqual([i["durum"] for i in haritaveri.istekler(self.ayar)], ["çözüldü", "kuyrukta"])


if __name__ == "__main__":
    unittest.main()
