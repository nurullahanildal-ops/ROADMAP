"""Harita ekran denetimi: MOT-HRT-16e. Playwright yoksa ya da harita.json yoksa atlanır.

MOT-VRM-1a (K-0181): ekran görüntüleri testin geçici klasörüne yazılır. `yol-haritasi/_durum/ekran/` referans görselleri
testte salt okunurdur; görüntüyü saklamak isteyen kişi `YH_EKRAN_CIKTI` ile depo dışı bir klasör verir.
"""
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import harita_sayfa

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "yol-haritasi" / "_durum" / "harita.json"
EKRAN = KOK / "yol-haritasi" / "_durum" / "ekran"  # referans görseller: testte salt okunur
ORTAM = "YH_EKRAN_CIKTI"
BOYUTLAR = ((1600, 1000), (1280, 800))


def cikti_dizini(gecici: Path) -> Path:
    """Görüntülerin yazılacağı yer: varsayılan testin geçici klasörü; `YH_EKRAN_CIKTI` verilmişse o klasör.
    Referans klasörü (ya da altı) verilirse ret: test izlenen görseli değiştiremez."""
    istenen = os.environ.get(ORTAM)
    if not istenen:
        return gecici
    yol = Path(istenen).resolve()
    ref = EKRAN.resolve()
    if yol == ref or ref in yol.parents:
        raise ValueError(f"{ORTAM} referans görsel klasörünü gösteriyor: {yol}")
    yol.mkdir(parents=True, exist_ok=True)
    return yol


def karmalar(dizin: Path) -> dict[str, str]:
    """Klasördeki dosyaların sha256 karması (yoksa boş)."""
    if not dizin.is_dir():
        return {}
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dizin.iterdir()) if p.is_file()}


class CiktiDiziniTesti(unittest.TestCase):
    def test_varsayilan_gecici_klasor(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(ORTAM, None)
            gecici = Path(tempfile.gettempdir())
            self.assertEqual(cikti_dizini(gecici), gecici)

    def test_referans_klasoru_reddedilir(self):
        for yol in (EKRAN, EKRAN / "alt"):
            with mock.patch.dict(os.environ, {ORTAM: str(yol)}), self.assertRaises(ValueError):
                cikti_dizini(Path(tempfile.gettempdir()))

    def test_ortam_klasoru_kullanilir(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {ORTAM: str(Path(d) / "ekran")}):
            self.assertEqual(cikti_dizini(Path(tempfile.gettempdir())), (Path(d) / "ekran").resolve())

OLCUM = """() => {
  const kart = ['beklenen', 'durum', 'sorunlar']  // ilk satır: birleşik paneller
    .map(id => document.querySelector('.pano > .panel[data-panel="' + id + '"]'))
    .filter(e => !e.classList.contains('uyku'));  // boş panel uyur (görünmez), ölçüme girmez
  const k = kart.map(e => e.getBoundingClientRect());
  const m = document.querySelector('#yol');
  const mr = m ? m.getBoundingClientRect() : null;
  const de = document.documentElement;
  return {
    kartSayisi: k.length,
    ustler: k.map(r => Math.round(r.top)),
    yukseklikler: k.map(r => Math.round(r.height)),
    taşan: [...document.querySelectorAll('.pano > .panel')].filter(e => e.scrollWidth > e.clientWidth + 1).length,
    metroUst: mr ? Math.round(mr.top) : null,
    pencereY: window.innerHeight,
    yatay: de.scrollWidth - de.clientWidth,
  };
}"""


@unittest.skipIf(sync_playwright is None, "playwright yok")
@unittest.skipUnless(VERI.exists(), "harita.json yok")
class EkranTesti(unittest.TestCase):
    def test_kartlar_ve_metro_ilk_ekranda(self):
        veri = json.loads(VERI.read_text(encoding="utf-8"))
        once = karmalar(EKRAN)
        self.addCleanup(lambda: self.assertEqual(karmalar(EKRAN), once, "referans ekran görselleri değişti"))
        with tempfile.TemporaryDirectory() as d:
            cikti = cikti_dizini(Path(d))
            sayfa_yolu = Path(d) / "Harita.html"
            sayfa_yolu.write_text(harita_sayfa.html(veri), encoding="utf-8")
            with sync_playwright() as p:
                try:
                    tarayici = p.chromium.launch()
                except Exception as e:  # tarayıcı kurulu değil
                    self.skipTest(f"chromium açılamadı: {str(e)[:80]}")
                try:
                    for g, y in BOYUTLAR:
                        s = tarayici.new_page(viewport={"width": g, "height": y})
                        s.goto(sayfa_yolu.as_uri())
                        s.wait_for_selector(".pano")
                        o = s.evaluate(OLCUM)
                        s.screenshot(path=str(cikti / f"harita_{g}x{y}.png"))
                        s.close()
                        ad = f"{g}x{y}"
                        self.assertEqual(o["yatay"], 0, f"{ad}: yatay kaydırma {o}")
                        self.assertEqual(o["taşan"], 0, f"{ad}: kart taşıyor {o}")
                        self.assertEqual(o["yukseklikler"], [o["yukseklikler"][0]] * o["kartSayisi"], f"{ad}: {o}")
                        self.assertIsNotNone(o["metroUst"], f"{ad}: metro yok")
                        self.assertLess(o["metroUst"], o["pencereY"], f"{ad}: metro ilk ekranda değil {o}")
                        if g >= 1600:
                            self.assertGreaterEqual(o["kartSayisi"], 2, ad)  # beklenen boşsa uyur; durum + sorunlar kalır
                            self.assertEqual(len(set(o["ustler"])), 1, f"{ad}: kartlar aynı satırda değil {o}")
                finally:
                    tarayici.close()


if __name__ == "__main__":
    unittest.main()
