"""MOT-BAS-40b: `yh hat planlar`: faktör planı planlar/ klasöründe dosya, tek tur kişi onayı, onay imzayla kaydedilir."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import faktor, hat, hat_plan, suzgec
from yolharitasi.cli import calistir
from yolharitasi.hata import YhHata

BOS = f"## Karar\n\n{faktor.BOS_BOLUM}"


class HatPlanTesti(KasaTesti):
    def kur(self) -> str:
        from yolharitasi import islem

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        kodlar = [self.harita().madde(i).deger("asama") for i in ids[1:]]
        self.assertEqual(kodlar[kodlar.index("kararlar") + 1], "planlar", "planlar aşaması kararlardan hemen sonra")
        return next(i for i in ids[1:] if self.harita().madde(i).deger("asama") == "planlar")

    def doldur(self, f: str, metin: str) -> None:
        yol = faktor.plan_yolu(self.ayar, f)
        eski = yol.read_text(encoding="utf-8")
        self.assertIn(BOS, eski)
        yol.write_text(eski.replace(BOS, f"## Karar\n\n{metin}"), encoding="utf-8", newline="\n")

    def yh(self, *argv: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(calistir(["--kok", str(self.kok), *argv]), 0)
        return cikti.getvalue()

    def test_dosya_tek_tur_onay_imza(self) -> None:
        asama = self.kur()
        self.assertIn("faktör eksik: mimari, teknoloji, backend, uiux", hat_plan.liste(self.ayar))
        with self.assertRaisesRegex(YhHata, "faktör yok: veri"):
            hat_plan.ekle_faktor(self.ayar, "veri")
        hat_plan.ekle_faktor(self.ayar, "mimari")
        with self.assertRaisesRegex(YhHata, "zaten açık"):
            hat_plan.ekle_faktor(self.ayar, "mimari")
        self.assertEqual(len(hat_plan.ekle_sablondan(self.ayar)), 3)
        self.assertEqual(hat_plan.ekle_sablondan(self.ayar), [], "ikinci kez eklenmez")
        with self.assertRaisesRegex(YhHata, "--neden"):
            hat_plan.gec(self.ayar, "uiux", " ")
        self.assertIn("geçilecek: arayüz yok", hat_plan.gec(self.ayar, "uiux", "arayüz yok"))
        with self.assertRaisesRegex(YhHata, "plan dosyası yok: mimari"):
            hat_plan.sor(self.ayar)

        cikti = hat_plan.taslak(self.ayar)
        self.assertEqual(cikti.count("taslak yazıldı"), 3, "geçilen faktöre dosya açılmaz")
        self.assertFalse(faktor.plan_yolu(self.ayar, "uiux").exists())
        self.assertEqual(hat_plan.taslak(self.ayar).count("var, dokunulmadı"), 3, "var olanın üstüne yazılmaz")
        metin = faktor.plan_yolu(self.ayar, "mimari").read_text(encoding="utf-8")
        self.assertTrue(metin.startswith("---\ntur: plan\nfaktor: mimari\n"))
        self.assertIn("planlar/mimari.md", cikti)
        for b in faktor.VARSAYILAN_BOLUM:
            self.assertIn(f"## {b}\n", metin)
        self.assertNotIn("\r\n", metin)
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "taslak")
        with self.assertRaisesRegex(YhHata, "plan boş"):
            hat_plan.sor(self.ayar)

        self.doldur("mimari", "Katmanlı yapı: komut, servis, depolama.")
        self.doldur("teknoloji", "Python 3.12, yalnız standart kitaplık.")
        self.doldur("backend", "Yerel SQLite dosyası.")
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(yok\)"):
            hat_plan.uygula(self.ayar)
        self.assertIn("onay: yok", hat_plan.liste(self.ayar))
        self.assertIn("1 dolu bölüm (Karar)", hat_plan.liste(self.ayar))

        self.assertIn("3 plan, 1 geçilen", hat_plan.sor(self.ayar))
        m = self.harita().madde(asama)
        self.assertEqual(m.kutu, "?")
        self.assertTrue(m.deger("imza"))
        soru = str(m.deger("soru") or "")
        self.assertIn("mimari (Karar)", soru)
        self.assertIn("geçilen: uiux", soru)
        with self.assertRaisesRegex(YhHata, "kişide bekliyor"):
            hat_plan.sor(self.ayar)
        self.assertIn("onay: bekliyor", hat_plan.liste(self.ayar))

        suzgec.cevap(self.ayar, asama, "onayla")
        self.assertIn("onay: onay", hat_plan.liste(self.ayar))
        yol = faktor.plan_yolu(self.ayar, "mimari")
        asil = yol.read_text(encoding="utf-8")
        yol.write_text(asil.replace("depolama", "önbellek"), encoding="utf-8", newline="\n")
        self.assertIn("onay: degisti", hat_plan.liste(self.ayar), "onaydan sonra gövde değişirse onay geçmez")
        with self.assertRaisesRegex(YhHata, "degisti"):
            hat_plan.uygula(self.ayar)
        yol.write_text(asil, encoding="utf-8", newline="\n")

        cikti = hat_plan.uygula(self.ayar)
        self.assertIn("3 plan imzalandı", cikti)
        self.assertIn("1 geçildi", cikti)
        self.assertIn("aşama kapandı", cikti)
        h = self.harita()
        self.assertEqual(h.etkin(h.madde(asama)), "x")
        cocuklar = {str(c.deger("faktor")): c for c in h.madde(asama).cocuklar}
        self.assertEqual(cocuklar["uiux"].kutu, "-", "geçilen iptal")
        kid = str(h.madde(asama).deger("karar"))
        self.assertTrue(kid.startswith("K-"))
        self.assertIn(
            f"kişi: onay {kid} · dosya: yol-haritasi/planlar/mimari.md (imzalı)", str(cocuklar["mimari"].deger("kanit"))
        )
        for f in ("mimari", "teknoloji", "backend"):
            self.assertEqual(faktor.durum(self.ayar, f), "onayli", f)
            metin = faktor.plan_yolu(self.ayar, f).read_text(encoding="utf-8")
            self.assertIn(f"\nimza: {faktor.govde_imzasi(metin)}\nonay: {kid}\n---\n", metin)
        self.assertEqual(
            faktor.plan_yolu(self.ayar, "mimari").read_text(encoding="utf-8").split("---\n", 2)[2], asil.split("---\n", 2)[2]
        )
        self.assertEqual(
            [b.kisa for b in faktor.onayli_bolumler(self.ayar)], ["mimari#Karar", "teknoloji#Karar", "backend#Karar"]
        )

    def test_red_ve_hepsi_gecilen(self) -> None:
        asama = self.kur()
        hat_plan.ekle_faktor(self.ayar, "mimari")
        hat_plan.taslak(self.ayar, "mimari")
        self.doldur("mimari", "Tek katman.")
        for f in ("teknoloji", "backend", "uiux"):
            hat_plan.gec(self.ayar, f, "küçük betik")
        hat_plan.sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "değiştir: iki katman olsun")
        self.assertIn("onay: red", hat_plan.liste(self.ayar))
        with self.assertRaisesRegex(YhHata, r"\(red\)"):
            hat_plan.uygula(self.ayar)
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "taslak", "red planı imzalanmaz")
        hat_plan.gec(self.ayar, "mimari", "kişi plan istemedi")
        with self.assertRaisesRegex(YhHata, "onaylanacak plan yok"):
            hat_plan.sor(self.ayar)
        self.assertIn("4 geçildi; aşama geçildi", hat_plan.uygula(self.ayar), "hepsi geçilince onay gerekmez")
        self.assertEqual(self.harita().etkin(self.harita().madde(asama)), "-", "plansız aşama geçilmiş sayılır")
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "taslak")

    def test_cli(self) -> None:
        self.kur()
        self.assertIn("4 faktör eklendi", self.yh("hat", "planlar", "ekle", "--sablon"))
        self.assertIn("geçilecek", self.yh("hat", "planlar", "gec", "uiux", "--neden", "arayüz yok"))
        self.assertIn("taslak yazıldı", self.yh("hat", "planlar", "taslak", "backend"))
        self.assertIn("backend: yol-haritasi/planlar/backend.md · plan taslak", self.yh("hat", "planlar"))
        with self.assertRaisesRegex(YhHata, r"hat planlar \[ekle"):
            calistir(["--kok", str(self.kok), "hat", "planlar", "bilinmez"])
