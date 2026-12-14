"""P08: `yh gorevler [--json]` — iki projeli örnekte dört grup (çalışıyor, seni bekliyor, durdu, son 24 saatte biten)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import gecici_sil, kur
from yolharitasi import cli, gorevler, islem, kos, kutu
from yolharitasi.ayar import yukle
from yolharitasi.eko import sirket
from yolharitasi.harita import Harita


class Gorevler(unittest.TestCase):
    def setUp(self) -> None:
        self._g = Path(tempfile.mkdtemp(prefix="yh-p08-")).resolve()
        self.addCleanup(gecici_sil, self._g)
        ev = self._g / ".home"
        ev.mkdir()
        for yama in (mock.patch.object(Path, "home", return_value=ev),
                     mock.patch.dict(os.environ, {"YH_EV": str(self._g / "yh-ev"), "CLAUDE_CODE_SESSION_ID": "",
                                                  "YH_KOS_SURUCU": ""}),
                     mock.patch("yolharitasi.kanca._limit_tazele_baslat")):
            yama.start()
            self.addCleanup(yama.stop)
        self.a = kur(self._g / "projeler" / "a")
        self.b = kur(self._g / "projeler" / "b")
        self.ilgisiz = kur(self._g / "baska-yer" / "c")  # şirket deposunda değil, kayıtlı değil
        self.kur_a()
        self.kur_b()

    def alan_ac(self, kok: Path) -> None:
        ayar = yukle(kok)
        shutil.rmtree(ayar.harita / "alanlar")
        islem.alan_ac(ayar, "BE-KOS", "Yürütücü", "BE")

    def ekle(self, kok: Path, baslik: str, **alan: str) -> str:
        return islem.ekle(yukle(kok), "BE-KOS", baslik, alanlar={"kabul": "x", **alan})

    def kur_a(self) -> None:
        self.alan_ac(self.a)
        a = yukle(self.a)
        self.a_suren = self.ekle(self.a, "Süren iş")
        self.a_soru = self.ekle(self.a, "Sorulu iş")
        self.a_engel = self.ekle(self.a, "Engelli iş")
        self.a_biten = self.ekle(self.a, "Biten iş")
        self.a_bekleyen = self.ekle(self.a, "Sıradan bekleyen iş")  # dört gruba girmez
        islem.basla(a, self.a_suren, oturum="o1")
        islem._kutu(a, self.a_soru, "?")
        islem.sorun(a, self.a_engel, "Disk dolu", "engel", belirti="yazılamadı")
        islem.bitti(a, self.a_biten, "test 3/3 geçti")

    def kur_b(self) -> None:
        self.alan_ac(self.b)
        b = yukle(self.b)
        self.b_el = self.ekle(self.b, "Kartı tak", kisi="el")
        self.b_canli = self.ekle(self.b, "Canlı işçideki iş")
        self.b_kutu = self.ekle(self.b, "Kutuda sorusu olan iş")
        v = kos.canli_oku(b)
        v["yuvalar"] = {"1": {"id": self.b_canli, "kod": "x"}}
        kos._canli_kaydet(b, v, time.time())
        kutu.ekle(b.ad, self.b, "Hangi renk?", ["Mavi", "Kırmızı"], "Mavi", madde=self.b_kutu)

    def kod(self, kok: Path, kimlik: str) -> str:
        return str(Harita.yukle(yukle(kok)).madde(kimlik).kod)

    def test_kayitli_projeler(self) -> None:
        adlar = [p.name for _, p in sirket.kayitli_projeler(yukle(self.a))]
        self.assertEqual(adlar, ["a", "b"])  # bulunulan önce, kardeş sonra; ilgisiz proje yok

    def test_dort_grup_dogru(self) -> None:
        v = gorevler.topla(yukle(self.a))
        self.assertEqual((v["sozlesme"], v["projeler"], v["hatalar"]), ("v1", ["a", "b"], []))

        pa, pb = "a", "b"
        self.assertEqual({(s["proje"], s["kod"]) for s in v["calisiyor"]},
                         {(pa, self.kod(self.a, self.a_suren)), (pb, self.kod(self.b, self.b_canli))})
        bekleyen = {(s["proje"], s["kod"]) for s in v["seni_bekliyor"]}
        self.assertTrue({(pa, self.kod(self.a, self.a_soru)), (pb, self.kod(self.b, self.b_el)),
                         (pb, self.kod(self.b, self.b_kutu))} <= bekleyen, bekleyen)
        self.assertIn((pa, self.kod(self.a, self.a_engel)), {(s["proje"], s["kod"]) for s in v["durdu"]})
        self.assertEqual([(s["proje"], s["kod"]) for s in v["bitti_son_24s"]], [(pa, self.kod(self.a, self.a_biten))])
        hepsi = {s["kod"] for g in gorevler.GRUPLAR for s in v[g] if s["proje"] == pa}
        self.assertNotIn(self.kod(self.a, self.a_bekleyen), hepsi)  # sıradan bekleyen iş dört grupta yok
        satir = {(s["proje"], s["kod"]): s for g in gorevler.GRUPLAR for s in v[g]}
        self.assertEqual(satir[(pb, self.kod(self.b, self.b_kutu))]["bekledigi"], "Cevabın bekleniyor: Hangi renk?")
        self.assertEqual(satir[(pb, self.kod(self.b, self.b_el))]["bekledigi"], "Elle yapman bekleniyor (kisi:: el).")
        self.assertEqual(satir[(pa, self.kod(self.a, self.a_engel))]["bekledigi"], "Engel: Disk dolu")
        self.assertIn("yuva 1", satir[(pb, self.kod(self.b, self.b_canli))]["bekledigi"])
        self.assertTrue(satir[(pa, self.kod(self.a, self.a_biten))]["bekledigi"].startswith("Bitti: test 3/3"))
        for s in satir.values():
            self.assertNotIn("\n", s["bekledigi"])
            self.assertTrue(s["son_degisiklik"], s)  # olayı olan her madde zamanını taşır

    def test_24_saatten_eski_biten_yok(self) -> None:
        v = gorevler.topla(yukle(self.a), simdi=time.time() + 25 * 3600)
        self.assertEqual(v["bitti_son_24s"], [])

    def test_okunamayan_proje_hatalara_duser(self) -> None:
        (self.b / ".yolharitasi.toml").write_text("bozuk = [", encoding="utf-8")
        v = gorevler.topla(yukle(self.a))
        self.assertEqual(v["projeler"], ["a"])  # öteki proje yine raporlanır
        self.assertEqual(len(v["hatalar"]), 1)  # ayar dosyası var ama okunamıyor: kayıtlı sayılır, hata olarak yazılır
        self.assertTrue(v["hatalar"][0].startswith("b: "), v["hatalar"])

    def test_komut_metin_ve_json(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.a), "gorevler", "--json"]), 0)
        self.assertEqual(json.loads(cikti.getvalue())["sozlesme"], "v1")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.a), "gorevler"]), 0)
        metin = cikti.getvalue()
        for baslik in ("Çalışıyor (2)", "Seni bekliyor (", "Durdu (", "Son 24 saatte biten (1)"):
            self.assertIn(baslik, metin)
