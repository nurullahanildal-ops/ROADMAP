from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos
from yolharitasi.hata import YhHata


class KosKipiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.iki = islem.ekle(self.ayar, "BE-KOS", "İkinci iş", bagimli=[self.bir])
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

    def bitiren(self, cagrilar: list[str], isteyen: str = "") -> Any:
        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            cagrilar.append(istem)
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            if isteyen and len(cagrilar) == 1:
                kos.dur_iste(ayar)
            return 0, "durum: bitti"

        return sahte

    def test_kos_kipi_dur_isteginde_eldeki_maddeden_sonra_durur(self) -> None:
        cagrilar: list[str] = []
        son = kos.sur(self.ayar, calistir=self.bitiren(cagrilar, "dur"), kip="kos")
        self.assertEqual(len(cagrilar), 1)
        self.assertIn("dur isteği", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, "x")
        self.assertEqual(self.harita().madde(self.iki).kutu, " ")
        self.assertFalse(kos.dur_isareti(self.ayar).exists(), "işaret koşu sonunda silinir")

    def test_dur_iste_isaret_yazar(self) -> None:
        self.assertFalse(kos.dur_isareti(self.ayar).exists())
        self.assertIn("dur isteği yazıldı", kos.dur_iste(self.ayar))
        self.assertTrue(kos.dur_isareti(self.ayar).exists())

    def test_gece_kipi_dur_isteğini_yok_sayar(self) -> None:
        cagrilar: list[str] = []
        kos.sur(self.ayar, calistir=self.bitiren(cagrilar, "dur"), kip="gece")
        self.assertEqual(len(cagrilar), 2)
        self.assertEqual(self.harita().madde(self.iki).kutu, "x")

    def test_eski_dur_istegi_yeni_kos_kosusunu_durdurmaz(self) -> None:
        kos.dur_isareti(self.ayar).write_text("dur", encoding="utf-8")
        cagrilar: list[str] = []
        kos.sur(self.ayar, calistir=self.bitiren(cagrilar), kip="kos")
        self.assertEqual(len(cagrilar), 2)

    def test_kos_kipi_limitte_bekleme_durur(self) -> None:
        bekleme: list[float] = []
        son = kos.sur(self.ayar, calistir=lambda *a: (1, "Claude usage limit reached"), kip="kos", uyku=bekleme.append)
        self.assertIn("DUR limit", son)
        self.assertEqual(bekleme, [])
        self.assertEqual(self.harita().madde(self.bir).kutu, "/")

    def test_kos_kipi_gece_dali_acmaz_rapor_yazar(self) -> None:
        cagrilar: list[str] = []
        kos.sur(self.ayar, calistir=self.bitiren(cagrilar), kip="kos")
        self.assertTrue(kos.rapor_yolu(self.ayar).exists())

    def test_bilinmeyen_kip_hata(self) -> None:
        with self.assertRaises(YhHata):
            kos.sur(self.ayar, calistir=lambda *a: (0, ""), kip="x")

    def test_devret_kipi_komuta_gecirir(self) -> None:
        komutlar: list[list[str]] = []
        kos.devret(self.ayar, baslat=lambda k, g: komutlar.append(k) or 7, kip="kos")
        self.assertEqual(komutlar[0][komutlar[0].index("--kip") + 1], "kos")


if __name__ == "__main__":
    unittest.main()


class KosBekciTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        self.baslayan: list[list[str]] = []

    def baslat(self, komut: list[str], gunluk: Any) -> int:
        self.baslayan.append(komut)
        return 777

    def yaz(self, olay_adi: str, **v: Any) -> None:
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, olay_adi, **v)

    def bekci(self, canli: bool = False) -> str:
        # sahte pid'in kimliği gerçek sisteme sorulmaz: CI'da 4242 numaralı başka bir süreç varsa "başka" sayılıyordu (P28 CI)
        return kos.bekci(self.ayar, baslat=self.baslat, canli=lambda pid: canli, dogum=lambda pid: None)

    def test_hic_kosu_yoksa_baslatmaz(self) -> None:
        self.assertTrue(self.bekci().startswith("BAŞLATMADI"))
        self.assertEqual(self.baslayan, [])

    def test_olu_surucuyu_yeniden_baslatir(self) -> None:
        self.yaz("kos_devret", pid=999999, azami=5, kip="gece")
        s = self.bekci()
        self.assertTrue(s.startswith("BAŞLATILDI"), s)
        self.assertEqual(len(self.baslayan), 1)

    def test_canli_surucuye_dokunmaz(self) -> None:
        self.yaz("kos_devret", pid=4242, azami=5, kip="gece")
        self.assertEqual(self.bekci(canli=True), "SÜRÜYOR pid 4242")
        self.assertEqual(self.baslayan, [])

    def test_ayni_pid_baska_surec_ise_yeniden_baslatir(self) -> None:
        """P28 CI: pid yaşıyor ama doğum zamanı kayıttan çok farklıysa o pid başka bir süreçtir; bekçi kimliği
        enjekte edilen `dogum` ile denetler (gerçek sisteme sormaz)."""
        self.yaz("kos_devret", pid=4242, azami=5, kip="gece")
        s = kos.bekci(self.ayar, baslat=self.baslat, canli=lambda pid: True, dogum=lambda pid: 1.0)
        self.assertTrue(s.startswith("BAŞLATILDI"), s)
        self.assertEqual(len(self.baslayan), 1)

    def test_limit_ve_azami_turdan_sonra_baslatir(self) -> None:
        for neden in ("DUR azami tur doldu", "DUR limit: hafta limiti ≥ %95"):
            self.baslayan.clear()
            self.yaz("kos_devret", pid=1, azami=5, kip="gece")
            self.yaz("kos_sur_bitti", neden=neden)
            self.assertTrue(self.bekci().startswith("BAŞLATILDI"), neden)
            self.assertEqual(len(self.baslayan), 1)

    def test_plan_bitti_ve_kisi_kararinda_baslatmaz(self) -> None:
        for neden in ("DUR plan bitti", "DUR dur isteği (kişi döndü)", "DUR kişi: 2 soru bekliyor"):
            self.yaz("kos_devret", pid=1, azami=5, kip="gece")
            self.yaz("kos_sur_bitti", neden=neden)
            self.assertTrue(self.bekci().startswith("BAŞLATMADI"), neden)
        self.assertEqual(self.baslayan, [])

    def test_hazir_is_yoksa_baslatmaz(self) -> None:
        self.yaz("kos_devret", pid=1, azami=5, kip="gece")
        self.yaz("kos_sur_bitti", neden="DUR azami tur doldu")
        h = self.harita()
        for m in list(h.maddeler.values()):
            islem.bitti(self.ayar, m.id, "test 1/1")
        s = self.bekci()
        self.assertTrue(s.startswith("BAŞLATMADI: hazır iş yok"), s)
        self.assertEqual(self.baslayan, [])

    def test_kos_kipi_ve_dur_isareti_baslatmaz(self) -> None:
        self.yaz("kos_devret", pid=1, azami=5, kip="kos")
        self.assertIn("gece kipi değil", self.bekci())
        self.yaz("kos_devret", pid=1, azami=5, kip="gece")
        kos.dur_iste(self.ayar)
        self.assertIn("dur isteği", self.bekci())
        self.assertEqual(self.baslayan, [])
