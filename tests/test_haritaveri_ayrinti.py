"""MOT-HRT-1d: harita veri dosyası `ayrinti` bölümü + ölçek (2000 madde)."""

from __future__ import annotations

import json
import os
import time

from tests.ornek import KasaTesti, yavas
from yolharitasi import haritaveri, islem
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita

# Paylaşımlı CI makinesi (GitHub Actions CI=true) yavaş ve oynak: süre sınırı orada 3 kat; yerelde 2 s.
SURE_SINIRI = 6.0 if os.environ.get("CI") else 2.0


class AyrintiTesti(KasaTesti):
    def test_kabul_kanit_bagimli_sorun(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "Ses kesiliyor", "engel", cozum="yeni")
        a = haritaveri.veri(self.ayar, self.harita())["ayrinti"]
        self.assertIn("12 ajanın", a["UI-AJN-1b"]["kabul"])
        self.assertEqual(a["UI-AJN-1b"]["bagimli"], ["be-ses-2"])
        self.assertEqual(a["UI-AJN-1a"]["kanit"], "test 4/4")
        self.assertEqual(a["BE-SES-2"]["sorunlar"], ["S-0001"])

    def test_bos_madde_yer_almaz(self) -> None:
        a = haritaveri.veri(self.ayar, self.harita())["ayrinti"]
        self.assertNotIn("UI-AJN-2", a)


@yavas
class OlcekTesti(KasaTesti):
    def test_2000_madde(self) -> None:
        satirlar = ["---", "tur: alan", 'kategori: "[[UI-UX]]"', "kod: UI-BUY", "---", "# Büyük", ""]
        for i in range(1, 2001):
            satirlar += [
                f"- [ ] **{i}** Madde {i} [id:: ui-buy-{i}] ^ui-buy-{i}",
                f"  - kabul:: kabul metni {i} " + "x" * 80,
                f"  - kanit:: kanıt {i} " + "y" * 60,
            ]
        (self.kok / "yol-haritasi" / "alanlar" / "UI").mkdir(parents=True, exist_ok=True)
        yol = self.kok / "yol-haritasi" / "alanlar" / "UI" / "Büyük.md"
        yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")
        ayar = yukle(self.kok)
        h = Harita.yukle(ayar)
        t = time.perf_counter()
        v = haritaveri.veri(ayar, h)
        sure = time.perf_counter() - t
        boyut = len(json.dumps(v, ensure_ascii=False, indent=1).encode("utf-8"))
        self.assertGreaterEqual(len(v["ayrinti"]), 2000)
        self.assertLessEqual(boyut, 2 * 1024 * 1024, boyut)
        self.assertLessEqual(sure, SURE_SINIRI, sure)
