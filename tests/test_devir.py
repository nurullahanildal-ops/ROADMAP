from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.canli import gunluk_birlestir, kasa_kopyala
from tests.ornek import KasaTesti
from yolharitasi import devir, islem, olay, onaytur, suzgec, taban, zincir
from yolharitasi.ayar import yukle
from yolharitasi.bilgi import karar_yaz
from yolharitasi.dosya import gecici_sil

KOK = Path(__file__).resolve().parent.parent


def satir(kart: str, bas: str) -> str:
    for s in kart.splitlines():
        if s.startswith(bas):
            return s[len(bas) :].strip()
    return ""


class DevirTesti(KasaTesti):
    def test_bicim_ve_dosya(self) -> None:
        k = devir.kart(self.ayar)
        satirlar = k.splitlines()
        self.assertTrue(satirlar[0].startswith("SONRAKİ ADIM ─"))
        self.assertEqual(satirlar[-1], "─" * 62)
        for bas in ("Proje", "Biten", "Sırada", "Sohbet", "Model", "Senden", "Yaz"):
            self.assertTrue(satir(k, bas), bas)
        self.assertIn("BE-SES-2 Node yolunu kapat", satir(k, "Sırada"))
        self.assertIn("neden: 1 işin önünü açıyor", k)
        self.assertIn("```", (self.ayar.durum_dizini / "devir.md").read_text(encoding="utf-8"))
        self.assertEqual(olay.oku(self.ayar.durum_dizini)[-1]["olay"], "devir")

    def test_biten_kanitla_ve_ayni_sohbet(self) -> None:
        suzgec.cevap(self.ayar, "ui-ajn-2a", "yalnız çalışan işte")
        islem.basla(self.ayar, "be-ses-2")
        islem.bitti(self.ayar, "be-ses-2", "test 12/12")
        k = devir.kart(self.ayar, baglam=20, model="sonnet")
        self.assertEqual(satir(k, "Biten"), "BE-SES-2 Node yolunu kapat · kanıt test 12/12")
        self.assertTrue(satir(k, "Sohbet").startswith("YENİ"), "sıradaki UI-AJN-1b başka alanda")
        self.assertIn("sıradaki başka alanda", satir(k, "Sohbet"))
        k2 = devir.kart(self.ayar, baglam=20, model="sonnet", calisma=self.kok)
        self.assertTrue(satir(k2, "Sohbet").startswith("AYNI"))
        self.assertEqual(satir(k2, "Yaz"), "devam")
        self.assertIn("yok", satir(k2, "Biten"))
        k3 = devir.kart(self.ayar, baglam=20, model="sonnet", calisma=self.kok.parent)
        self.assertEqual(satir(k3, "Yaz"), f"/yh {self.kok.resolve().name}:UI-AJN-1b", "başka dizinde 'devam' yerine tam komut")

    def test_biten_yarim_hat_adimlari(self) -> None:
        """MOT-BEY-20: madde kapanmadan zincire yazılan yarım hat adımları Biten satırında sayılır."""
        import time

        from yolharitasi import zincir

        devir.kart(self.ayar, baglam=20, model="sonnet")
        sonra = int(time.time()) + 5
        v = {
            "adimlar": {
                "MOT-BAS-2a": {"zaman": sonra, "bayat": False},
                "MOT-BAS-2b": {"zaman": sonra, "bayat": False},
                "MOT-BAS-2d": {"zaman": sonra, "bayat": True},
                "MOT-BAS-2c": {"zaman": sonra, "bayat": False, "onay": "bekliyor"},
            }
        }
        zincir.yaz(self.ayar, v)
        k = devir.kart(self.ayar, baglam=20, model="sonnet")
        self.assertEqual(satir(k, "Biten"), "2 yarım hat adımı (keşif, amaç)", "bayat ve onay bekleyen sayılmaz")
        islem.basla(self.ayar, "be-ses-2")
        islem.bitti(self.ayar, "be-ses-2", "test 12/12")
        zincir.yaz(self.ayar, {"adimlar": {"MOT-BAS-2a": {"zaman": int(time.time()) + 10, "bayat": False}}})
        k = devir.kart(self.ayar, baglam=20, model="sonnet")
        self.assertEqual(satir(k, "Biten"), "BE-SES-2 Node yolunu kapat · kanıt test 12/12 · +1 yarım hat adımı (keşif)")
        zincir.yaz(self.ayar, {"adimlar": {"MOT-BAS-2a": {"zaman": 1, "bayat": False}}})
        self.assertIn("yok", satir(devir.kart(self.ayar, baglam=20, model="sonnet"), "Biten"), "önceki oturumun adımı sayılmaz")

    def test_onay_turu_bekleyen_sirada_onde(self) -> None:
        """MOT-BEY-21: kişide bekleyen onay turu varken kart onu öne alır, Senden'in başına yazar."""
        k = devir.kart(self.ayar, baglam=20, model="sonnet")
        self.assertNotIn("onay turu", k)
        kod = islem.ekle(
            self.ayar,
            "BE-SES",
            "Yarım hat: onay turu",
            alanlar={"hat": "yarim", "asama": onaytur.ASAMA, "bekleyen": "2", "boyut": "S"},
        )
        k = devir.kart(self.ayar, baglam=20, model="sonnet")
        self.assertEqual(satir(k, "Sırada").split()[0], kod.upper(), "sıradaki zaten onay turuysa ek satır yok")
        self.assertNotIn("önce kişi onayı", k)
        tur = self.harita().madde(kod)
        islem.ekle(self.ayar, "BE-SES", "Açık dal işi")
        with mock.patch.object(onaytur, "bekleyen_tur", return_value=tur), mock.patch.object(devir, "imlec") as im:
            im.return_value = self.harita().madde("be-ses-2")
            k = devir.kart(self.ayar, baglam=20, model="sonnet", yaz=False)
        self.assertIn(f"önce kişi onayı: {tur.kod} onay turu bekliyor", k)
        self.assertTrue(satir(k, "Senden").startswith(f"onay turu bekliyor: {kod.upper()}"), satir(k, "Senden"))

    def test_yaz_tam_komut(self) -> None:
        """EKL-KUR-3e: YENİ kartta Yaz = /yh <ID>; kart proje kökü dışında okunuyorsa /yh <klasör>:<ID>."""
        suzgec.cevap(self.ayar, "ui-ajn-2a", "yalnız çalışan işte")
        k = devir.kart(self.ayar, baglam=70, model="sonnet", calisma=self.kok / "yol-haritasi")
        self.assertTrue(satir(k, "Sohbet").startswith("YENİ"))
        self.assertEqual(satir(k, "Yaz"), "/yh BE-SES-2", "alt dizin de aynı proje")
        k = devir.kart(self.ayar, baglam=70, model="sonnet", calisma=self.kok.parent)
        self.assertEqual(satir(k, "Yaz"), f"/yh {self.kok.resolve().name}:BE-SES-2")

    def test_baglam_esigi_ve_model(self) -> None:
        k = devir.kart(self.ayar, baglam=62, model="sonnet")
        self.assertIn("bağlam %62 dolu", satir(k, "Sohbet"))
        self.assertTrue(satir(k, "Sohbet").startswith("YENİ"))
        k = devir.kart(self.ayar, baglam=10, model="opus")
        self.assertIn("model değişiyor", satir(k, "Sohbet"))
        (self.ayar.durum_dizini / "baglam.json").write_text(json.dumps({"yuzde": 55}), encoding="utf-8")
        self.assertIn("bağlam %55", devir.kart(self.ayar, model="sonnet"))

    def test_efor_kurallari(self) -> None:
        h = self.harita()
        e = devir.efor_sec(self.ayar, h, h.madde("be-ses-2"))
        self.assertEqual(e.kademe, "sonnet-medium")
        e = devir.efor_sec(self.ayar, h, h.madde("ui-ajn-2b"))
        self.assertEqual((e.kademe, e.neden), ("sonnet-medium", "alan efor"))
        e = devir.efor_sec(self.ayar, h, h.madde("ui-ajn-1b"))
        self.assertEqual(e.kademe, "sonnet-medium")
        islem.ekle(self.ayar, "BE-SES", "Gözlük protokol çözümü")
        h = self.harita()
        self.assertEqual(devir.efor_sec(self.ayar, h, h.madde("be-ses-6")).kademe, "opus-high")
        islem.ekle(self.ayar, "BE-SES", "Büyük iş", alanlar={"boyut": "L"})
        h = self.harita()
        self.assertEqual(devir.efor_sec(self.ayar, h, h.madde("be-ses-7")).kademe, "opus-high")
        islem.sorun(self.ayar, "be-ses-2", "olmadı", "dis")
        h = self.harita()
        e = devir.efor_sec(self.ayar, h, h.madde("be-ses-2"))
        self.assertEqual(e.kademe, "opus-high")
        self.assertIn("+1", e.neden)

    def test_senden_ve_soru_turu(self) -> None:
        k = devir.kart(self.ayar)
        self.assertIn("1 soru (ilk: UI-AJN-2a", satir(k, "Senden"))
        self.assertEqual(satir(k, "Yaz"), "/yh sorular", "kritik yoldaki soru (2a'nın çocuğu bekliyor)")
        suzgec.cevap(self.ayar, "ui-ajn-2a", "yalnız çalışan işte")
        k = devir.kart(self.ayar)
        self.assertIn("iş elinizi bekliyor (ilk: BE-SES-5", satir(k, "Senden"))
        self.assertNotEqual(satir(k, "Yaz"), "/yh sorular")

    def test_senden_ben_kosarim(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "ölçümü kim koşsun?", "karar")
        suzgec.cevap(self.ayar, "be-ses-2", "Ben koşarım: py olc.py (3 tekrar); rapor dolunca kapansın (panelden, 2026-12-04)")
        senden = satir(devir.kart(self.ayar), "Senden")
        self.assertIn("1 işi sen koşacaksın (ilk: BE-SES-2 py olc.py (3 tekrar))", senden)
        islem.bitti(self.ayar, "be-ses-2", "test 1/1")
        self.assertNotIn("koşacaksın", satir(devir.kart(self.ayar), "Senden"), "kapanan iş düşer")

    def test_senden_ajan_kossun(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "ölçümü kim koşsun?", "karar")
        suzgec.cevap(self.ayar, "be-ses-2", "Ajan koşsun: izin kuralı ekleyeceğim")
        self.assertNotIn("koşacaksın", satir(devir.kart(self.ayar), "Senden"))

    def test_kilometre_bitince_yeni(self) -> None:
        yol = self.kok / "yol-haritasi" / "alanlar" / "Backend-Çekirdek" / "Ses yolu.md"
        yol.write_text(
            yol.read_text(encoding="utf-8").replace("kod: BE-SES\n", 'kod: BE-SES\nkilometre: "[[M1 Ses]]"\n'),
            encoding="utf-8",
            newline="\n",
        )
        for kim in ("be-ses-3", "be-ses-4", "be-ses-5"):
            islem.iptal(self.ayar, kim, "test")
        devir.kart(self.ayar, baglam=5, model="sonnet")
        islem.bitti(self.ayar, "be-ses-2", "test 1/1")
        k = devir.kart(self.ayar, baglam=5, model="sonnet")
        self.assertIn("kilometre taşı bitti: M1 Ses", satir(k, "Sohbet"))

    def test_eklenen_satiri(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "fikir_yerlesti", fikir="F-0001", maddeler=["UI-AJN-3"])
        self.assertEqual(satir(devir.kart(self.ayar), "Eklenen"), "F-0001 → UI-AJN-3")

    def test_vekil_satiri(self) -> None:
        """MOT-BEY-14b: vekil kararı devir kartında Vekil satırında görünür; kişi cevabı sonraki ise düşer."""
        h = self.harita()
        m = h.madde("be-ses-2")
        kk = karar_yaz(self.ayar, "hangi yol?", "yol-a", "madde", m.id, "", "vekil")
        olay.yaz(self.ayar.durum_dizini, "vekil_karari", id=m.id, karar=kk.id)
        k = devir.kart(self.ayar, yaz=False)
        vekil_s = satir(k, "Vekil")
        self.assertIn("BE-SES-2", vekil_s)
        self.assertIn("yol-a", vekil_s)

    def test_vekil_satiri_kisinin_cevabi_gecer(self) -> None:
        """MOT-BEY-14b: kişi sonradan cevap verirse vekil kararı Vekil satırından düşer."""
        h = self.harita()
        m = h.madde("be-ses-2")
        kk = karar_yaz(self.ayar, "hangi yol?", "yol-a", "madde", m.id, "", "vekil")
        olay.yaz(self.ayar.durum_dizini, "vekil_karari", id=m.id, karar=kk.id)
        # Kişi daha sonra cevap verir
        kk2 = karar_yaz(self.ayar, "hangi yol?", "yol-b", "madde", m.id, "", "kisi")
        olay.yaz(self.ayar.durum_dizini, "cevap", id=m.id, karar=kk2.id)
        k = devir.kart(self.ayar, yaz=False)
        self.assertEqual(satir(k, "Vekil"), "", "kişi cevabı vekil kararını geçmeli")


class GercekOlaylarTesti(unittest.TestCase):
    """Kart motorun kendi haritasındaki gerçek Y1 olaylarından üretilir (§16 Y2 kabul)."""

    def test_kendi_haritasi(self) -> None:
        if not (KOK / "yol-haritasi" / "_durum" / "olaylar.jsonl").is_file():
            self.skipTest("kendi haritası yok")
        d = Path(tempfile.mkdtemp(prefix="yh-kendi-"))
        try:
            shutil.copy2(KOK / ".yolharitasi.toml", d / ".yolharitasi.toml")
            # Canlı kasa: koşu sırasında başka yh süreci yazabilir (MOT-CEK-7); kopya yarışa dayanıklı.
            kasa_kopyala(KOK / "yol-haritasi", d / "yol-haritasi")
            kayitlar = gunluk_birlestir(d / "yol-haritasi" / "_durum", atla="devir")
            bitenler = [x for x in kayitlar if x["olay"] == "bitti"]
            if not bitenler:
                # Taze iş ağacında günlüğü yalnız başka komutlar (ör. `yh hafiza gecis`) açmış olabilir: denenecek kart yok.
                self.skipTest("kendi haritasında 'bitti' kaydı yok")
            k = devir.kart(yukle(d), baglam=30, model="opus", yaz=False)
            son = bitenler[-1]["id"]
            self.assertIn(son, satir(k, "Biten").lower(), (son, satir(k, "Biten")))
            # Kanıt içeriği gerçek haritaya bağlı (test|commit|ölçüm|kişi|motor/… olabilir): sınıf değil, kart
            # kanıtı son 'bitti' kaydının kanıtının ilk 60 karakteri olmalı.
            kanit = str(bitenler[-1].get("kanit", ""))[:60]
            self.assertTrue(f"· kanıt {kanit}" in satir(k, "Biten"), (kanit, satir(k, "Biten")))
        finally:
            gecici_sil(d)


class BilinmeyenTesti(KasaTesti):
    """MOT-DVR-12a: adımların yazdığı bilinmeyenler kayda geçer, devir kartında ve onay turunda listelenir."""

    def test_kayit(self) -> None:
        cikti = "## Rapor\n- bilinmeyen: giriş noktası\nbilinmeyen:  sürümler \n- bilinmeyen: giriş noktası\n"
        zincir.kaydet(self.ayar, "MOT-BAS-10a", "g", cikti + "bilinmeyen bağımlılık: x\nbilinmeyen:\n")
        self.assertEqual(zincir.oku(self.ayar)["adimlar"]["MOT-BAS-10a"]["bilinmeyen"], ["giriş noktası", "sürümler"])
        zincir.kaydet(self.ayar, "MOT-BAS-10a", "onay turu K-0001", "cevap")
        self.assertEqual(len(zincir.bilinmeyenler(self.ayar)), 2, "cevap kaydı bilinmeyeni silmez")
        zincir.kaydet(self.ayar, "MOT-BAS-10a", "g", "temiz")
        self.assertNotIn("bilinmeyen", zincir.oku(self.ayar)["adimlar"]["MOT-BAS-10a"])
        self.assertEqual(zincir.bilinmeyenler(self.ayar), [])

    def test_devir_karti(self) -> None:
        self.assertEqual(satir(devir.kart(self.ayar, yaz=False), "Meçhul"), "")
        zincir.kaydet(self.ayar, "MOT-BAS-10b", "g", "bilinmeyen: c\nbilinmeyen: d")
        zincir.kaydet(self.ayar, "MOT-BAS-10a", "g", "bilinmeyen: a\nbilinmeyen: b")
        s = satir(devir.kart(self.ayar, yaz=False), "Meçhul")
        self.assertTrue(s.startswith("4 bilinmeyen: a; b; c (+1"), s)

    def test_taban_kosunca_duser(self) -> None:
        zincir.kaydet(self.ayar, "MOT-BAS-2b", "g", f"bilinmeyen: {zincir.TABAN_YOK}: x\nbilinmeyen: y")
        with mock.patch.object(taban, "oku", return_value={"sonuc": "gecti"}):
            self.assertEqual(zincir.bilinmeyenler(self.ayar), [("MOT-BAS-2b", "y")])

    def test_onay_turu_metni(self) -> None:
        konu = [("a", {"konu": "amac", "soru": "Amaç bu mu?"})]
        metin = onaytur._metin(konu, ["giriş noktası", "sürümler"])
        self.assertTrue(metin.endswith("Bilinmeyenler (cevap istemez): giriş noktası; sürümler"), metin)
        self.assertNotIn("Bilinmeyenler", onaytur._metin(konu))


if __name__ == "__main__":
    unittest.main()
