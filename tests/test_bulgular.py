"""Yarım projede mimari denetim: bulgular haritaya, büyük değişiklik tek turda kişiye (MOT-BAS-10d)."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import bilgi, bulgular, fikir, mimari, sira, suzgec, yapi
from yolharitasi.bicim import not_ayristir, not_yaz
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata

ALAN_NOTU = '---\ntur: alan\nkategori: "[[Backend-Çekirdek]]"\nkod: {kod}\nkaynak_tur: yarim\nyol: {yol}\n---\n# {yol}\n'


class BulgularTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str = "x = 1\n") -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def proje(self) -> None:
        """api ↔ cekirdek döngüsü, tanrı modül adayı, kökte dağınık kod (yapi büyük), README yok."""
        self.yaz("cekirdek/__init__.py", "")
        self.yaz("cekirdek/ortak.py", "X = 1\n" * 900)
        self.yaz("cekirdek/is.py", "from api import uc\nfrom cekirdek import ortak\n")
        self.yaz("api/__init__.py", "")
        self.yaz("api/uc.py", "from cekirdek import ortak\n")
        for i in range(4):
            self.yaz(f"arayuz/e{i}.py", "from cekirdek import ortak\nfrom api import uc\n")
        for i in range(5):
            self.yaz(f"modul{i}.py")

    def denetim_maddeleri(self) -> list:
        h = self.harita()
        return [m for m in h.maddeler.values() if str(m.deger("ice") or "").startswith("denetim:")]

    def karar(self) -> object:
        km = bulgular.karar_maddesi(self.harita(), "be-ses-2")
        self.assertIsNotNone(km)
        return km

    # --- ölçüt

    def test_olcut_alan_cekirdek_bayrak(self) -> None:
        self.yaz("motor/a.py")
        self.yaz("web/b.py")
        self.yaz("yol-haritasi/alanlar/Backend-Çekirdek/motor.md", ALAN_NOTU.format(kod="BE-MOT", yol="motor"))
        self.yaz("yol-haritasi/alanlar/Backend-Çekirdek/web.md", ALAN_NOTU.format(kod="BE-WEB", yol="web"))
        h = self.harita()
        olc = bulgular.Olcut.kur(self.ayar, h, "BE-SES")
        self.assertEqual(olc.alan("motor/a.py"), "BE-MOT")
        self.assertEqual(olc.alan("README.md"), "BE-SES", "dal notu olmayan yer: varsayılan alan")
        self.assertEqual(olc.neden(["motor/a.py"], ["motor/a.py:3"]), "", "tek alan, dosya: küçük")
        self.assertEqual(olc.neden(["motor/a.py", "web/b.py"], []), "2 alan: BE-MOT, BE-WEB")
        self.assertIn("motor", olc.cekirdek, "kod taşıyan klasör src karşılığı")
        self.assertEqual(olc.neden(["motor"], ["motor/"]), "kod çekirdeği klasörü: motor/", "klasörün kendisi")
        self.assertEqual(olc.neden(["test", "tests"], ["test/", "tests/"]), "", "test klasörü kod çekirdeği değil")
        self.assertEqual(olc.neden([], ["(README yok)"], "elle"), "elle", "denetimin bayrağı")

    def test_kart_onerisi(self) -> None:
        class Kart:
            durum = "kanitli"

            def secilen_yol(self) -> str:
                return "cevap: Kismen · kanıt: döngü · öneri: api   çekirdeğe\nbağımlı tek yön"

        self.assertEqual(bulgular._kart_onerisi(Kart()), ("kısmen", "api çekirdeğe bağımlı tek yön"))
        Kart.durum = "taslak"
        self.assertEqual(bulgular._kart_onerisi(Kart()), ("", ""), "kanıtsız kart öneri sayılmaz")
        self.assertEqual(bulgular._kart_onerisi(None), ("", ""))

    # --- uygula + tek soru

    def test_uygula_kucuk_madde_buyuk_kapi_tek_soru(self) -> None:
        self.proje()
        t = bulgular.taslak(self.ayar, "be-ses-2")
        tur = {x["baslik"]: (x["kaynak"], x["tur"]) for x in t}
        self.assertEqual(tur["Dallar arası döngü: api ↔ cekirdek"], ("mimari", "büyük"))
        self.assertEqual(tur["Tanrı modül adayı: cekirdek/ortak.py"], ("mimari", "küçük"))
        self.assertEqual(tur["README yok"], ("yapi", "küçük"))
        self.assertEqual(next(v for k, v in tur.items() if k.startswith("Kod kökte dağınık")), ("yapi", "büyük"))
        self.assertFalse(any(x["var"] for x in t))

        r = bulgular.uygula(self.ayar, "be-ses-2")
        buyuk = {x["baslik"] for x in t if x["tur"] == "büyük"}
        self.assertEqual(r["buyuk"], len(buyuk))
        self.assertEqual(r["madde"], sum(1 for x in t if x["tur"] == "küçük"))
        h = self.harita()
        yeni = [m for m in self.denetim_maddeleri() if not str(m.deger("ice")).startswith(bulgular.KARAR_ON)]
        self.assertEqual(len(yeni), len(t))
        self.assertTrue(all(m.deger("bulundu") == "be-ses-2" for m in yeni))
        for m in yeni:
            if m.baslik in buyuk or m.baslik.startswith("Kod kökte dağınık"):
                self.assertEqual(m.deger("kisi"), "karar", m.baslik)
                self.assertEqual(sira.kapi(h, m), "kapı: kişi (karar)", "büyük onaysız sıraya girmez")
                self.assertIn("büyük: ", m.deger("not"))
            else:
                self.assertIsNone(m.deger("kisi"), m.baslik)
        dongu = next(m for m in yeni if m.baslik.startswith("Dallar arası döngü"))
        self.assertIn("kod çekirdeği klasörü: api/, cekirdek/", dongu.deger("not"))
        # tek soru: tek karar maddesi, bütün büyükler soruda
        km = self.karar()
        self.assertEqual(km.kutu, "?")
        self.assertEqual(km.deger("kisi"), "karar", "karar maddesi sürücüye iş olmaz")
        soru = km.deger("soru")
        for m in bulgular.bekleyen(h, "be-ses-2"):
            self.assertIn(m.kod, soru)
        self.assertEqual(km.alanlar.get("secenek"), bulgular.SECENEKLER)
        self.assertIn("soru kişiye", r["soru"])
        self.assertEqual(sum(1 for m in h.maddeler.values() if m.kutu == "?" and m.deger("bulundu") == "be-ses-2"), 1)
        self.assertEqual([s for s in dogrula(self.ayar) if s.seviye == "hata"], [])
        # yeniden: hiçbir şey eklenmez, ikinci soru açılmaz
        r2 = bulgular.uygula(self.ayar, "be-ses-2")
        self.assertEqual((r2["madde"], r2["buyuk"], r2["var"]), (0, 0, len(t)))
        self.assertIn("zaten kişide", r2["soru"])
        self.assertEqual(len(self.denetim_maddeleri()), len(t) + 1)
        self.assertTrue(all(x["var"] for x in bulgular.taslak(self.ayar, "be-ses-2")))

    def test_onay_hepsi_kapi_acilir(self) -> None:
        self.proje()
        bulgular.uygula(self.ayar, "be-ses-2")
        km = self.karar()
        with self.assertRaises(YhHata) as b:
            bulgular.onay(self.ayar, "be-ses-2")
        self.assertIn("cevabı bekliyor", str(b.exception))
        liste = bulgular.bekleyen(self.harita(), "be-ses-2")
        suzgec.cevap(self.ayar, km.id, "Hepsi")
        cikti = bulgular.onay(self.ayar, "be-ses-2")
        self.assertIn(f"{len(liste)} onay", cikti)
        h = self.harita()
        for m in liste:
            mm = h.madde(m.id)
            self.assertTrue(sira.onayli(mm))
            self.assertNotEqual(sira.kapi(h, mm), "kapı: kişi (karar)")
        self.assertEqual(h.madde(km.id).kutu, "x")
        self.assertEqual(bulgular.bekleyen(h, "be-ses-2"), [])
        self.assertIsNone(bulgular.karar_maddesi(h, "be-ses-2"))
        self.assertEqual([s for s in dogrula(self.ayar) if s.seviye == "hata"], [])

    def test_onay_kodla_secim_ve_hicbiri(self) -> None:
        self.proje()
        bulgular.uygula(self.ayar, "be-ses-2")
        liste = bulgular.bekleyen(self.harita(), "be-ses-2")
        self.assertGreaterEqual(len(liste), 2)
        secilen, oteki = liste[0], liste[1:]
        suzgec.cevap(self.ayar, self.karar().id, f"yalnız {secilen.kod.lower()} şimdi")
        bulgular.onay(self.ayar, "be-ses-2")
        h = self.harita()
        self.assertTrue(sira.onayli(h.madde(secilen.id)))
        for m in oteki:
            self.assertEqual(h.madde(m.id).kutu, "-", "seçilmeyen iptal")
        self.assertIn("sıraya girmedi", h.madde(oteki[0].id).deger("iptal"))

    def test_onay_hicbiri_anlasilmayan_ve_liste_degisti(self) -> None:
        self.proje()
        bulgular.uygula(self.ayar, "be-ses-2")
        km = self.karar()
        suzgec.cevap(self.ayar, km.id, "belki sonra")
        with self.assertRaises(YhHata) as b:
            bulgular.onay(self.ayar, "be-ses-2")
        self.assertIn("anlaşılmadı", str(b.exception))
        # liste soruldan sonra değişti: yeni büyük bulgu (mimari öneri kartı kanıtlı oldu)
        bilgi.karar_yaz(self.ayar, "Proje ne için?", "Sesle bilgisayar kullanımı", "proje", "", "amac", "kisi")
        k = mimari.fikir_ac(self.ayar, mimari.ozet(self.ayar))
        n = not_ayristir(k.yol)
        i = n.satirlar.index("## Seçilen yol") + 1
        n.satirlar[i:i] = ["", "cevap: değil · kanıt: döngü · öneri: katmanlı yapı, api yalnız çekirdeği çağırır"]
        not_yaz(k.yol, n.satirlar)
        fikir._durum_yaz(fikir.kart_oku(k.yol), "kanitli")
        r = bulgular.uygula(self.ayar, "be-ses-2")
        self.assertEqual(r["buyuk"], 1, "mimari öneri büyük")
        oneri = next(m for m in self.denetim_maddeleri() if m.baslik.startswith("Mimari öneri"))
        self.assertEqual(oneri.deger("kisi"), "karar")
        self.assertIn("amaca değil uygun", oneri.deger("not"))
        self.assertIn("uygulanmayı bekliyor", r["soru"], "cevaplanmış ama uygulanmamış soru varken yeni soru açılmaz")
        with self.assertRaises(YhHata) as b:
            bulgular.onay(self.ayar, "be-ses-2")
        self.assertIn("değişti", str(b.exception))
        # yeniden sor: aynı karar maddesi, yeni imza; hiçbiri → hepsi iptal
        bulgular.sor(self.ayar, "be-ses-2", "hiçbiri")
        km2 = self.karar()
        self.assertEqual(km2.id, km.id)
        self.assertEqual(km2.deger("oneri"), "hiçbiri")
        self.assertEqual(km2.alanlar.get("secenek"), ["hiçbiri", "hepsi", "yalnız şu kodlar: …"], "öneri önde; çoğalmaz")
        self.assertIsNone(km2.deger("karar"), "eski cevap silinir")
        self.assertIn(oneri.kod, km2.deger("soru"))
        suzgec.cevap(self.ayar, km2.id, "Hiçbiri")
        cikti = bulgular.onay(self.ayar, "be-ses-2")
        self.assertIn("0 onay", cikti)
        self.assertTrue(all(m.kutu == "-" for m in self.denetim_maddeleri() if m.deger("kisi") == "karar" and m.id != km.id))

    def test_modul_dongusu_bulgu_olur(self) -> None:
        """MOT-DVR-29: aynı daldaki dosya döngüsü küçük iş adayı; ikinci uygulamada yinelenmez."""
        self.yaz("README.md", "# x\n")
        self.yaz("paket/__init__.py", "")
        self.yaz("paket/a.py", "from paket import b\n")
        self.yaz("paket/b.py", "from paket import a\n")
        ad = "Modül döngüsü: paket/a.py → paket/b.py → paket/a.py"
        b = next(x for x in bulgular.mimari_bulgulari(self.ayar) if x.baslik == ad)
        self.assertEqual(b.dosyalar, ["paket/a.py", "paket/b.py"])
        self.assertIn("içe aktarma: paket/a.py:1", b.oneri)
        t = next(x for x in bulgular.taslak(self.ayar, "be-ses-2") if x["baslik"] == ad)
        self.assertEqual((t["kaynak"], t["tur"], t["var"]), ("mimari", "küçük", False))
        bulgular.uygula(self.ayar, "be-ses-2")
        bulgular.uygula(self.ayar, "be-ses-2")
        m = [x for x in self.denetim_maddeleri() if x.baslik == ad]
        self.assertEqual(len(m), 1)
        self.assertIsNone(m[0].deger("kisi"))
        self.assertIn("paket/a.py:1", m[0].deger("not"))

    def test_yapi_ve_backend_uygula_ortak_olcut(self) -> None:
        """Tek başına `yh yarim yapi --uygula` da aynı ölçütü kullanır (iki alana dokunan küçük bulgu büyür)."""
        self.yaz("test/test_a.py", "def test_a():\n    pass\n")
        self.yaz("tests/test_b.py", "def test_b():\n    pass\n")
        self.yaz("README.md", "# x\n")
        self.yaz("yol-haritasi/alanlar/Backend-Çekirdek/test.md", ALAN_NOTU.format(kod="BE-TST", yol="test"))
        self.yaz("yol-haritasi/alanlar/Backend-Çekirdek/tests.md", ALAN_NOTU.format(kod="BE-TSS", yol="tests"))
        r = yapi.uygula(self.ayar, yapi.denetle(self.ayar), "be-ses-2")
        iki = next(m for m in self.denetim_maddeleri() if "Aynı işe iki klasör" in m.baslik)
        self.assertEqual(iki.deger("kisi"), "karar")
        self.assertIn("2 alan: BE-TSS, BE-TST", iki.deger("not"))
        self.assertGreaterEqual(r["buyuk"], 1)

    def test_backend_iki_alana_dokunan_buyuk_sorun_kapisiz(self) -> None:
        """Ters katman (veri → giriş) iki dal alanına dokunur: büyük; SQL f-dizesi sorun olarak kalır (engel + P0)."""
        self.yaz("requirements.txt", "flask>=3\nsqlalchemy\n")
        self.yaz("README.md", "# x\n")
        self.yaz("routes/__init__.py", "")
        self.yaz(
            "routes/users.py",
            "from models.user import User\nfrom flask import Flask\napp = Flask(__name__)\n\n"
            "@app.get('/users/<int:uid>')\ndef al(uid):\n"
            '    q = f"SELECT * FROM users WHERE id = {uid}"\n    return q\n',
        )
        self.yaz("models/__init__.py", "")
        self.yaz("models/user.py", "from routes.users import app\n\nclass User:\n    pass\n")
        self.yaz("yol-haritasi/alanlar/Backend-Çekirdek/routes.md", ALAN_NOTU.format(kod="BE-ROT", yol="routes"))
        self.yaz("yol-haritasi/alanlar/Backend-Çekirdek/models.md", ALAN_NOTU.format(kod="BE-MOD", yol="models"))
        t = {x["baslik"]: x for x in bulgular.taslak(self.ayar, "be-ses-2")}
        ters = next(x for k, x in t.items() if k.startswith("Veri katmanı giriş katmanını"))
        self.assertEqual((ters["kaynak"], ters["tur"], ters["neden"]), ("backend", "büyük", "2 alan: BE-MOD, BE-ROT"))
        self.assertEqual(next(x for k, x in t.items() if k.startswith("SQL sorgusu"))["tur"], "sorun")
        r = bulgular.uygula(self.ayar, "be-ses-2")
        self.assertGreaterEqual(r["sorun"], 1)
        m = next(m for m in self.denetim_maddeleri() if m.baslik.startswith("Veri katmanı giriş katmanını"))
        self.assertEqual((m.deger("kisi"), m.alan.kod), ("karar", "BE-MOD"))
        self.assertEqual(m.deger("dosyalar"), "models/user.py, routes/users.py")
        sql = next(m for m in self.denetim_maddeleri() if "SQL sorgusu" in m.baslik)
        self.assertIsNone(sql.deger("kisi"), "sorunun çözümü kişi kapısına girmez")
        self.assertIn(m.kod, self.karar().deger("soru"))

    def test_cli(self) -> None:
        self.proje()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(main(["--kok", str(self.kok), "yarim", "bulgular", "--dugum", "be-ses-2"]), 0)
        self.assertIn("bulgular haritaya (MOT-BAS-10d)", cikti.getvalue())
        self.assertIn("[büyük] (mimari) Dallar arası döngü", cikti.getvalue())
        self.assertEqual(self.denetim_maddeleri(), [], "--uygula olmadan yazmaz")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = main(["--kok", str(self.kok), "yarim", "bulgular", "--uygula", "--dugum", "be-ses-2", "--oneri", "hepsi"])
        self.assertEqual(kod, 0)
        self.assertIn("Yazıldı:", cikti.getvalue())
        self.assertIn("tek soru kişiye", cikti.getvalue())
        self.assertEqual(self.karar().deger("oneri"), "hepsi")
        with self.assertRaises(YhHata):
            bulgular.calistir(self.ayar, None, None, True, False, False, "")


if __name__ == "__main__":
    import unittest

    unittest.main()
