"""MOT-VRM-7b (R-20): proje veri klasörü kimliği çakışmaz; eski `<kod>` klasörü okunur; taşıma eşleme + onayla, silme yok."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti, kur
from yolharitasi import dosya
from yolharitasi.ayar import Ayar, yukle
from yolharitasi.hata import YhHata


class DosyaKimlikTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = self._gecici / "ev"
        self.ev.mkdir()
        yama = mock.patch("pathlib.Path.home", return_value=self.ev)  # kişinin gerçek ~ dizini okunmaz / yazılmaz
        yama.start()
        self.addCleanup(yama.stop)
        self.ikiz = kur(self._gecici / "başka yer" / "proje kökü")  # aynı ayar, aynı kod, başka yol
        self.veri = self.ev / ".yolharitasi" / "veri"

    def ikiz_ayar(self) -> Ayar:
        return yukle(self.ikiz)

    def kaynak(self, ad: str = "rapor.txt", metin: str = "x") -> Path:
        p = self._gecici / ad
        p.write_text(metin, encoding="utf-8")
        return p

    def test_ayni_kodlu_iki_proje_ayri_klasor_ve_katalog(self) -> None:
        a, b = self.ayar, self.ikiz_ayar()
        self.assertEqual(a.kod, b.kod)
        ka, kb = dosya.proje_kimligi(a), dosya.proje_kimligi(b)
        self.assertNotEqual(ka, kb, "yol farklı: kimlik farklı")
        self.assertTrue(ka.startswith(a.kod.lower() + "-"), ka)
        self.assertEqual(ka, dosya.proje_kimligi(self.ayar), "aynı yol + ayar: kimlik kararlı")
        self.assertEqual(dosya.veri_koku(a), self.veri / ka)
        self.assertNotEqual(dosya.veri_koku(a), dosya.veri_koku(b))
        ma, mb = dosya.motor(a), dosya.motor(b)
        ya = ma.yayinla(self.kaynak(), "BE-SES-2", "rapor")
        mb.yayinla(self.kaynak("b.txt"), "BE-SES-9", "rapor")
        self.assertTrue(ya.is_relative_to(self.veri / ka))
        self.assertEqual([r["gorev"] for r in ma.ara("BE-SES")], ["BE-SES-2"], "öteki projenin kaydı görünmez")
        self.assertEqual([r["gorev"] for r in mb.ara("BE-SES")], ["BE-SES-9"])
        self.assertNotEqual(ma.yer("gecici", "F-0001"), mb.yer("gecici", "F-0001"))
        isaret = json.loads((self.veri / ka / dosya.ISARET).read_text(encoding="utf-8"))
        self.assertEqual((isaret["kimlik"], isaret["kok"]), (ka, str(a.kok)))

    def test_kimlik_ayardaki_kod_ile_degisir(self) -> None:
        once = dosya.proje_kimligi(self.ayar)
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8").replace(f'kod = "{self.ayar.kod}"', 'kod = "BAŞKA"'), encoding="utf-8")
        self.assertEqual(self.ayar.kod, "BAŞKA")
        self.assertNotEqual(dosya.proje_kimligi(self.ayar), once)

    def test_acik_kimlik_ayardan(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[dosya]\nkimlik = "kask-ana"\n', encoding="utf-8")
        self.assertEqual(dosya.veri_koku(self.ayar), self.veri / "kask-ana")
        t.write_text(t.read_text(encoding="utf-8").replace("kask-ana", "../kaçak"), encoding="utf-8")
        with self.assertRaises(YhHata):
            dosya.proje_kimligi(self.ayar)

    def eski_kur(self) -> tuple[Path, Path]:
        """Kimlikten önceki düzen: `veri/<kod>` altında indirme + gecici + katalog."""
        eski = self.veri / self.ayar.kod
        indir = eski / "10-projeler" / self.ayar.kod.lower() / "indirilen" / "BE-HAT-5"
        indir.mkdir(parents=True)
        (indir / "model.bin").write_bytes(b"m")
        (eski / "80-gecici" / "F-0001").mkdir(parents=True)
        cikti = eski / "20-ciktilar" / "rapor" / self.ayar.kod.lower() / "eski_v001.txt"
        cikti.parent.mkdir(parents=True)
        cikti.write_text("e", encoding="utf-8")
        db = sqlite3.connect(eski / dosya.KATALOG)
        db.execute("CREATE TABLE dosya (yol TEXT PRIMARY KEY, gorev TEXT, tur TEXT, katman TEXT, sha256 TEXT, zaman TEXT)")
        db.execute("INSERT INTO dosya VALUES (?,?,?,?,?,?)", (str(cikti), "BE-SES-1", "rapor", "cikti", "s", "2026-01-01"))
        db.commit()
        db.close()
        return eski, indir

    def test_eski_kod_klasoru_okunur_yazilmaz(self) -> None:
        eski, indir = self.eski_kur()
        katalog_once = (eski / dosya.KATALOG).read_bytes()
        m = dosya.motor(self.ayar)
        yeni = dosya.veri_koku(self.ayar)
        self.assertEqual(m.yer("indirme", "BE-HAT-5"), indir, "eski indirme yerinde bulunur")
        self.assertEqual(m.yer("gecici", "F-0001"), eski / "80-gecici" / "F-0001")
        self.assertTrue(m.yer("gecici", "F-0002").is_relative_to(yeni), "yeni iş yeni yere")
        self.assertTrue(m.yer("cikti", "BE-SES-1", "rapor").is_relative_to(yeni), "yayın hep yeni yere")
        cikti = eski / "20-ciktilar" / "rapor" / self.ayar.kod.lower() / "eski_v001.txt"
        self.assertEqual(m.ara("BE-SES-1"), [{"yol": str(cikti), "gorev": "BE-SES-1", "tur": "rapor", "eski": True}])
        m.yayinla(self.kaynak(), "BE-SES-1", "rapor")
        sonuc = m.ara("BE-SES-1")
        self.assertEqual([bool(r.get("eski")) for r in sonuc], [False, True], "yeni kayıt önce, eski kayıt da görünür")
        self.assertEqual((eski / dosya.KATALOG).read_bytes(), katalog_once, "eski katalog değişmez")
        self.assertFalse((eski / dosya.ISARET).exists(), "eski klasöre işaret yazılmaz")

    def test_eski_klasor_baska_kimligin_ise_okunmaz(self) -> None:
        eski, _ = self.eski_kur()
        (eski / dosya.ISARET).write_text(json.dumps({"kimlik": "baska-0000"}), encoding="utf-8")
        self.assertIsNone(dosya.eski_veri_koku(self.ayar))
        self.assertEqual(dosya.motor(self.ayar).ara("BE-SES-1"), [])

    def test_tasima_esleme_tablosu_onay_ve_silme_yok(self) -> None:
        eski, indir = self.eski_kur()
        yeni = dosya.veri_koku(self.ayar)
        tablo = dosya.eslesme_tablosu(self.ayar)
        self.assertEqual(len(tablo), 1)
        self.assertEqual((tablo[0]["eski"], tablo[0]["yeni"], tablo[0]["dosya"]), (str(eski), str(yeni), 2))
        self.assertFalse(yeni.exists(), "tablo yalnız okur")
        with self.assertRaisesRegex(YhHata, "kişiye sorulur"):
            dosya.tasi(self.ayar)
        self.assertFalse(yeni.exists())
        hedef = yeni / indir.relative_to(eski) / "model.bin"
        hedef.parent.mkdir(parents=True)
        hedef.write_bytes(b"yeni")
        sonuc = dosya.tasi(self.ayar, onay=True)
        self.assertEqual(sonuc[0]["kopyalanan"], 1, "çakışan dosyanın üstüne yazılmaz")
        self.assertEqual(hedef.read_bytes(), b"yeni")
        self.assertTrue((indir / "model.bin").is_file(), "eski silinmez")
        self.assertTrue((eski / dosya.KATALOG).is_file())
        self.assertFalse((yeni / dosya.KATALOG).exists(), "eski katalog kopyalanmaz, yerinde okunur")

    def test_yolu_degismis_proje_tabloda(self) -> None:
        eski_kimlik = self.veri / "ör-eskiyol"
        (eski_kimlik / "80-gecici" / "F-0003").mkdir(parents=True)
        (eski_kimlik / "80-gecici" / "F-0003" / "not.txt").write_text("n", encoding="utf-8")
        a = self.ayar
        bilgi = {"kimlik": "ör-eskiyol", "kok": "C:/eski/yer", "kod": a.kod, "ad": a.ad}
        (eski_kimlik / dosya.ISARET).write_text(json.dumps(bilgi), encoding="utf-8")
        tablo = dosya.eslesme_tablosu(a)
        self.assertEqual([(t["eski"], t["dosya"]) for t in tablo], [(str(eski_kimlik), 1)])
        self.assertIn("C:/eski/yer", tablo[0]["neden"])
        self.assertEqual(dosya.eslesme_tablosu(self.ikiz_ayar())[0]["eski"], str(eski_kimlik), "ikiz de görür; karar kişinin")

    def test_ortak_kokte_kod_klasoru_sahiplenilir(self) -> None:
        ortak = self._gecici / "ortak"
        for k in (self.kok, self.ikiz):
            t = k / ".yolharitasi.toml"
            t.write_text(t.read_text(encoding="utf-8") + f'\n[dosya]\nkok = "{ortak.as_posix()}"\n', encoding="utf-8")
        ma = dosya.motor(self.ayar)
        ilk = ma.yer("is", "BE-SES-2")
        self.assertEqual(ilk, ortak / "10-projeler" / self.ayar.kod.lower() / "is" / "claude" / "BE-SES-2", "eski düzen korunur")
        mb = dosya.motor(self.ikiz_ayar())
        ikinci = mb.yer("is", "BE-SES-2")
        self.assertEqual(ikinci, ortak / "10-projeler" / dosya.proje_kimligi(self.ikiz_ayar()) / "is" / "claude" / "BE-SES-2")
        self.assertEqual(dosya.motor(self.ayar).yer("is", "BE-SES-2"), ilk, "sahip kendi klasöründe kalır")
        self.assertIsNone(dosya.eski_veri_koku(self.ayar), "açık kökte eski klasör yok")
