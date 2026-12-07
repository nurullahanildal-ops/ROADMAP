"""Bilgisayarlar paneli (EKO-KPT-3a): iki makine, nabız verisi, bağlantı yoksa son bilinen durum."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import ekip, ekip_kos, ekip_uzak, haritaveri

KOKPIT = Path(__file__).resolve().parents[1] / "harita" / "kokpit.js"

VERI = {
    "proje": "deneme",
    "uretildi": "2026-12-08T10:00:00+03:00",
    "pano": {"surucu": {"canli": False}},
    "serit": {
        "dal": "main",
        "ekip": {
            "makine": "ana",
            "ortak": {"sayi": 2, "pr": 1},
            "esler": [{
                "makine": "laptop", "acik": True, "kosu": True, "madde": "AAA-1", "adim": 4,
                "zaman": "2026-12-08T09:59:00+03:00",
                "olcum": {"cpu_yuzde": 12, "ram": {"kullanilan_mb": 8192, "toplam_mb": 16384}, "gpu": []},
            }],
        },
    },
}


@unittest.skipUnless(shutil.which("node"), "node yok")
class MakinelerPaneli(unittest.TestCase):
    def js(self, ifade: str, veri: dict) -> str:
        betik = (
            f"const k=require({json.dumps(KOKPIT.as_posix())});const v={json.dumps(veri)};"
            f"process.stdout.write({ifade})"
        )
        r = subprocess.run(["node", "-e", betik], capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout

    def test_iki_makine_olcum_ve_git(self) -> None:
        h = self.js("k.makinelerPanel(v,null)", VERI)
        for parca in ('data-makine="ana"', 'data-makine="laptop"', "AAA-1", "4 adım", "CPU %12",
                      "RAM 8.0 / 16.0 GB", "GPU ölçüm yok", "dal main", "biten 2 iş", "1 tanesi dalda"):
            self.assertIn(parca, h)
        self.assertNotIn("Bağlantı yok", h)

    def test_bu_makine_olcumu_ve_commit_farki(self) -> None:
        veri = json.loads(json.dumps(VERI))
        veri["serit"]["ekip"].update(
            ileride=3, geride=0, olcum={"cpu_yuzde": 55, "ram": None, "gpu": []},
        )
        h = self.js("k.makinelerPanel(v,null)", veri)
        self.assertIn("CPU %55", h)
        self.assertIn("3 commit ileride, 0 commit geride", h)

    def test_uzak_dal_yoksa_fark_uydurulmaz(self) -> None:
        h = self.js("k.makinelerPanel(v,null)", VERI)
        self.assertIn("uzakla commit farkı: ölçüm yok", h)

    def test_baglanti_yoksa_son_bilinen_durum(self) -> None:
        veri = json.loads(json.dumps(VERI))
        veri["serit"]["ekip"]["esler"][0].update(acik=False, olcum=None)
        h = self.js("k.makinelerPanel(v,null)", veri)
        self.assertIn("Bağlantı yok. Son bilinen durum (", h)
        self.assertIn("AAA-1", h)
        self.assertIn("CPU / GPU / RAM: ölçüm yok", h)

    def test_bosta_duran_kosu_calisiyor_gorunmez(self) -> None:
        veri = json.loads(json.dumps(VERI))
        veri["serit"]["ekip"]["esler"][0].update(acik=True, kosu=True, madde="", bekliyor="limit")
        self.assertIn("Koşu açık, boşta: limit", self.js("k.makinelerPanel(v,null)", veri))
        canli = "{canli:true,surucu:true,ajanlar:[],asama:{ad:'bosta',metin:'cevap bekliyor'}}"
        self.assertIn("Koşu açık, boşta: cevap bekliyor", self.js(f"k.makinelerPanel(v,{canli})", veri))

    def test_bu_makinenin_ajanlari(self) -> None:
        canli = "{canli:true,kod:'BBB-2',adim:3,ajanlar:[{kod:'BBB-2',model:'sonnet'}]}"
        h = self.js(f"k.makinelerPanel(v,{canli})", VERI)
        self.assertIn("Ajanlar: BBB-2 (sonnet)", h)

    def test_panoda_yalniz_ekip_kipinde(self) -> None:
        self.assertIn('data-panel="makineler"', self.js("k.yerlesimHtml(v,{},null)", VERI))
        tek = {**VERI, "serit": {"dal": "main"}}
        self.assertNotIn('class="kutu panel p-makineler', self.js("k.yerlesimHtml(v,{},null)", tek))


class EkipVerisi(unittest.TestCase):
    def veri(self, git_cikti: str | None) -> dict:
        olcum = {"cpu_yuzde": 7, "ram": None, "gpu": []}
        with mock.patch.object(ekip_kos, "rol", return_value="ana"), \
                mock.patch.object(ekip, "makine_adi", return_value="ana"), \
                mock.patch.object(ekip_uzak, "esler", return_value={}), \
                mock.patch.object(haritaveri, "olcum_al", return_value=olcum), \
                mock.patch.object(haritaveri.git, "_git", return_value=git_cikti):
            return haritaveri._ekip(mock.Mock())

    def test_olcum_ve_fark(self) -> None:
        v = self.veri("2\t5\n")
        self.assertEqual((v["olcum"]["cpu_yuzde"], v["geride"], v["ileride"]), (7, 2, 5))

    def test_uzak_dal_yok(self) -> None:
        v = self.veri(None)
        self.assertEqual((v["geride"], v["ileride"]), (None, None))


if __name__ == "__main__":
    unittest.main()
