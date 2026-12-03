"""MOT-KOS-93c: onarım sınırı. Sağlık turu aynı onarımı (tür + madde) iki kez yaparsa koşu tek ajana iner (hız 1), madde
üzerinde sorun açılır, kişiye tek satır uyarı olayı yazılır; tetik bir kez olur."""

from __future__ import annotations

import time

from tests.test_denetci_93b import OLU, _canli
from tests.test_paralel_guvence_78 import GitKasa
from yolharitasi import denetci, islem, yuva
from yolharitasi.harita import Harita


class OnarimSiniriTesti(GitKasa):
    def basla(self, dosya: str) -> tuple[str, str]:
        mid = self.ekle(dosya)
        islem._kutu(self.a, mid, "/")
        return mid, Harita.yukle(self.a).madde(mid).kod

    def tur(self) -> list[dict[str, str]]:
        return denetci.saglik_turu(self.a, (), saat=time.time, pid_canli=_canli, durdur=lambda _p: None)

    def olu_yuva(self, mid: str) -> None:
        islem_kutu = Harita.yukle(self.a).madde(mid)
        yuva.ac(self.a, 1, islem_kutu, "sonnet", "medium", "iş ağacı")
        yuva.pid_yaz(self.a, 1, OLU)

    def yeniden_basla(self, mid: str) -> None:
        islem._kutu(self.a, mid, "/")
        self.olu_yuva(mid)

    def test_ilk_onarimda_tetik_yok(self) -> None:
        mid, _ = self.basla("a.py")
        self.olu_yuva(mid)
        rapor = self.tur()
        self.assertNotIn("onarim_siniri", [r["tur"] for r in rapor])
        self.assertIsNone(yuva.hiz_oku(self.a))
        self.assertFalse(self.olaylar("onarim_siniri"))

    def test_ayni_hata_iki_kez_tek_ajana_iner_sorun_uyari(self) -> None:
        yuva.hiz_yaz(self.a, "3")
        mid, kod = self.basla("a.py")
        self.olu_yuva(mid)
        self.tur()
        self.yeniden_basla(mid)
        rapor = self.tur()
        sinir = [r for r in rapor if r["tur"] == "onarim_siniri"]
        self.assertEqual(len(sinir), 1)
        self.assertEqual(sinir[0]["kod"], kod)
        self.assertEqual(yuva.hiz_oku(self.a), "1")
        self.assertEqual(yuva.genislik(self.a), 1)
        o = self.olaylar("onarim_siniri")
        self.assertEqual(len(o), 1)
        uyari = o[0]["uyari"]
        self.assertNotIn("\n", uyari)
        self.assertIn("tek ajana indi", uyari)
        self.assertIn("3→1", uyari)
        self.assertTrue(o[0]["sorun"])
        h = Harita.yukle(self.a)
        s = h.sorunlar[o[0]["sorun"]]
        self.assertEqual((s.tur, s.durum, s.madde), ("borc", "acik", mid))
        self.assertEqual(h.madde(mid).kutu, " ")  # sorun maddeyi kilitlemez, kuyruğa dönüş korunur

    def test_tetik_bir_kez(self) -> None:
        mid, _ = self.basla("a.py")
        for _ in range(3):
            self.yeniden_basla(mid)
            self.tur()
        self.assertEqual(len(self.olaylar("onarim_siniri")), 1)
        self.assertEqual(len(Harita.yukle(self.a).sorunlar), 1)

    def test_farkli_maddeler_ayri_sayilir(self) -> None:
        m1, _ = self.basla("a.py")
        m2, _ = self.basla("b.py")
        self.yeniden_basla(m1)
        self.tur()
        self.yeniden_basla(m2)
        self.tur()
        self.assertFalse(self.olaylar("onarim_siniri"))
        self.assertIsNone(yuva.hiz_oku(self.a))

    def test_maddesiz_onarim_sorunsuz_uyari(self) -> None:
        rapor = [{"tur": "kilit_artigi", "kod": "", "neden": "harita.kilit", "sonuc": "silindi"}]
        self.assertEqual(denetci.onarim_siniri(self.a, rapor), [])
        cikti = denetci.onarim_siniri(self.a, rapor)
        self.assertEqual(len(cikti), 1)
        self.assertEqual(yuva.hiz_oku(self.a), "1")
        o = self.olaylar("onarim_siniri")[0]
        self.assertIsNone(o.get("sorun"))
        self.assertNotIn("sorun", o["uyari"])

    def test_esik_ayardan(self) -> None:
        self.a.ham.setdefault("kos", {})["onarim_esigi"] = 3
        rapor = [{"tur": "olu_isci", "kod": "X-1", "neden": "pid", "sonuc": ""}]
        self.assertEqual(denetci.onarim_siniri(self.a, rapor), [])
        self.assertEqual(denetci.onarim_siniri(self.a, rapor), [])
        self.assertEqual(len(denetci.onarim_siniri(self.a, rapor)), 1)

    def test_kuyruga_satiri_sayilmaz(self) -> None:
        rapor = [{"tur": "kuyruga", "kod": "X-1", "neden": "temizlik", "sonuc": "[ ]"}]
        for _ in range(3):
            self.assertEqual(denetci.onarim_siniri(self.a, rapor), [])

