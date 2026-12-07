"""MOT-DZN-4a (K-0290): oluşturma kapısı; yalnız yeni maddeler yer (L) ve sıra (M) denetiminden geçer."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from tests.test_fikir import IKI_DEPO, kart_doldur
from tests.test_fikir_taslak_110 import taslak_koy
from yolharitasi import cli, fikir, islem, olay

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YABANCI = "Ajan kartlarında ajanlar ekranı görseli tıklanabilir"


class KapiTesti(KasaTesti):
    def _ekle(self, baslik: str, alan: str = "BE-SES") -> str:
        return islem.ekle(self.ayar, alan, baslik)

    def _olaylar(self, ad: str) -> list[dict[str, object]]:
        return [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == ad]

    def test_kisi_fikrinde_tek_guclu_aday_kendisi_tasinir_ve_gunluge_yazilir(self) -> None:
        kimlik = self._ekle(YABANCI)
        r = fikir.kapi(self.ayar, [kimlik], kendi_tasi=True)
        yeni = r["eslesme"][kimlik]
        self.assertTrue(yeni.startswith("ui-ajn-"), r)
        self.assertEqual(self.harita().madde(kimlik).kutu, "-")
        self.assertEqual(self.harita().madde(yeni).baslik, YABANCI)
        self.assertEqual((r["bulgular"], r["soru"]), ([], ""))
        self.assertEqual(len(self._olaylar("tasi")), 1)
        self.assertEqual(len(self._olaylar("yer_kapisi")), 1)

    def test_ajan_onerisi_tasinmaz_tek_soru(self) -> None:
        kimlik = self._ekle(YABANCI)
        r = fikir.kapi(self.ayar, [kimlik], kendi_tasi=False)
        self.assertEqual((r["eslesme"], r["soru"]), ({}, "SOR"), r)
        self.assertIn("aday alan UI-AJN", r["bulgular"][0])
        self.assertEqual(self.harita().madde(kimlik).kutu, "?")

    def test_yerinde_madde_sessiz_gecer(self) -> None:
        kimlik = self._ekle("Yeni iş")
        r = fikir.kapi(self.ayar, [kimlik], kendi_tasi=True)
        self.assertEqual(r, {"eslesme": {}, "bulgular": [], "soru": ""})

    def test_eski_maddenin_bulgusu_sorulmaz(self) -> None:
        self._ekle(YABANCI)
        yeni = self._ekle("Yeni iş")
        self.assertEqual(fikir.kapi(self.ayar, [yeni], kendi_tasi=False)["bulgular"], [])

    def test_sira_bulgusu_tek_soruda(self) -> None:
        a = islem.ekle(self.ayar, "BE-SES", "Birinci iş", alanlar={"dosyalar": "ortak/x.py"})
        b = islem.ekle(self.ayar, "BE-SES", "İkinci iş", alanlar={"dosyalar": "ortak/x.py"})
        r = fikir.kapi(self.ayar, [a, b], kendi_tasi=True)
        self.assertEqual(r["soru"], "SOR", r)
        self.assertTrue(any("ortak/x.py" in o for o in r["bulgular"]), r)
        self.assertEqual(len(self._olaylar("soru")), 1)

    def test_yerlestir_kapidan_gecer(self) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + '\n[arastirma]\nag = "izinli"\n', encoding="utf-8", newline="\n")
        k = fikir.ac(self.ayar, "Ses yoluna ek", boyut="S", kaynak="kisi")
        kart_doldur(k.yol, IKI_DEPO)
        taslak_koy(k.yol, f"## Yapı taslağı\n\nalan: BE-SES\n- 1 Yeni dal\n  - 1a {YABANCI}\n")
        from tests.test_fikir import sahte_github

        d = fikir.dogrula(self.ayar, k.id, getir=sahte_github)
        self.assertEqual(d["eksik"], [])
        r = fikir.yerlestir(self.ayar, k.id)
        self.assertTrue(r["maddeler"][0].startswith("UI-AJN-"), r)
        self.assertEqual(len(r["denetim"]["eslesme"]), 2)
        self.assertIn(next(iter(r["denetim"]["eslesme"].values())), str(fikir.kart_bul(self.ayar, k.id).on["maddeler"]))

    def test_yh_ekle_kapidan_gecer_ve_sonucu_yazar(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "ekle", "BE-SES", YABANCI, "--sade", "Kart tıklanınca ekran açılır"])
        self.assertEqual(kod, 0)
        self.assertIn("yer / sıra:", cikti.getvalue())
        self.assertIn("aday alan UI-AJN", cikti.getvalue())
        self.assertIn("tek soru kişiye soruldu", cikti.getvalue())
