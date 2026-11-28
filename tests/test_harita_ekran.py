"""Harita ekran denetimi: MOT-HRT-16e. Playwright yoksa ya da harita.json yoksa atlanır."""
import json
import tempfile
import unittest
from pathlib import Path

from yolharitasi import harita_sayfa

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "yol-haritasi" / "_durum" / "harita.json"
EKRAN = KOK / "yol-haritasi" / "_durum" / "ekran"
BOYUTLAR = ((1600, 1000), (1280, 800))

OLCUM = """() => {
  const kart = ['beklenen', 'kaldik', 'sirada', 'sorunlar', 'bitis']
    .map(id => document.querySelector('.pano > .panel[data-panel="' + id + '"]'));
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
        EKRAN.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as d:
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
                        s.screenshot(path=str(EKRAN / f"harita_{g}x{y}.png"))
                        s.close()
                        ad = f"{g}x{y}"
                        self.assertEqual(o["yatay"], 0, f"{ad}: yatay kaydırma {o}")
                        self.assertEqual(o["taşan"], 0, f"{ad}: kart taşıyor {o}")
                        self.assertEqual(o["yukseklikler"], [o["yukseklikler"][0]] * o["kartSayisi"], f"{ad}: {o}")
                        self.assertIsNotNone(o["metroUst"], f"{ad}: metro yok")
                        self.assertLess(o["metroUst"], o["pencereY"], f"{ad}: metro ilk ekranda değil {o}")
                        if g >= 1600:
                            self.assertEqual(o["kartSayisi"], 5, ad)  # MOT-HRT-28d: hatalar alt şeritte
                            self.assertEqual(len(set(o["ustler"])), 1, f"{ad}: kartlar aynı satırda değil {o}")
                finally:
                    tarayici.close()


if __name__ == "__main__":
    unittest.main()
