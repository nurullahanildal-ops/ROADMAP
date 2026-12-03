"""MOT-BAS-118 önlem (ders: Miras alınan test sınıfına eklenen test alt sınıfta da koşar).

Başka test dosyasındaki sınıfı miras alan test sınıfı, oradan gelen `test_*` yöntemlerini kendi kurulumuyla yeniden koşar;
taban dosyaya eklenen yeni test alt sınıfta belirlenimci kırmızı olabilir. Kural: başka dosyadan gelen her `test_*` alt
sınıfta kapatılır (`= None`) ya da yeniden yazılır. Taban dosyaya test eklenince bu denetim kapatılmamış adı gösterir.
"""

from __future__ import annotations

import importlib
import inspect
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


def _test_modulleri() -> list[str]:
    return [f"tests.{p.stem}" for p in sorted((KOK / "tests").glob("test_*.py"))]


def miras_ihlalleri(sinif: type) -> list[str]:
    """Sınıfın başka modülden gelip kapatılmadan koşacak `test_*` adları (`modül.Sınıf.test_x`)."""
    kendi = sinif.__module__
    sonuc: list[str] = []
    for ad in sorted(dir(sinif)):
        if not ad.startswith("test_"):
            continue
        sahip = next((k for k in sinif.__mro__ if ad in vars(k)), None)
        if sahip is None or sahip.__module__ == kendi or not sahip.__module__.startswith("tests."):
            continue
        if callable(vars(sahip)[ad]):
            sonuc.append(f"{kendi}.{sinif.__qualname__}.{ad} ← {sahip.__module__}.{sahip.__qualname__}")
    return sonuc


class MirasOnlemTesti(unittest.TestCase):
    def test_baska_dosyadan_miras_test_kapatilmis(self) -> None:
        ihlal: list[str] = []
        for m in _test_modulleri():
            mod = importlib.import_module(m)
            for _, sinif in inspect.getmembers(mod, inspect.isclass):
                if sinif.__module__ == m and issubclass(sinif, unittest.TestCase):
                    ihlal.extend(miras_ihlalleri(sinif))
        self.assertEqual(ihlal, [], "başka dosyadan miras gelen test alt sınıfta koşuyor; `= None` ile kapat ya da yeniden yaz")

    def test_denetim_kapatilmamis_mirasi_yakalar(self) -> None:
        from tests.test_esdongu_71c import EsDonguTesti

        acik = type("Acik", (EsDonguTesti,), {"__module__": "tests.zz_sahte"})
        self.assertTrue(any(".test_paralel_1_eski_yol ←" in x for x in miras_ihlalleri(acik)))
        kapali = type("Kapali", (EsDonguTesti,), {
            "__module__": "tests.zz_sahte",
            **{ad: None for ad in dir(EsDonguTesti) if ad.startswith("test_")},
        })  # fmt: skip
        self.assertEqual(miras_ihlalleri(kapali), [])


if __name__ == "__main__":
    unittest.main()
