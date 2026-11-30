from __future__ import annotations

import contextlib
import io
import json
import unittest
from unittest import mock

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


class KontrastTesti(unittest.TestCase):
    def test_wcag_bilinen_oranlar(self) -> None:
        self.assertAlmostEqual(brandkit.kontrast("#000000", "#ffffff"), 21.0, places=6)
        self.assertAlmostEqual(brandkit.kontrast("#fff", "#fff"), 1.0, places=6)
        self.assertEqual(brandkit.kontrast("#2563eb", "#ffffff"), brandkit.kontrast("#ffffff", "#2563eb"), "sıra önemsiz")
        # sınır: #767676 beyazda 4.54 geçer, #777777 4.48 kalır (yuvarlanmaz)
        self.assertGreaterEqual(brandkit.kontrast("#767676", "#ffffff"), 4.5)
        self.assertLess(brandkit.kontrast("#777777", "#ffffff"), 4.5)
        for a, b in (("#2563eb", "#f8fafc"), ("#10b981", "#111827"), ("#f59e0b", "#000")):
            self.assertAlmostEqual(brandkit.kontrast(a, b), _karsitlik(a, b), places=9, msg="bağımsız hesapla aynı")

    def test_her_ton_kapidan_gecer(self) -> None:
        # 36 ton × 2 doygunluk, roller anadan türer ya da hepsi verilir: merdiven adımları her tonda okunur kalır
        import colorsys

        for h in range(0, 360, 10):
            for s in (0.5, 1.0):
                hx = brandkit.hex_yaz(colorsys.hls_to_rgb(h / 360, 0.5, s))
                ters = brandkit.hex_yaz(colorsys.hls_to_rgb(((h + 150) % 360) / 360, 0.5, s))
                for renkler in ({"ana": hx}, dict.fromkeys(brandkit.ROLLER, hx) | {"vurgu": ters}):
                    olcum = brandkit.kontrast_kapisi(brandkit.tokens(brandkit.Yon("x", renkler=renkler), "t"))
                    self.assertEqual(len(olcum), 2 * len(brandkit.CIFTLER))
                    self.assertTrue(all(c.gecti for c in olcum), hx)

    def test_esik_alti_reddedilir(self) -> None:
        tk = brandkit.tokens(brandkit.Yon("x", renkler={"ana": "#2563eb"}), "t")
        tk["tema"]["acik"]["ana-ustu"]["$value"] = "{renk.ana.400}"  # ana 600 üstünde ana 400: okunmaz
        olcum = brandkit.kontrast_denetle(tk)
        kalan = [c for c in olcum if not c.gecti]
        self.assertEqual([(c.kip, c.on, c.arka) for c in kalan], [("acik", "ana-ustu", "ana")])
        self.assertLess(kalan[0].oran, 4.5)
        with self.assertRaisesRegex(YhHata, r"acik ana-ustu / ana \d\.\d\d \(≥ 4\.5; #[0-9a-f]{6} / #[0-9a-f]{6}\)"):
            brandkit.kontrast_kapisi(tk)
        tk["tema"]["koyu"]["odak"]["$value"] = "{renk.yok.500}"
        with self.assertRaisesRegex(YhHata, "tema rolü çözülemedi: koyu.odak"):
            brandkit.kontrast_denetle(tk)
        # odak halkası metin dışı öğe: eşik 3
        self.assertEqual({e for o, _, e in brandkit.CIFTLER if o == "odak"}, {3.0})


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
        self.assertIn(f"kontrast: {2 * len(brandkit.CIFTLER)} çift geçti (iki tema)", cikti.getvalue())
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

        # tema çiftleri okunur (kapıdan bağımsız hesapla çapraz denetim)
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
            "## Kontrast",
            "## Yazı",
            "## Logo kullanımı",
            "## Yapılır",
            "## Yapılmaz",
        ):
            self.assertIn(baslik, md)
        self.assertIn("yumuşak, güven veren", md)
        self.assertIn("| vurgu | #f59e0b |", md)
        self.assertIn("| yuzey | türedi |", md)
        self.assertRegex(md, r"\| `--metin` / `--zemin` \| \d+\.\d\d \| \d+\.\d\d \| 4\.5 \|")
        self.assertIn("| `--odak` / `--zemin` |", md)

        self.assertTrue(hat.brandkit_bul(self.ayar), "üretimden sonra brandkit izi görünür")
        # yh'nin ürettiği yenilenir; elle yazılmış dosyaya dokunulmaz
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#10b981"}, tarih="2026-12-01")
        self.assertIn("2026-12-01", (d / "theme.css").read_text(encoding="utf-8"))
        (d / "BRAND.md").write_text("# kendi notum\n", encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "elle yazılmış dosya var, üstüne yazılmaz: BRAND.md"):
            brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#10b981"})
        self.assertEqual((d / "BRAND.md").read_text(encoding="utf-8"), "# kendi notum\n")

    def test_kontrast_kapisi_yazdirmaz(self) -> None:
        # metin-soluk açık temada 400'e kaydırılırsa (L 0.71) zemin ve yüzey üstünde 4.5 altına düşer: kapı durdurur
        bozuk = dict(brandkit.TEMA, **{"metin-soluk": ("metin", 400, 300)})
        beklenen = r"okunması zor renk çifti, tasarım dili yazılmadı: acik metin-soluk / zemin \d"
        with mock.patch.object(brandkit, "TEMA", bozuk), self.assertRaisesRegex(YhHata, beklenen):
            brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb"})
        self.assertFalse((self.kok / "tasarim-dili").exists(), "kapı geçmezse hiçbir dosya yazılmaz")
        # ayrıca var olan yh dosyası da bozuk temayla yenilenmez
        brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb"}, tarih="2026-12-01")
        css = self.kok / "tasarim-dili" / "theme.css"
        once = css.read_bytes()
        with mock.patch.object(brandkit, "TEMA", bozuk), self.assertRaises(YhHata):
            brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb"}, tarih="2026-12-02")
        self.assertEqual(css.read_bytes(), once)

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
