"""MOT-BAS-43d: kurulu tasarım skill'ine devir + çıktının yh doğrulaması (bilinen kontrast değerleriyle)."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import brandkit, brandkit_devir, hat, islem
from yolharitasi.dosya import gecici_sil
from yolharitasi.hata import YhHata

# shadcn benzeri dış skill çıktısı: çıplak HSL üçlüleri, hsl(var()) kullanımı, .dark sınıfı
DIS_CSS = """/* dış skill */
:root {
  --background: 0 0% 100%;
  --foreground: 222 47% 11%;
  --primary: #1d4ed8;
  --primary-foreground: #ffffff;
  --muted: #f1f5f9;
  --muted-foreground: #475569;
  --gray-100: #f3f4f6;
  --radius: 0.5rem;
}
.dark {
  --background: 222 47% 11%;
  --foreground: 210 40% 98%;
  --primary: oklch(0.7 0.15 250);
  --primary-foreground: #0f172a;
  --muted: #1e293b;
  --muted-foreground: #94a3b8;
}
body { color: hsl(var(--foreground)); background: hsl(var(--background)); }
"""
DIS_TOKENS = {"color": {"$type": "color", "primary": {"$value": "#1d4ed8"}}, "radius": {"$type": "dimension", "$value": "8px"}}


def _skill(kok: Path, klasor: str, ad: str) -> Path:
    d = kok / klasor
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {ad}\ndescription: tasarım\n---\n# {ad}\n", encoding="utf-8")
    return d / "SKILL.md"


class CssTesti(unittest.TestCase):
    def test_acik_koyu_ayrilir_koyu_acigi_kalitir(self) -> None:
        css = ":root{--a:#fff;--b:#000}\n@media (prefers-color-scheme: dark){:root:not([data-theme=\"light\"]){--a:#111}}"
        k = brandkit_devir.css_degiskenleri(css)
        self.assertEqual(k["acik"], {"a": "#fff", "b": "#000"})
        self.assertEqual(k["koyu"], {"a": "#111", "b": "#000"})

    def test_renk_cozumu(self) -> None:
        d = {"x": "#0af", "y": "var(--x)", "h": "0 0% 100%"}
        coz = brandkit_devir.renk_coz
        self.assertEqual(coz("#0af", d), "#00aaff")
        self.assertEqual(coz("var(--y)", d), "#00aaff", "var zinciri")
        self.assertEqual(coz("var(--yok, #123456)", d), "#123456", "yedek değer")
        self.assertEqual(coz("rgb(255 0 0)", d), "#ff0000")
        self.assertEqual(coz("rgb(0, 128, 0)", d), "#008000")
        self.assertEqual(coz("hsl(var(--h))", d), "#ffffff")
        self.assertEqual(coz("222 47% 11%", d), "#0f1729")
        self.assertEqual(coz("oklch(0.6280 0.2577 29.23)", d), "#ff0000")
        self.assertEqual(coz("oklch(100% 0 0)", d), "#ffffff")
        for saydam in ("#ffffff80", "rgb(0 0 0 / 0.5)", "rgba(0, 0, 0, 0.2)", "transparent", "var(--yok)"):
            self.assertIsNone(coz(saydam, d), saydam)
        self.assertEqual(coz("#000000ff", d), "#000000", "tam opak alfa")

    def test_cift_ad_kurali(self) -> None:
        adlar = {"background", "foreground", "primary", "primary-foreground", "on-accent", "accent", "muted", "gray-900"}
        adlar |= {"text-muted", "surface"}
        c = {(on, arka) for on, arka, _ in brandkit_devir.ciftler(adlar)}
        self.assertEqual(
            c,
            {
                ("primary-foreground", "primary"),
                ("on-accent", "accent"),
                ("foreground", "background"),
                ("foreground", "surface"),
                ("text-muted", "background"),
                ("text-muted", "surface"),
            },
        )
        yh = {a for cift in brandkit.CIFTLER for a in cift[:2]}
        self.assertEqual(brandkit_devir.ciftler(yh), list(brandkit.CIFTLER), "yh adları tam varsa yh çiftleri")

    def test_bilinen_kontrast_esigi(self) -> None:
        # WebAIM: #767676 / beyaz 4.54 (AA geçer), #777777 / beyaz 4.48 (kalır)
        gecer = brandkit_devir.css_kontrast(":root{--text:#767676;--background:#fff}.dark{--text:#fff;--background:#000}")
        self.assertEqual([round(c.oran, 2) for c in gecer], [4.54, 21.0])
        self.assertTrue(all(c.gecti for c in gecer))
        kalir = brandkit_devir.css_kontrast(":root{--text:#777;--background:#fff}")
        self.assertEqual(round(kalir[0].oran, 2), 4.48)
        self.assertFalse(kalir[0].gecti)

    def test_dtcg_sayimi_tur_kalitilir(self) -> None:
        self.assertEqual(brandkit_devir.dtcg_say(DIS_TOKENS), (2, 1))
        self.assertEqual(brandkit_devir.dtcg_say({"a": {"b": 1}}), (0, 0))


class DevirTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = Path(tempfile.mkdtemp(prefix="yh-ev-"))
        self.addCleanup(gecici_sil, self.ev)

    def _dis_cikti(self, css: str = DIS_CSS, tokens: object = DIS_TOKENS, brand: str = "# Marka\nton: sakin\n") -> Path:
        d = self.kok / "tasarim-dili"
        d.mkdir(exist_ok=True)
        (d / "tokens.json").write_text(json.dumps(tokens) if not isinstance(tokens, str) else tokens, encoding="utf-8")
        (d / "theme.css").write_text(css, encoding="utf-8")
        (d / "BRAND.md").write_text(brand, encoding="utf-8")
        return d

    def test_skill_bulma_onceligi(self) -> None:
        self.assertIsNone(brandkit_devir.devir_bul(self.ayar, self.ev))
        _skill(self.ev / ".claude" / "plugins" / "cache" / "plugin87" / "skills", "brandkit", "brandkit")
        sk = brandkit_devir.devir_bul(self.ayar, self.ev)
        assert sk is not None
        self.assertEqual((sk.ad, sk.yer), ("brandkit", "eklenti"))
        _skill(self.ev / ".claude" / "skills", "ui-ux-pro-max", "ui-ux-pro-max")
        sk = brandkit_devir.devir_bul(self.ayar, self.ev)
        assert sk is not None
        self.assertEqual((sk.ad, sk.yer), ("ui-ux-pro-max", "kullanıcı"), "kullanıcı yeri eklentiden önce")
        _skill(self.kok / ".claude" / "skills", "x", "brand-kit-uretici")
        sk = brandkit_devir.devir_bul(self.ayar, self.ev)
        assert sk is not None
        self.assertEqual((sk.ad, sk.yer), ("brand-kit-uretici", "proje"))

    def test_devir_istemi(self) -> None:
        from yolharitasi import bilgi
        from yolharitasi.cli import main

        self.assertIn("yh hat kararlar brandkit", brandkit_devir.devir_istemi(self.ayar, self.ev))
        _skill(self.ev / ".claude" / "skills", "ui-ux-pro-max", "ui-ux-pro-max")
        with self.assertRaisesRegex(YhHata, "yön yok"):
            brandkit_devir.devir_istemi(self.ayar, self.ev)
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        bilgi.karar_yaz(self.ayar, "Ürün ne işe yarar?", "Saha ekibi için sesli not defteri", "proje", konu="amac")
        yonler = ["YÖN 1: Saha — sağlam", "YÖN 2: Sakin — yumuşak", "YÖN 3: Oyunsu — canlı"]
        kod = hat.yon_sec(self.ayar, yonler).split()[0]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), "cevap", kod, "Saha — sağlam"]), 0)
        istem = brandkit_devir.devir_istemi(self.ayar, self.ev, hedef="ui/marka")
        self.assertIn("devir: ui-ux-pro-max skill (kullanıcı:", istem)
        self.assertIn("Seçilen tasarım yönü: Saha — sağlam", istem)
        self.assertIn("Saha ekibi için sesli not defteri", istem)
        self.assertIn("`ui/marka/`", istem)
        self.assertTrue(istem.rstrip().endswith("yh hat kararlar dogrula --yol ui/marka"))

    def test_yh_ciktisi_dogrulamadan_gecer(self) -> None:
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        cikti = brandkit_devir.dogrula(self.ayar)
        self.assertIn("tasarım dili geçti: tasarim-dili/", cikti)
        self.assertIn(f"kontrast: {2 * len(brandkit.CIFTLER)} çift geçti", cikti)

    def test_dis_cikti_gecer_cli(self) -> None:
        from yolharitasi.cli import main

        self._dis_cikti()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kodu = main(["--kok", str(self.kok), "hat", "kararlar", "dogrula"])
        self.assertEqual(kodu, 0, cikti.getvalue())
        self.assertIn("tokens.json: 2 DTCG token, 1 renk", cikti.getvalue())
        # primary-foreground/primary, muted-foreground/muted, foreground/background × 2 tema; gray-900 palet basamağı
        self.assertIn("kontrast: 6 çift geçti", cikti.getvalue())
        olaylar = (self.ayar.durum_dizini / "olaylar.jsonl").read_text(encoding="utf-8")
        self.assertIn('"brandkit_dogrula"', olaylar)

    def test_dis_cikti_sorunlari_birlikte_soylenir(self) -> None:
        self._dis_cikti(css=DIS_CSS.replace("--muted-foreground: #475569", "--muted-foreground: #94a3b8"))
        with self.assertRaisesRegex(YhHata, r"okunması zor çift: acik muted-foreground / muted 2\.\d\d"):
            brandkit_devir.dogrula(self.ayar)
        self._dis_cikti(css=":root{--text:#000;--background:#fff}")
        with self.assertRaisesRegex(YhHata, "koyu tema yok"):
            brandkit_devir.dogrula(self.ayar)
        self._dis_cikti(css=":root{--radius:4px}.dark{--radius:2px}")
        with self.assertRaisesRegex(YhHata, "metin / zemin çifti bulunamadı"):
            brandkit_devir.dogrula(self.ayar)
        self._dis_cikti(tokens="{bozuk", brand="  ")
        with self.assertRaises(YhHata) as h:
            brandkit_devir.dogrula(self.ayar)
        self.assertIn("tokens.json geçerli JSON değil", str(h.exception))
        self.assertIn("BRAND.md boş", str(h.exception), "bütün sorunlar tek hatada")
        self._dis_cikti(tokens={"radius": {"$type": "dimension", "$value": "8px"}})
        with self.assertRaisesRegex(YhHata, "renk tokeni yok"):
            brandkit_devir.dogrula(self.ayar)
        (self.kok / "tasarim-dili" / "BRAND.md").unlink()
        with self.assertRaisesRegex(YhHata, "BRAND.md yok"):
            brandkit_devir.dogrula(self.ayar)
        with self.assertRaisesRegex(YhHata, "klasörü yok"):
            brandkit_devir.dogrula(self.ayar, "baska")

    def test_devirden_sonra_yh_uretimi_dis_dosyayi_ezmez(self) -> None:
        self._dis_cikti()
        with self.assertRaisesRegex(YhHata, "elle yazılmış dosya var"):
            brandkit.uret(self.ayar, "A — x", {"ana": "#2563eb"})


if __name__ == "__main__":
    unittest.main()
