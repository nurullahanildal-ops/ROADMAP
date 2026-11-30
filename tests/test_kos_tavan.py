"""MOT-VRM-2d (K-0185): deneme toplam token'ı 2,5 M'yi aşarsa `kos kaydet` uyarır, durdurmaz; olaya `tavan` yazılır."""

from __future__ import annotations

import os
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay


class TokenTavaniTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        islem.alan_ac(self.ayar, "BE-TVN", "Tavan", "BE")
        self.m = islem.ekle(self.ayar, "BE-TVN", "Pahalı iş")

    def _son(self, ad: str) -> dict[str, object]:
        return [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == ad and k.get("id") == self.m][-1]

    def test_toplam_token_cikti_dahil(self) -> None:
        self.assertEqual(kos.toplam_token({"token": 10, "cikti": 5}), 15)
        self.assertEqual(kos.toplam_token({"token": 10}), 10)
        self.assertIsNone(kos.toplam_token({"olcum": kos.OLCULEMEDI}))

    def test_tavan_asilinca_uyarir_durdurmaz(self) -> None:
        islem.basla(self.ayar, self.m)
        islem.bitti(self.ayar, self.m, "test 1/1")
        kullanim = {"arac": 9, "token": 2_400_000, "cikti": 200_000}
        k = kos.kaydet(self.ayar, self.m, "bitti", kullanim)
        ilk, *kalan = k.splitlines()
        self.assertTrue(ilk.startswith("TAMAM"))  # sürücü ilk satırı okur: değişmez
        self.assertEqual(len(kalan), 1)
        self.assertIn("UYARI", kalan[0])
        self.assertIn("2,6 M", kalan[0])
        self.assertIn("K-0185", kalan[0])
        self.assertEqual(self._son("kos_kaydet")["tavan"], kos.TOKEN_TAVANI)

    def test_kapanmayan_denemede_de_uyarir_tekrar_bozulmaz(self) -> None:
        islem.basla(self.ayar, self.m)
        k = kos.kaydet(self.ayar, self.m, "olmadı", {"arac": 1, "token": 3_000_000})
        self.assertTrue(k.startswith("TEKRAR"))
        self.assertRegex(k.splitlines()[0], r"model: (\w+) · efor: (\w+)")
        self.assertIn("UYARI", k)
        self.assertEqual(self._son("kos_deneme")["tavan"], kos.TOKEN_TAVANI)

    def test_tavan_altinda_uyari_yok(self) -> None:
        islem.basla(self.ayar, self.m)
        islem.bitti(self.ayar, self.m, "test 1/1")
        k = kos.kaydet(self.ayar, self.m, "bitti", {"arac": 2, "token": 2_000_000, "cikti": 500_000})
        self.assertNotIn("\n", k)  # tam tavan: aşmadı
        self.assertNotIn("tavan", self._son("kos_kaydet"))

    def test_olculemeyen_denemede_uyari_yok(self) -> None:
        islem.basla(self.ayar, self.m)
        islem.bitti(self.ayar, self.m, "test 1/1")
        k = kos.kaydet(self.ayar, self.m, "bitti", {})
        self.assertNotIn("UYARI", k)
