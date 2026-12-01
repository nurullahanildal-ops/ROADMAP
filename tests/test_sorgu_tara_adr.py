"""MOT-BAS-68: yük taşıyan seçim yh'nin yarım hat adımlarını değil, projenin ADR / karar belgelerini tanır."""

import unittest

from tests.ornek import KasaTesti
from yolharitasi import sorgu_tara, yarim


class AdrTesti(KasaTesti):
    def _yaz(self, goreli: str, metin: str) -> None:
        yol = self.kok / goreli
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(metin, encoding="utf-8", newline="\n")

    def test_adr_belgeleri_bulunur(self) -> None:
        self._yaz("docs/adr/0001-veritabani.md", "# Veritabanı olarak SQLite\n\nStatus: Accepted\n")
        self._yaz("docs/decisions/0002-api.md", "# REST yerine gRPC\n")
        self._yaz("docs/adr/README.md", "# ADR dizini\n")
        self._yaz("docs/rehber.md", "# Rehber\n")
        adr = {a["id"]: a for a in sorgu_tara.proje_kararlari(self.ayar)}
        self.assertEqual(set(adr), {"docs/adr/0001-veritabani.md", "docs/decisions/0002-api.md"})
        self.assertEqual(adr["docs/adr/0001-veritabani.md"]["metin"], "Veritabanı olarak SQLite")
        self.assertEqual(adr["docs/decisions/0002-api.md"]["tur"], "adr")

    def test_eskimis_adr_ve_harita_klasoru_girmez(self) -> None:
        self._yaz("docs/adr/0003-eski.md", "# Eski seçim\n\n## Status\n\nSuperseded by 0004\n")
        self._yaz("yol-haritasi/adr/0009-ic.md", "# yh içi\n")
        self._yaz("node_modules/x/adr/0001.md", "# bağımlılık\n")
        self.assertEqual(sorgu_tara.proje_kararlari(self.ayar), [])

    def test_yarim_hat_maddesi_tanınır(self) -> None:
        kod = yarim.kurulum_dugumu(self.ayar)
        h = self.harita()
        adimlar = [c for c in h.madde(kod).cocuklar if c.deger("hat") == "yarim"]
        self.assertTrue(adimlar)
        self.assertTrue(all(sorgu_tara.hat_yarim(c, h) for c in adimlar))
        self.assertFalse(sorgu_tara.hat_yarim(h.madde("BE-SES-2"), h))


if __name__ == "__main__":
    unittest.main()
