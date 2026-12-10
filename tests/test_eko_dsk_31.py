from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import onaytur, sira, suzgec
from yolharitasi.harita import Harita


class PushSorusuTesti(KasaTesti):
    """EKO-DSK-31 (S-0205): push / gönderme soran kişi sorusu maddeyi dış eylem yapar."""

    def sor(self, soru: str) -> suzgec.Sonuc:
        h = Harita.yukle(self.ayar)
        self.kimlik = next(m.id for m in h.maddeler.values() if m.kutu == " ")
        return suzgec.suz(self.ayar, soru, self.kimlik, ["Gönder", "Gönderme"], "Gönder")

    def madde(self):  # type: ignore[no-untyped-def]
        return Harita.yukle(self.ayar).madde(self.kimlik)

    def test_push_sorusu_dis_eylem_yazar_ve_tam_metin_sorar(self) -> None:
        r = self.sor("Kayıtları GitHub'daki kapalı depoya gönderelim mi?")
        m = self.madde()
        self.assertEqual(r.karar, "SOR")
        self.assertTrue(sira.dis_eylem(m))
        self.assertTrue(m.deger("hedef"))
        self.assertEqual(m.kutu, "?")
        self.assertIn(onaytur.dis_ozet(m), r.metin)
        self.assertIn("GitHub", onaytur.dis_ozet(m))

    def test_siradan_soru_tur_yazmaz(self) -> None:
        for soru in ("Telefona bildirim gönderilsin mi?", "Push kancası depoda değişsin mi?"):
            self.sor(soru)
            self.assertFalse(sira.dis_eylem(self.madde()), soru)

    def test_eski_onay_push_acmaz(self) -> None:
        self.sor("Bir şey soruyorum, olur mu?")
        yol = self.madde().alan.yol
        satirlar = yol.read_text(encoding="utf-8").split("\n")
        i = next(i for i, s in enumerate(satirlar) if f"[id:: {self.kimlik}]" in s)
        satirlar.insert(i + 1, "  - onay:: kişi 2026-12-10 panelden: onay")
        yol.write_text("\n".join(satirlar), encoding="utf-8", newline="\n")
        self.assertTrue(sira.onayli(self.madde()))
        self.sor("git push yapılsın mı?")
        self.assertFalse(sira.onayli(self.madde()))
