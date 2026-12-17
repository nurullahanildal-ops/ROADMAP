"""Varez HUD kokpit + Meta Quest 3 (XR) + `yh sor durum --json` tek kaynak testleri."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import harita_sayfa

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")

DURUM_JSON = {
    "sema": 1,
    "var": True,
    "uretildi": "2026-12-17T15:18:44+03:00",
    "proje": "VAREZ",
    "yuzde": 46,
    "sayilar": {"toplam": 470, "biten": 219, "soru": 2, "engelli": 1, "acik_sorun": 3},
    "yapilan": [{"id": "ui-src-2", "kod": "UI-SRC-2", "baslik": "Aktif görev başlığı", "yol": "UI / UX › Harita HUD › 2"}],
    "siradaki": {"id": "xr-1", "kod": "XR-1", "baslik": "Quest 3 panel ölçekleme", "yol": "XR / Quest 3 › WebXR › 1"},
    "sorular": [
        {
            "id": "q-1",
            "kod": "UI-R102-4",
            "baslik": "Eski arayüz silinsin mi?",
            "yol": "UI / UX › Plan › 4",
            "soru": "Eski arayüz silinsin mi?",
        },
        {"id": "q-2", "kod": "YON-1", "baslik": "F2 başlasın mı?", "yol": "Yönetim › Fazlar › 1", "soru": "F2 başlasın mı?"},
    ],
    "sorunlar": [{"id": "S-0001", "tur": "engel", "baslik": "Lint kırmızı", "madde": "ui-src-2"}],
}

HARITA_JSON = {
    "proje": "VAREZ",
    "serit": {"dal": "main", "surucu": {"canli": True, "madde": "UI-1"}},
    "pano": {
        "simdi": {"kod": "UI-1", "baslik": "HUD kurulumu", "sade": "Varez HUD kokpiti hazırlanıyor", "yapiliyor": True},
        "siradaki": [{"kod": "UI-2", "baslik": "XR ölçek", "sade": "Quest 3 dokunmatik ölçekleme"}],
        "kisiden": {
            "sayi": 1,
            "kapilar": [],
            "sorular": [
                {
                    "kod": "UI-3",
                    "baslik": "Onay?",
                    "soru": "Yayın açılsın mı?",
                    "secenek": ["Evet", "Bekle"],
                    "oneri": "Evet",
                }
            ],
        },
        "bitis": {
            "yuzde": 62,
            "biten": 31,
            "toplam": 50,
            "engelli": 1,
            "kilometreler": [
                {"ad": "M1 Çekirdek", "biten": 10, "toplam": 10},
                {"ad": "M2 HUD & XR", "biten": 4, "toplam": 8},
            ],
        },
    },
    "sorunlar": {"acik": [{"id": "S-1", "baslik": "Test uyarısı"}], "engellenen": ["UI-4"], "reddedilen": [], "dersler": []},
    "yol": [
        {
            "kod": "UI-1", "baslik": "HUD kurulumu", "sade": "Varez HUD kokpiti",
            "durum": "/", "ana": "Arayüz", "alan": "HUD", "ust": "",
        },
        {"kod": "UI-2", "baslik": "XR ölçek", "sade": "Quest 3 ölçek", "durum": " ", "ana": "Arayüz", "alan": "HUD", "ust": ""},
    ],
    "ayrinti": {"UI-1": {"kabul": "halka görünür; drawer açılır", "kanit": "test 10/10"}},
}


def js(fonk: str, *arg: object) -> str:
    kod = (
        "const k=require(process.argv[1]);"
        "const a=JSON.parse(require('fs').readFileSync(0,'utf8'));"
        f"process.stdout.write(String(k.{fonk}(...a)))"
    )
    r = subprocess.run(
        [NODE or "node", "-e", kod, str(JS)],
        input=json.dumps(list(arg)),
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class HudKokpitTesti(unittest.TestCase):
    def test_durum_json_uyarlanir_ve_hud_cizer(self) -> None:
        h = js("hudYerlesimHtml", DURUM_JSON, {}, None)
        for parca in (
            'class="hud-ust"',
            'class="hud-halka"',
            "%46",
            "219 / 470",
            "Aktif görev başlığı",
            'data-hud-cekmece="onay"',
            "Onay <b>2</b>",
            'id="yol"',
        ):
            self.assertIn(parca, h)
        # Brandkit §9: üretim HUD UI'ında emoji yok
        for emoji in ("💻", "🟢", "🟡", "⚪", "🤝", "⏳"):
            self.assertNotIn(emoji, h)

    def test_hud_kilometre_ve_drawer_icerikleri(self) -> None:
        canli = {"canli": True, "kod": "UI-1", "model": "gemini-4-neon", "adim": 4, "arac": "edit_file"}
        h = js("hudYerlesimHtml", HARITA_JSON, {}, canli)
        for parca in ("M1 Çekirdek", "M2 HUD &amp; XR", "Varez HUD kokpiti hazırlanıyor", "gemini-4-neon", "hud-model uzman"):
            self.assertIn(parca, h)
        onay = js("hudDrawerHtml", HARITA_JSON, "onay", None, "")
        self.assertIn("Yayın açılsın mı?", onay)
        self.assertIn("hud-cekmece", onay)
        madde = js("hudDrawerHtml", HARITA_JSON, "madde", None, "UI-1")
        self.assertIn("halka görünür", madde)
        self.assertIn("test 10/10", madde)

    def test_varez_token_ve_gpu_kurallari(self) -> None:
        src = HTML.read_text(encoding="utf-8")
        tokens = (
            "--vz-bg-950:#030914", "--vz-cyan-500:#16C8FF",
            "--vz-amber-500:#FFB020", "--vz-green-500:#20D890", "--vz-hud-glass",
        )
        for token in tokens:
            self.assertIn(token, src)
        self.assertNotIn("backdrop-filter", src)

    def test_harita_sayfa_hud_ve_xr_modlari(self) -> None:
        h_hud = harita_sayfa.html(DURUM_JSON, mod="hud")
        self.assertIn('data-varsayilan-mod="hud"', h_hud)
        h_xr = harita_sayfa.html(DURUM_JSON, mod="xr")
        self.assertIn('data-yuzey="xr"', h_xr)


@unittest.skipIf(sync_playwright is None, "playwright yok")
class HudTarayiciTesti(unittest.TestCase):
    def test_xr_modunda_48px_hedefler_ve_cekmece(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            sayfa = Path(d) / "hud_xr.html"
            sayfa.write_text(harita_sayfa.html(HARITA_JSON, mod="xr"), encoding="utf-8")
            with sync_playwright() as p:
                try:
                    b = p.chromium.launch()
                except Exception as e:
                    self.skipTest(f"chromium açılamadı: {str(e)[:80]}")
                try:
                    s = b.new_page(viewport={"width": 1280, "height": 720})
                    hatalar: list[str] = []
                    s.on("pageerror", lambda e: hatalar.append(str(e)))
                    s.goto(sayfa.as_uri())
                    s.wait_for_selector(".hud-pano")
                    olcum = s.evaluate("""() => {
                      const btns = [...document.querySelectorAll('.hud-ust button, .hud-kart button')];
                      const minH = Math.min(...btns.map(b => Math.round(b.getBoundingClientRect().height)));
                      const de = document.documentElement;
                      return {
                        gorunum: document.body.getAttribute('data-gorunum'),
                        yuzey: document.body.getAttribute('data-yuzey'),
                        minH,
                        yatay: de.scrollWidth - de.clientWidth,
                      };
                    }""")
                    self.assertEqual(olcum["gorunum"], "hud")
                    self.assertEqual(olcum["yuzey"], "xr")
                    self.assertGreaterEqual(olcum["minH"], 48, olcum)
                    self.assertEqual(olcum["yatay"], 0, olcum)
                    # Onay rozetine tıklayınca kayar drawer açılır
                    s.click('.hud-onay-rozet')
                    s.wait_for_selector('#cekmece .hud-cekmece')
                    self.assertIn("Yayın açılsın mı?", s.locator("#cekmece").inner_text())
                    # Kapat düğmesi (min 48px)
                    kapat_h = s.evaluate("Math.round(document.querySelector('.hud-kapat').getBoundingClientRect().height)")
                    self.assertGreaterEqual(kapat_h, 48)
                    s.click('.hud-kapat')
                    self.assertEqual(s.locator('#cekmece .hud-cekmece').count(), 0)
                    self.assertEqual(hatalar, [])
                finally:
                    b.close()


if __name__ == "__main__":
    unittest.main()
