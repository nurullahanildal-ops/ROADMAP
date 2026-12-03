"""MOT-VRM-20a: bekleyen soruların yaşı ve cevap süresi ölçümü."""

from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta

from tests.ornek import KasaTesti
from yolharitasi import beyin, olay, soruyas

T0 = datetime.fromisoformat("2026-12-01T10:00:00+03:00")


def _o(olay_: str, mid: str, saat: float, **ek: object) -> dict[str, object]:
    return {"zaman": (T0 + timedelta(hours=saat)).isoformat(), "olay": olay_, "id": mid, **ek}


class HesapTesti(unittest.TestCase):
    def test_yas_ve_cevap_suresi(self) -> None:
        s = soruyas.hesapla(
            [
                _o("soru", "a", 0),
                _o("soru", "b", 1),
                _o("soru", "a", 2),  # yeniden sorma yaşı sıfırlamaz
                _o("cevap", "a", 4),
                _o("kos_kaydet", "c", 5, sonuc="soru"),
                _o("kos_kaydet", "d", 5, sonuc="bitti"),  # soru değil
                _o("cevap", "z", 6),  # sorusuz cevap sayılmaz
                _o("soru", "a", 10),  # cevaptan sonra yeniden açılan soru
            ]
        )
        self.assertEqual(s.cevap, [timedelta(hours=4)])
        self.assertEqual(s.ortanca(), timedelta(hours=4))
        self.assertEqual(set(s.acik), {"a", "b", "c"})
        simdi = T0 + timedelta(days=3, hours=1)
        self.assertEqual(s.yas("b", simdi), timedelta(days=3))
        self.assertEqual(s.yas("a", simdi), timedelta(days=2, hours=15))
        self.assertIsNone(s.yas("d", simdi))

    def test_bozuk_zaman_ve_bos(self) -> None:
        s = soruyas.hesapla([{"zaman": "bozuk", "olay": "soru", "id": "a"}, {"olay": "soru"}])
        self.assertEqual(s.acik, {})
        self.assertIsNone(s.ortanca())

    def test_sure_metni(self) -> None:
        self.assertEqual(soruyas.sure_metni(timedelta(days=2, hours=5)), "2 gün")
        self.assertEqual(soruyas.sure_metni(timedelta(hours=3, minutes=10)), "3 saat")
        self.assertEqual(soruyas.sure_metni(timedelta(seconds=20)), "1 dk")


class BekleyenSoruTesti(KasaTesti):
    def test_bekleyen_soruda_yas_ve_ortanca(self) -> None:
        s = beyin.sor(self.ayar, "bekleyen_sorular")
        self.assertNotIn("bekliyor:", s)  # olay yoksa yaş uydurulmaz
        self.assertNotIn("ortanca", s)
        mid = self.harita().madde("ui-ajn-2a").id
        eski = (datetime.now().astimezone() - timedelta(days=5)).isoformat()
        sorudan = (datetime.now().astimezone() - timedelta(days=9)).isoformat()
        cevaptan = (datetime.now().astimezone() - timedelta(days=7)).isoformat()
        gunluk = self.ayar.durum_dizini / olay.GUNLUK
        gunluk.parent.mkdir(parents=True, exist_ok=True)
        with gunluk.open("a", encoding="utf-8") as f:
            for k in (
                {"zaman": sorudan, "olay": "soru", "id": "baska"},
                {"zaman": cevaptan, "olay": "cevap", "id": "baska"},
                {"zaman": eski, "olay": "soru", "id": mid},
            ):
                f.write(json.dumps(k, ensure_ascii=False) + "\n")
        s = beyin.sor(self.ayar, "bekleyen_sorular")
        self.assertIn("UI-AJN-2a: düğme her ajanda mı", s)
        self.assertIn("bekliyor: 5 gün", s)
        self.assertIn("ortanca cevap süresi 2 gün (1 cevap)", s)


if __name__ == "__main__":
    unittest.main()
