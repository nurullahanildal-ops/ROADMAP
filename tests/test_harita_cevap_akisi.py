# ruff: noqa: E501
"""MOT-HRT-28: panelden cevap listeden düşer, seçenekler soruya özgü, kokpitte canlı ajan bandı."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import haritaveri, kos, olay, suzgec
from yolharitasi.dosya import gecici_sil
from yolharitasi.hata import YhHata

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")


def node(kod: str, *arg: str, girdi: str = "") -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], input=girdi, capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


class CevapListedenDuserTesti(KasaTesti):
    """MOT-HRT-28a: madde açmayan cevap ("Bekle", "Hayır") soruyu `cevaplanan`a taşır; sayı azalır."""

    def kisiden(self) -> dict:
        return haritaveri.pano(self.ayar, self.harita())["kisiden"]

    def test_bekle_cevabi_soruyu_beklenenden_cikarir(self) -> None:
        suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "be-ses-2", ["7 gün", "30 gün"], "7 gün")
        once = self.kisiden()
        self.assertIn("BE-SES-2", [q["kod"] for q in once["sorular"]])
        suzgec.cevap(self.ayar, "be-ses-2", "Bekle, sonra sor (panelden, 2026-11-28)")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, "?", "MOT-CEK-12: madde açılmaz")
        sonra = self.kisiden()
        self.assertNotIn("BE-SES-2", [q["kod"] for q in sonra["sorular"]])
        self.assertEqual(sonra["sayi"], once["sayi"] - 1)
        c = next(q for q in sonra["cevaplanan"] if q["kod"] == "BE-SES-2")
        self.assertTrue(c["cevap"].startswith("Bekle"))
        self.assertEqual(c["secenek"], ["7 gün", "30 gün"], "cevabı değiştirmek için seçenekler kalır")

    def test_yeni_soru_yeniden_beklenene_doner(self) -> None:
        suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "be-ses-2", ["7 gün", "30 gün"], "7 gün")
        suzgec.cevap(self.ayar, "be-ses-2", "Hayır")
        suzgec.suz(self.ayar, "Hangi biçimde saklansın?", "be-ses-2", ["JSON", "CSV"], "JSON", geri_donussuz=True)
        ki = self.kisiden()
        self.assertIn("BE-SES-2", [q["kod"] for q in ki["sorular"]])
        self.assertNotIn("BE-SES-2", [q["kod"] for q in ki["cevaplanan"]])


class SoruyaOzguSecenekTesti(KasaTesti):
    """MOT-HRT-28b: yeni soru eski seçenekleri silmeli; kalıp seçenekle soru reddedilir."""

    def test_kapi_sorusundan_sonra_ajan_sorusu_yalniz_kendi_seceneklerini_tasir(self) -> None:
        from yolharitasi import yeniden

        yeniden.ayarla(self.ayar, "be-ses-2", "kisi", "el", "test")
        self.assertIn("BE-SES-2", kos.askiya_al(self.ayar))
        kapi = self.harita().madde("be-ses-2").alanlar["secenek"]
        self.assertEqual(len(kapi), 3)
        suzgec.suz(self.ayar, "Repo adresi ne olsun?", "be-ses-2", ["Bekle: repo açılınca", "Şunu kullan: <yaz>"], "Bekle: repo açılınca", geri_donussuz=True)
        m = self.harita().madde("be-ses-2")
        self.assertEqual(m.alanlar["secenek"], ["Bekle: repo açılınca", "Şunu kullan: <yaz>"])
        self.assertEqual(m.deger("oneri"), "Bekle: repo açılınca")
        self.assertEqual(len(m.alanlar.get("oneri", [])), 1)

    def test_kalip_secenek_reddedilir(self) -> None:
        with self.assertRaises(YhHata):
            suzgec.suz(self.ayar, "Ne yapalım?", "be-ses-2", ["Şimdi yap", "Bekle, sonra sor"], "Şimdi yap")


class SonCikisTesti(KasaTesti):
    """MOT-HRT-28c: koşu durunca canlı bant son çıkışı yazar."""

    def test_son_cikis_pano_surucude(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden="DUR plan bitti")
        su = haritaveri.pano(self.ayar, self.harita())["surucu"]
        self.assertFalse(su["canli"])
        self.assertEqual(su["son_cikis"]["neden"], "DUR plan bitti")


@unittest.skipUnless(NODE, "node yok")
class CanliDurumTesti(unittest.TestCase):
    """MOT-HRT-28c: eklenti kos_canli.json + CANLI.md'yi birleştirir; kokpit bandı çizer."""

    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp())
        self.addCleanup(gecici_sil, self.kok)
        self.d = self.kok / "yol-haritasi" / "_durum"
        self.d.mkdir(parents=True)

    def durum(self, simdi: float) -> dict:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.canliDurum(process.argv[2],Number(process.argv[3]))))"
        return json.loads(node(k, str(EXT), str(self.kok), str(simdi)))

    def test_canli_madde_ve_adimlar(self) -> None:
        t = time.time()
        (self.d / "kos_canli.json").write_text(json.dumps({"guncelleme": t, "surucu": {"pid": os.getpid(), "kip": "kos", "arac": "Bash", "ayrinti": "testler"},
            "madde": {"id": "a-b-1", "kod": "A-B-1", "model": "opus", "efor": "high", "baslangic": t - 90, "adim": 2}}), encoding="utf-8")
        (self.d / "CANLI.md").write_text("# Şimdi yürüyen: A-B-1\n\nKanıtlı iş\n\nalt ajan · opus · başladı 10:00:00\n\n## Adımlar\n\n"
                                         "- 10:00:01 **Read** · dosya oku\n- 10:00:05 **Bash** · testler\n", encoding="utf-8")
        c = self.durum(t)
        self.assertTrue(c["canli"])
        self.assertEqual((c["kod"], c["baslik"], c["model"], c["adim"], c["kip"]), ("A-B-1", "Kanıtlı iş", "opus", 2, "kos"))
        self.assertEqual([a["arac"] for a in c["adimlar"]], ["Read", "Bash"])
        self.assertEqual(c["son"], "Bash · testler")
        h = node("const k=require(process.argv[1]);process.stdout.write(k.canliBantHtml(JSON.parse(require('fs').readFileSync(0,'utf8')),{},Number(process.argv[2])))",
                 str(JS), str(t), girdi=json.dumps(c))
        self.assertIn("Koşu çalışıyor", h)
        self.assertIn("A-B-1", h)
        self.assertIn('süre: <span class="bsure"', h)  # süre canlı sayaç (.bsure saniyede bir yürür)
        self.assertIn("1 dk 30 sn</span>", h)
        self.assertLess(h.index("Bash"), h.index("Read"), "en yeni adım üstte")

    def test_olu_pid_canli_degil(self) -> None:
        t = time.time()
        (self.d / "kos_canli.json").write_text(json.dumps({"guncelleme": t, "surucu": {"pid": 999999}, "madde": {"kod": "A-B-1"}}), encoding="utf-8")
        self.assertFalse(self.durum(t)["canli"])

    def test_durdu_bandi_son_cikis(self) -> None:
        h = node("const k=require(process.argv[1]);process.stdout.write(k.canliBantHtml(null,{canli:false,son_cikis:{zaman:'2026-11-28T17:08:52+03:00',neden:'DUR plan bitti'}},0))", str(JS))
        self.assertIn("Koşu çalışmıyor", h)
        self.assertIn("17:08: plan bitti", h)


@unittest.skipUnless(NODE, "node yok")
class SoruKartiTesti(unittest.TestCase):
    """MOT-HRT-28b: Claude tarzı kart: A / B / C seçenek, önerilen önde ve etiketli, en altta Diğer."""

    def html(self, v: dict) -> str:
        return node("const {kokpitHtml}=require(process.argv[1]);process.stdout.write(kokpitHtml(JSON.parse(require('fs').readFileSync(0,'utf8'))))", str(JS), girdi=json.dumps(v))

    def test_harfli_secenek_onerilen_ve_diger(self) -> None:
        q = {"kod": "A-1", "baslik": "b", "soru": "A-1: Repo adresi ne olsun? (verilirse maddeye `onay:: kisi` yazılır)",
             "secenek": ["Şunu yaz", "Bekle: repo açılınca"], "oneri": "Bekle: repo açılınca"}
        h = self.html({"pano": {"kisiden": {"sayi": 1, "kapilar": [], "sorular": [q], "cevaplanan": []}}})
        self.assertIn('<span class="harf">A</span><span class="ym">Bekle: repo açılınca</span><span class="etk">Önerilen</span>', h)
        self.assertIn('<span class="harf">B</span><span class="ym">Şunu yaz</span>', h)
        self.assertIn('class="diger"><span class="harf">C</span>', h)
        self.assertIn('<div class="soruMetin">Repo adresi ne olsun?</div>', h, "kod ve kapı eki düşer")

    def test_cevaplanan_sayiya_girmez_degistirilebilir(self) -> None:
        c = {"kod": "A-2", "baslik": "b", "soru": "S?", "secenek": ["x", "y"], "oneri": "x", "cevap": "Bekle, sonra sor (panelden, 2026-11-28)"}
        h = self.html({"pano": {"kisiden": {"sayi": 0, "kapilar": [], "sorular": [], "cevaplanan": [c]}}})
        self.assertIn("Senden beklenen (0)", h)
        self.assertIn("Cevapladıkların, iş bekliyor (1)", h)
        self.assertIn("→ Bekle, sonra sor</span>", h)
        self.assertIn('class="yenidenCevap" data-kod="A-2"', h)


if __name__ == "__main__":
    unittest.main()
