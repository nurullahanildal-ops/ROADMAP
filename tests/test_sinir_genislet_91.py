"""MOT-KOS-91 (K-0234): paket dosya ipucu geçmiş isabetten öğrenilir; yazma sınırı ihlali bir kez otomatik genişletilir."""

from __future__ import annotations

import os
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import dosya_ogren, islem, kos, olay


class DosyaOgrenTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        for y in ("motor/a.py", "motor/b.py", "motor/c.py", "docs/d.md"):
            (self.kok / y).parent.mkdir(parents=True, exist_ok=True)
            (self.kok / y).write_text("x\n", encoding="utf-8")
        islem.alan_ac(self.ayar, "BE-OGR", "Öğren", "BE")
        self.kardes = islem.ekle(self.ayar, "BE-OGR", "Kardeş iş")
        self.m = islem.ekle(self.ayar, "BE-OGR", "Asıl iş", alanlar={"dosyalar": "motor/a.py"})
        self.yabanci = islem.ekle(self.ayar, "BE-OGR", "Başka", alanlar={"dosyalar": "x.py"})
        islem.alan_ac(self.ayar, "BE-UZK", "Uzak", "BE")
        self.uzak = islem.ekle(self.ayar, "BE-UZK", "Uzak iş")

    def _isabet(self, kimlik: str, eksik: list[str], ad: str = "kos_deneme") -> None:
        olay.yaz(self.ayar.durum_dizini, ad, id=kimlik, isabet={"eksik": len(eksik), "eksik_ornek": eksik})

    def test_gecmis_yoksa_bos(self) -> None:
        self.assertEqual(dosya_ogren.ogren(self.ayar, self.harita(), self.harita().madde(self.m)), [])

    def test_kendi_ve_kardes_gecmisinden_ogrenir_kendi_once(self) -> None:
        self._isabet(self.kardes, ["motor/c.py", "motor/b.py"], "kos_kaydet")
        self._isabet(self.m, ["motor/b.py", "motor/a.py", "yol-haritasi/SIMDI.md", "yok.py"])
        olay.yaz(self.ayar.durum_dizini, "yazma_genisledi", id=self.m, dosyalar=["docs/d.md"])
        self._isabet(self.uzak, ["motor/c.py"])  # başka alan: sayılmaz
        h = self.harita()
        y = dosya_ogren.ogren(self.ayar, h, h.madde(self.m))
        # kendi (×3) önce; listede olan (a.py), kasa yolu ve var olmayan dosya elenir
        self.assertEqual(y, ["motor/b.py", "docs/d.md", "motor/c.py"])

    def test_paket_ogrenilen_satiri_ve_isabet_sayar(self) -> None:
        self._isabet(self.m, ["motor/b.py"])
        h = self.harita()
        p = kos.paket(self.ayar, h, h.madde(self.m))
        self.assertIn("okunması muhtemel (geçmiş isabet): motor/b.py", p)
        i = kos.paket_isabeti(self.ayar, h.madde(self.m), ["motor/a.py", "motor/b.py"], ["motor/b.py"])
        self.assertEqual((i["onerilen"], i["ortak"], i["eksik"]), (2, 2, 0))


class SinirGenisletTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        islem.alan_ac(self.ayar, "BE-GNS", "Genişlet", "BE")
        self.kim = islem.ekle(self.ayar, "BE-GNS", "Sınırlı", alanlar={"dosyalar": "src/a.py"})
        with mock.patch.object(kos, "_anlik", return_value={"src/a.py": "h1", "eski.py": "h1"}):
            kos.taban_al(self.ayar, self.kim)

    def _kaydet(self, simdi: dict[str, str], ozet: str = "durum: bitti") -> str:
        with mock.patch.object(kos, "_anlik", return_value=simdi):
            return kos.kaydet(self.ayar, self.kim, ozet)

    def test_ilk_ihlal_genisletilir_madde_kapanir(self) -> None:
        islem.bitti(self.ayar, self.kim, "test 1/1")
        t = self._kaydet({"src/a.py": "h2", "eski.py": "h2"})
        self.assertTrue(t.startswith("TAMAM"), t)
        m = self.harita().madde(self.kim)
        self.assertIn("eski.py", str(m.deger("dosyalar")))
        g = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kos_genislet"]
        self.assertEqual([k["dosyalar"] for k in g], [["eski.py"]])
        self.assertFalse([k for k in olay.oku(self.ayar.durum_dizini) if k.get("sonuc") == "yazma_siniri"])

    def test_ikinci_ihlal_genisletilmez(self) -> None:
        t = self._kaydet({"src/a.py": "h2", "eski.py": "h2"}, "durum: kapanmadı")
        self.assertTrue(t.startswith("TEKRAR") and "yazma sınırı aşıldı" not in t, t)
        t = self._kaydet({"src/a.py": "h2", "eski.py": "h2", "yeni.py": "?h3"}, "durum: yine")
        self.assertTrue(t.startswith("DUR") and "yeni.py" in t and "yazma sınırı" in t, t)
        self.assertNotIn("yeni.py", str(self.harita().madde(self.kim).deger("dosyalar")))

    def test_korunan_yol_genisletilmez(self) -> None:
        ayar = self.ayar  # özellik her çağrıda yeni Ayar verir
        ayar.korunan = ["eski.py"]
        self.assertEqual(kos._sinir_genislet(ayar, self.harita().madde(self.kim), ["eski.py"]), [])
        self.assertNotIn("eski.py", str(self.harita().madde(self.kim).deger("dosyalar")))


if __name__ == "__main__":
    import unittest

    unittest.main()
