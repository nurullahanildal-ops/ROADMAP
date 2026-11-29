from __future__ import annotations

import shutil
import threading
import unittest

from tests.ornek import KasaTesti
from yolharitasi import ara, duraklat, islem, kos, olay


class SurucuDuraklatTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-SUR", "Sür", "BE")
        self.bir = islem.ekle(self.ayar, "BE-SUR", "Birinci iş")
        self.iki = islem.ekle(self.ayar, "BE-SUR", "İkinci iş")

    def olaylar(self, ad: str) -> list[dict[str, object]]:
        return [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == ad]

    def test_duraklatilan_isci_deneme_sayilmaz_surucu_durur(self) -> None:
        cagrilar: list[str] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kod = istem.split("PAKET ", 1)[1].split()[0]
            cagrilar.append(kod)
            duraklat.duraklat(ayar, kod)  # işçi çalışırken kişi duraklatır
            return 0, "durum: kapanmadı"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertEqual(len(cagrilar), 1)  # ikinci madde başlamadı
        self.assertIn("duraklatıldı", son)
        m = self.harita().madde(self.bir) if cagrilar[0] == self.harita().madde(self.bir).kod else self.harita().madde(self.iki)
        self.assertEqual(kos.denemeler(self.ayar, m.id), 0)
        self.assertEqual(self.olaylar("kos_deneme"), [])
        self.assertEqual(len(self.olaylar("kos_duraklat")), 1)
        self.assertNotEqual(self.harita().etkin(m), "x")

    def test_bekci_sure_dolunca_isci_sonlanir_mekanik_ara(self) -> None:
        m = self.harita().madde(self.bir)
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "BE › Sür")
        duraklat.duraklat(self.ayar, m.kod)

        class Surec:
            oldu = False

            def kill(self) -> None:
                self.oldu = True

        p = Surec()
        saatler = iter([100.0, 100.0, 130.0, 170.0, 170.0, 170.0])
        self.ayar.ham.setdefault("kos", {})["duraklat_sn"] = 60
        # ilk bakış 100'de görür; 130'da süre dolmadı; 170'te doldu
        self.assertTrue(kos.duraklat_bekcisi(self.ayar, p, threading.Event(), aralik=0.0, saat=lambda: next(saatler)))
        self.assertTrue(p.oldu)
        self.assertEqual(len(self.olaylar("duraklat_mekanik")), 1)
        self.assertTrue(any("duraklatıldı" in s for s in ara.oku(self.ayar, m.id)))

    def test_bekci_isci_kendi_yazdiysa_mekanik_yok(self) -> None:
        m = self.harita().madde(self.bir)
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "BE › Sür")
        duraklat.duraklat(self.ayar, m.kod)
        ara.yaz(self.ayar, m.kod, "kendi yazdım", "")
        self.assertFalse(duraklat.mekanik_ara(self.ayar, m.id, m.kod, 0.0))
        self.assertEqual(self.olaylar("duraklat_mekanik"), [])

    def test_bekci_duraklatma_yoksa_bekler_ve_biter(self) -> None:
        m = self.harita().madde(self.bir)
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "BE › Sür")
        bitti = threading.Event()
        bitti.set()
        self.assertFalse(kos.duraklat_bekcisi(self.ayar, object(), bitti, aralik=0.0))


if __name__ == "__main__":
    unittest.main()
