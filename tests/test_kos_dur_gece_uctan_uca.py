from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay


class KosDurGeceUctanUcaTesti(KasaTesti):
    """MOT-KOS-36g: gece kipi (limit beklemesi, dur isteğini yok sayma) + bekçi + kos kipi (dur isteği, kişi dönüşü)."""

    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.isler = [
            islem.ekle(self.ayar, "BE-KOS", ad, alanlar={"kabul": "çıktı doğru"})
            for ad in ("Birinci iş", "İkinci iş", "Üçüncü iş", "Dördüncü iş")
        ]
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        self.baslayan: list[list[str]] = []

    def kutu(self, i: int) -> str:
        return self.harita().madde(self.isler[i]).kutu

    def olaylar(self) -> list[str]:
        return [str(k.get("olay")) for k in olay.oku(self.ayar.durum_dizini)]

    def bekci(self) -> str:
        return kos.bekci(self.ayar, baslat=lambda k, g: self.baslayan.append(k) or 777, canli=lambda pid: False)

    def bitiren(self, cagrilar: list[str], dur_tur: int = 0, limit_ilk: bool = False) -> Any:
        """Her çağrı paketteki maddeyi bitirir; `dur_tur` (1 tabanlı) çağrısında kişi `yh kos dur` der."""

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            cagrilar.append(istem)
            if limit_ilk and len(cagrilar) == 1:
                bilgi = {"rateLimitType": "five_hour", "utilization": 1.0, "resetsAt": 4000}
                satir = {"type": "rate_limit_event", "rate_limit_info": bilgi}
                return 1, json.dumps(satir)
            kimlik = next(i for i in self.isler if f"PAKET {self.harita().madde(i).kod}" in istem)
            islem.bitti(ayar, kimlik, "test 1/1")
            if dur_tur and len(cagrilar) == dur_tur:
                kos.dur_iste(ayar)
            return 0, "durum: bitti"

        return sahte

    def test_gece_bekler_dur_yok_sayilir_bekci_baslatir_kos_durur_kisi_doner(self) -> None:
        # 1) gece kipi: ilk çağrı limite takılır, bekler, sonra sürer; çağrı 2'de gelen dur isteği yok sayılır
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[kos]\nmotor = "claude"\n', encoding="utf-8", newline="\n")
        simdi = [1000.0]
        uykular: list[float] = []

        def uyu(sn: float) -> None:
            uykular.append(sn)
            simdi[0] += sn

        olay.yaz(self.ayar.durum_dizini, "kos_devret", pid=1, azami=3, kip="gece")
        cagrilar: list[str] = []
        son = kos.sur(
            self.ayar,
            calistir=self.bitiren(cagrilar, dur_tur=2, limit_ilk=True),
            azami=3,
            uyku=uyu,
            saat=lambda: simdi[0],
            dal_ac=False,
            kip="gece",
        )
        self.assertEqual(len(uykular), 1)
        self.assertGreaterEqual(uykular[0], 3000)
        self.assertIn("kos_limit_bekle", self.olaylar())
        self.assertIn("azami tur doldu", son)
        self.assertEqual([self.kutu(i) for i in range(4)], ["x", "x", " ", " "])
        self.assertFalse(kos.dur_isareti(self.ayar).exists(), "gece koşusu sonunda işaret silinir")

        # 2) bekçi: sürücü ölü, azami tur doldu, hazır iş var -> yeniden başlatır
        self.assertTrue(self.bekci().startswith("BAŞLATILDI"))
        self.assertEqual(len(self.baslayan), 1)

        # 3) kişi dönüp dur der: bekçi artık başlatmaz
        kos.dur_iste(self.ayar)
        self.assertIn("dur isteği", self.bekci())
        self.assertEqual(len(self.baslayan), 1)

        # 4) kos kipi: eski istek yeni koşuyu durdurmaz; çağrı 1'de yeni dur isteği gelir, eldeki biter, koşu durur
        cagrilar = []
        son = kos.sur(self.ayar, calistir=self.bitiren(cagrilar, dur_tur=1), kip="kos")
        self.assertEqual(len(cagrilar), 1)
        self.assertIn("dur isteği (kişi döndü)", son)
        self.assertEqual([self.kutu(i) for i in range(4)], ["x", "x", "x", " "])
        self.assertFalse(kos.dur_isareti(self.ayar).exists())

        # 5) bekçi kişi kararı olan çıkışı yeniden başlatmaz
        kos.dur_isareti(self.ayar).unlink(missing_ok=True)
        s = self.bekci()
        self.assertTrue(s.startswith("BAŞLATMADI"), s)
        self.assertEqual(len(self.baslayan), 1)

        # 6) kişi dönüşü: yeni kos koşusu kalan işi bitirir, plan biter
        cagrilar = []
        son = kos.sur(self.ayar, calistir=self.bitiren(cagrilar), kip="kos")
        self.assertEqual(len(cagrilar), 1)
        self.assertEqual(self.kutu(3), "x")
        self.assertNotIn("dur isteği", son)


if __name__ == "__main__":
    unittest.main()


class KosDurKisiGeceTesti(KosDurGeceUctanUcaTesti):
    """MOT-HRT-31a: `dur --kisi` gece kipinde de durdurur, eldeki madde kesilmez."""

    def test_kisi_isareti_gece_kipini_madde_arasinda_durdurur(self) -> None:
        cagrilar: list[str] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            cagrilar.append(istem)
            kimlik = next(i for i in self.isler if f"PAKET {self.harita().madde(i).kod}" in istem)
            kos.dur_iste(ayar, kisi=True)  # madde sürerken istek gelir
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        son = kos.sur(self.ayar, calistir=sahte, azami=4, dal_ac=False, kip="gece")
        self.assertEqual(len(cagrilar), 1)
        self.assertIn("dur isteği (kişi döndü)", son)
        self.assertEqual([self.kutu(i) for i in range(4)], ["x", " ", " ", " "], "eldeki madde bitti, kesilmedi")
        self.assertFalse(kos.dur_isareti(self.ayar).exists())

    def test_duz_dur_gece_kipinde_yine_yok_sayilir(self) -> None:
        self.assertIn("kişi", kos.dur_iste(self.ayar, kisi=True))
        self.assertEqual(kos.dur_isareti(self.ayar).read_text(encoding="utf-8"), "kisi")
        kos.dur_iste(self.ayar)
        self.assertEqual(kos.dur_isareti(self.ayar).read_text(encoding="utf-8"), "dur")
