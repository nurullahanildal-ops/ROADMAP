# ruff: noqa: E501 (gömülü JS satırları)
"""dockview yerleşimi (EKO-KPT-2a): betik bağlama + dock.js gizle / aç / sıfırla (sahte DOM, sahte dockview, node)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
EKLENTI = KOK / "eklenti" / "yh-harita"

SAYFA = r"""
const e = require(process.argv[1]);
const a = { nonce: "N1", cspSource: "x:", kokpitUri: "k.js", dockUri: "v.js", dockPanelUri: "d.js", grafUri: "c.js" };
console.log(JSON.stringify([e.sayfa({}, a), e.sayfa({}, { nonce: "N1", kokpitUri: "k.js" })]));
"""

DOCK = r"""
function oge(sinif, panel) {
  const k = new Set(sinif ? [sinif] : []), o = { children: [], style: {}, attr: panel ? { "data-panel": panel } : {}, hidden: false, parent: null,
    classList: { add: (a) => k.add(a), remove: (a) => k.delete(a), contains: (a) => k.has(a) },
    getAttribute(a) { return a in this.attr ? this.attr[a] : null; }, setAttribute(a, v) { this.attr[a] = v; }, removeAttribute() {},
    querySelector: () => null,
    appendChild(c) { if (c.parent) c.parent.removeChild(c); c.parent = this; this.children.push(c); },
    removeChild(c) { this.children.splice(this.children.indexOf(c), 1); c.parent = null; } };
  return o;
}
global.document = { head: oge(), body: oge(), getElementById: () => null, createElement: () => oge() };
let kurulum = 0;
global["dockview-core"] = { createDockview: (kap, s) => { kurulum++; const api = { panels: [],
  addPanel(p) { s.createComponent({ id: p.id, name: p.component }); this.panels.push({ id: p.id }); },
  removePanel(p) { this.panels.splice(this.panels.indexOf(p), 1); }, fromJSON() { throw new Error("bozuk"); },
  clear() { this.panels = []; }, toJSON: () => ({}), onDidLayoutChange() {}, dispose() {} }; global.api = api; return api; } };
require(process.argv[1]);
const pano = oge(), a = oge("panel", "yol"), b = oge("panel", "durum");
pano.appendChild(a); pano.appendChild(b);
const olc = () => ({ bolme: global.api.panels.map((x) => x.id).sort(), panoda: pano.children.filter((x) => x === a || x === b).length, gizli: b.hidden, kurulum });
const d = { gizli: {}, dock: { eski: 1 } }, r = {};
r.donus = YhDock.uygula(pano, d, () => {}); r.ilk = olc();
d.gizli.durum = true; YhDock.uygula(pano, d, () => {}); r.gizle = olc();
delete d.gizli.durum; YhDock.uygula(pano, d, () => {}); r.ac = olc();
YhDock.uygula(pano, { gizli: {} }, () => {}); r.sifir = olc();
global.innerWidth = 500; r.dar = YhDock.uygula(pano, d, () => {}); r.darPanoda = pano.children.length;
console.log(JSON.stringify(r));
"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class DockPanel(unittest.TestCase):
    def kos(self, betik: str, hedef: Path):
        c = subprocess.run(["node", "-e", betik, str(hedef)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(c.returncode, 0, c.stderr)
        return json.loads(c.stdout)

    def test_sayfa_betikleri_nonce_ile_sirali(self):
        dolu, bos = self.kos(SAYFA, EKLENTI / "extension.js")
        yerler = [dolu.index(x) for x in ('src="k.js"', 'src="v.js"', 'src="c.js"', "delete document.createElement", 'src="d.js"', "function duzenUygula")]
        self.assertEqual(yerler, sorted(yerler))
        self.assertIn('<script nonce="N1" src="v.js">', dolu)
        self.assertIn("e.setAttribute('nonce','N1')", dolu)
        self.assertNotIn("delete document.createElement", bos)
        for ad in ("media/vendor/dockview-core.min.js", "media/vendor/cytoscape.min.js", "src/panel/dock.js"):
            self.assertTrue((EKLENTI / ad).is_file(), ad)

    def test_gizle_ac_sifirla_dar_ekran(self):
        r = self.kos(DOCK, EKLENTI / "src" / "panel" / "dock.js")
        self.assertTrue(r["donus"])
        self.assertEqual(r["ilk"], {"bolme": ["durum", "yol"], "panoda": 0, "gizli": False, "kurulum": 1})
        self.assertEqual(r["gizle"], {"bolme": ["yol"], "panoda": 1, "gizli": True, "kurulum": 1})
        self.assertEqual(r["ac"]["bolme"], ["durum", "yol"])
        self.assertEqual((r["sifir"]["bolme"], r["sifir"]["kurulum"]), (["durum", "yol"], 2))
        self.assertEqual((r["dar"], r["darPanoda"]), (False, 2))  # dar ekran: paneller akışa döner

    def test_alti_yeni_panel_konu_sekmesinde_dockview_disinda(self):
        """EKO-KPT-14: altı panel dockview'in sabit yüksekliğindeki Pano'ya girmez, konu sekmesinde gruplanır."""
        betik = 'const k = require(process.argv[1]); console.log(JSON.stringify(["isler","depolar","bilgi","araclar","modeller","ayarlar"].map(k.panelSekme)));'
        self.assertEqual(self.kos(betik, KOK / "harita" / "kokpit.js"), ["isler", "projeler", "isler", "araclar", "araclar", "araclar"])


if __name__ == "__main__":
    unittest.main()
