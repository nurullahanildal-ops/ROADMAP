# ruff: noqa: E501
"""Kokpit toplama paneli: MOT-BAS-35a (envanter sayıları, öneriler, onay düğmeleri, yh toplama kaydı)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, haritaveri, olay, toplama

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")

ENVANTER = {
    "uretildi": "2026-11-29T10:00:00+03:00",
    "envanter": {"dal": 2, "stash": 1, "olu_kod": 4, "kopya_kod": 0, "yeni_tur": 3},
    "kalemler": [
        {"id": "T-1", "tur": "dal", "ad": "eski-ozellik", "ozet": "3 önde, birleşmemiş", "oneri": "birlestir", "neden": "ana dalda yok"},
        {"id": "T-2", "tur": "olu_kod", "ad": "motor/eski.py", "oneri": "arsivle_sil"},
        {"id": "kötü id!", "tur": "dal", "ad": "atlanır"},
    ],
}


def node(kod: str, *arg: str, girdi: str = "") -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], input=girdi, capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


def panel_html(v: dict) -> str:
    return node("const {toplamaPanel}=require(process.argv[1]);process.stdout.write(toplamaPanel(JSON.parse(require('fs').readFileSync(0,'utf8'))))", str(JS), girdi=json.dumps(v))


class VeriTest(KasaTesti):
    def yaz(self) -> None:
        toplama.veri_yolu(self.ayar).write_text(json.dumps(ENVANTER), encoding="utf-8")

    def test_envanter_yoksa_panel_yok(self) -> None:
        self.assertIsNone(toplama.panel(self.ayar))
        self.assertIsNone(haritaveri.veri(self.ayar, self.harita())["toplama"])

    def test_sayilar_oneriler_bekleyen(self) -> None:
        self.yaz()
        p = toplama.panel(self.ayar)
        assert p is not None
        say = {s["tur"]: s["sayi"] for s in p["sayilar"]}
        self.assertEqual((say["dal"], say["stash"], say["olu_kod"], say["worktree"], say["yeni_tur"]), (2, 1, 4, 0, 3))
        self.assertEqual(p["toplam"], 10)
        self.assertEqual([k["id"] for k in p["kalemler"]], ["T-1", "T-2"])
        self.assertEqual(p["kalemler"][0]["oneri_ad"], "birleştir")
        self.assertEqual(p["kalemler"][1]["oneri_ad"], "arşivle ve sil")
        self.assertEqual(p["bekleyen"], 2)

    def test_karar_kaydedilir_envanter_yenilense_de_kalir(self) -> None:
        self.yaz()
        self.assertEqual(cli.main(["--kok", str(self.kok), "toplama", "onay", "t-1", "--soz", "birleşsin"]), 0)
        self.assertEqual(cli.main(["--kok", str(self.kok), "toplama", "ret", "T-2"]), 0)
        self.yaz()  # envanter yeniden üretildi
        p = toplama.panel(self.ayar)
        assert p is not None
        k = {x["id"]: x for x in p["kalemler"]}
        self.assertEqual((k["T-1"]["karar"], k["T-1"]["soz"]), ("onay", "birleşsin"))
        self.assertEqual(k["T-2"]["karar"], "ret")
        self.assertEqual((p["bekleyen"], p["onayli"], p["reddedilen"]), (0, 1, 1))
        kayit = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "toplama_karar"]
        self.assertEqual([(o["kalem"], o["karar"]) for o in kayit], [("T-1", "onay"), ("T-2", "ret")])
        hv = json.loads(haritaveri.yol(self.ayar).read_text(encoding="utf-8"))  # panel verisi komutla yenilendi
        self.assertEqual(hv["toplama"]["onayli"], 1)

    def test_bilinmeyen_kalem_ya_da_envanter_yok_hata(self) -> None:
        self.assertNotEqual(cli.main(["--kok", str(self.kok), "toplama", "onay", "T-1"]), 0)
        self.yaz()
        self.assertNotEqual(cli.main(["--kok", str(self.kok), "toplama", "onay", "T-9"]), 0)
        self.assertFalse(toplama.onay_yolu(self.ayar).exists())


@unittest.skipUnless(NODE, "node yok")
class KokpitTest(unittest.TestCase):
    def test_sayilar_oneri_ve_dugmeler(self) -> None:
        p = {"toplam": 7, "bekleyen": 1, "sayilar": [{"tur": "dal", "ad": "Dal", "sayi": 2}, {"tur": "stash", "ad": "Stash", "sayi": 0}, {"tur": "olu_kod", "ad": "Ölü kod", "sayi": 5}],
             "kalemler": [{"id": "T-1", "tur": "dal", "ad": "eski-ozellik", "ozet": "3 önde", "oneri": "birlestir", "oneri_ad": "birleştir", "neden": "ana dalda yok", "karar": ""},
                          {"id": "T-2", "tur": "olu_kod", "ad": "eski.py", "oneri": "arsivle_sil", "oneri_ad": "arşivle ve sil", "karar": "ret", "soz": "kalsın"}]}
        h = panel_html({"toplama": p})
        self.assertIn("Toplama (7 · 1 onay bekliyor)", h)
        self.assertIn("Dal <b>2</b>", h)
        self.assertIn("Ölü kod <b>5</b>", h)
        self.assertNotIn("Stash", h)  # sıfır sayı gösterilmez
        self.assertIn('Öneri: <b class="toneri">birleştir</b>', h)
        self.assertIn('data-tur="toplama" data-kod="T-1" data-yanit="onay"', h)
        self.assertIn('data-tur="toplama" data-kod="T-1" data-yanit="ret"', h)
        self.assertIn('class="cevapdurum sade" data-kod="T-1"', h)
        self.assertNotIn('data-kod="T-2" data-yanit', h)  # kararı verilmiş kalemde düğme yok
        self.assertIn("Reddedildi: kalsın", h)

    def test_envanter_yoksa_bos_ve_yerlesimde_yok(self) -> None:
        self.assertEqual(panel_html({}), "")
        h = node("const {yerlesimHtml}=require(process.argv[1]);process.stdout.write(yerlesimHtml(JSON.parse(require('fs').readFileSync(0,'utf8')),{},{}))", str(JS), girdi=json.dumps({}))
        self.assertNotIn('data-panel="toplama" style', h)
        h = node("const {yerlesimHtml}=require(process.argv[1]);process.stdout.write(yerlesimHtml(JSON.parse(require('fs').readFileSync(0,'utf8')),{},{}))", str(JS),
                 girdi=json.dumps({"toplama": {"toplam": 0, "bekleyen": 0, "sayilar": [], "kalemler": []}}))
        self.assertIn('data-panel="toplama" style', h)
        self.assertIn("Dağınık iş bulunmadı.", h)

    def test_eklenti_komutu(self) -> None:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.cevapKomutu('K',JSON.parse(process.argv[2]),'2026-11-29')))"
        self.assertEqual(json.loads(node(k, str(EXT), json.dumps({"tur": "toplama", "kod": "T-1", "yanit": "onay", "soz": "evet"})))[-5:],
                         ["toplama", "onay", "T-1", "--soz", "evet"])
        self.assertEqual(json.loads(node(k, str(EXT), json.dumps({"tur": "toplama", "kod": "T-1", "yanit": "ret", "soz": ""})))[-5:],
                         ["toplama", "ret", "T-1", "--soz", ""])
        self.assertIsNone(json.loads(node(k, str(EXT), json.dumps({"tur": "toplama", "kod": "x; rm", "yanit": "onay"}))))


if __name__ == "__main__":
    unittest.main()
