"""Yerleşim iskeleti (harita/kokpit.js yerlesimHtml, harita.html sekmeleri): MOT-HRT-13b."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")

VERI = {
    "serit": {
        "dal": "yh/gece",
        "dallar": [{"ad": "Motor", "toplam": 4, "biten": 1}],
        "renkler": [{"kod": "tamam", "ad": "Tamamlanan", "sayi": 3}, {"kod": "engelli", "ad": "Engelli", "sayi": 0}],
        "surucu": {"canli": True, "madde": "MOT-1"},
    },
    "alt_serit": {
        "yedi_gun": [{"gun": "2026-11-27", "biten": 2, "acilan": 1, "reddedilen": 0}],
        "son_kararlar": [{"id": "K-1", "soru": "<b>?", "cevap": "evet", "tarih": "x"}],
        "gece_raporu": {"var": False, "ozet": []},
        "limitler": [{"hesap": "ana", "bes_saat": {"yuzde": 40}, "bayat": False}],
    },
    "durum_cubugu": {"metin": "%40"},
    "pano": {"bitis": {"biten": 9}},
}


@unittest.skipUnless(NODE, "node yok")
class Yerlesim(unittest.TestCase):
    def html(self) -> str:
        kod = (
            "const {yerlesimHtml}=require(process.argv[1]);"
            "process.stdout.write(yerlesimHtml(JSON.parse(require('fs').readFileSync(0,'utf8'))))"
        )
        r = subprocess.run(
            [NODE, "-e", kod, str(JS)], input=json.dumps(VERI), capture_output=True, text=True, encoding="utf-8", check=True
        )
        return r.stdout

    def test_dort_bolge(self) -> None:
        h = self.html()
        for parca in ('class="ust"', 'id="pano"', 'id="ayrinti"', 'data-panel="gece"', "Tamamlanan", "Canlı", "MOT-1"):
            self.assertIn(parca, h)

    def test_ust_serit_13c(self) -> None:
        h = self.html()
        parcalar = (
            'class="f-durum"', 'class="f-dal"', "Soru bekleyen", "Motor (1/4)",
            'class="tema"', "Koşu: Canlı", "yh/gece")
        for parca in parcalar:
            self.assertIn(parca, h)

    def test_alt_serit_13g(self) -> None:
        h = self.html()
        parcalar = (
            'class="cubuk"', "7 günde 2 biten, 1 açılan, 0 reddedilen", 'class="lh yesil"',
            'aria-valuenow="40"', "<b>ana</b>", "Gece raporu yok", "&lt;b&gt;?")
        for parca in parcalar:
            self.assertIn(parca, h)

    def test_ust_serit_secili_suzgec(self) -> None:
        kod = (
            "const {yerlesimHtml}=require(process.argv[1]);"
            "process.stdout.write(yerlesimHtml(JSON.parse(require('fs').readFileSync(0,'utf8')),{durum:'?',dal:'Motor'}))"
        )
        r = subprocess.run(
            [NODE, "-e", kod, str(JS)], input=json.dumps(VERI), capture_output=True, text=True, encoding="utf-8", check=True
        )
        self.assertIn('value="?" selected', r.stdout)
        self.assertIn('value="Motor" selected', r.stdout)

    def test_metin_kacirilir(self) -> None:
        self.assertNotIn("<b>?", self.html())

    def test_sekmeler_tek_tanimdan(self) -> None:
        """MOT-HRT-55 (kişi kararı 2026-12-08, MOT-HRT-27a'nın "tek sayfa"sını değiştirir): paneller sekmelere dağılır;
        sekme listesi tek tablodan (SEKMELER) gelir, her panelin bir sekmesi vardır, Pano ve Komutlar her zaman durur."""
        s = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        k = (KOK / "harita" / "kokpit.js").read_text(encoding="utf-8")
        self.assertEqual(k.count('role="tab"'), 1)
        kod = (
            "const k=require(process.argv[1]);const ids=k.SEKMELER.map(x=>x[0]);"
            "process.stdout.write(JSON.stringify({ids,yetim:k.PANELLER.filter(p=>!ids.includes(p[4])).map(p=>p[0]),"
            "pano:k.PANELLER.filter(p=>p[4]==='pano').map(p=>p[0])}))"
        )
        c = subprocess.run([NODE, "-e", kod, str(JS)], capture_output=True, text=True, encoding="utf-8", check=True)
        r = json.loads(c.stdout)
        self.assertEqual(r["ids"][0], "pano")
        self.assertEqual(r["ids"][-1], "komutlar")
        self.assertEqual(r["yetim"], [])
        self.assertEqual(r["pano"], ["canli", "beklenen", "durum", "sorunlar", "yol", "ayrinti"])
        self.assertIn("yerlesimHtml(v, suz, canliD)", s)
        self.assertIn(".pano{display:flex;flex-wrap:wrap", s)  # MOT-HRT-29b: paneller akışta, yüzde genişlik
        self.assertIn("@media(max-width:900px){.pano>.panel{width:100%!important}}", s)

    def test_sekme_secimi_ve_bos_sekme(self) -> None:
        """MOT-HRT-55: seçili sekmenin gövdesi açık, ötekiler gizli; paneli olmayan sekme çubukta yok;
        bilinmeyen ya da görünmeyen sekme seçilirse Pano açılır. Pano dışı panelde "Detaylar →" olmaz."""
        kod = (
            "const k=require(process.argv[1]);const v=JSON.parse(require('fs').readFileSync(0,'utf8'));const o={};"
            "for(const s of ['genel','yok','araclar']){k.sekmeYap(s);o[s]=k.yerlesimHtml(v,{},null);}k.sekmeYap('pano');"
            "process.stdout.write(JSON.stringify(o))"
        )
        r = json.loads(subprocess.run([NODE, "-e", kod, str(JS)], input=json.dumps(VERI), capture_output=True, text=True,
                                      encoding="utf-8", check=True).stdout)
        g = r["genel"]
        self.assertIn('data-sekme-govde="pano" id="panoSekme" hidden', g)
        self.assertIn('id="sekme-govde-genel" class="sekmegovde" data-sekme-govde="genel">', g)
        self.assertIn('data-sekme="genel" aria-selected="true" tabindex="0"', g)
        self.assertIn('id="pano-genel"', g)
        genel_govde = g[g.index('id="pano-genel"'):]
        self.assertNotIn("Detaylar →", genel_govde.split("data-sekme-govde=")[0])
        self.assertIn('data-sekme-govde="pano" id="panoSekme">', r["yok"])  # bilinmeyen ad: Pano
        if 'data-sekme="araclar"' not in r["araclar"]:  # Araçlar paneli verisi yoksa sekme de yok, Pano açılır
            self.assertIn('data-sekme-govde="pano" id="panoSekme">', r["araclar"])

    def test_eski_duzen_kaydi_bir_kez_sifirlanir(self) -> None:
        """MOT-HRT-55: sekmeler öncesi kayıt (surum yok) sıra / boyut / gizli / dock taşımaz; yeni kayıt surum 2 ile kalır."""
        s = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        self.assertIn("var DUZEN_SURUM = 2;", s)
        sifir = "if (d.surum !== DUZEN_SURUM) { d.sira = []; d.boyut = {}; d.gizli = {}; delete d.dock; d.surum = DUZEN_SURUM; }"
        self.assertIn(sifir, s)

    def test_16a_tek_sayfa_bolgeleri(self) -> None:
        """Bölgelerin sırası korunur; MOT-HRT-55'dan beri İlerleme / Gece "Genel bakış" sekmesinde, Pano'dan sonra."""
        h = self.html()
        parcalar = (
            'class="ust"', 'id="sonbak"', 'id="pano"', 'data-panel="canli" style', 'data-panel="beklenen" style',
            'data-panel="sorunlar" style', 'id="yol"', 'id="ayrinti"', 'data-panel="ilerleme" style', 'data-panel="gece" style')
        sira = [h.index(x) for x in parcalar]
        self.assertEqual(sira, sorted(sira))
        self.assertEqual(h.count("Detaylar →"), 3)  # MOT-HRT-55: yalnız Pano kartlarında; öteki sekmede panel tam boy
        for ad in ("Son 7 gün", "İlerleme", "Sorunlar ve dersler", "Nerede kaldık, sırada ne var", "Kararlar",
                   "Gece raporu ve limitler"):
            self.assertIn(ad, h)


if __name__ == "__main__":
    unittest.main()
