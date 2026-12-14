"""MOT-KOS-77a: durum satırı kaç ajanın çalıştığını ve nedenini gösterir."""

from __future__ import annotations

import os
import shutil
import unittest
from unittest import mock

from tests import test_esdongu_71c as e71
from tests.ornek import KasaTesti
from yolharitasi import islem, kos, yuva
from yolharitasi.ayar import Ayar


class YuvaOzetTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        kimlikler = [islem.ekle(self.ayar, "BE-YUV", f"İş {i}") for i in range(2)]
        h = self.harita()
        self.m = [h.madde(k) for k in kimlikler]
        self.a = self.ayar
        self.a.ham.setdefault("kos", {})["paralel"] = 3

    def test_kayit_yoksa_bos(self) -> None:
        self.assertEqual(yuva.ozet(self.a), "")

    def test_ozet_ve_bos_neden(self) -> None:
        yuva.ozet_yaz(self.a, 3, "oto: tavan 3 (sınama geçti)", 2, "DUR çakışmasız hazır iş yok", lambda: 100.0)
        self.assertEqual(yuva.ozet(self.a), "2/3 ajan · oto: tavan 3 (sınama geçti) · boş: çakışmasız hazır iş yok")
        yuva.ozet_yaz(self.a, 2, "kişinin seçimi", 2, "", lambda: 100.0)
        self.assertEqual(yuva.ozet(self.a), "2/2 ajan · kişinin seçimi")
        # yuvalar doluysa boş nedeni gösterilmez
        yuva.ozet_yaz(self.a, 1, "oto: tavan 1, limit (5 saat %85 ≥ %80)", 1, "BEKLE seri iş tek başına yürür")
        self.assertEqual(yuva.ozet(self.a), "1/1 ajan · oto: tavan 1, limit (5 saat %85 ≥ %80)")

    def test_durum_satiri_basinda_ajan_sayisi(self) -> None:
        kos.canli_surucu(self.a, os.getpid(), lambda: 100.0)
        yuva.ac(self.a, 1, self.m[0], "sonnet", "medium", "sürücü", lambda: 100.0)
        yuva.ozet_yaz(self.a, 2, "oto: tavan 2 (sınama geçti)", 1, "BEKLE seri iş tek başına yürür", lambda: 100.0)
        s = kos.durum_satiri(self.a, lambda: 110.0)
        self.assertTrue(s.startswith("kos ▶ 1/2 ajan · oto: tavan 2"), s)
        self.assertIn("boş: seri iş tek başına yürür", s)
        self.assertIn(f" | yuva 1 · {self.m[0].kod}", s)

    def test_hic_ajan_yokken_neden_gorunur(self) -> None:
        kos.canli_surucu(self.a, os.getpid(), lambda: 100.0)
        yuva.ozet_yaz(self.a, 2, "kişinin seçimi", 0, "DUR hazır iş yok", lambda: 100.0)
        self.assertEqual(kos.durum_satiri(self.a, lambda: 110.0), "kos ▶ 0/2 ajan · kişinin seçimi · boş: hazır iş yok")

    def test_degismeyen_kayit_yeniden_yazilmaz(self) -> None:
        yuva.ozet_yaz(self.a, 2, "x", 1, "", lambda: 100.0)
        g1 = kos.canli_oku(self.a).get("guncelleme")
        yuva.ozet_yaz(self.a, 2, "x", 1, "", lambda: 200.0)
        self.assertEqual(kos.canli_oku(self.a).get("guncelleme"), g1)


class CanliKayitYarisi(KasaTesti):
    """P23 tam takımı (2026-12-14): Windows'ta canlı kayıt yer değiştirirken okuyucu PermissionError aldı ve boş kayıt
    döndü (özet boş göründü); yazıcı da tek denemede vazgeçiyordu. İkisi de kısa arayla yeniden dener."""

    def test_okuyucu_gecici_izin_hatasinda_yeniden_dener(self) -> None:
        ayar = self.ayar
        yuva.ozet_yaz(ayar, 2, "kişinin seçimi", 2, "", lambda: 100.0)
        hedef = str(kos.canli_yolu(ayar))
        sinif = type(kos.canli_yolu(ayar))
        gercek = sinif.read_text
        sayac = {"n": 0}

        def bir_kez_kilitli(p, *a, **k):  # type: ignore[no-untyped-def]
            if sayac["n"] == 0 and os.fspath(p) == hedef:
                sayac["n"] += 1
                raise PermissionError(13, "Erişim engellendi")
            return gercek(p, *a, **k)

        with mock.patch.object(sinif, "read_text", bir_kez_kilitli):
            self.assertEqual(yuva.ozet(ayar), "2/2 ajan · kişinin seçimi")
        self.assertEqual(sayac["n"], 1)

    def test_dosya_yoksa_beklemeden_bos(self) -> None:
        self.assertEqual(kos.canli_oku(self.ayar), {})

    def test_yazici_gecici_izin_hatasinda_yeniden_dener(self) -> None:
        gercek = os.replace
        sayac = {"n": 0}

        def bir_kez_kilitli(a, b):  # type: ignore[no-untyped-def]
            if sayac["n"] == 0:
                sayac["n"] += 1
                raise PermissionError(13, "Erişim engellendi")
            return gercek(a, b)

        with mock.patch.object(kos.os, "replace", bir_kez_kilitli):
            yuva.ozet_yaz(self.ayar, 3, "oto", 1, "", lambda: 100.0)
        self.assertEqual(yuva.ozet(self.ayar), "1/3 ajan · oto")
        artik = [p.name for p in kos.canli_yolu(self.ayar).parent.glob(f"{kos.canli_yolu(self.ayar).name}.*.tmp")]
        self.assertEqual(artik, [])


class SurucuOzetTesti(e71.EsDonguTesti):
    """Gerçek eşzamanlı döngü: iş sürerken canlı kayıtta `2/2 ajan`."""

    # 71c'nin testleri burada yeniden koşmasın
    test_iki_yuva_ayni_anda_cakisan_beklemede = None  # type: ignore[assignment]
    test_birlesim_cakismasi_seri_yeniden_dener = None  # type: ignore[assignment]
    test_paralel_1_eski_yol = None  # type: ignore[assignment]

    def sahte(self, a: Ayar, istem: str, model: str, efor: str, yuva_no: int) -> tuple[int, str]:
        with self.kilit:
            self.gorulen.append(yuva.ozet(self.a))
        return super().sahte(a, istem, model, efor, yuva_no)

    def test_surucu_ozet_yazar(self) -> None:
        self.gorulen: list[str] = []
        self.ekle("motor/zz_a.py")
        self.ekle("motor/zz_b.py")
        self.ekle("motor/zz_a.py")
        self.calistir()
        self.assertTrue(any(x.startswith("2/2 ajan · kişinin seçimi") for x in self.gorulen), self.gorulen)
        self.assertIsNone(kos.canli_oku(self.a).get("genislik"))  # koşu bitince artık kayıt kalmaz


if __name__ == "__main__":
    unittest.main()
