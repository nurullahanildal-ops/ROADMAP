"""Karar dosya adı kişinin görünen adını taşımaz (MOT-HRT-42): ad içerikte kalır, dosya adından atılır."""

from __future__ import annotations

import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import bilgi, gizlilik

AD = "Zeyno" + "kan"  # uydurma görünen ad


class KararAdiKimlikTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        d = self.kok / ".claude-plugin"
        d.mkdir(exist_ok=True)
        (d / "plugin.json").write_text(json.dumps({"name": "x", "author": {"name": AD}}) + "\n", encoding="utf-8")

    def test_dosya_adinda_ad_yok_icerikte_var(self) -> None:
        k = bilgi.karar_yaz(self.ayar, f"Yazar adı {AD} olarak yazıldı. Adres ne olsun?", "bekle", "madde")
        yol = next(self.ayar.harita.joinpath("kararlar").glob(f"{k.id} *.md"))
        self.assertNotIn(AD.lower(), yol.name.lower())
        self.assertIn("Yazar adı olarak yazıldı", yol.name)
        self.assertIn(AD, yol.read_text(encoding="utf-8"))

    def test_kelime_icindeki_parca_dokunulmaz(self) -> None:
        k = bilgi.karar_yaz(self.ayar, f"{AD}lar paketi mi seçilsin?", "evet", "madde")
        yol = next(self.ayar.harita.joinpath("kararlar").glob(f"{k.id} *.md"))
        self.assertIn(f"{AD}lar", yol.name)

    def test_dosya_adi_bekcisi_acik_kimligi_tanir(self) -> None:
        # MOT-KOS-54: bekçi dosya adı testleri de içerik gibi açık kimlik istisnasını tanır.
        kamu = gizlilik.kamu_kimligi(self.kok)
        terim = AD[:4]
        self.assertTrue(gizlilik.serbest_mi(f"belge {AD}.md", terim, kamu))
        self.assertFalse(gizlilik.serbest_mi(f"belge {terim}x.md", terim, kamu))
        self.assertFalse(gizlilik.serbest_mi(f"belge {AD}.md", terim, set()))


if __name__ == "__main__":
    unittest.main()
