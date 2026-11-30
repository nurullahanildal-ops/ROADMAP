"""MOT-BAS-44b: tasarım dili sürümü değişince eski sürüme bağlı arayüz maddelerine gözden geçir maddesi açılır."""

from __future__ import annotations

import shutil
import tomllib

from tests.ornek import KasaTesti
from yolharitasi import brandkit, brandkit_surum, islem


class GozdenTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-UI", "Arayüz", "BE")
        self.bir = islem.ekle(self.ayar, "BE-UI", "Giriş ekranı").split()[0]
        self.iki = islem.ekle(self.ayar, "BE-UI", "Ayarlar ekranı").split()[0]
        self.uc = islem.ekle(self.ayar, "BE-UI", "Bağsız ekran").split()[0]

    def _surum(self) -> str:
        t = tomllib.loads((self.kok / ".yolharitasi.toml").read_text(encoding="utf-8"))["tasarim"]
        return str(t["surum"])

    def _gozdenler(self) -> list:  # type: ignore[type-arg]
        return [m for m in self.harita().maddeler.values() if m.deger(brandkit_surum.GOZDEN)]

    def test_surum_degisince_bagli_maddelere_gozden_gecir_acilir(self) -> None:
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        ilk = self._surum()
        brandkit_surum.bagla(self.ayar, [self.bir, self.iki])
        self.assertEqual(self._gozdenler(), [], "sürüm değişmeden gözden geçir açılmaz")

        cikti = brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#16a34a"}, tarih="2026-12-01")
        yeni = self._surum()
        g = self._gozdenler()
        self.assertEqual(sorted(m.deger("bulundu") for m in g), sorted([self.bir, self.iki]), "bağsız madde dışarıda")
        for m in g:
            self.assertEqual(m.deger(brandkit_surum.GOZDEN), yeni)
            self.assertTrue(m.baslik.startswith("Gözden geçir: "))
            self.assertIn(f"{ilk} → {yeni}", m.baslik)
            self.assertEqual(m.alan.kod, "BE-UI")
            self.assertIsNone(m.deger("brandkit"), "gözden geçir maddesi kendisi bağlı sayılmaz")
            self.assertTrue(m.deger("sade"))
        self.assertIn("2 arayüz maddesi için gözden geçir açıldı", cikti)

        # aynı sürümle yeniden üretim yinelemez
        cikti = brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#16a34a"}, tarih="2026-12-02")
        self.assertEqual(len(self._gozdenler()), 2)
        self.assertIn("(değişmedi)", cikti)

        # bakılıp yeni sürüme bağlanan madde bir sonraki değişimde yine yakalanır; iptal edilen yakalanmaz
        brandkit_surum.bagla(self.ayar, [self.bir])
        m = self.harita().madde(self.iki)
        m.alan.satirlar[m.satir] = m.alan.satirlar[m.satir].replace("- [ ]", "- [-]", 1)
        from yolharitasi.bicim import not_yaz

        not_yaz(m.alan.yol, m.alan.satirlar)
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#dc2626"}, tarih="2026-12-01")
        ucuncu = self._surum()
        son = [m for m in self._gozdenler() if m.deger(brandkit_surum.GOZDEN) == ucuncu]
        self.assertEqual([m.deger("bulundu") for m in son], [self.bir])

    def test_bagli_madde_yoksa_eski_satir(self) -> None:
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        cikti = brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#16a34a"}, tarih="2026-12-01")
        self.assertIn("eski sürüme bağlı arayüz maddesi yok", cikti)
        self.assertEqual(self._gozdenler(), [])
