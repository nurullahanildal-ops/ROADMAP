"""Bölünme adayı puanı (MOT-CEK-16a): saf fonksiyon, eşik ayarı, atıf satırı."""

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from tests.ornek import KasaTesti
from yolharitasi import bolunme

KOK = Path(__file__).resolve().parent.parent


def _madde(baslik: str = "kısa iş", kutu: str = " ", cocuk: bool = False, bagimli: list[str] | None = None,
           **alanlar: list[str]) -> Any:
    m = SimpleNamespace(baslik=baslik, kutu=kutu, cocuklar=[object()] if cocuk else [], bagimli=bagimli or [],
                        alanlar=alanlar)
    m.deger = lambda ad: (alanlar.get(ad) or [None])[0]
    return m


class PuanTest(unittest.TestCase):
    def test_kucuk_is_dusuk(self) -> None:
        self.assertEqual(bolunme.puan("tek satır düzelt", alt_madde_var=True), 1)
        self.assertEqual(bolunme.puan("tek satır düzelt"), 2)  # alt madde yok +1

    def test_ayni_girdi_ayni_cikti(self) -> None:
        g = ("`a.py` ile `b_c` değişir " * 30, 5, 3, "M", False)
        self.assertEqual({bolunme.puan(*g) for _ in range(5)}, {bolunme.puan(*g)})

    def test_aralik_ve_tavan(self) -> None:
        buyuk = " ".join(f"modul_{i} dosya{i}.py" for i in range(60))
        self.assertEqual(bolunme.puan(buyuk, 20, 10, "L", False), 10)
        self.assertGreaterEqual(bolunme.puan("", -3, -1, None, True), 1)

    def test_her_sinyal_artirir(self) -> None:
        taban = bolunme.puan("iş", 0, 0, "S", True)
        self.assertGreater(bolunme.puan("x" * 450, 0, 0, "S", True), taban)
        self.assertGreater(bolunme.puan("iş", 6, 0, "S", True), taban)
        self.assertGreater(bolunme.puan("iş", 0, 4, "S", True), taban)
        self.assertGreater(bolunme.puan("iş", 0, 0, "L", True), bolunme.puan("iş", 0, 0, "M", True))
        self.assertGreater(bolunme.puan("iş", 0, 0, "m", True), taban)  # küçük harf boyut
        terimli = "a_b c_d e.py f/g.toml --bayrak"
        self.assertGreater(bolunme.puan(terimli, alt_madde_var=True), taban)

    def test_teknik_terim(self) -> None:
        self.assertEqual(bolunme.teknik_terim_sayisi("düz Türkçe cümle, terim yok."), 0)
        self.assertEqual(bolunme.teknik_terim_sayisi("`yh plan` ve kos_bol, kos_bol, motor/a.py --kanit"), 4)

    def test_madde_puani(self) -> None:
        kucuk = _madde(cocuk=True)
        self.assertEqual(bolunme.madde_puani(kucuk), 1)
        buyuk = _madde("geniş iş", bagimli=["a-1", "a-2", "a-3", "a-4"], boyut=["L"],
                       dosyalar=["a.py, b.py, c.py", "d.py, e.py, f.py"], kabul=["x " * 300])
        self.assertGreaterEqual(bolunme.madde_puani(buyuk), 9)


class EsikTest(unittest.TestCase):
    def test_varsayilan_ve_ayar(self) -> None:
        self.assertEqual(bolunme.esik(SimpleNamespace(ham={})), 6)
        self.assertEqual(bolunme.esik(SimpleNamespace(ham={"kos": {"bolunme_esigi": 8}})), 8)
        self.assertEqual(bolunme.esik(SimpleNamespace(ham={"kos": {"bolunme_esigi": 99}})), 10)
        self.assertEqual(bolunme.esik(SimpleNamespace(ham={"kos": {"bolunme_esigi": "yok"}})), 6)
        self.assertEqual(bolunme.esik(object()), 6)

    def test_aday_mi(self) -> None:
        buyuk = dict(bagimli=["a-1", "a-2", "a-3", "a-4"], boyut=["L"], dosyalar=["a.py, b.py, c.py, d.py, e.py, f.py"])
        ayar = SimpleNamespace(ham={})
        self.assertTrue(bolunme.aday_mi(_madde(**buyuk), ayar))  # type: ignore[arg-type]
        self.assertFalse(bolunme.aday_mi(_madde(kutu="x", **buyuk), ayar))  # type: ignore[arg-type]
        self.assertFalse(bolunme.aday_mi(_madde(cocuk=True, **buyuk), ayar))  # type: ignore[arg-type]
        self.assertFalse(bolunme.aday_mi(_madde(**buyuk), SimpleNamespace(ham={"kos": {"bolunme_esigi": 10}})))  # type: ignore[arg-type]
        self.assertFalse(bolunme.aday_mi(_madde(), ayar))


class AtifTest(unittest.TestCase):
    def test_third_party_satiri(self) -> None:
        metin = (KOK / "THIRD_PARTY.md").read_text(encoding="utf-8")
        self.assertIn("gannonh/agent-pm", metin)
        self.assertIn("MIT", metin)


if __name__ == "__main__":
    unittest.main()


class DenetimOnerisiTesti(KasaTesti):
    """MOT-CEK-16b: `yh dogrula` ve `yh saglik` eşik üstü alt maddesiz açık maddeye `yh plan` önerir; hata değil."""

    BUYUK = (
        "- [ ] **2** Büyük iş [id:: guv-ony-2] [dependsOn:: be-ses-1, be-ses-2, ui-ajn-2b, guv-ony-1] ^guv-ony-2\n"
        "  - boyut:: L\n"
    )

    def buyuk_ekle(self) -> None:
        self.not_yaz("alanlar/Güvenlik ve onay/Onay akışı.md", self.not_metni("alanlar/Güvenlik ve onay/Onay akışı.md")
                     + self.BUYUK)

    def test_dogrula_uyarir_hata_degil(self) -> None:
        from yolharitasi.dogrula import dogrula

        self.assertFalse([b for b in dogrula(self.ayar) if "bölünmesi önerilir" in b.mesaj])  # örnekte aday yok
        self.buyuk_ekle()
        bol = [b for b in dogrula(self.ayar) if "bölünmesi önerilir" in b.mesaj]
        self.assertEqual(len(bol), 1, bol)
        self.assertEqual(bol[0].seviye, "uyari")
        self.assertIn("yh plan GUV-ONY-2", bol[0].mesaj)

    def test_saglik_uyarir_esik_ayarla_susar(self) -> None:
        from yolharitasi.saglik import saglik

        self.buyuk_ekle()
        self.assertTrue(any("yh plan GUV-ONY-2" in s for s in saglik(self.ayar)))
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[kos]\nbolunme_esigi = 10\n", encoding="utf-8", newline="\n")
        self.assertFalse(any("bölünmesi önerilir" in s for s in saglik(self.ayar)))

    def test_alt_maddeli_ya_da_bitmis_onerilmez(self) -> None:
        from yolharitasi.dogrula import dogrula

        self.not_yaz("alanlar/Güvenlik ve onay/Onay akışı.md", self.not_metni("alanlar/Güvenlik ve onay/Onay akışı.md")
                     + self.BUYUK + "  - [ ] **2a** Parça [id:: guv-ony-2a] ^guv-ony-2a\n")
        self.assertFalse([b for b in dogrula(self.ayar) if "bölünmesi önerilir" in b.mesaj])
        self.not_yaz("alanlar/Güvenlik ve onay/Onay akışı.md", self.not_metni("alanlar/Güvenlik ve onay/Onay akışı.md")
                     .replace("  - [ ] **2a** Parça [id:: guv-ony-2a] ^guv-ony-2a\n", "")
                     .replace("- [ ] **2** Büyük", "- [-] **2** Büyük"))
        self.assertFalse([b for b in dogrula(self.ayar) if "bölünmesi önerilir" in b.mesaj])
