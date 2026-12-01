"""MOT-HRT-1a: harita veri dosyası `_durum/harita.json` pano bölümü."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from typing import Any

from tests.ornek import KasaTesti
from yolharitasi import ag, beyin, devir, gorunum, haritaveri, islem


def agac(kok: Path) -> dict[str, bytes]:
    return {p.relative_to(kok).as_posix(): p.read_bytes() for p in kok.rglob("*") if p.is_file()}


class PanoTesti(KasaTesti):
    def oku(self) -> dict[str, Any]:
        v: dict[str, Any] = json.loads(haritaveri.yol(self.ayar).read_text(encoding="utf-8"))
        return v

    def test_uret_yazar_ve_bicim(self) -> None:
        yollar = gorunum.uret(self.ayar)
        hedef = haritaveri.yol(self.ayar)
        self.assertIn(hedef, yollar)
        v = self.oku()
        self.assertEqual((v["bicim"], v["proje"]), (haritaveri.VERI_BICIMI, "Örnek"))
        self.assertEqual(
            set(v["pano"]),
            {"kaldigimiz_yer", "simdi", "son_devir", "commitlenmemis", "kosu_sonu", "siradaki", "kisiden", "bitis", "surucu"},
        )
        self.assertFalse(list(hedef.parent.glob("*.tmp")), "geçici dosya kalmaz")
        self.assertNotIn(b"\r\n", hedef.read_bytes())

    def test_yarim_ayrimi(self) -> None:
        from yolharitasi.harita import Harita

        h = Harita.yukle(self.ayar)
        m = next(iter(h.maddeler.values()))
        m.kutu = "/"
        yarim = {x["kod"]: x["yarim"] for x in haritaveri.yol_listesi(h)}
        self.assertTrue(yarim[m.kod], "canlı kos maddesi değil: yarım")
        self.assertFalse(any(v for k, v in yarim.items() if k != m.kod), "[/] olmayan yarım sayılmaz")
        canli = self.ayar.durum_dizini / "kos_canli.json"
        canli.write_text(json.dumps({"madde": {"kod": m.kod}}), encoding="utf-8")
        yarim = {x["kod"]: x["yarim"] for x in haritaveri.yol_listesi(h, self.ayar)}
        self.assertFalse(yarim[m.kod], "kos canlı maddesi yarım değil")

    def test_durum_degisince_yenilenir(self) -> None:
        gorunum.uret(self.ayar)
        self.assertIsNone(self.oku()["pano"]["kaldigimiz_yer"], "iş kaydı yok")
        islem.basla(self.ayar, "be-ses-2")
        self.assertEqual(ag.yay(self.ayar, "basla"), [])  # CLI her yazma komutundan sonra: gorunum.uret
        p = self.oku()["pano"]
        self.assertEqual(p["simdi"]["kod"], "BE-SES-2")
        self.assertTrue(p["simdi"]["yapiliyor"])
        k = p["kaldigimiz_yer"]
        self.assertEqual((k["kod"], k["kapandi"], k["siradaki"]), ("BE-SES-2", False, "BE-SES-2"))
        self.assertEqual(k["son_olay"]["olay"], "basla")
        islem.bitti(self.ayar, "be-ses-2", "test 3/3")
        ag.yay(self.ayar, "bitti")
        k = self.oku()["pano"]["kaldigimiz_yer"]
        self.assertEqual((k["kod"], k["kapandi"], k["durum"], k["siradaki"]), ("BE-SES-2", True, "x", "UI-AJN-1b"))

    def test_siradaki_bes_ve_yapilan_haric(self) -> None:
        for i in range(6):
            islem.ekle(self.ayar, "UI-AJN", f"ek iş {i}")
        islem.basla(self.ayar, "be-ses-2")
        p = haritaveri.pano(self.ayar, self.harita())
        kodlar = [x["kod"] for x in p["siradaki"]]
        self.assertEqual(len(kodlar), haritaveri.SIRADAKI)
        self.assertNotIn("BE-SES-2", kodlar, "yapılan madde 'simdi'de, sırada değil")
        self.assertTrue(all(x["yol"] and x["baslik"] for x in p["siradaki"]))

    def test_kisiden_kapi_ve_soru(self) -> None:
        ki = haritaveri.pano(self.ayar, self.harita())["kisiden"]
        kapi = {x["kod"]: x["neden"] for x in ki["kapilar"]}
        self.assertIn("korunan yol", kapi["BE-SES-3"])
        self.assertIn("kişi (el)", kapi["BE-SES-5"])
        self.assertNotIn("GUV-ONY-1", kapi, "kişi kategorisi yalnız otomatik sürücüde kapı")
        ki_oto = haritaveri.pano(self.ayar, self.harita(), otomatik=True)["kisiden"]
        self.assertIn("GUV-ONY-1", {x["kod"] for x in ki_oto["kapilar"]})
        soru = ki["sorular"]
        self.assertEqual([x["kod"] for x in soru], ["UI-AJN-2a"])
        self.assertIn("düğme her ajanda", soru[0]["soru"])
        self.assertEqual(ki["sayi"], len(ki["kapilar"]) + 1)

    def test_kisiden_soru_atlanan_bagli_maddeler(self) -> None:
        """MOT-KOS-35c: her sorunun altında önü ona bağlı bitmemiş maddeler (atlanan) adıyla ve sayısıyla gelir."""
        islem.ekle(self.ayar, "UI-AJN", "Soruya bağlı iş", bagimli=["ui-ajn-2a"])
        ki = haritaveri.pano(self.ayar, self.harita())["kisiden"]
        soru = next(q for q in ki["sorular"] if q["kod"] == "UI-AJN-2a")
        self.assertIn("Soruya bağlı iş", [x["baslik"] for x in soru["atlanan"]])
        for q in ki["sorular"] + ki["onden"]:
            self.assertEqual(q["atlanan_sayi"], q["acar"])
            self.assertEqual(len(q["atlanan"]), min(q["acar"], haritaveri.ATLANAN_EN_COK))
            self.assertTrue(all(x["kod"] and x["baslik"] for x in q["atlanan"]))

    def test_kisiden_onden_sirasi_gelmemis_kapi(self) -> None:
        """MOT-KOS-34a: bağımlılığı bitmemiş kişi kapılı iş `onden`de öneri cevapla durur; hazır kapı `kapilar`da kalır."""
        alanlar = {"kisi": "el", "oneri": "onay"}
        islem.ekle(self.ayar, "BE-SES", "Kişi onayı isteyen sonraki iş", bagimli=["be-ses-2"], alanlar=alanlar)
        ki = haritaveri.pano(self.ayar, self.harita())["kisiden"]
        onden = {x["kod"]: x for x in ki["onden"]}
        yeni = next(x for k, x in onden.items() if "Kişi onayı" in x["baslik"])
        self.assertIn("kişi (el)", yeni["neden"])
        self.assertIn("bekliyor: BE-SES-2", yeni["bekleme"])
        self.assertEqual((yeni["secenek"], yeni["oneri"]), (["onay", "ret"], "onay"))
        self.assertTrue(yeni["soru"])
        self.assertNotIn("BE-SES-5", onden, "hazır kapı zaten `kapilar`da")
        self.assertNotIn(yeni["kod"], {x["kod"] for x in ki["kapilar"]})

    def test_son_devir_karti(self) -> None:
        self.assertIsNone(haritaveri.pano(self.ayar, self.harita())["son_devir"])
        devir.kart(self.ayar, baglam=10, calisma=self.kok)
        d = haritaveri.pano(self.ayar, self.harita())["son_devir"]
        self.assertTrue(d["zaman"])
        self.assertTrue(any(s.startswith("Sırada") for s in d["kart"]))
        self.assertFalse(any("───" in s for s in d["kart"]), "çerçeve çizgisi yok")
        self.assertTrue(d["yaz"], "Yaz satırının komutu")

    def test_son_devir_bayat_ve_taze(self) -> None:
        from yolharitasi import olay

        devir.kart(self.ayar, baglam=10, calisma=self.kok)
        taze = haritaveri.pano(self.ayar, self.harita())["son_devir"]
        self.assertFalse(taze["bayat"], "devirden sonra iş bitmedi")
        self.assertIsNone(taze["surdur"])
        olay.yaz(self.ayar.durum_dizini, "bitti", id="x-yok-1")
        d = haritaveri.pano(self.ayar, self.harita())["son_devir"]
        self.assertTrue(d["bayat"], "devirden sonra bitti olayı")
        self.assertTrue(d["surdur"], "sürdürülecek kod verilir")
        self.assertTrue(d["zaman"] and d["yaz"], "eski kart tarihiyle kalır")

    def test_son_devir_bayat_tazelikten(self) -> None:
        devir.kart(self.ayar, baglam=10, calisma=self.kok)
        self.assertFalse(haritaveri.pano(self.ayar, self.harita())["son_devir"]["bayat"])
        yol = self.ayar.durum_dizini / "devir.md"
        metin = yol.read_text(encoding="utf-8")
        bozuk = re.sub(r"%\d+ \(\d+ / \d+\)", "%1 (1 / 999)", metin, count=1)
        self.assertNotEqual(metin, bozuk, "kartta oran var")
        yol.write_text(bozuk, encoding="utf-8", newline="\n")
        self.assertTrue(haritaveri.pano(self.ayar, self.harita())["son_devir"]["bayat"], "oran farkı bayat sayılır")

    def test_bitis_ve_ilerleme(self) -> None:
        b = haritaveri.pano(self.ayar, self.harita())["bitis"]
        s = gorunum.sayilar(self.harita())
        self.assertEqual((b["toplam"], b["biten"]), (s["toplam"], s["biten"]))
        self.assertEqual(b["yuzde"], 100 * s["biten"] // s["toplam"])
        self.assertTrue(b["tahmin"]["metin"].startswith("~"))
        self.assertIn("düşük", b["tahmin"]["guven"])

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_commitlenmemis(self) -> None:
        def git(*argv: str) -> None:
            subprocess.run(
                ["git", "-c", "user.name=t", "-c", "user.email=t@t", *argv], cwd=self.kok, check=True, capture_output=True
            )

        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "ilk")
        (self.kok / "çekirdek").mkdir()
        (self.kok / "çekirdek" / "ses.py").write_text("X = 1\n", encoding="utf-8")
        (self.kok / "başka.txt").write_text("y\n", encoding="utf-8")
        c = haritaveri.pano(self.ayar, self.harita())["commitlenmemis"]
        self.assertEqual(c["sayi"], 2)
        self.assertIn("çekirdek/ses.py", c["dosyalar"])
        self.assertEqual(c["sahipli"], {"BE-SES-3": ["çekirdek/ses.py"]})
        self.assertEqual(c["sahipsiz"], 1)
        self.assertEqual(c["son_commit"]["konu"], "ilk")


class OkumaKipiTesti(KasaTesti):
    def test_salt_okumada_yazilmaz(self) -> None:
        ayar = self.ayar
        ayar.salt_okuma = True
        gorunum.uret(ayar)
        self.assertFalse(haritaveri.yol(ayar).exists())
        self.assertIsNone(haritaveri.yaz(ayar, self.harita()))

    def test_okuma_komutlari_yazmaz(self) -> None:
        once = agac(self.kok)
        h = self.harita()
        haritaveri.pano(self.ayar, h)
        haritaveri.veri(self.ayar, h, otomatik=True)
        gorunum.simdi(h)
        self.assertEqual(once, agac(self.kok), "pano hesabı dosya / imleç / olay yazmaz")
        self.assertFalse(any(m.kutu == "/" for m in self.harita().maddeler.values()))

    def test_salt_okuma_sorgusu_dosya_acmaz(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        ayar = self.ayar
        ayar.salt_okuma = True
        beyin.sor(ayar, "kaldigimiz_yer")
        self.assertFalse(haritaveri.yol(ayar).exists())


class IptalTesti(KasaTesti):
    def test_iptal_kapanmis_sayilir(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        islem.iptal(self.ayar, "be-ses-2", "gereksiz")
        s = beyin.sor(self.ayar, "kaldigimiz_yer")
        self.assertIn("İPTAL", s)
        self.assertNotIn("Sıradaki adım: BE-SES-2", s)
        k = haritaveri.pano(self.ayar, self.harita())["kaldigimiz_yer"]
        self.assertTrue(k["kapandi"])
        self.assertNotEqual(k["siradaki"], "BE-SES-2")


if __name__ == "__main__":
    unittest.main()
