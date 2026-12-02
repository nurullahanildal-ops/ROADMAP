"""MOT-KOS-64b: tekrarlayan iş türünde skill üretme önerisi (eşik, sayaç sıfırlama, sorun + süzgeçli soru)."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import olay, olcum


def _bitti(kid: str, skill: list[str] | None = None) -> dict[str, object]:
    k: dict[str, object] = {"olay": "kos_kaydet", "id": kid, "sonuc": "tamam"}
    if skill is not None:
        k["skill"] = skill
    return k


class UretimHesap(unittest.TestCase):
    def test_is_turu(self) -> None:
        self.assertEqual(olcum.is_turu("BE-SES-12"), "be-ses")
        self.assertEqual(olcum.is_turu("x"), "x")

    def test_yalniz_skillsiz_ve_tekrarsiz_sayilir(self) -> None:
        kayit = [_bitti(f"a-b-{i}", []) for i in range(4)]
        kayit += [_bitti("a-b-1", []), _bitti("a-b-9", ["var"]), _bitti("a-b-10")]
        kayit.append({"olay": "kos_deneme", "id": "a-b-11", "skill": []})
        t = olcum.tekrar_turleri(kayit)
        self.assertEqual(t["a-b"]["sayi"], 4, "aynı iş iki kez, skill'li, alansız eski ve başarısız sayılmaz")
        self.assertEqual(olcum.uretim_adaylari(kayit), [])

    def test_esik_ve_soru_sayaci_sifirlar(self) -> None:
        kayit = [_bitti(f"a-b-{i}", []) for i in range(olcum.URETIM_EN_AZ)]
        self.assertEqual(olcum.uretim_adaylari(kayit), [("a-b", olcum.URETIM_EN_AZ)])
        kayit.append({"olay": olcum.URETIM_OLAYI, "tur": "a-b"})
        kayit.append(_bitti("a-b-99", []))
        self.assertEqual(olcum.uretim_adaylari(kayit), [])


class UretimOneri(KasaTesti):
    def _yaz(self, kayit: list[dict[str, object]]) -> None:
        for k in kayit:
            olay.yaz(self.ayar.durum_dizini, str(k["olay"]), **{a: b for a, b in k.items() if a != "olay"})

    def test_esikte_sorun_ve_soru_bir_kez(self) -> None:
        self._yaz([_bitti(f"be-ses-{i}", []) for i in range(1, 1 + olcum.URETIM_EN_AZ)])
        satirlar = olcum.uretim_oner(self.ayar)
        self.assertEqual(len(satirlar), 1)
        self.assertIn("«be-ses»", satirlar[0])
        h = self.harita()
        (s,) = [s for s in h.sorunlar.values() if s.tur == "skill"]
        self.assertIn("«be-ses» iş türü", s.baslik)
        self.assertIn("skill üretilsin mi", str(h.madde(s.cozum).deger("soru")))
        self.assertEqual(olcum.uretim_oner(self.ayar), [], "aynı tür için ikinci kez sorulmaz")

    def test_esik_altinda_sessiz(self) -> None:
        self._yaz([_bitti(f"be-ses-{i}", []) for i in range(2, 5)])
        self.assertEqual(olcum.uretim_oner(self.ayar), [])


if __name__ == "__main__":
    unittest.main()
