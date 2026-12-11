"""EKO-VRZ-7c: proje yönlendirici."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))

from yolharitasi.eko import yetenek, yonlendir
from yolharitasi.hata import YhHata

PROJELER = """bicim = 1

[[proje]]
ad = "devre"
gorunen = "Şirket Devre"
aciklama = "Arduino ve elektronik kart tasarımı"

[[proje]]
ad = "bicim"
gorunen = "Şirket Biçim"
aciklama = "kutu ve parça modelleme tasarımı"

[[proje]]
ad = "ses"
gorunen = "Şirket Ses"
etiketler = ["müzik", "seslendirme"]
"""


def _yetenek(kimlik: str, proje: str, ozet: str, durum: str = "hazir") -> str:
    return f'''id = "{kimlik}"
proje = "{proje}"
tur = "skill"
surum = "1.0.0"
durum = "{durum}"
ozet = "{ozet}"

[izin]
oku = []
yaz = []
ag = false
dis_eylem = false
'''


class Yonlendirici(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dizin = Path(tmp.name)
        (self.dizin / "projeler.toml").write_text(PROJELER, encoding="utf-8")
        self.yayin = self.dizin / yetenek.YAYIN_DIZINI / yetenek.YAYIMLANAN
        self.yayin.mkdir(parents=True)

    def _yayimla(self, kimlik: str, proje: str, ozet: str, durum: str = "hazir") -> None:
        (self.yayin / f"{kimlik}@1.0.0.toml").write_text(_yetenek(kimlik, proje, ozet, durum), encoding="utf-8")

    def test_tek_aday_soru_sormaz(self) -> None:
        self._yayimla("kart-cizimi", "devre", "Arduino şeması çizer")
        y = yonlendir.yonlendir(self.dizin, "bir Arduino tasarla")
        self.assertEqual(("devre", ""), (y.proje, y.soru))
        self.assertEqual(("kart-cizimi",), y.adaylar[0].yetenekler)

    def test_yalniz_yetenekten_bulur(self) -> None:
        self._yayimla("lehim-denetimi", "devre", "lehim noktalarını denetler")
        self.assertEqual("devre", yonlendir.yonlendir(self.dizin, "lehimlere bak").proje)

    def test_hazir_olmayan_yetenek_sayilmaz(self) -> None:
        self._yayimla("lehim-denetimi", "devre", "lehim noktalarını denetler", durum="taslak")
        self.assertEqual("", yonlendir.yonlendir(self.dizin, "lehimlere bak").proje)

    def test_esitlikte_tek_soru(self) -> None:
        y = yonlendir.yonlendir(self.dizin, "yeni tasarım yap")
        self.assertEqual("", y.proje)
        self.assertEqual(("bicim", "devre"), y.secenekler)
        self.assertEqual(1, y.soru.count("?"))

    def test_eslesme_yoksa_butun_projeler_sorulur(self) -> None:
        y = yonlendir.yonlendir(self.dizin, "faturaları öde")
        self.assertEqual((), y.adaylar)
        self.assertEqual(("bicim", "devre", "ses"), y.secenekler)
        self.assertTrue(y.soru)

    def test_adi_gecen_proje_secilir(self) -> None:
        y = yonlendir.yonlendir(self.dizin, "Şirket Ses için kutu ve parça modelleme")
        self.assertEqual(("ses", ""), (y.proje, y.soru))

    def test_ortak_ad_sozcugu_ayirmaz(self) -> None:
        self.assertEqual("devre", yonlendir.yonlendir(self.dizin, "şirket için elektronik iş").proje)

    def test_katalogda_olmayan_yetenek_projesi_aday(self) -> None:
        self._yayimla("video-kes", "kurgu", "video keser")
        self.assertEqual("kurgu", yonlendir.yonlendir(self.dizin, "videoyu kes").proje)

    def test_kisa_sozcugun_ekli_hali(self) -> None:
        for cumle in ("kutulu bir şey", "kutuları göster", "kutusuz olsun", "kutuyu aç"):
            self.assertEqual("bicim", yonlendir.yonlendir(self.dizin, cumle).proje, cumle)
        self.assertEqual("ses", yonlendir.yonlendir(self.dizin, "sesli anlatım").proje)

    def test_kisa_sozcukle_baslayan_baska_sozcuk_eslesmez(self) -> None:
        for cumle in ("kutup gezisi", "sesame al", "sese"):
            self.assertEqual((), yonlendir.yonlendir(self.dizin, cumle).adaylar, cumle)

    def test_bos_cumle(self) -> None:
        with self.assertRaises(YhHata):
            yonlendir.yonlendir(self.dizin, "  ")

    def test_hicbir_sey_yazmaz(self) -> None:
        once = sorted(p.name for p in self.dizin.rglob("*"))
        yonlendir.yonlendir(self.dizin, "bir Arduino tasarla")
        self.assertEqual(once, sorted(p.name for p in self.dizin.rglob("*")))


if __name__ == "__main__":
    unittest.main()
