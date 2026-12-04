"""MOT-BAS-130: güvenlik taraması aynı belirtili açık sorunu bulursa yenisini açmaz, var olanı günceller."""

from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import guvenlik, hat, islem
from yolharitasi.backend import denetle, uygula

# Sahte gizli değer parça parça kurulur: bu test dosyası taranınca kendisi bulgu vermesin.
AWS = "AKIA" + "Q7ZP" * 4


class GuvenlikTekrarTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        p = mock.patch.object(guvenlik, "_bul", return_value="")
        p.start()
        self.addCleanup(p.stop)
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        m = hat._asama(self.harita(), "guvenlik")
        assert m is not None
        self.asama = str(m.id)
        self.yaz("app/ayar.py", f'AWS_ID = "{AWS}"\n')

    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def test_backend_engeli_varken_yeni_sorun_acilmaz_var_olan_guncellenir(self) -> None:
        uygula(self.ayar, denetle(self.ayar), self.asama)
        once = self.harita()
        (eski,) = [s for s in once.sorunlar.values() if s.baslik.startswith("Kodda gizli bilgi")]
        self.assertEqual(eski.tur, "engel")
        cikti = guvenlik.tara(self.ayar)
        h = self.harita()
        ayni = [s for s in h.sorunlar.values() if s.baslik.startswith("Kodda gizli bilgi")]
        self.assertEqual([s.id for s in ayni], [eski.id], cikti)
        self.assertEqual((ayni[0].tur, ayni[0].ciddiyet, ayni[0].cozum), ("guvenlik", "kritik", eski.cozum))
        self.assertEqual(len(h.maddeler), len(once.maddeler), "ikinci çözüm maddesi açılmaz")
        self.assertIn(eski.id, guvenlik.acik_kritik(h))
        metin = ayni[0].yol.read_text(encoding="utf-8")
        self.assertIn("app/ayar.py:1", metin)
        self.assertNotIn(AWS, metin)

    def test_yeniden_tarama_yerleri_gunceller_satiri_cogaltmaz(self) -> None:
        guvenlik.tara(self.ayar)
        sayi = len(self.harita().sorunlar)
        self.yaz("app/baska.py", f'KIMLIK = "{AWS}"\n')
        guvenlik.tara(self.ayar)
        cikti = guvenlik.tara(self.ayar)
        h = self.harita()
        self.assertEqual(len(h.sorunlar), sayi, cikti)
        metin = "\n".join(s.yol.read_text(encoding="utf-8") for s in h.sorunlar.values())
        self.assertEqual(metin.count("- Güncel (güvenlik taraması"), sayi)
        self.assertIn("app/baska.py:1", metin)
        self.assertNotIn("güncellendi", cikti, "değişiklik yoksa yazılmaz")

    def test_kuru_tarama_kaydi_degistirmez(self) -> None:
        uygula(self.ayar, denetle(self.ayar), self.asama)
        once = {s.id: s.yol.read_text(encoding="utf-8") for s in self.harita().sorunlar.values()}
        guvenlik.tara(self.ayar, kuru=True)
        self.assertEqual({s.id: s.yol.read_text(encoding="utf-8") for s in self.harita().sorunlar.values()}, once)
