"""MOT-BAS-44c: tasarım dili UI/UX faktör planına bağlanır; kontrast hesabı bilinen WCAG değerleriyle sınanır."""

from __future__ import annotations

import shutil

from tests.ornek import KasaTesti
from yolharitasi import brandkit, brandkit_devir, brandkit_surum, faktor, islem, olay
from yolharitasi.hata import YhHata

UIUX_PLAN = """# UI/UX planı

## Karar

Renk paleti ve yazı tipi tasarım dilinden gelir; ekranlar açık ve koyu temayı destekler.

## Yapı

Ayarlar ekranı ve giriş ekranı aynı bileşen kitaplığını kullanır.
"""

MIMARI_PLAN = """# Mimari planı

## Karar

Depolama SQLite veritabanı.
"""

# WCAG 2.x göreli parlaklık oranları: WebAIM Contrast Checker ve W3C örneklerinde yayımlanan iki haneli değerler.
BILINEN = (
    ("#000000", "#ffffff", 21.00),
    ("#ffffff", "#ffffff", 1.00),
    ("#767676", "#ffffff", 4.54),  # beyaz üstünde AA geçen en açık gri
    ("#777777", "#ffffff", 4.48),  # bir ton açığı geçmez
    ("#595959", "#ffffff", 7.00),  # AAA sınırı
    ("#808080", "#ffffff", 3.95),
    ("#ff0000", "#ffffff", 4.00),
    ("#0000ff", "#ffffff", 8.59),
    ("#008000", "#ffffff", 5.14),
    ("#ffff00", "#ffffff", 1.07),
    ("#595959", "#ffff00", 6.52),
)


class BilinenKontrastTesti(KasaTesti):
    def test_bilinen_oranlar(self) -> None:
        for on, arka, beklenen in BILINEN:
            with self.subTest(on=on, arka=arka):
                self.assertAlmostEqual(brandkit.kontrast(on, arka), beklenen, delta=0.005)
                self.assertAlmostEqual(brandkit.kontrast(arka, on), beklenen, delta=0.005, msg="sıra önemsiz")

    def test_esik_kenari_kapida_ve_devirde_ayni(self) -> None:
        for on, arka, beklenen in BILINEN:
            with self.subTest(on=on, arka=arka):
                css = f":root{{--text:{on};--background:{arka}}}"
                (c,) = [x for x in brandkit_devir.css_kontrast(css) if x.kip == "acik"]
                self.assertAlmostEqual(c.oran, beklenen, delta=0.005, msg="devir doğrulaması aynı hesabı kullanır")
                self.assertEqual(c.gecti, beklenen >= 4.5)

    def test_kapi_bilinen_kotu_cifti_reddeder(self) -> None:
        tk = brandkit.tokens(brandkit.Yon("Sakin — yumuşak", renkler={"ana": "#2563eb"}), "2026-12-01")
        olcum = brandkit.kontrast_kapisi(tk)
        self.assertTrue(all(c.gecti for c in olcum))
        # metin rolünü #777777 / arka planı beyaz yap: 4.48 < 4.5 kapıda kalır
        tk["renk"]["kapi"] = {"gri": {"$value": {"hex": "#777777"}}, "beyaz": {"$value": {"hex": "#ffffff"}}}
        on, arka = brandkit.CIFTLER[0][0], brandkit.CIFTLER[0][1]
        tk["tema"]["acik"][on]["$value"] = "{renk.kapi.gri}"
        tk["tema"]["acik"][arka]["$value"] = "{renk.kapi.beyaz}"
        with self.assertRaises(YhHata) as ctx:
            brandkit.kontrast_kapisi(tk)
        self.assertIn("4.48", str(ctx.exception))


class UiuxBagTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-UI", "Arayüz", "BE")
        self.renk = islem.ekle(self.ayar, "BE-UI", "Giriş ekranı renk paleti").split()[0]
        self.elle = islem.ekle(self.ayar, "BE-UI", "Menü", alanlar={"kaynak": "[[planlar/uiux#Yapı]]"}).split()[0]
        self.depo = islem.ekle(self.ayar, "BE-UI", "Depolama SQLite veritabanı").split()[0]
        self.onceki = islem.ekle(self.ayar, "BE-UI", "Koyu tema renk", alanlar={"brandkit": "eskisurum00"}).split()[0]

    def plan_yaz(self, ad: str, govde: str) -> None:
        yol = faktor.plan_yolu(self.ayar, ad)
        yol.parent.mkdir(parents=True, exist_ok=True)
        imza = faktor.govde_imzasi(govde)
        yol.write_text(f"---\ntur: plan\nfaktor: {ad}\nimza: {imza}\n---\n{govde}", encoding="utf-8", newline="\n")

    def bagla(self) -> list[tuple[str, str]]:
        with olay.harita_kilidi(self.ayar.durum_dizini):  # faktor.bagla: çağıran kilidi tutar, notu kilitte okur
            h = self.harita()
            n = h.madde(self.renk).alan
            return faktor.bagla(self.ayar, n, [m for m in h.maddeler.values() if m.alan.kod == "BE-UI"])

    def test_uiux_kaynakli_tanir(self) -> None:
        self.assertTrue(faktor.uiux_kaynakli("[[planlar/uiux#Karar]]"))
        self.assertTrue(faktor.uiux_kaynakli("[[uiux#Yapı]]"))
        self.assertTrue(faktor.uiux_kaynakli("[[planlar\\uiux]]"))
        self.assertFalse(faktor.uiux_kaynakli("[[planlar/mimari#Karar]]"))
        self.assertFalse(faktor.uiux_kaynakli("[[F-0032 Brandkit]]"))
        self.assertFalse(faktor.uiux_kaynakli(""))

    def test_uiux_maddesine_surum_yazilir_ve_gozden_gecire_girer(self) -> None:
        self.plan_yaz("uiux", UIUX_PLAN)
        self.plan_yaz("mimari", MIMARI_PLAN)
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        surum = brandkit_surum.ayarli(self.ayar)[1]
        self.assertIn(f"tasarım dili {surum} UI/UX maddelerine bağlanır", faktor.ozet_satiri(self.ayar))

        bagli = dict(self.bagla())
        h = self.harita()
        self.assertTrue(bagli[h.madde(self.renk).kod].startswith("uiux#"))
        self.assertEqual(bagli[h.madde(self.depo).kod], "mimari#Karar")
        self.assertEqual(h.madde(self.renk).deger("brandkit"), surum, "yeni uiux bağı sürümü de alır")
        self.assertEqual(h.madde(self.elle).deger("brandkit"), surum, "önceden uiux kaynaklı madde de alır")
        self.assertEqual(h.madde(self.elle).deger("kaynak"), "[[planlar/uiux#Yapı]]", "elle kaynak korunur")
        self.assertIsNone(h.madde(self.depo).deger("brandkit"), "mimari maddesi tasarım diline bağlanmaz")
        self.assertEqual(h.madde(self.onceki).deger("brandkit"), "eskisurum00", "var olan bağ ezilmez")
        self.assertEqual(h.madde(self.renk).deger("kaynak").count("uiux"), 1)  # type: ignore[union-attr]

        self.assertEqual(self.bagla(), [], "ikinci koşu bir şey yazmaz")
        self.assertEqual(self.harita().madde(self.renk).deger("brandkit"), surum)

        ilk_gozden = [m for m in self.harita().maddeler.values() if m.deger(brandkit_surum.GOZDEN)]
        self.assertEqual([m.deger("bulundu") for m in ilk_gozden], [self.onceki], "yalnız eski sürümlü madde")
        self.assertIsNone(ilk_gozden[0].deger("brandkit"), "gözden geçir maddesi tasarım diline bağlanmaz")

        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#16a34a"}, tarih="2026-12-01")
        yeni = brandkit_surum.ayarli(self.ayar)[1]
        gozden = sorted(
            str(m.deger("bulundu")) for m in self.harita().maddeler.values() if m.deger(brandkit_surum.GOZDEN) == yeni
        )
        self.assertEqual(gozden, sorted([self.renk, self.elle, self.onceki]), "uiux bağlı maddeler gözden geçire girer")

    def test_surum_yoksa_yalniz_kaynak(self) -> None:
        self.plan_yaz("uiux", UIUX_PLAN)
        self.assertNotIn("tasarım dili", faktor.ozet_satiri(self.ayar))
        self.bagla()
        h = self.harita()
        self.assertTrue(faktor.uiux_kaynakli(h.madde(self.renk).deger("kaynak") or ""))
        self.assertIsNone(h.madde(self.renk).deger("brandkit"))

    def test_plan_yok_surum_var_elle_uiux_baglanir(self) -> None:
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        surum = brandkit_surum.ayarli(self.ayar)[1]
        self.assertEqual(self.bagla(), [])
        h = self.harita()
        self.assertEqual(h.madde(self.elle).deger("brandkit"), surum)
        self.assertIsNone(h.madde(self.renk).deger("brandkit"), "kaynaksız madde tasarım diline kendiliğinden bağlanmaz")
