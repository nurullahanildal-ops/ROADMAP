from __future__ import annotations

import unittest

from tests.ornek import KasaTesti, elle_yaz
from yolharitasi.bicim import kutu_degistir, not_ayristir, on_bilgi


class BicimTesti(KasaTesti):
    def test_ayristirma(self) -> None:
        h = self.harita()
        m = h.madde("UI-AJN-1b")
        self.assertEqual(m.id, "ui-ajn-1b")
        self.assertEqual(m.kod, "UI-AJN-1b")
        self.assertEqual(m.numara, "1b")
        self.assertEqual(m.baslik, "Kartın üstünde ajan görseli")
        self.assertEqual(m.bagimli, ["be-ses-2"])
        self.assertEqual(m.blok, "ui-ajn-1b")
        self.assertEqual(m.deger("boyut"), "M")
        self.assertIn("12 ajanın", m.deger("kabul") or "")
        assert m.ust is not None
        self.assertEqual(m.ust.id, "ui-ajn-1")
        self.assertEqual([c.id for c in h.madde("ui-ajn-2a").cocuklar], ["ui-ajn-2a-1"])
        self.assertEqual(h.madde("ui-ajn-2a").deger("soru"), "düğme her ajanda mı, yalnız çalışan işte mi?")
        self.assertEqual(h.madde("ui-ajn-2a").kutu, "?")

    def test_turkce_adlar_ve_yol(self) -> None:
        h = self.harita()
        m = h.madde("be-ses-2")
        self.assertEqual(m.alan.yol.name, "Ses yolu.md")
        self.assertEqual(h.yol_adi(m), "Backend / Çekirdek › Ses yolu › 2")
        self.assertEqual(h.yol_adi(h.madde("ui-ajn-2a-1")), "UI / UX › Ajanlar ekranı › 2 › 2a › 2a-1")

    def test_on_bilgi(self) -> None:
        on, basi, hata = on_bilgi(["---", 'a: "[[X]]"', 'b: ["[[Y#1]]", z]', "c:", "  - bir", "  - iki", "---", "# B"])
        self.assertIsNone(hata)
        self.assertEqual(basi, 7)
        self.assertEqual(on, {"a": "[[X]]", "b": ["[[Y#1]]", "z"], "c": ["bir", "iki"]})
        _, _, hata = on_bilgi(["---", "a: 1"])
        self.assertIsNotNone(hata)

    def test_kutu_degisimi_kisi_metnine_dokunmaz(self) -> None:
        yol = self.kok / "yol-haritasi" / "alanlar" / "UI-UX" / "Ajanlar ekranı.md"
        once = yol.read_text(encoding="utf-8").split("\n")
        n = not_ayristir(yol)
        m = next(x for x in n.maddeler if x.id == "ui-ajn-2b")
        kutu_degistir(n.satirlar, m, "/")
        elle_yaz(yol, n.satirlar)
        sonra = yol.read_text(encoding="utf-8").split("\n")
        farkli = [i for i, (a, b) in enumerate(zip(once, sonra, strict=True)) if a != b]
        self.assertEqual(farkli, [m.satir])
        self.assertIn("- [/] **2b**", sonra[m.satir])
        self.assertNotIn(b"\r\n", yol.read_bytes())

    def test_kod_blogu_ve_crlf(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/Deneme.md",
            '---\r\ntur: alan\r\nkod: UI-DNM\r\nkategori: "[[UI-UX]]"\r\n---\r\n# Deneme\r\n'
            "```\r\n- [ ] kod içi [id:: ui-dnm-9]\r\n```\r\n"
            "- [ ] **1** gerçek [id:: ui-dnm-1] ^ui-dnm-1\r\n",
        )
        h = self.harita()
        self.assertIn("ui-dnm-1", h.maddeler)
        self.assertNotIn("ui-dnm-9", h.maddeler)
        self.assertTrue(h.madde("ui-dnm-1").alan.crlf)


if __name__ == "__main__":
    unittest.main()
