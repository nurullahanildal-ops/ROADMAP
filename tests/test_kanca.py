from __future__ import annotations

import io
import json
import os
import sys
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import devir, kanca, kos


class BaglamOturumTesti(KasaTesti):
    """MOT-KOS-3: başka oturumdan kalan baglam.json /clear sonrası ilk /yh-kos'u yanlış DUR'durmaz."""

    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        self.yol = self.ayar.durum_dizini / "baglam.json"

    def test_baslangic_baglam_json_sifirlar(self) -> None:
        """SessionStart önceki oturumdan kalan baglam.json'u siler."""
        self.yol.write_text(json.dumps({"yuzde": 90, "oturum": "eski"}), encoding="utf-8")
        girdi = io.TextIOWrapper(io.BytesIO(json.dumps({"cwd": str(self.kok)}).encode()))
        cikti = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "stdout", cikti):
            self.assertEqual(kanca.main(["baslangic"]), 0)
        self.assertFalse(self.yol.exists())

    def test_oturum_bilinirken_etiketsiz_deger_sayilmaz(self) -> None:
        """Oturum kimliği bilinirken `oturum` alanı olmayan ya da farklı olan baglam.json yok sayılır."""
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bu-oturum"}):
            self.yol.write_text(json.dumps({"yuzde": 89}), encoding="utf-8")
            self.assertIsNone(devir.baglam_oku(self.ayar), "etiketsiz değer sayılmaz")
            self.yol.write_text(json.dumps({"yuzde": 89, "oturum": "baska"}), encoding="utf-8")
            self.assertIsNone(devir.baglam_oku(self.ayar), "başka oturumun değeri sayılmaz")
            self.yol.write_text(json.dumps({"yuzde": 89, "oturum": "bu-oturum"}), encoding="utf-8")
            self.assertEqual(devir.baglam_oku(self.ayar), 89, "aynı oturumun değeri sayılır")


class IstekKancasiTesti(KasaTesti):
    """MOT-KOS-36c: kos kipinde canlı sürücü varken kişi yazınca dur isteği yazılır."""

    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        os.environ.pop("YH_KOS_SURUCU", None)

    def girdi(self, prompt: str = "dur bakalım") -> dict[str, object]:
        return {"cwd": str(self.kok), "prompt": prompt}

    def test_kos_kipi_canli_surucu_dur_istegi_yazar(self) -> None:
        kos.canli_surucu(self.ayar, os.getpid(), kip="kos")
        cikti = kanca.istek(self.girdi())
        self.assertTrue(kos.dur_isareti(self.ayar).exists())
        self.assertIn("dur isteği", json.dumps(cikti, ensure_ascii=False))

    def test_gece_kipi_dokunmaz(self) -> None:
        kos.canli_surucu(self.ayar, os.getpid(), kip="gece")
        self.assertIsNone(kanca.istek(self.girdi()))
        self.assertFalse(kos.dur_isareti(self.ayar).exists())

    def test_surucu_yoksa_ya_da_oluyse_dokunmaz(self) -> None:
        self.assertIsNone(kanca.istek(self.girdi()))
        kos.canli_surucu(self.ayar, 999999, kip="kos")
        self.assertIsNone(kanca.istek(self.girdi()))
        self.assertFalse(kos.dur_isareti(self.ayar).exists())

    def test_surucunun_kendi_alt_oturumu_ve_bos_istem_dokunmaz(self) -> None:
        kos.canli_surucu(self.ayar, os.getpid(), kip="kos")
        self.assertIsNone(kanca.istek(self.girdi("  ")))
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
            self.assertIsNone(kanca.istek(self.girdi()))
        self.assertFalse(kos.dur_isareti(self.ayar).exists())

    def test_yh_ikinci_istemi_dur_istegi_yazmaz(self) -> None:
        """MOT-KOS-41b: `/yh-ikinci KOD` istemi canlı kos sürücüsünü durdurmaz."""
        kos.canli_surucu(self.ayar, os.getpid(), kip="kos")
        self.assertIsNone(kanca.istek(self.girdi("/yh-ikinci BE-SES-2")))
        self.assertFalse(kos.dur_isareti(self.ayar).exists())

    def test_ikinci_isin_sahibi_oturum_dur_istegi_yazmaz(self) -> None:
        """MOT-KOS-41b: `[/]` işi olan (ikinci iş sahibi) oturumun istemleri durdurmaz; işsiz başka oturum durdurur."""
        from yolharitasi import islem

        kos.canli_surucu(self.ayar, os.getpid(), kip="kos")
        islem.basla(self.ayar, "be-ses-2", oturum="ikinci-oturum")
        self.assertIsNone(kanca.istek({**self.girdi(), "session_id": "ikinci-oturum"}))
        self.assertFalse(kos.dur_isareti(self.ayar).exists())
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "ikinci-oturum"}):
            self.assertIsNone(kanca.istek(self.girdi()))
        self.assertFalse(kos.dur_isareti(self.ayar).exists())
        self.assertIsNotNone(kanca.istek({**self.girdi(), "session_id": "kisi-oturumu"}))
        self.assertTrue(kos.dur_isareti(self.ayar).exists())

    def test_main_istek_sessiz_cikar(self) -> None:
        kos.canli_surucu(self.ayar, os.getpid(), kip="kos")
        girdi = io.TextIOWrapper(io.BytesIO(json.dumps(self.girdi()).encode()))
        cikti = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "stdout", cikti):
            self.assertEqual(kanca.main(["istek"]), 0)
        self.assertTrue(kos.dur_isareti(self.ayar).exists())


class SenYokkenOzetiTesti(KasaTesti):
    """MOT-KOS-36d: sürücü durunca kişinin ilk isteğinde bir kez kısa özet."""

    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        os.environ.pop("YH_KOS_SURUCU", None)

    def girdi(self) -> dict[str, object]:
        return {"cwd": str(self.kok), "prompt": "döndüm"}

    def kosu(self, neden: str = "DUR plan bitti") -> None:
        from yolharitasi import olay

        d = self.ayar.durum_dizini
        olay.yaz(d, "kos_sur_basla", kip="gece")
        olay.yaz(d, "kos_deneme", id="yok-1")
        olay.yaz(d, "kos_sur_bitti", neden=neden)

    def test_ozet_bir_kez_gelir(self) -> None:
        self.kosu()
        cikti = kanca.istek(self.girdi())
        self.assertIsNotNone(cikti)
        self.assertIn("Sen yokken: 0 madde bitti", json.dumps(cikti, ensure_ascii=False))
        self.assertIn("kapanmayan: yok-1", json.dumps(cikti, ensure_ascii=False))
        self.assertIsNone(kanca.istek(self.girdi()), "ikinci istekte tekrar yok")

    def test_kosu_yoksa_yeniden_baslayan_cikis_ve_canli_surucu_sessiz(self) -> None:
        self.assertIsNone(kanca.istek(self.girdi()))
        self.kosu("motor kodu değişti: sürücü yeni süreçte yeniden başlıyor")
        self.assertIsNone(kanca.istek(self.girdi()))
        self.kosu()
        kos.canli_surucu(self.ayar, os.getpid(), kip="gece")
        self.assertIsNone(kanca.istek(self.girdi()))
