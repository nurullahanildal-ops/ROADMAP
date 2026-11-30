"""MOT-BAS-44a: tasarım dili sürümü `[tasarim]` ayarında, arayüz maddeleri `brandkit::` alanıyla sürüme bağlı."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tomllib

from tests.ornek import KasaTesti
from yolharitasi import brandkit, brandkit_devir, brandkit_surum, islem
from yolharitasi.hata import YhHata

CSS = ":root{--metin:#111111;--zemin:#ffffff}\n[data-theme=dark]{--metin:#eeeeee;--zemin:#111111}\n"


class SurumTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-UI", "Arayüz", "BE")
        self.bir = islem.ekle(self.ayar, "BE-UI", "Giriş ekranı").split()[0]
        self.iki = islem.ekle(self.ayar, "BE-UI", "Ayarlar ekranı").split()[0]

    def _tasarim(self) -> dict[str, str]:
        t: dict[str, str] = tomllib.loads((self.kok / ".yolharitasi.toml").read_text(encoding="utf-8")).get("tasarim", {})
        return t

    def test_uretim_tasarim_ayarina_yol_ve_surum_yazar(self) -> None:
        cikti = brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        t = self._tasarim()
        self.assertEqual(t["brandkit"], "tasarim-dili")
        self.assertRegex(t["surum"], r"^[0-9a-f]{12}$")
        self.assertEqual(t["surum"], brandkit_surum.surum_hesapla(self.kok / "tasarim-dili"))
        self.assertIn(f"sürüm: {t['surum']} ([tasarim] brandkit + surum yazıldı)", cikti)

    def test_ayni_icerik_baska_gun_ayni_surum(self) -> None:
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        ilk = self._tasarim()["surum"]
        cikti = brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2027-01-15")
        self.assertEqual(self._tasarim()["surum"], ilk, "yalnız tarih değişti: sürüm aynı")
        self.assertIn(f"sürüm: {ilk} (değişmedi)", cikti)

    def test_renk_degisince_surum_degisir(self) -> None:
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        ilk = self._tasarim()["surum"]
        cikti = brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#16a34a"}, tarih="2026-12-01")
        yeni = self._tasarim()["surum"]
        self.assertNotEqual(yeni, ilk)
        self.assertIn(f"sürüm: {ilk} → {yeni}", cikti)
        metin = (self.kok / ".yolharitasi.toml").read_text(encoding="utf-8")
        self.assertEqual(metin.count("[tasarim]"), 1, "bölüm tekrar eklenmez, güncellenir")

    def test_dogrulama_dis_ciktiya_surum_yazar_ve_ayarli_yolu_kullanir(self) -> None:
        d = self.kok / "ui" / "marka"
        d.mkdir(parents=True)
        (d / "tokens.json").write_text(json.dumps({"color": {"$type": "color", "a": {"$value": "#111111"}}}), encoding="utf-8")
        (d / "theme.css").write_text(CSS, encoding="utf-8")
        (d / "BRAND.md").write_text("# Marka\n", encoding="utf-8")
        brandkit_devir.dogrula(self.ayar, "ui/marka")
        t = self._tasarim()
        self.assertEqual(t["brandkit"], "ui/marka")
        # --yol verilmeden ayardaki yol doğrulanır
        self.assertIn("tasarım dili geçti: ui/marka/", brandkit_devir.dogrula(self.ayar))
        (d / "BRAND.md").write_text("# Marka v2\n", encoding="utf-8")
        brandkit_devir.dogrula(self.ayar)
        self.assertEqual(self._tasarim()["surum"], t["surum"], "BRAND.md sürüme girmez")

    def test_maddeler_surume_baglanir(self) -> None:
        with self.assertRaisesRegex(YhHata, r"\[tasarim\] surum yok"):
            brandkit_surum.bagla(self.ayar, [self.bir])
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#2563eb"}, tarih="2026-12-01")
        surum = self._tasarim()["surum"]
        from yolharitasi.cli import main

        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kodu = main(["--kok", str(self.kok), "hat", "kararlar", "bagla", self.bir, self.iki])
        self.assertEqual(kodu, 0, cikti.getvalue())
        self.assertIn(f"sürüm {surum}: 2 madde", cikti.getvalue())
        h = self.harita()
        self.assertEqual(h.madde(self.bir).deger("brandkit"), surum)
        self.assertEqual(h.madde(self.iki).deger("brandkit"), surum)
        # yeniden bağlama tek değerli: satır çoğalmaz
        self.assertIn("zaten bağlı", brandkit_surum.bagla(self.ayar, [self.bir]))
        self.assertEqual(self.harita().madde(self.bir).alanlar["brandkit"], [surum])
        # sürüm değişince yeniden bağlama eskiyi gösterir
        brandkit.uret(self.ayar, "Sakin — yumuşak", {"ana": "#16a34a"}, tarih="2026-12-01")
        yeni = self._tasarim()["surum"]
        self.assertIn(f"{surum} → {yeni}", brandkit_surum.bagla(self.ayar, [self.bir]))
        self.assertEqual(self.harita().madde(self.iki).deger("brandkit"), surum, "bağlanmayan madde eski sürümde kalır")
        with self.assertRaisesRegex(YhHata, "madde yok"):
            brandkit_surum.bagla(self.ayar, ["YOK-1"])

    def test_dosya_yoksa_surum_cikmaz(self) -> None:
        with self.assertRaisesRegex(YhHata, "sürüm çıkmaz"):
            brandkit_surum.surum_hesapla(self.kok)
