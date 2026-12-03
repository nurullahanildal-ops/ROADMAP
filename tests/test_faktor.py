"""MOT-BAS-40c: onaylı faktör planı bölümü dal maddelerine kaynak olur; `yh kaynak` yalnız o bölümü okur."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import faktor, hat, islem, suzgec
from yolharitasi.cli import kaynak_bolumu

GOVDE = """# Mimari planı

## Bağlam

Komut satırı aracı; veri yerel dosyada.

## Seçenekler

<!-- doldurulacak -->

## Karar

Katmanlı yapı: komut, servis, depolama. Depolama SQLite veritabanı.

## Yapı

Komut katmanı argparse ile; servis katmanı saf fonksiyonlar.

## Açık sorular

Veritabanı yedekleme sıklığı ne olacak?
"""


class FaktorTesti(KasaTesti):
    def plan_yaz(self, faktor_adi: str = "mimari", govde: str = GOVDE, onayla: bool = True) -> None:
        imza = f"imza: {faktor.govde_imzasi(govde)}\n" if onayla else ""
        yol = faktor.plan_yolu(self.ayar, faktor_adi)
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(f"---\ntur: plan\nfaktor: {faktor_adi}\n{imza}---\n{govde}", encoding="utf-8", newline="\n")

    def test_onay_imza_ve_bolumler(self) -> None:
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "yok")
        self.plan_yaz(onayla=False)
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "taslak")
        self.assertEqual(faktor.onayli_bolumler(self.ayar), [], "taslak plan kaynak olmaz")
        self.plan_yaz()
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "onayli")
        basliklar = [b.baslik for b in faktor.onayli_bolumler(self.ayar)]
        self.assertEqual(basliklar, ["Bağlam", "Karar", "Yapı", "Açık sorular"], "boş / yalnız yorum bölüm atlanır")
        yol = faktor.plan_yolu(self.ayar, "mimari")
        yol.write_text(yol.read_text(encoding="utf-8").replace("SQLite", "Postgres"), encoding="utf-8", newline="\n")
        self.assertEqual(faktor.durum(self.ayar, "mimari"), "degisti", "onaydan sonra gövde değişirse onay geçmez")
        self.assertEqual(faktor.onayli_bolumler(self.ayar), [])

    def test_eslestir_acik_sorular_baglanmaz(self) -> None:
        self.plan_yaz()
        adaylar = faktor.onayli_bolumler(self.ayar)
        b = faktor.eslestir("SQLite depolama katmanı", adaylar)
        self.assertIsNotNone(b)
        assert b is not None
        self.assertEqual((b.kisa, b.bag), ("mimari#Karar", "[[planlar/mimari#Karar]]"))
        self.assertIsNone(faktor.eslestir("Veritabanı yedekleme sıklığı", adaylar[3:]), "açık soru bağlanmaz")
        self.assertIsNone(faktor.eslestir("Logo rengi", adaylar), "ortak kök yoksa bağ yok")

    def test_kaynak_yalniz_o_bolumu_okur(self) -> None:
        islem.alan_ac(self.ayar, "BE-CEK", "Çekirdek", "BE")
        kod = islem.ekle(self.ayar, "BE-CEK", "Depolama", alanlar={"kaynak": "[[planlar/mimari#Karar]]"})
        self.plan_yaz()
        metin = kaynak_bolumu(self.ayar, kod)
        self.assertIn("Depolama SQLite veritabanı", metin)
        self.assertIn("yol-haritasi/planlar/mimari.md:", metin)
        self.assertNotIn("argparse", metin, "başka bölüm okunmaz")
        self.assertNotIn("onaysız", metin)
        self.plan_yaz(onayla=False)
        self.assertIn("plan onaysız (taslak)", kaynak_bolumu(self.ayar, kod))
        kod2 = islem.ekle(self.ayar, "BE-CEK", "Yok", alanlar={"kaynak": "[[planlar/mimari#Dağıtım]]"})
        self.assertIn("planda bölüm yok", kaynak_bolumu(self.ayar, kod2))

    def test_hat_maddeler_onayli_bolumden_beslenir(self) -> None:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        asama = self.harita().madde(ids[12])  # 12: maddeler (MOT-BAS-38a guvenlik, 40b planlar)
        dal = self.harita().madde(ids[5])
        hat.dal_ekle(self.ayar, "Çekirdek", "BE-CEK")
        hat.dal_sor(self.ayar)
        suzgec.cevap(self.ayar, dal.id, "onayla")
        hat.dal_uygula(self.ayar)
        hat.maddeler_ac(self.ayar)
        (be,) = self.harita().madde(asama.id).cocuklar
        depo = islem.ekle(self.ayar, "BE-CEK", "Depolama katmanı")
        sql = islem.ekle(self.ayar, None, "SQLite veritabanı şeması", ust=depo, alanlar={"dosyalar": "db.py"})
        elle = islem.ekle(
            self.ayar, None, "Komut katmanı", ust=depo, alanlar={"kaynak": "[[planlar/mimari#Yapı]]", "dosyalar": "cli.py"}
        )
        logo = islem.ekle(self.ayar, None, "Logo rengi", ust=depo, alanlar={"dosyalar": "logo.py"})
        self.assertNotIn("plan kaynakları", hat.maddeler_listesi(self.ayar), "plan yoksa satır yok")
        self.plan_yaz("backend", "## Karar\n\nREST yok.\n", onayla=False)
        self.plan_yaz()
        liste = hat.maddeler_listesi(self.ayar)
        self.assertIn("plan kaynakları (onaylı): mimari: Bağlam, Karar, Yapı, Açık sorular", liste)
        self.assertIn("onaysız plan kaynak olmaz: backend (taslak)", liste)
        self.assertIn("kaynaksız 3 madde", liste)
        hat.maddeler_sor(self.ayar)
        h = self.harita()
        self.assertEqual(h.madde(sql).deger("kaynak"), "[[planlar/mimari#Karar]]")
        self.assertEqual(h.madde(depo).deger("kaynak"), "[[planlar/mimari#Karar]]")
        self.assertEqual(h.madde(elle).deger("kaynak"), "[[planlar/mimari#Yapı]]", "elle yazılan kaynak korunur")
        self.assertFalse(h.madde(logo).deger("kaynak"), "eşleşmeyen madde kaynaksız kalır")
        soru = h.madde(be.id).deger("soru") or ""
        self.assertIn("plan kaynağı: 2 madde (mimari#Karar)", soru)
        self.assertIn("Depolama SQLite veritabanı", kaynak_bolumu(self.ayar, sql), "yh kaynak bağlı bölümü okur")
        suzgec.cevap(self.ayar, be.id, "onayla")
        self.assertIn("aşama kapandı", hat.maddeler_kapat(self.ayar, ac=False), "kaynak yazımı onay imzasını bozmaz")
