"""MOT-KOS-101a: izin verilen her dış eylem olay günlüğünde kalır ve yapılanlarda onaylanan metniyle görünür."""

from __future__ import annotations

import unittest

from tests.test_dis_eylem_1c import ICERIK, SES, TekOnayTesti
from yolharitasi import kanca, olay, yapilanlar


class _Taban(TekOnayTesti):
    """Yalnız kurulum ve yardımcılar alınır; 1c'nin testleri burada yeniden koşmaz."""


for _ad in [a for a in vars(TekOnayTesti) if a.startswith("test_")]:
    setattr(_Taban, _ad, None)


class EylemKaydiTesti(_Taban):
    def topla(self) -> dict[str, object]:
        return yapilanlar.topla(self.ayar, tum=True)

    def test_izinli_eylem_listede(self) -> None:
        self.evet()
        self.assertIsNone(self.komut("git push"))
        kayit = [k for k in olay.oku(self.ayar.durum_dizini) if k["olay"] == "dis_eylem_onay"]
        self.assertEqual(len(kayit), 1)
        v = self.topla()
        met = yapilanlar.metin(v)
        for parca in ("## Dış eylemler", "BE-SES-7", "karar K-", "ornek.invalid duyuru hesabı", "25 TL", ICERIK):
            self.assertIn(parca, met)
        self.assertNotIn("güncel nottan", met)
        yol = yapilanlar.not_yaz(self.ayar, v)
        self.assertIn(ICERIK, yol.read_text(encoding="utf-8"))
        self.assertIn("1 dış eylem", yapilanlar.ozet(v, yol).splitlines()[0])

    def test_calisan_komut_kayitta(self) -> None:
        self.evet()
        self.assertIsNone(self.komut("git  push origin main"))
        met = yapilanlar.metin(self.topla())
        self.assertIn("  komut: git push origin main", met)
        self.assertIn("komut: git push origin main", yapilanlar.not_yaz(self.ayar, self.topla()).read_text(encoding="utf-8"))

    def test_komuttaki_gizli_deger_yazilmaz(self) -> None:
        self.evet()
        komut = (
            'curl -H "Authorization: Bearer GIZLI-BIR" -u ad:GIZLI-IKI -d "api_key=GIZLI-UC" '
            + "https://ad:GIZLI-DORT@example.invalid/x"
        )
        self.assertIsNone(self.komut(komut))
        self.assertIsNotNone(self.komut(komut))  # onay harcandı: red kaydı da maskeli
        gunluk = (self.ayar.durum_dizini / olay.GUNLUK).read_text(encoding="utf-8")
        self.assertIn("dis_eylem_komut", gunluk)
        self.assertIn("dis_eylem_red", gunluk)
        self.assertIn("example.invalid/x", yapilanlar.metin(self.topla()))
        for deger in ("GIZLI-BIR", "GIZLI-IKI", "GIZLI-UC", "GIZLI-DORT"):
            self.assertNotIn(deger, gunluk)

    def test_uzun_komut_kisalir(self) -> None:
        self.evet()
        self.assertIsNone(self.komut("git push origin " + "x" * 900))
        komut = self.topla()["dis_eylemler"][0]["komut"]  # type: ignore[index]
        self.assertEqual(len(komut), kanca.KOMUT_AZAMI)

    def test_komutsuz_eski_kayit(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "dis_eylem_onay", id="be-ses-7", karar=None, gecerli=True)
        self.assertNotIn("komut:", yapilanlar.metin(self.topla()))

    def test_sonradan_degisen_not_kaydi_degistirmez(self) -> None:
        self.evet()
        self.assertIsNone(self.komut("git push"))
        self.not_yaz(SES, self.not_metni(SES).replace("tutar:: 25 TL", "tutar:: 900 TL"))
        met = yapilanlar.metin(self.topla())
        self.assertIn("25 TL", met)
        self.assertNotIn("900 TL", met)

    def test_engellenen_eylem_listeye_girmez(self) -> None:
        self.assertIsNotNone(self.komut("git push"))  # onay yok
        self.evet()
        self.not_yaz(SES, self.not_metni(SES).replace("tutar:: 25 TL", "tutar:: 900 TL"))
        self.assertIsNotNone(self.komut("git push"))  # onaylanan metin değişti
        v = self.topla()
        self.assertEqual(v["dis_eylemler"], [])
        self.assertNotIn("Dış eylemler", yapilanlar.metin(v))

    def test_kararsiz_onay_guncel_nottan(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "dis_eylem_onay", id="be-ses-7", karar=None, gecerli=True)
        self.assertIn("(güncel nottan)", yapilanlar.metin(self.topla()))


del TekOnayTesti  # modülde adı kalırsa yükleyici 1c testlerini ikinci kez koşar


if __name__ == "__main__":
    unittest.main()
