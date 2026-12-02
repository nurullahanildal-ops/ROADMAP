"""MOT-KOS-63b (F-0044): bayraklı kapanış koşu durumu, devir kartı ve yapılanlar raporunda görünür."""

from __future__ import annotations

import unittest

from yolharitasi.yapilanlar import bayrakli, metin


class _M:
    kod = "X-1"


class _H:
    maddeler = {"a": _M()}


class BayrakGorunur(unittest.TestCase):
    def test_bayrakli_son_kayit_ve_not(self) -> None:
        kayit = [
            {"olay": "kos_kaydet", "id": "a", "sonuc": "tamam"},
            {"olay": "kos_kaydet", "id": "a", "sonuc": "tamam", "bayrak": "bulgu", "bayrak_not": "ilk  not"},
            {"olay": "kos_deneme", "id": "a", "bayrak": "uyum"},
            {"olay": "kos_kaydet", "id": "yok", "bayrak": "uyum"},
        ]
        self.assertEqual(bayrakli(_H(), kayit), ["X-1: uyum", "yok: uyum"])  # type: ignore[arg-type]
        self.assertEqual(bayrakli(_H(), kayit[1:2]), ["X-1: bulgu — ilk not"])  # type: ignore[arg-type]

    def test_bayraksiz_bos(self) -> None:
        self.assertEqual(bayrakli(_H(), [{"olay": "kos_kaydet", "id": "a"}]), [])  # type: ignore[arg-type]

    def test_rapor_metni_bayrak_satiri(self) -> None:
        v = {"tum": False, "olay_sayisi": 0, "amaca_gore": {}, "iptal": [], "sorunlar": [], "kararlar": [], "askida": [],
             "kapanmayan": [], "bayrakli": ["X-1: bulgu — not"], "ilerleme": {"bitti": 0, "iptal": 0, "acik": 0}}
        self.assertIn("- Bayrak X-1: bulgu — not", metin(v))
        v["bayrakli"] = []
        self.assertNotIn("Bayrak", metin(v))


if __name__ == "__main__":
    unittest.main()
