# ruff: noqa: E501 (gömülü JS satırları)
"""Yerleşim göçü (EKO-KPT-2b): eski kayıt yeni sürümde açılır, yeni / kalkan sekme bozmaz (sahte DOM ve dockview, node)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

DOCK = Path(__file__).resolve().parents[1] / "eklenti" / "yh-harita" / "src" / "panel" / "dock.js"

BETIK = r"""
function oge(sinif, panel) {
  const k = new Set(sinif ? [sinif] : []);
  return { children: [], style: {}, attr: panel ? { "data-panel": panel } : {}, hidden: false, parent: null,
    classList: { add: (a) => k.add(a), remove: (a) => k.delete(a), contains: (a) => k.has(a) },
    getAttribute(a) { return a in this.attr ? this.attr[a] : null; }, setAttribute(a, v) { this.attr[a] = v; }, removeAttribute() {},
    querySelector: () => null,
    appendChild(c) { if (c.parent) c.parent.removeChild(c); c.parent = this; this.children.push(c); },
    removeChild(c) { this.children.splice(this.children.indexOf(c), 1); c.parent = null; } };
}
global.document = { head: oge(), body: oge(), getElementById: () => null, createElement: () => oge() };
global.PANELLER = [["yol", "Yol", 50], ["durum", "Durum", 50], ["ajan", "Ajan", 50], ["yeni", "Yeni", 50]];
let api;
global["dockview-core"] = { createDockview: (kap, s) => (api = { panels: [], eklenen: [],
  addPanel(p) {
    if (this.panels.some((x) => x.id === p.id)) throw new Error("yinelenen " + p.id);
    s.createComponent({ id: p.id, name: p.component }); this.panels.push({ id: p.id });
    this.eklenen.push([p.id, p.position ? p.position.direction : ""]);
  },
  removePanel(p) { this.panels.splice(this.panels.indexOf(p), 1); },
  // gerçek kütüphane gibi: kayıttaki her paneli kurar; "boz" kaydı yarıda patlar
  fromJSON(j) { j.paneller.forEach((id) => { s.createComponent({ id, name: id }); this.panels.push({ id }); }); if (j.boz) throw new Error("bozuk"); },
  clear() { this.panels = []; }, toJSON: () => ({}), onDidLayoutChange() {}, dispose() {} }) };
require(process.argv[1]);
const d = JSON.parse(process.argv[2]), pano = oge();
const bolum = global.PANELLER.map((x) => oge("panel", x[0]));
bolum.forEach((b) => pano.appendChild(b));
const donus = YhDock.uygula(pano, d, () => {});
console.log(JSON.stringify({ donus, bolme: api.panels.map((x) => x.id), eklenen: api.eklenen,
  gizli: bolum.filter((b) => b.hidden).map((b) => b.attr["data-panel"]),
  kayip: bolum.filter((b) => !b.parent).length }));
"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class YerlesimGocu(unittest.TestCase):
    def ac(self, duzen: dict):
        c = subprocess.run(["node", "-e", BETIK, str(DOCK), json.dumps(duzen)], capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        self.assertEqual(c.returncode, 0, c.stderr)
        r = json.loads(c.stdout)
        self.assertTrue(r["donus"], c.stderr)
        self.assertEqual(r["kayip"], 0)
        return r

    def test_eski_kayit_sira_genislik_gizli(self):
        r = self.ac({"sira": ["ajan", "yol", "durum"], "boyut": {"ajan": {"w": 100}}, "gizli": {"durum": True}})
        # eski sıra korunur, tam genişlik panel tek satır, kayıtta olmayan "yeni" sona gelir
        self.assertEqual(r["eklenen"], [["ajan", ""], ["yol", "below"], ["yeni", "right"]])
        self.assertEqual(r["gizli"], ["durum"])

    def test_kalkan_ve_yinelenen_kimlik(self):
        r = self.ac({"sira": ["eski", "durum", "durum"], "boyut": {"eski": {"w": 30}}, "gizli": {"eski": True}})
        self.assertEqual(r["bolme"], ["durum", "yol", "ajan", "yeni"])

    def test_bos_ve_bicimsiz_kayit(self):
        for duzen in ({"gizli": {}}, {"sira": {"a": 1}, "boyut": None, "gizli": {}}):
            self.assertEqual(self.ac(duzen)["bolme"], ["yol", "durum", "ajan", "yeni"])

    def test_dockview_kaydina_yeni_sekme_eklenir_kalkan_atilir(self):
        r = self.ac({"gizli": {}, "dockSurum": 2, "dock": {"paneller": ["durum", "eski", "yol", "ajan"]}})
        self.assertEqual(r["bolme"], ["durum", "yol", "ajan", "yeni"])
        self.assertEqual(r["eklenen"], [["yeni", "below"]])  # kayıtlı dizilim yeniden kurulmaz

    def test_eski_surum_dock_kaydi_yeniden_dizilir(self):
        """MOT-HRT-55: sekmeler öncesi (sürümsüz) dockview kaydı bütün panelleri taşır; yeni Pano düzeni sıfırdan kurulur."""
        r = self.ac({"gizli": {}, "dock": {"paneller": ["durum", "eski", "yol", "ajan"]}})
        self.assertEqual(r["bolme"], ["yol", "durum", "ajan", "yeni"])
        self.assertEqual(r["eklenen"][0], ["yol", ""])

    def test_yarida_patlayan_kayit_panel_kaybettirmez(self):
        r = self.ac({"sira": ["durum"], "gizli": {}, "dockSurum": 2, "dock": {"paneller": ["yol", "ajan"], "boz": True}})
        self.assertEqual(r["bolme"], ["durum", "yol", "ajan", "yeni"])
        self.assertEqual(r["gizli"], [])


if __name__ == "__main__":
    unittest.main()
