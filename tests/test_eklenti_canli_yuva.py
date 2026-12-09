# ruff: noqa: E501
"""Eklentinin canliDurum'u: MOT-HRT-49a (yuva listesi, sürücü aşaması, sağlık), 50a (zaman çizelgesi), 50b (motor kaydı)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.ornek import KasaTesti
from yolharitasi import islem, kos
from yolharitasi import yuva as motor_yuva

EXT = Path(__file__).resolve().parent.parent / "eklenti" / "yh-harita" / "extension.js"
KOKPIT = EXT.parent.parent.parent / "harita" / "kokpit.js"
NODE = shutil.which("node")
SIMDI = 10000


def ciz(d: dict[str, Any], simdi: int = SIMDI) -> tuple[str, str]:
    """Aynı canliDurum çıktısından (kokpit bandı, kenar kokpit)."""
    betik = ("const e=require(process.argv[1]),k=require(process.argv[2]),n=Number(process.argv[3]);"
             "const c=JSON.parse(require('fs').readFileSync(0,'utf8'));"
             "process.stdout.write(JSON.stringify([k.canliBantHtml(c,{},n,{}),e.kenarCanli(c,{},n)]))")
    r = subprocess.run([NODE or "node", "-e", betik, str(EXT), str(KOKPIT), str(simdi)], input=json.dumps(d),
                       capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    bant, kenar = json.loads(r.stdout)
    return bant, kenar


def durum(kayit: dict[str, Any], olu: tuple[int, ...] = (), simdi: int = SIMDI, notu: str = "",
          olaylar: tuple[dict[str, Any], ...] = ()) -> dict[str, Any]:
    betik = ("const e=require(process.argv[1]);const olu=JSON.parse(process.argv[4]);"
             "process.stdout.write(JSON.stringify(e.canliDurum(process.argv[2],Number(process.argv[3]),(p)=>!olu.includes(p))))")
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "yol-haritasi" / "_durum"
        d.mkdir(parents=True)
        (d / "kos_canli.json").write_text(json.dumps(kayit), encoding="utf-8")
        if olaylar:
            (d / "olaylar.jsonl").write_text("".join(json.dumps(o) + "\n" for o in olaylar), encoding="utf-8")
        if notu:
            (d / "CANLI.md").write_text(notu, encoding="utf-8")
        r = subprocess.run([NODE or "node", "-e", betik, str(EXT), t, str(simdi), json.dumps(olu)],
                           capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    sonuc: dict[str, Any] = json.loads(r.stdout)
    return sonuc


def yuva(k: int, **ek: Any) -> dict[str, Any]:
    return {"yuva": k, "id": f"a-{k}", "kod": f"A-{k}", "baslik": f"iş {k}", "model": "sonnet", "efor": "medium",
            "hesap": "ana", "baslangic": SIMDI - 100, "adim": 0, "pid": 100 + k, "adimlar": [], **ek}


def kayit(*yuvalar: dict[str, Any], **ek: Any) -> dict[str, Any]:
    return {"surucu": {"pid": 1, "kip": "gece"}, "guncelleme": SIMDI - 5,
            "yuvalar": {str(y["yuva"]): y for y in yuvalar}, **ek}


@unittest.skipUnless(NODE, "node yok")
class CanliYuvaTest(unittest.TestCase):
    def test_yuva_listesi_ve_tekil_alanlar(self) -> None:
        bir = yuva(1, adim=3, arac="Read", ayrinti="bir.py", arac_zaman=SIMDI - 30,
                   adimlar=[{"saat": SIMDI - 30, "arac": "Read", "ayrinti": "bir.py"}])
        iki = yuva(2, model="opus", makine="laptop", adim=4, arac="Bash", ayrinti="testler", arac_zaman=SIMDI - 10,
                   adimlar=[{"saat": SIMDI - 10, "arac": "Bash", "ayrinti": "testler"}])
        d = durum(kayit(iki, bir), notu="# Şimdi yürüyen: A-1 · A-2\n\n2 ajan çalışıyor\n")
        self.assertEqual([a["kod"] for a in d["ajanlar"]], ["A-1", "A-2"])
        a = d["ajanlar"][1]
        self.assertEqual((a["baslik"], a["model"], a["efor"], a["hesap"], a["makine"], a["baslangic"], a["adim"]),
                         ("iş 2", "opus", "medium", "ana", "laptop", SIMDI - 100, 4))
        self.assertEqual((a["arac"], a["aracAyrinti"], a["aracZaman"]), ("Bash", "testler", SIMDI - 10))
        self.assertRegex(a["adimlar"][0]["saat"], r"^\d\d:\d\d:\d\d$")
        self.assertEqual((d["kod"], d["baslik"], d["adim"], d["son"]), ("A-1", "iş 1", 7, "Bash · testler"))
        self.assertEqual([x["arac"] for x in d["adimlar"]], ["Read", "Bash"])

    def test_sessizlik_ve_olu_surec(self) -> None:
        d = durum(kayit(yuva(1, arac_zaman=SIMDI - 20), yuva(2, baslangic=SIMDI - 900, arac="Bash", arac_zaman=SIMDI - 700)))
        self.assertEqual([a["saglik"]["durum"] for a in d["ajanlar"]], ["iyi", "sessiz"])
        self.assertEqual((d["saglik"]["durum"], d["saglik"]["kod"], d["saglik"]["sessiz"], d["saglik"]["pidYasiyor"]),
                         ("sessiz", "A-2", 700, True))
        d = durum(kayit(yuva(1, baslangic=SIMDI - 900), yuva(2)), olu=(102,))
        self.assertEqual([a["saglik"]["durum"] for a in d["ajanlar"]], ["sessiz", "surec_yok"])
        self.assertEqual(d["saglik"]["durum"], "surec_yok")

    def test_yuva_asamasi_takilma_sayilmaz(self) -> None:
        d = durum(kayit(yuva(1, baslangic=SIMDI - 900, asama={"ad": "birlestirme", "metin": "birleştiriyor", "baslangic": SIMDI - 5})), olu=(101,))
        self.assertEqual(d["ajanlar"][0]["asama"]["metin"], "birleştiriyor")
        self.assertEqual(d["ajanlar"][0]["saglik"]["durum"], "iyi")

    def test_ajan_arasi_surucu_asamasi(self) -> None:
        d = durum(kayit(asama={"ad": "secim", "metin": "sıradaki seçiliyor", "baslangic": SIMDI - 3}))
        self.assertEqual((d["canli"], d["ajanlar"], d["asama"]["ad"], d["saglik"]["durum"]), (True, [], "secim", "iyi"))
        d = durum(kayit(tam_takim={"baslangic": SIMDI - 180, "sha": "x"}))
        self.assertEqual((d["asama"]["metin"], d["tamTest"]["baslangic"]), ("tam test koşuyor", SIMDI - 180))
        d = durum({"surucu": {"pid": 1}, "guncelleme": SIMDI - 700})
        self.assertEqual((d["asama"], d["saglik"]["durum"]), (None, "sessiz"))

    def test_limit_beklemesi_bayat_sayilmaz(self) -> None:
        k = {"surucu": {"pid": 1}, "guncelleme": SIMDI - 7200,
             "asama": {"ad": "limit", "metin": "limit bekleniyor 06:20", "baslangic": SIMDI - 7200, "bitis": SIMDI + 600}}
        d = durum(k)
        self.assertEqual((d["canli"], d["saglik"]["durum"]), (True, "iyi"))
        self.assertFalse(durum(k, olu=(1,))["canli"])

    def test_tek_madde_kipi(self) -> None:
        k = {"surucu": {"pid": 1, "arac": "Edit", "ayrinti": "x.py", "arac_zaman": SIMDI - 4}, "guncelleme": SIMDI - 4,
             "madde": {"id": "b", "kod": "B-1", "model": "opus", "adim": 2, "baslangic": SIMDI - 50}}
        d = durum(k, notu="# Şimdi yürüyen: B-1\n\nbaşlık\n\n## Adımlar\n\n- 10:00:00 **Edit** · x.py\n")
        self.assertEqual((d["kod"], d["adim"], len(d["ajanlar"])), ("B-1", 2, 1))
        a = d["ajanlar"][0]
        self.assertEqual((a["kod"], a["baslik"], a["adim"], a["arac"], a["saglik"]["durum"]), ("B-1", "başlık", 2, "Edit", "iyi"))
        self.assertEqual(a["adimlar"][0]["saat"], "10:00:00")

    def test_kosu_yoksa_bos(self) -> None:
        d = durum(kayit(yuva(1)), olu=(1,), simdi=SIMDI + 9000)
        self.assertEqual((d["canli"], d["ajanlar"], d["saglik"], d["asama"]), (False, [], None, None))

    def test_cizim_her_ajan(self) -> None:
        bir = yuva(1, adim=3, arac="Read", ayrinti="bir.py", arac_zaman=SIMDI - 125,
                   adimlar=[{"saat": SIMDI - 125, "arac": "Read", "ayrinti": "bir.py"}])
        iki = yuva(2, model="opus", baslik="iş <2>")
        for h in ciz(durum(kayit(bir, iki))):
            for beklenen in ("2 ajan çalışıyor", "A-1", "A-2", "iş &lt;2&gt;", "ajan sonnet · medium", "ajan opus", "hesap ana",
                             "başladı ", "3 adım", "bir.py", "önce", "Adım bekleniyor… ajan başlatıldı"):
                self.assertIn(beklenen, h)
            self.assertNotIn("0 adım", h)
            self.assertNotIn("Takılmış olabilir", h)

    def test_cizim_takilma_dosya_degismeden(self) -> None:
        d = durum(kayit(yuva(1, arac="Bash", arac_zaman=SIMDI - 20)))
        for h in ciz(d, SIMDI + 700):  # eklentinin anlık değeri "iyi", çizim anında 12 dk sessiz
            self.assertIn("Takılmış olabilir", h)
            self.assertIn("12 dk sessiz · süreç yaşıyor", h)
            self.assertTrue('data-eylem="denetle" data-kapsam="bu"' in h or 'data-komut="denetle"' in h,
                            "takılma uyarısında Kontrol et düğmesi (bant: opk, kenar: pr)")
        for h in ciz(durum(kayit(yuva(1)), olu=(101,))):
            self.assertIn("süreç yaşamıyor", h)

    def test_cizim_ajan_arasi_asama(self) -> None:
        k = kayit(asama={"ad": "limit", "metin": "limit bekleniyor 06:20", "baslangic": SIMDI - 180, "bitis": SIMDI + 600})
        for h in ciz(durum(k)):
            self.assertIn("limit bekleniyor 06:20", h)
            self.assertIn("3 dk", h)
            self.assertNotIn("Adım bekleniyor", h)
            self.assertNotIn("0 adım", h)
            self.assertNotIn("Takılmış olabilir", h)
        y = yuva(1, asama={"ad": "birlestirme", "metin": "birleştiriyor", "baslangic": SIMDI - 5})
        for h in ciz(durum(kayit(y))):
            self.assertIn("Adım bekleniyor… birleştiriyor", h)

    def test_cizelge_son_kosunun_olaylari(self) -> None:
        def o(olay: str, dk: int, **ek: Any) -> dict[str, Any]:
            return {"zaman": f"2026-12-05T06:{dk:02d}:00", "olay": olay, **ek}

        olaylar = (o("bitti", 0, id="eski-1"), o("kos_sur_basla", 1, kip="gece"), o("basla", 2, id="a-1", oturum="yuva-2"),
                   o("kos_kaydet", 3, id="a-1"), o("bitti", 4, id="a-1"), o("kos_birlestir", 5, id="a-1", durum="cakisma", yuva=2),
                   o("kos_tam_takim", 6, sonuc="kırık"))
        d = durum(kayit(yuva(1)), olaylar=olaylar)
        satir = d["kosu"]["olaylar"]
        self.assertEqual([(x["saat"], x["ad"], x["id"], x["yuva"]) for x in satir], [
            ("06:01:00", "koşu başladı", "", 0), ("06:02:00", "işe başlandı", "a-1", 2), ("06:04:00", "iş bitti", "a-1", 2),
            ("06:05:00", "birleştirilemedi", "a-1", 2), ("06:06:00", "tam test: kırık", "", 0)])
        bant = ciz(d)[0]
        self.assertIn("Bu koşuda ne oldu (5)", bant)
        self.assertIn("A-1", bant)
        self.assertIn("yuva 2", bant)
        self.assertLess(bant.index("tam test: kırık"), bant.index("koşu başladı"))  # en yeni üstte
        self.assertIn("Bu koşuda ne oldu", ciz(durum(kayit(), olu=(1,), simdi=SIMDI + 9000, olaylar=olaylar))[0])  # duran bant

    def test_cizelge_son_yirmi(self) -> None:
        olaylar = ({"olay": "kos_sur_basla"},) + tuple({"olay": "ekle", "id": f"y-{i}"} for i in range(25))
        satir = durum(kayit(yuva(1)), olaylar=olaylar)["kosu"]["olaylar"]
        self.assertEqual((len(satir), satir[0]["id"], satir[-1]["id"]), (20, "y-5", "y-24"))
        self.assertNotIn("Bu koşuda ne oldu", ciz(durum(kayit(yuva(1))))[0])


@unittest.skipUnless(NODE, "node yok")
class MotorKaydiPanelTest(KasaTesti):
    """MOT-HRT-50b: elle kurulmuş kayıt değil, motorun yazdığı 2 yuvalı canlı kayıt panelde okunur."""

    def test_iki_yuva_adim_sayisi_arac_sayisiyla_tutar(self) -> None:
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        kimlikler = [islem.ekle(self.ayar, "BE-YUV", f"İş {i}") for i in range(2)]
        h = self.harita()
        a = self.ayar
        kos.canli_surucu(a, 1, lambda: float(SIMDI - 100))
        for k, kimlik in enumerate(kimlikler, 1):
            motor_yuva.ac(a, k, h.madde(kimlik), "sonnet", "medium", "iş ağacı", lambda: float(SIMDI - 100))
        for k, n in ((1, 11), (2, 3)):
            for i in range(n):
                motor_yuva.arac(a, k, "Read", f"y{k}-{i}", lambda i=i: float(SIMDI - 50 + i))
        betik = ("const e=require(process.argv[1]);"
                 "process.stdout.write(JSON.stringify(e.canliDurum(process.argv[2],Number(process.argv[3]),()=>true)))")
        kok = a.durum_dizini.parents[1]
        r = subprocess.run([NODE or "node", "-e", betik, str(EXT), str(kok), str(SIMDI)],
                           capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertEqual([x["adim"] for x in d["ajanlar"]], [11, 3])
        self.assertEqual([x["baslik"] for x in d["ajanlar"]], ["İş 0", "İş 1"])
        self.assertEqual([len(x["adimlar"]) for x in d["ajanlar"]], [8, 3])
        self.assertEqual((d["adim"], d["ajanlar"][0]["aracAyrinti"]), (14, "y1-10"))
        for h_ in ciz(d):
            for beklenen in ("2 ajan çalışıyor", "İş 0", "İş 1", "11 adım", "3 adım"):
                self.assertIn(beklenen, h_)


if __name__ == "__main__":
    unittest.main()
