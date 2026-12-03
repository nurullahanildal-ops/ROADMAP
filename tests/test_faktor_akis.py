"""MOT-BAS-42a: faktör planları uçtan uca (F-0031): taslak → tek tur onay → imza → dal maddesine kaynak → yalnız o bölüm okunur.

Parça testleri: tablo (test_faktor_tablo), onay ve kaynak (test_faktor), aşama (test_hat_plan), yarım proje (test_faktor_yarim),
boşluk (test_bosluk). Burada parçaların birlikte çalıştığı ve imzanın kenar durumları denetlenir.
"""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import faktor, faktor_yarim, hat, hat_plan, islem, suzgec
from yolharitasi.cli import kaynak_bolumu
from yolharitasi.hata import YhHata

BOS = faktor.BOS_BOLUM


class FaktorAkisTesti(KasaTesti):
    def hat_kur(self) -> tuple[str, str, str]:
        """Hattı kurar; (planlar, dallar, maddeler) aşama kimlikleri."""
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        h = self.harita()
        asama = {str(h.madde(i).deger("asama")): i for i in ids[1:]}
        return asama["planlar"], asama["dallar"], asama["maddeler"]

    def bolum_yaz(self, f: str, baslik: str, metin: str) -> None:
        yol = faktor.plan_yolu(self.ayar, f)
        eski = yol.read_text(encoding="utf-8")
        parca = f"## {baslik}\n\n{BOS}"
        self.assertIn(parca, eski, f"{f}#{baslik} boş değil")
        yol.write_text(eski.replace(parca, f"## {baslik}\n\n{metin}"), encoding="utf-8", newline="\n")

    def test_yeni_proje_plan_onaydan_dal_maddesine(self) -> None:
        planlar, dallar, maddeler = self.hat_kur()
        hat_plan.ekle_sablondan(self.ayar)
        hat_plan.gec(self.ayar, "uiux", "arayüz yok, komut satırı")
        hat_plan.taslak(self.ayar)
        self.bolum_yaz("mimari", "Karar", "Katmanlı yapı: komut, servis, depolama.")
        self.bolum_yaz("mimari", "Yapı", "Komut katmanı argparse ile; servis katmanı saf fonksiyonlar.")
        self.bolum_yaz("mimari", "Açık sorular", "Depolama yedeği ne sıklıkla alınır?")
        self.bolum_yaz("teknoloji", "Karar", "Python 3.12, yalnız standart kitaplık.")
        self.bolum_yaz("backend", "Karar", "Yerel SQLite veritabanı, şema sürümlü.")
        self.assertEqual(faktor.onayli_bolumler(self.ayar), [], "onaysız plan kaynak olmaz")

        hat_plan.sor(self.ayar)
        suzgec.cevap(self.ayar, planlar, "onayla")
        hat_plan.uygula(self.ayar)
        self.assertEqual(self.harita().etkin(self.harita().madde(planlar)), "x")
        self.assertEqual(faktor.planlar(self.ayar), {"mimari": "onayli", "teknoloji": "onayli", "backend": "onayli"})

        hat.dal_ekle(self.ayar, "Çekirdek", "BE-CEK")
        hat.dal_sor(self.ayar)
        suzgec.cevap(self.ayar, dallar, "onayla")
        hat.dal_uygula(self.ayar)
        hat.maddeler_ac(self.ayar)
        (be,) = self.harita().madde(maddeler).cocuklar
        komut = islem.ekle(self.ayar, "BE-CEK", "Komut katmanı argparse")
        sema = islem.ekle(self.ayar, None, "SQLite şema sürümü", ust=komut, alanlar={"dosyalar": "db.py"})
        yedek = islem.ekle(self.ayar, None, "Yedek sıklığı", ust=komut, alanlar={"dosyalar": "yedek.py"})
        liste = hat.maddeler_listesi(self.ayar)
        self.assertIn("plan kaynakları (onaylı): mimari: Karar, Yapı, Açık sorular", liste)
        self.assertNotIn("onaysız plan", liste)

        hat.maddeler_sor(self.ayar)
        h = self.harita()
        self.assertEqual(h.madde(komut).deger("kaynak"), "[[planlar/mimari#Yapı]]")
        self.assertEqual(h.madde(sema).deger("kaynak"), "[[planlar/backend#Karar]]")
        self.assertFalse(h.madde(yedek).deger("kaynak"), "Açık sorular kaynak olmaz (cevapsız soru karar değil)")
        metin = kaynak_bolumu(self.ayar, sema)
        self.assertIn("Yerel SQLite veritabanı", metin)
        self.assertIn("yol-haritasi/planlar/backend.md:", metin)
        self.assertNotIn("argparse", metin, "başka plan / bölüm okunmaz")
        self.assertNotIn("onaysız", metin)
        suzgec.cevap(self.ayar, be.id, "onayla")
        self.assertIn("aşama kapandı", hat.maddeler_kapat(self.ayar, ac=False))

        yol = faktor.plan_yolu(self.ayar, "backend")
        yol.write_text(yol.read_text(encoding="utf-8").replace("SQLite", "Postgres"), encoding="utf-8", newline="\n")
        self.assertEqual(faktor.durum(self.ayar, "backend"), "degisti")
        self.assertIn("plan onaysız (degisti)", kaynak_bolumu(self.ayar, sema), "onaydan sonra değişen plan karar değil")
        self.assertNotIn("backend", [b.faktor for b in faktor.onayli_bolumler(self.ayar)])

    def test_yarim_proje_bulgudan_onaya_ve_korunma(self) -> None:
        yaz = self.kok / "app" / "routes" / "users.py"
        yaz.parent.mkdir(parents=True)
        (self.kok / "app" / "__init__.py").write_text("", encoding="utf-8")
        (yaz.parent / "__init__.py").write_text("", encoding="utf-8")
        yaz.write_text(
            "from flask import Flask\napp = Flask(__name__)\n\n"
            "@app.get('/users')\ndef liste():\n    return []\n",
            encoding="utf-8",
            newline="\n",
        )
        (self.kok / "requirements.txt").write_text("flask>=3\n", encoding="utf-8")
        planlar, _, _ = self.hat_kur()
        hat_plan.ekle_faktor(self.ayar, "mimari")
        hat_plan.ekle_faktor(self.ayar, "backend")
        for f in ("teknoloji", "uiux"):
            hat_plan.gec(self.ayar, f, "yarım projede belli")
        cikti = faktor_yarim.calistir(self.ayar)
        self.assertIn("mimari: yol-haritasi/planlar/mimari.md · dolduruldu", cikti)
        dugum = self.harita().madde(planlar).cocuklar[0].id
        self.assertIn(f"\ndugum: {dugum}\n", faktor.plan_yolu(self.ayar, "mimari").read_text(encoding="utf-8"))
        self.assertIn("Bağlam", [b.baslik for b in faktor.bolumler(self.ayar, "mimari")])
        self.assertNotIn("Karar", [b.baslik for b in faktor.bolumler(self.ayar, "mimari")], "karar kişinin: boş kalır")
        self.assertIn("var, dokunulmadı", hat_plan.taslak(self.ayar), "taslak bulguların üstüne yazmaz")

        self.bolum_yaz("mimari", "Karar", "Var olan Flask yapısı korunur.")
        hat_plan.sor(self.ayar)
        suzgec.cevap(self.ayar, planlar, "onayla")
        self.assertIn("2 plan imzalandı", hat_plan.uygula(self.ayar))
        once = faktor.plan_yolu(self.ayar, "mimari").read_text(encoding="utf-8")
        self.assertIn("plan onaylı, dokunulmadı", faktor_yarim.calistir(self.ayar, "mimari"))
        self.assertEqual(faktor.plan_yolu(self.ayar, "mimari").read_text(encoding="utf-8"), once, "onaylı plan bozulmaz")

    def test_imza_kenar_durumlari(self) -> None:
        govde = "# Mimari\n\n## Karar\n\nTek katman.\n"
        lf = f"---\ntur: plan\nfaktor: mimari\n---\n{govde}"
        self.assertEqual(faktor.govde_imzasi(lf), faktor.govde_imzasi(lf.replace("\n", "\r\n")), "CRLF imzayı bozmaz")
        self.assertEqual(faktor.govde_imzasi(lf), faktor.govde_imzasi(lf.replace("katman.", "katman.   ") + "\n\n"))
        self.assertEqual(
            faktor.govde_imzasi(lf), faktor.govde_imzasi(lf.replace("tur: plan", "tur: plan\netiket: x")), "ön bilgi sayılmaz"
        )
        self.assertNotEqual(faktor.govde_imzasi(lf), faktor.govde_imzasi(lf.replace("Tek", "İki")))

        with self.assertRaisesRegex(YhHata, "plan dosyası yok"):
            faktor.imza_yaz(self.ayar, "mimari", "K-0001")
        yol = faktor.plan_yolu(self.ayar, "mimari")
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(govde, encoding="utf-8", newline="\n")
        imza = faktor.imza_yaz(self.ayar, "mimari", "K-0001")
        metin = yol.read_text(encoding="utf-8")
        self.assertTrue(metin.startswith(f"---\ntur: plan\nfaktor: mimari\nimza: {imza}\nonay: K-0001\n---\n# Mimari"))
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "onayli", "ön bilgisiz plana ön bilgi açılır")
        faktor.imza_yaz(self.ayar, "mimari", "K-0002")
        metin = yol.read_text(encoding="utf-8")
        self.assertEqual((metin.count("imza:"), metin.count("onay:")), (1, 1), "yeniden onay eski satırı değiştirir")
        self.assertIn("onay: K-0002", metin)

        b, d = faktor.bul(self.ayar, "mimari", "Kar")
        self.assertEqual((b.kisa if b else None, d), ("mimari#Karar", "onayli"), "bölüm adının başı yeter")
        b, _ = faktor.bul(self.ayar, "planlar\\mimari", "karar")
        self.assertEqual(b.kisa if b else None, "mimari#Karar", "ters bölü ve küçük harf eşlenir")
        self.assertEqual(faktor.bul(self.ayar, "planlar/uiux", "Karar"), (None, "yok"))
