"""Sorgula yarım proje modu: 2d ağacından sonra MOT-BAS-10'un 3 sorusu (MOT-SRG-1d)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import olay, sorgu, sorgu_paket, sorgu_yarim, yarim


class SorguYarimTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def kod(self) -> None:
        self.yaz("README.md", "# Proje\n\nSes komutlarıyla çalışan\nmasaüstü asistanı.\n")
        self.yaz("cekirdek/__init__.py", "")
        self.yaz("cekirdek/ortak.py", "X = 1\n" * 900)
        self.yaz("cekirdek/is.py", "from api import uc\nfrom cekirdek import ortak\n")
        self.yaz("api/__init__.py", "")
        self.yaz("api/uc.py", "from cekirdek import ortak\n")
        for i in range(4):
            self.yaz(f"arayuz/e{i}.py", "from cekirdek import ortak\nfrom api import uc\n")

    def test_agac_yoksa_calismaz(self) -> None:
        self.kod()
        self.assertFalse(sorgu_yarim.agac_var(self.ayar))
        m = sorgu.calistir(self.ayar, self.harita(), "yarim")
        self.assertIn("önce var olanı ağaca dök", m)
        self.assertEqual(sorgu.oku(self.ayar).get("bulgular"), [])

    def test_uc_soru_bulgu_ve_kayit(self) -> None:
        self.kod()
        yarim.uygula(self.ayar)
        self.assertTrue(sorgu_yarim.agac_var(self.ayar))
        s = sorgu_yarim.tara(self.ayar)
        self.assertEqual(set(s["sayim"]), {"mimari", "backend", "yapi"})
        self.assertGreater(s["sayim"]["mimari"], 0, "döngü / tanrı modül işareti")
        for b in s["bulgular"]:
            self.assertIn(b["onem"], sorgu_paket.ONEMLER)
            self.assertEqual(b["mercek"], "yarim")
            self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, b["kanit"]), b)
        self.assertTrue(any(b["gecis"] == "mimari" and b["onem"] == "YÜKSEK" for b in s["bulgular"]))
        m = sorgu.calistir(self.ayar, self.harita(), "yarim")
        self.assertIn("sorgula yarim:", m)
        self.assertTrue(any(o.get("olay") == "sorgu" and o.get("eylem") == "yarim" for o in olay.oku(self.ayar.durum_dizini)))

    def test_yeniden_kosu_yarim_bulgulari_yeniler_digerleri_kalir(self) -> None:
        self.kod()
        yarim.uygula(self.ayar)
        sorgu.yaz(self.ayar, {"bulgular": [{"mercek": "motor", "ozet": "m"}, {"mercek": "yarim", "ozet": "eski"}]})
        sorgu.calistir(self.ayar, self.harita(), "yarim")
        sorgu.calistir(self.ayar, self.harita(), "yarim")
        bul = sorgu.oku(self.ayar)["bulgular"]
        self.assertEqual(sum(1 for b in bul if b["mercek"] == "motor"), 1)
        self.assertFalse(any(b["ozet"] == "eski" for b in bul))
        self.assertEqual(len(bul) - 1, len(sorgu_yarim.tara(self.ayar)["bulgular"]), "ikinci koşu yinelemez")

    def test_backend_yoksa_backend_bulgusu_yok(self) -> None:
        self.kod()
        yarim.uygula(self.ayar)
        self.assertEqual(sorgu_yarim.tara(self.ayar)["sayim"]["backend"], 0)
