from __future__ import annotations

import contextlib
import io
import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import brandkit, hat, islem
from yolharitasi.hata import YhHata


def _parlaklik(hx: str) -> float:
    r, g, b = (brandkit._dogrusal(c) for c in brandkit.hex_oku(hx))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _karsitlik(a: str, b: str) -> float:
    x, y = sorted((_parlaklik(a), _parlaklik(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


class RenkTesti(unittest.TestCase):
    def test_bilinen_oklch_degerleri(self) -> None:
        # başvuru: CSS Color 4 / Ottosson; #ff0000 = oklch(0.6280 0.2577 29.23), beyaz L 1, siyah L 0
        L, C, H = brandkit.srgb_oklch(brandkit.hex_oku("#ff0000"))
        self.assertAlmostEqual(L, 0.6280, places=3)
        self.assertAlmostEqual(C, 0.2577, places=3)
        self.assertAlmostEqual(H, 29.23, places=1)
        self.assertAlmostEqual(brandkit.srgb_oklch(brandkit.hex_oku("#fff"))[0], 1.0, places=4)
        self.assertEqual(brandkit.srgb_oklch(brandkit.hex_oku("#000000")), (0.0, 0.0, 0.0))
        for hx in ("#2563eb", "#10b981", "#f59e0b", "#7c3aed"):
            self.assertEqual(brandkit.hex_yaz(brandkit.oklch_srgb(*brandkit.srgb_oklch(brandkit.hex_oku(hx)))), hx, "gidiş-dönüş")
        with self.assertRaisesRegex(YhHata, "hex değil"):
            brandkit.hex_oku("mavi")

    def test_merdiven_ton_sabit_aciklik_iner_gamda(self) -> None:
        L, C, H = brandkit.srgb_oklch(brandkit.hex_oku("#2563eb"))
        m = brandkit.merdiven(L, C, H)
        self.assertEqual([b.adim for b in m], list(brandkit.ADIMLAR))
        self.assertEqual({b.H for b in m}, {round(H, 2)}, "ton sabit")
        acik = [b.L for b in m]
        self.assertEqual(acik, sorted(acik, reverse=True), "50'den 950'ye koyulaşır")
        for b in m:
            self.assertTrue(brandkit.gamda(b.L, b.C, b.H, pay=1e-4), f"{b.adim} sRGB gamında")
            self.assertLessEqual(b.C, C * brandkit.DOYGUNLUK[b.adim] + 1e-4)
        self.assertLess(m[0].C, m[5].C, "uçta doygunluk kısık")
        parlak = [_parlaklik(b.hex) for b in m]
        self.assertEqual(parlak, sorted(parlak, reverse=True), "hex de sırayla koyulaşır")


class BrandkitTesti(KasaTesti):
    def test_yon_kararindan_uc_dosya(self) -> None:
        from yolharitasi import bilgi
        from yolharitasi.cli import main

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        bilgi.karar_yaz(self.ayar, "Ürün ne işe yarar?", "Saha ekibi için sesli not defteri", "proje", konu="amac")
        with self.assertRaisesRegex(YhHata, "yön yok"):
            brandkit.uret(self.ayar, renkler={"ana": "#2563eb"})
        yonler = ["YÖN 1: Saha — sağlam, büyük dokunma", "YÖN 2: Sakin — yumuşak, güven veren", "YÖN 3: Oyunsu — canlı"]
        kod = hat.yon_sec(self.ayar, yonler, oneri=yonler[1]).split()[0]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), "cevap", kod, "Sakin — yumuşak, güven veren"]), 0)
        self.assertEqual(brandkit.secilen_yon(self.ayar), "Sakin — yumuşak, güven veren")

        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kodu = main(
                ["--kok", str(self.kok), "hat", "kararlar", "brandkit", "--renk", "ana=#2563eb", "--renk", "vurgu=#f59e0b"]
                + ["--yazi", "baslik=Space Grotesk", "--yazi", "govde=Inter", "--olcu", "kose=12"]
            )
        self.assertEqual(kodu, 0, cikti.getvalue())
        self.assertIn("brandkit yazıldı: tasarim-dili/", cikti.getvalue())
        self.assertIn("anadan türedi: ikincil, yuzey, metin", cikti.getvalue())
        d = self.kok / "tasarim-dili"
        for ad in ("tokens.json", "theme.css", "BRAND.md"):
            self.assertNotIn(b"\r", (d / ad).read_bytes(), f"{ad} LF")

        tk = json.loads((d / "tokens.json").read_text(encoding="utf-8"))
        self.assertEqual(tk["$extensions"]["yh"]["yon"], "Sakin")
        self.assertEqual(set(tk["renk"]), set(brandkit.ROLLER))
        ana500 = tk["renk"]["ana"]["500"]
        self.assertEqual(ana500["$type"], "color")
        self.assertEqual(ana500["$value"]["colorSpace"], "oklch", "DTCG 2025.10 renk nesnesi")
        self.assertEqual(len(ana500["$value"]["components"]), 3)
        self.assertRegex(ana500["$value"]["hex"], r"^#[0-9a-f]{6}$")
        self.assertEqual(tk["tema"]["acik"]["metin"]["$value"], "{renk.metin.900}", "tema takma adla bağlı")
        self.assertEqual(tk["tema"]["koyu"]["zemin"]["$value"], "{renk.yuzey.950}")
        self.assertEqual(tk["yazi"]["aile"]["baslik"]["$value"][0], "Space Grotesk")
        self.assertEqual(tk["yazi"]["boyut"]["md"]["$value"], {"value": 1, "unit": "rem"})
        self.assertEqual(tk["kose"]["md"]["$value"], {"value": 12, "unit": "px"})
        self.assertEqual(tk["bosluk"]["4"]["$value"], {"value": 16, "unit": "px"})

        # tema çiftleri okunur (asıl kapı ayrı işte; burada üretimin seçtiği adımlar sınanır)
        def hx(kip: str, rol: str) -> str:
            r, ac, ko = brandkit.TEMA[rol]
            return str(tk["renk"][r][str(ac if kip == "acik" else ko)]["$value"]["hex"])

        for kip in ("acik", "koyu"):
            for on, zemin in (("metin", "zemin"), ("metin-soluk", "zemin"), ("metin", "yuzey"), ("ana-ustu", "ana")):
                self.assertGreaterEqual(_karsitlik(hx(kip, on), hx(kip, zemin)), 4.5, f"{kip} {on}/{zemin}")

        css = (d / "theme.css").read_text(encoding="utf-8")
        self.assertTrue(css.startswith("/* yh brandkit: Sakin"))
        self.assertIn("--renk-ana-500: " + ana500["$value"]["hex"] + ";", css, "hex taban")
        self.assertIn("@supports (color: oklch(0 0 0))", css)
        self.assertRegex(css, r"--renk-ana-500: oklch\(0\.6200 0\.\d{4} \d+\.\d{2}\);")
        self.assertIn('[data-theme="dark"] {', css)
        self.assertIn("@media (prefers-color-scheme: dark)", css)
        self.assertIn("--metin: var(--renk-metin-900);", css)
        self.assertIn("--metin: var(--renk-metin-50);", css)
        self.assertIn('--yazi-aile-baslik: "Space Grotesk", system-ui, sans-serif;', css)
        self.assertIn("--kose-md: 12px;", css)
        self.assertEqual(css.count("{"), css.count("}"))

        md = (d / "BRAND.md").read_text(encoding="utf-8")
        for baslik in (
            "# Marka: Sakin",
            "## Yön ve ton",
            "## Renkler",
            "## Yazı",
            "## Logo kullanımı",
            "## Yapılır",
            "## Yapılmaz",
        ):
            self.assertIn(baslik, md)
        self.assertIn("yumuşak, güven veren", md)
        self.assertIn("| vurgu | #f59e0b |", md)
        self.assertIn("| yuzey | türedi |", md)

        self.assertTrue(hat.brandkit_bul(self.ayar), "üretimden sonra brandkit izi görünür")
        # yh'nin ürettiği yenilenir; elle yazılmış dosyaya dokunulmaz
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#10b981"}, tarih="2026-12-01")
        self.assertIn("2026-12-01", (d / "theme.css").read_text(encoding="utf-8"))
        (d / "BRAND.md").write_text("# kendi notum\n", encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "elle yazılmış dosya var, üstüne yazılmaz: BRAND.md"):
            brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#10b981"})
        self.assertEqual((d / "BRAND.md").read_text(encoding="utf-8"), "# kendi notum\n")

    def test_girdi_reddi(self) -> None:
        with self.assertRaisesRegex(YhHata, "ana renk gerekli"):
            brandkit.uret(self.ayar, "A — x", {"vurgu": "#f59e0b"})
        with self.assertRaisesRegex(YhHata, "bilinmeyen renk rolü: mor"):
            brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb", "mor": "#7c3aed"})
        with self.assertRaisesRegex(YhHata, "bilinmeyen yazı rolü"):
            brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb"}, {"alt": "Inter"})
        with self.assertRaisesRegex(YhHata, "0–64 px"):
            brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb"}, olculer={"kose": "200"})
        with self.assertRaisesRegex(YhHata, "proje dışında"):
            brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb"}, hedef="../baska")
        with self.assertRaisesRegex(YhHata, "harita klasörünün"):
            brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb"}, hedef=str(self.ayar.harita / "tasarim"))
        with self.assertRaisesRegex(YhHata, "ad=değer"):
            brandkit.anahtar_deger(["ana#2563eb"], "renk")
        self.assertFalse((self.kok / "tasarim-dili").exists(), "ret durumunda dosya yazılmaz")


if __name__ == "__main__":
    unittest.main()
