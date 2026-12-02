import json
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import dosya_tahmin as dt


def _gecmis() -> dt.Gecmis:
    g = dt.Gecmis()
    g.dosyalar = {"A-B-1": {"src/ortak.py", "src/eski.py"}, "A-B-2": {"src/ortak.py"}}
    g.ilk = {"A-B-1": 0, "A-B-2": 5}
    return g


class TahminTesti(KasaTesti):
    def _ilk(self):
        h = self.harita()
        m = next(x for x in h.maddeler.values() if x.yaprak)
        return h, m

    def test_metindeki_modul_adi_ve_yol_tahmin_edilir(self) -> None:
        h, m = self._ilk()
        m.baslik = "sahiplik düzeltmesi ve `src/ortak.py` değişir"
        t = dt.tahmin_et(m, h, ["src/ortak.py", "motor/yolharitasi/sahiplik.py", "motor/yolharitasi/cli.py"], dt.Gecmis())
        self.assertIn("src/ortak.py", t)
        self.assertIn("motor/yolharitasi/sahiplik.py", t)
        self.assertEqual(t["src/ortak.py"][1], ["metin"])

    def test_komut_cli_ve_ayni_adli_modulu_verir(self) -> None:
        h, m = self._ilk()
        m.baslik = "yh sahiplik komutu"
        t = dt.tahmin_et(m, h, ["motor/yolharitasi/cli.py", "motor/yolharitasi/sahiplik.py"], dt.Gecmis())
        self.assertIn("motor/yolharitasi/cli.py", t)
        self.assertIn("komut", t["motor/yolharitasi/sahiplik.py"][1])

    def test_kardes_gecmisi_sinirdan_sonrasi_sayilmaz(self) -> None:
        h, m = self._ilk()
        m.baslik = "başka bir şey"
        kardes = mock.Mock(kod="A-B-1")
        with mock.patch.object(dt, "kardesler", return_value=[kardes]):
            g = _gecmis()
            self.assertIn("src/eski.py", dt.tahmin_et(m, h, ["src/eski.py", "src/ortak.py"], g))
            self.assertEqual(dt.tahmin_et(m, h, ["src/eski.py"], g, sinir=0), {})

    def test_bos_gecmis_tahmin_yok(self) -> None:
        h, m = self._ilk()
        m.baslik = "hiçbir ad geçmiyor"
        self.assertEqual(dt.tahmin_et(m, h, ["src/ortak.py"], dt.Gecmis()), {})

    def test_uygula_json_yazar_notlara_dokunmaz(self) -> None:
        notlar = {p: p.read_bytes() for p in (self.kok / "yol-haritasi").rglob("*.md")}
        with (
            mock.patch.object(dt, "izlenen", return_value=["motor/x/sahiplik.py"]),
            mock.patch.object(dt, "gecmis_oku", return_value=dt.Gecmis()),
            mock.patch.object(dt, "hazirlar", return_value=[self._ilk()[1]]),
            mock.patch.object(dt, "_metin", return_value="sahiplik"),
        ):
            cikti = dt.calistir(self.ayar, False, False)
            self.assertFalse((self.ayar.durum_dizini / dt.CIKTI).exists())
            self.assertIn("yazılmadı", cikti)
            dt.calistir(self.ayar, True, False)
        veri = json.loads((self.ayar.durum_dizini / dt.CIKTI).read_text(encoding="utf-8"))
        self.assertEqual(list(veri.values()), [["motor/x/sahiplik.py"]])
        self.assertEqual(notlar, {p: p.read_bytes() for p in (self.kok / "yol-haritasi").rglob("*.md")})

    def test_olc_yalniz_onceki_gecmisle_ve_metni(self) -> None:
        r = {"madde": 0}
        self.assertIn("yok", dt.olc_metni(r))
        r = dict(madde=4, kapsama_medyan=0.5, kapsama_ortalama=0.4, tahminsiz=1, cift=6, gercek_ortak=2, yakalanan=1,
                 ortaksiz=4, yanlis_alarm=1)
        self.assertIn("çakışma yakalama 1/2", dt.olc_metni(r))
        self.assertIn("yanlış alarm 1/4", dt.olc_metni(r))


if __name__ == "__main__":
    unittest.main()
