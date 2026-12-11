"""EKO-IDX-4a: büyük ağaçta ilk ve artımlı indeks süresi; Windows yol uç durumları.

Takımda küçük ağaç taranır. 100k ölçümü:
    YH_BUYUK_DOSYA=100000 py -3.12 -m unittest tests.test_eko_indeks_buyuk
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path

from yolharitasi.eko import indeks

DOSYA = int(os.environ.get("YH_BUYUK_DOSYA", "2000"))


def _uzun(yol: Path) -> str:
    """260 karakter sınırını ve sondaki nokta / boşluk kırpmasını aşan yazım."""
    return f"\\\\?\\{yol}" if os.name == "nt" else str(yol)


class _Agac(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(gecici.cleanup)
        ust = Path(gecici.name).resolve()
        self.kok = ust / "proje"
        self.kok.mkdir()
        self._yaz(".yolharitasi.toml", f"[eko]\nindeks_koku = '{ust / 'indeks'}'\n")

    def _yaz(self, ad: str, metin: str) -> Path:
        yol = self.kok / ad
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(metin.encode("utf-8"))
        return yol

    def _ozetler(self, db: Path) -> dict[str, str]:
        with closing(sqlite3.connect(db)) as bag:
            return dict(bag.execute("SELECT yol, sha256 FROM dosya"))


class BuyukAgacTest(_Agac):
    def _tara(self, ad: str) -> indeks.Sonuc:
        basla = time.perf_counter()
        sonuc = indeks.indeksle(self.kok)
        sure = time.perf_counter() - basla
        if "YH_BUYUK_DOSYA" in os.environ:
            print(f"{ad}: {sonuc.dosya} dosya, {sonuc.okunan} okunan, {sure:.1f} sn", file=sys.stderr)
        return sonuc

    def test_ilk_tarama_hepsini_artimli_yalniz_degiseni_okur(self) -> None:
        for k in range(0, DOSYA, 100):
            klasor = self.kok / f"k{k // 100:04}"
            klasor.mkdir()
            for i in range(k, min(k + 100, DOSYA)):
                if i % 4:
                    (klasor / f"d{i}.txt").write_bytes(b"%d\n" % i)
                else:  # dörtte biri ayrıştırılır: kenar ve sembol maliyeti ölçüme girer
                    (klasor / f"m{i}.py").write_bytes(b"from . import m0\n\n\ndef f%d():\n    pass\n" % i)
        ilk = self._tara("ilk")
        self.assertEqual((ilk.dosya, ilk.okunan, ilk.atlanan), (DOSYA + 1, DOSYA + 1, ()))

        ayni = self._tara("artımlı, değişiklik yok")
        self.assertEqual((ayni.dosya, ayni.okunan), (DOSYA + 1, 0))

        for i in range(1, 41, 4):
            self._yaz(f"k0000/d{i}.txt", "değişti")
        (self.kok / "k0000" / "d2.txt").unlink()
        self._yaz("k0000/yeni.txt", "yeni")
        degisen = self._tara("artımlı, 10 değişen + 1 yeni + 1 silinen")
        self.assertEqual((degisen.dosya, degisen.okunan), (DOSYA + 1, 11))


class WindowsYolTest(_Agac):
    def test_bosluk_turkce_ve_ozel_karakterli_adlar(self) -> None:
        adlar = {"boş luk/ğüşİöç.txt", "a#b %20 (1)/[x] & 'y'.txt", "漢字/😀.txt"}
        for ad in adlar:
            self._yaz(ad, ad)
        sonuc = indeks.indeksle(self.kok)
        ozetler = self._ozetler(sonuc.db)
        self.assertEqual(set(ozetler), adlar | {".yolharitasi.toml"})  # ayraç her sistemde `/`
        for ad in adlar:
            self.assertEqual(ozetler[ad], hashlib.sha256(ad.encode()).hexdigest())
        self.assertEqual(indeks.indeksle(self.kok).okunan, 0)

    def test_yalniz_harf_buyuklugu_degisen_ad_yeni_adla_kaydedilir(self) -> None:
        self._yaz("Alt/Dosya.txt", "bir")
        indeks.indeksle(self.kok)
        (self.kok / "Alt" / "Dosya.txt").rename(self.kok / "Alt" / "dosya.txt")
        sonuc = indeks.indeksle(self.kok)
        self.assertEqual(set(self._ozetler(sonuc.db)), {".yolharitasi.toml", "Alt/dosya.txt"})
        self.assertEqual(sonuc.okunan, 1)

    def test_260_karakteri_asan_yol_taramayi_durdurmaz(self) -> None:
        goreli = "/".join(["u" * 60] * 5) + "/dip.txt"
        yol = self.kok / goreli
        os.makedirs(_uzun(yol.parent))
        with open(_uzun(yol), "wb") as f:
            f.write(b"dip")
        sonuc = indeks.indeksle(self.kok)
        ozetler = self._ozetler(sonuc.db)
        # uzun yol desteği kapalı makinede dosya (ya da üst klasörü) atlananlara düşer, sessizce kaybolmaz
        if goreli in ozetler:
            self.assertEqual(ozetler[goreli], hashlib.sha256(b"dip").hexdigest())
        else:
            self.assertTrue(any(goreli.startswith(a) for a in sonuc.atlanan), sonuc.atlanan)

    @unittest.skipUnless(os.name == "nt", "sondaki nokta / boşluk kırpması Windows'a özgü")
    def test_sonu_nokta_ya_da_bosluk_olan_ad_atlanir(self) -> None:
        for ad in ("nokta.", "bosluk "):
            with open(_uzun(self.kok / ad), "wb") as f:
                f.write(b"x")
        sonuc = indeks.indeksle(self.kok)
        self.assertEqual(set(sonuc.atlanan), {"nokta.", "bosluk "})
        self.assertEqual(set(self._ozetler(sonuc.db)), {".yolharitasi.toml"})

    @unittest.skipUnless(os.name == "nt", "sondaki nokta / boşluk kırpması Windows'a özgü")
    def test_sonu_noktali_ad_komsunun_icerigiyle_kaydedilmez(self) -> None:
        self._yaz("komsu", "komsu")
        self._yaz("Alt/dosya.txt", "komsu")
        for goreli in ("komsu.", "komsu ", "Alt./dosya.txt"):
            os.makedirs(_uzun((self.kok / goreli).parent), exist_ok=True)
            with open(_uzun(self.kok / goreli), "wb") as f:
                f.write(b"kendi")
        sonuc = indeks.indeksle(self.kok)
        self.assertEqual(set(sonuc.atlanan), {"komsu.", "komsu ", "Alt."})
        self.assertEqual(set(self._ozetler(sonuc.db)), {".yolharitasi.toml", "komsu", "Alt/dosya.txt"})

    @unittest.skipUnless(os.name == "nt", "bayt aralığı kilidi Windows'ta okumayı engeller")
    def test_kilitli_dosya_atlanir_tarama_surer(self) -> None:
        import msvcrt

        kilitli = self._yaz("kilitli.txt", "gizli")
        self._yaz("acik.txt", "acik")
        with kilitli.open("r+b") as f:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 5)
            try:
                sonuc = indeks.indeksle(self.kok)
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 5)
        self.assertEqual(sonuc.atlanan, ("kilitli.txt",))
        self.assertEqual(set(self._ozetler(sonuc.db)), {".yolharitasi.toml", "acik.txt"})

    @unittest.skipUnless(os.name == "nt", "büyük / küçük harf ayrımsız dosya sistemi")
    def test_kok_baska_harf_ve_ayracla_verilse_de_ayni_indeks(self) -> None:
        baska = Path(str(self.kok).upper().replace("\\", "/"))
        self.assertEqual(indeks.db_yolu(baska), indeks.db_yolu(self.kok))


if __name__ == "__main__":
    unittest.main()
