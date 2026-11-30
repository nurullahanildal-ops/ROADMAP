"""Olay günlüğü arşivi (MOT-VRM-9c, R-14): tekrar çalıştırılabilir, güvenli, kimlik ve sıra korunur, silme yok."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path

from yolharitasi import olay
from yolharitasi.hata import YhHata


class OlayArsivTest(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.d = Path(self._td.name) / "_durum"

    def tearDown(self) -> None:
        self._td.cleanup()

    def _doldur(self, n: int, bas: int = 0) -> None:
        for i in range(bas, bas + n):
            olay.yaz(self.d, "deneme", no=i, metin="ğüşİöç")

    def _tum_bayt(self) -> bytes:
        return b"".join(p.read_bytes() for p in olay.parcalar(self.d)) + (self.d / olay.GUNLUK).read_bytes()

    def test_esik_altinda_is_yok(self) -> None:
        self._doldur(3)
        once = (self.d / olay.GUNLUK).read_bytes()
        self.assertIsNone(olay.arsivle(self.d, esik=10**9))
        self.assertEqual((self.d / olay.GUNLUK).read_bytes(), once)
        self.assertEqual(olay.parcalar(self.d), [])

    def test_oku_ayni_sonuc_kimlik_sira_bayt(self) -> None:
        self._doldur(20)
        once_kayit = olay.oku(self.d)
        once_bayt = (self.d / olay.GUNLUK).read_bytes()
        parca = olay.arsivle(self.d, esik=0)
        self.assertIsNotNone(parca)
        assert parca is not None
        self.assertEqual(parca.read_bytes(), once_bayt)  # yeniden yazılmadı, bayt bayt aynı
        self.assertTrue((self.d / olay.GUNLUK).is_file())  # canlı günlük var kalır
        self.assertEqual(olay.oku(self.d), once_kayit)
        self.assertEqual(olay.oku(self.d, arsiv=False), [])

    def test_tekrar_calistirma_ve_parca_sirasi(self) -> None:
        self._doldur(5)
        olay.arsivle(self.d, esik=0)
        self.assertIsNone(olay.arsivle(self.d, esik=0))  # boş canlı günlük: iş yok
        self._doldur(5, bas=5)
        olay.arsivle(self.d, esik=0)
        self._doldur(5, bas=10)
        self.assertEqual([p.name for p in olay.parcalar(self.d)], ["olaylar.000001.jsonl", "olaylar.000002.jsonl"])
        self.assertEqual([k["no"] for k in olay.oku(self.d)], list(range(15)))
        self.assertEqual([k["no"] for k in olay.oku(self.d, arsiv=False)], list(range(10, 15)))

    def test_numara_sirasi_alfabetik_degil(self) -> None:
        a = self.d / olay.ARSIV
        a.mkdir(parents=True)
        (a / "olaylar.000010.jsonl").write_text('{"olay": "b"}\n', encoding="utf-8")
        (a / "olaylar.000009.jsonl").write_text('{"olay": "a"}\n', encoding="utf-8")
        (a / "baska.jsonl").write_text('{"olay": "x"}\n', encoding="utf-8")  # parça değil, okunmaz
        self.assertEqual([k["olay"] for k in olay.oku(self.d)], ["a", "b"])
        self._doldur(1)
        self.assertEqual(olay.arsivle(self.d, esik=0), a / "olaylar.000011.jsonl")

    def test_ozet_ve_yarida_kesilme(self) -> None:
        self._doldur(4)
        olay.yaz(self.d, "baska")
        olay.arsivle(self.d, esik=0)
        oz = json.loads((self.d / olay.ARSIV / olay.OZET).read_text(encoding="utf-8"))
        g = oz["parcalar"][0]
        self.assertEqual((oz["satir"], g["satir"], g["olay"]), (5, 5, {"baska": 1, "deneme": 4}))
        self.assertLessEqual(g["ilk"], g["son"])
        # taşıma bitti, özet yazılamadan kesildi: yeniden çalıştırmak özeti tamamlar, veri değişmez
        (self.d / olay.ARSIV / olay.OZET).unlink()
        once = olay.oku(self.d)
        self.assertIsNone(olay.arsivle(self.d, esik=0))
        self.assertEqual(olay.ozet(self.d), oz)
        self.assertEqual(olay.oku(self.d), once)

    def test_bozuk_ozet_onarilir(self) -> None:
        self._doldur(2)
        olay.arsivle(self.d, esik=0)
        (self.d / olay.ARSIV / olay.OZET).write_text("{bozuk", encoding="utf-8")
        self.assertEqual(olay.ozet(self.d)["satir"], 2)

    def test_parca_ustune_yazilmaz(self) -> None:
        self._doldur(2)
        olay.arsivle(self.d, esik=0)
        self._doldur(2, bas=2)
        a = self.d / olay.ARSIV
        # sıradaki numara (bir yarışta) zaten varsa: durur, üstüne yazmaz, canlı günlüğe dokunmaz
        hedef = a / "olaylar.000002.jsonl"
        orig_parcalar = olay.parcalar
        try:
            olay.parcalar = lambda d: [a / "olaylar.000001.jsonl"]  # type: ignore[assignment]
            hedef.write_text('{"olay": "elle"}\n', encoding="utf-8")
            once = (self.d / olay.GUNLUK).read_bytes()
            with self.assertRaises(YhHata):
                olay.arsivle(self.d, esik=0)
        finally:
            olay.parcalar = orig_parcalar  # type: ignore[assignment]
        self.assertEqual(hedef.read_text(encoding="utf-8"), '{"olay": "elle"}\n')
        self.assertEqual((self.d / olay.GUNLUK).read_bytes(), once)
        self.assertFalse((self.d / olay.ARSIV_KILIT).exists())  # kilit bırakıldı

    def test_eszamanli_yazma_kayipsiz(self) -> None:
        self._doldur(50)
        dur = threading.Event()
        yazilan: list[int] = []

        def yazici() -> None:
            i = 1000
            while not dur.is_set() or i < 1200:
                olay.yaz(self.d, "yaris", no=i)
                yazilan.append(i)
                i += 1

        t = threading.Thread(target=yazici)
        t.start()
        for _ in range(5):
            olay.arsivle(self.d, esik=0)
        dur.set()
        t.join()
        nolar = [k["no"] for k in olay.oku(self.d)]
        self.assertEqual(nolar, list(range(50)) + yazilan)  # kayıp yok, çift yok, sıra aynı
        self.assertTrue(self._tum_bayt().endswith(b"\n"))

    def test_kilit_ad_varsayilan_ayni(self) -> None:
        with olay.Kilit(self.d) as k:
            self.assertEqual(k.yol.name, olay.KILIT)
            with olay.Kilit(self.d, ad=olay.ARSIV_KILIT) as k2:  # ayrı kilit: harita yazıcısı arşivi kilitlemez
                self.assertEqual(k2.yol.name, olay.ARSIV_KILIT)

    def test_arsivle_gerekirse_esik(self) -> None:
        self._doldur(10)
        self.assertIsNone(olay.arsivle_gerekirse(self.d, esik=10**9))
        self.assertEqual(olay.parcalar(self.d), [])
        self.assertIsNotNone(olay.arsivle_gerekirse(self.d, esik=10))
        self.assertEqual(len(olay.parcalar(self.d)), 1)
        self.assertIsNone(olay.arsivle_gerekirse(self.d / "yok", esik=10))  # günlük yok: sessiz

    def test_oku_son_canlida_bulur_yoksa_arsive_iner(self) -> None:
        self._doldur(5)
        olay.yaz(self.d, "nadir", no=99)
        olay.arsivle(self.d, esik=10)
        self._doldur(2, bas=100)
        # "nadir" yalnız arşivde; canlıda aranan bulunamayınca arşive bakılır
        bul = lambda ks: next((k for k in reversed(ks) if k.get("olay") == "nadir"), None)  # noqa: E731
        self.assertEqual(olay.oku_son(self.d, bul)["no"], 99)
        # canlıda varsa arşive inilmez: canlı sonuç döner
        son = lambda ks: next((k for k in reversed(ks) if k.get("olay") == "deneme"), None)  # noqa: E731
        self.assertEqual(olay.oku_son(self.d, son)["no"], 101)


if __name__ == "__main__":
    unittest.main()
