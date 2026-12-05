"""Gizlilik serbest listesi: depo açık yayınlanmıyorsa kişi bazı denetimleri kapatır.

`.yolharitasi.toml` `[gizlilik] serbest = ["oteki_proje", "eposta", "ev_yolu"]`:
- oteki_proje: yer imlerinden gelen öteki proje adları gizli sayılmaz (elle `gizlilik.txt` listesi yine sayılır);
- eposta: e-posta kalıbı ve git `user.email` gizli sayılmaz;
- ev_yolu: ev dizini yolu (`C:\\Users\\<ad>` …) gizli sayılmaz.
Liste yoksa motor eskisi gibi korur. Git `user.name` denetimi listede yok, hep sürer.
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bilgi, gizlilik, islem
from yolharitasi.dosya import gecici_sil

KOK = Path(__file__).resolve().parent.parent
AT = "@"
EPOSTA = "biri" + AT + "baskaalan.org"
EV = "C:\\Users\\" + "kisiadi" + "\\belgeler"


class SerbestTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = Path(tempfile.mkdtemp(prefix="yh-serbest-ev-"))
        self.addCleanup(gecici_sil, self.ev)
        satir = {"proje": "Obursuzcuk", "kok": "D:/projeler/obursuzcuk"}
        (self.ev / "yerimleri.jsonl").write_text(json.dumps(satir) + "\n", encoding="utf-8")
        (self.ev / "gizlilik.txt").write_text("elleyazilan\n", encoding="utf-8")
        yama = mock.patch.object(gizlilik, "_ev_dizinleri", return_value=[self.ev])
        yama.start()
        self.addCleanup(yama.stop)

    def serbest_yaz(self, *turler: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        liste = ", ".join(f'"{x}"' for x in turler)
        t.write_text(t.read_text(encoding="utf-8") + f"\n[gizlilik]\nserbest = [{liste}]\n", encoding="utf-8", newline="\n")

    def test_liste_okunur_bilinmeyen_atilir(self):
        self.assertEqual(gizlilik.serbest(self.kok), frozenset())
        self.serbest_yaz("oteki_proje", "eposta", "uydurma")
        self.assertEqual(gizlilik.serbest(self.kok), frozenset({"oteki_proje", "eposta"}))

    def test_oteki_proje_serbest_elle_liste_kalir(self):
        self.assertIn("obursuzcuk", gizlilik.proje_adlari(self.kok))
        self.serbest_yaz("oteki_proje")
        adlar = gizlilik.proje_adlari(self.kok)
        self.assertNotIn("obursuzcuk", adlar)
        self.assertIn("elleyazilan", adlar)  # kişinin bilerek gizlediği terim

    def test_karar_notu_maskelenmez(self):
        self.serbest_yaz("oteki_proje")
        k = bilgi.karar_yaz(self.ayar, "hangi kopyada denensin?", "Obursuzcuk (3 değişiklik)")
        self.assertIn("Obursuzcuk", k.yol.read_text(encoding="utf-8"))

    def test_satir_denetle_serbest(self):
        satir = f"adres {EPOSTA} yol {EV}"
        turler = {t for t, _ in gizlilik.satir_denetle(satir, set(), "", None)}
        self.assertEqual(turler, {"e-posta", "ev yolu"})
        self.assertEqual(gizlilik.satir_denetle(satir, set(), "", None, frozenset({"eposta", "ev_yolu"})), [])
        kalan = {t for t, _ in gizlilik.satir_denetle(satir, set(), "", None, frozenset({"eposta"}))}
        self.assertEqual(kalan, {"ev yolu"})

    def test_terimler_eposta_ve_ev_yolu_dusulur(self):
        gitler = {"user.name": "Gitkisi Adi", "user.email": "gitkisi.posta" + AT + "ornekalan.net"}
        with mock.patch.object(gizlilik, "_git", side_effect=lambda k, *a: gitler.get(a[-1])):
            once = gizlilik.terimler(self.kok)
            self.serbest_yaz("eposta", "ev_yolu")
            sonra = gizlilik.terimler(self.kok)
        self.assertIn("gitkisi.posta", once)
        self.assertNotIn("gitkisi.posta", sonra)
        self.assertNotIn("gitkisi.posta" + AT + "ornekalan.net", sonra)
        self.assertIn("gitkisi", sonra)  # user.name denetimi sürer
        ev = str(Path.home()).lower()
        self.assertIn(ev, once)
        self.assertNotIn(ev, sonra)

    def test_denetle_serbestle_temiz(self):
        (self.kok / "motor").mkdir(exist_ok=True)
        (self.kok / "motor" / "a.py").write_text(f"x = '{EPOSTA}'\ny = r'{EV}'\n", encoding="utf-8")
        with mock.patch.object(gizlilik, "paket_dosyalari", return_value=["motor/a.py"]):
            self.assertTrue(gizlilik.denetle(self.kok))
            self.serbest_yaz("eposta", "ev_yolu")
            self.assertEqual(gizlilik.denetle(self.kok), [])

    def test_kanit_sizintisi_serbest(self):
        self.assertNotEqual(islem.kanit_sizintisi("obursuzcuk deposunda denendi", self.kok), [])
        self.serbest_yaz("oteki_proje", "eposta", "ev_yolu")
        self.assertEqual(islem.kanit_sizintisi(f"obursuzcuk deposunda denendi · {EV}", self.kok), [])


class DepoKarariTesti(unittest.TestCase):
    def test_bu_depo_uc_turu_serbest_birakir(self):
        # depo açık yayınlanmaz (kişi kararı 2026-12-04): öteki proje adı, e-posta, ev yolu depoda bulunabilir
        self.assertEqual(gizlilik.serbest(KOK), frozenset({"oteki_proje", "eposta", "ev_yolu"}))


if __name__ == "__main__":
    unittest.main()
