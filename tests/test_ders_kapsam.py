"""Ders kapsamı (MOT-VRM-7a, K-0178, R-15): proje / süreç / genel-aday; otomatik terfi yok."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import bilgi, kalip, katman, olay
from yolharitasi.hata import YhHata


class DersKapsamTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(
            yol.read_text(encoding="utf-8") + '\n[baglayicilar]\nhafiza = "hafiza"\nbeyin = "beyin"\n',
            encoding="utf-8",
            newline="\n",
        )
        self.hafiza = self.kok / "hafiza"
        self.hafiza.mkdir()
        self.beyin = self.kok / "beyin"
        self.beyin.mkdir()
        (self.beyin / "genel kural.md").write_text("# Genel kural\n\nmotor/x.py #mesh\n", encoding="utf-8", newline="\n")

    def ders(self, ad: str, ust: str = "", tarih: str = "2026-11-01") -> Path:
        on = f"---\n{ust}\n---\n" if ust else ""
        p = self.hafiza / f"{ad}.md"
        govde = f"# {ad}\n\n- Tarih: {tarih}\n\n## Belirti\nb\n\n## Sebep\ns\n\n## Çözüm\nç\n"
        p.write_text(on + govde, encoding="utf-8", newline="\n")
        return p

    def karar(self, kid: str, kaynak: str) -> None:
        d = bilgi.klasor(self.ayar, "karar")
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{kid} Ders genel olsun mu.md").write_text(
            f"---\ntur: karar\nid: {kid}\nkapsam: proje\nkaynak: {kaynak}\ntarih: 2026-11-30\nkonu: ders\n---\n"
            f"# {kid} Ders genel olsun mu\n\n- Soru: genel mi?\n- Cevap: evet\n",
            encoding="utf-8",
            newline="\n",
        )

    def beyin_durumu(self) -> dict[str, bytes]:
        return {str(p): p.read_bytes() for p in self.beyin.rglob("*")}

    def test_etiketsiz_eski_ders_belirsiz_kaybolmaz_ayri_raporlanir(self) -> None:
        eski = self.ders("Eski ders")
        icerik = eski.read_bytes()
        self.ders("Süreç dersi", "etiket: surec")
        self.ders("Proje dersi", "kapsam: proje")
        self.ders("Aday ders", "kapsam: genel-aday")
        self.ders("Garip ders", "kapsam: uydurma")
        r = kalip.kapsam_raporu(self.ayar)
        self.assertEqual(r["belirsiz"], ["Eski ders", "Garip ders"])
        self.assertEqual(r["dersler"]["süreç"], ["Süreç dersi"])
        self.assertEqual(r["dersler"]["proje"], ["Proje dersi"])
        self.assertEqual(r["onay_bekleyen"], ["Aday ders"])
        self.assertEqual(sum(r["sayilar"].values()), 5, "hiçbir ders düşmez")
        self.assertEqual(eski.read_bytes(), icerik, "rapor eski derse yazmaz (kanıtsız yeniden sınıflama yok)")
        metin = "\n".join(kalip.kapsam_metni(r))
        self.assertIn("belirsiz 2", metin)
        self.assertIn("belirsiz (etiketsiz eski ders", metin)
        self.assertIn("onay bekliyor: Aday ders → yh sor --kisiye", metin)

    def test_taslak_ders_surec_kapsamli_acilir(self) -> None:
        ad = kalip._taslak_yaz(self.ayar, "ret|kanıt yok", {"sayi": 3, "ilk": "a", "son": "b", "maddeler": ["x-1"]})
        assert ad is not None
        ust = kalip.ust_bilgi((self.hafiza / f"{ad}.md").read_text(encoding="utf-8"))
        self.assertEqual(ust["kapsam"], "süreç")
        self.assertEqual(kalip.kapsam_ust(ust), "süreç")

    def test_surec_dersleri_kapsam_ve_eski_etiket(self) -> None:
        self.ders("Yeni süreç", "kapsam: süreç")
        self.ders("Eski süreç", "etiket: surec")
        self.ders("Taslak süreç", "taslak: evet\nkapsam: süreç")
        self.ders("Proje", "kapsam: proje")
        self.assertEqual(sorted(kalip.surec_dersleri(self.ayar, sinir=5)), ["Eski süreç", "Yeni süreç"])

    def test_otomatik_terfi_yok_onaysiz_genel_aday_sayilir(self) -> None:
        self.ders("Elle genel", "kapsam: genel")
        self.ders("Sahte onay", "kapsam: genel\nonay: K-0900")
        self.karar("K-0900", "on-cevap")
        r = kalip.kapsam_raporu(self.ayar)
        self.assertEqual(r["dersler"]["genel"], [])
        self.assertEqual(r["onay_bekleyen"], ["Elle genel", "Sahte onay"])
        self.assertTrue(any("Sahte onay" in u for u in r["uyarilar"]))

    def test_genel_yalniz_kisi_karariyla(self) -> None:
        self.ders("Aday", "kapsam: genel-aday")
        self.ders("Proje", "kapsam: proje")
        with self.assertRaises(YhHata):
            kalip.kapsam_ata(self.ayar, "Aday", "genel", "kişi istedi")  # karar yok
        self.karar("K-0901", "on-cevap")
        with self.assertRaises(YhHata):
            kalip.kapsam_ata(self.ayar, "Aday", "genel", "kişi istedi", karar="K-0901")  # kişi kararı değil
        self.karar("K-0902", "kisi")
        with self.assertRaises(YhHata):
            kalip.kapsam_ata(self.ayar, "Proje", "genel", "x", karar="K-0902")  # genel-aday değil
        once = self.beyin_durumu()
        self.assertEqual(kalip.kapsam_ata(self.ayar, "Aday", "genel", "kişi onayladı", karar="k-0902"), "genel")
        self.assertEqual(self.beyin_durumu(), once, "BEYİN'e yazım yok")
        r = kalip.kapsam_raporu(self.ayar)
        self.assertEqual(r["dersler"]["genel"], ["Aday"])
        self.assertEqual(kalip.ust_bilgi((self.hafiza / "Aday.md").read_text(encoding="utf-8"))["onay"], "K-0902")

    def test_ekosistem_ve_makine_kapsami_genele_kendiliginden_donmez(self) -> None:
        self.ders("Eko dersi", "kapsam: ekosistem")
        self.ders("Makine dersi", "kapsam: Makine")
        self.karar("K-0903", "kisi")
        once = self.beyin_durumu()
        r = kalip.kapsam_raporu(self.ayar)
        self.assertEqual((r["dersler"]["ekosistem"], r["dersler"]["makine"]), (["Eko dersi"], ["Makine dersi"]))
        self.assertEqual((r["belirsiz"], r["onay_bekleyen"], r["dersler"]["genel"]), ([], [], []))
        self.assertIn("ekosistem 1 · makine 1", kalip.kapsam_metni(r)[0])
        for ad in ("Eko dersi", "Makine dersi"):
            with self.assertRaises(YhHata):
                kalip.kapsam_ata(self.ayar, ad, "genel", "x", karar="K-0903")  # önce genel-aday
        self.ders("Eski ders")
        self.assertEqual(kalip.kapsam_ata(self.ayar, "Eski ders", "makine", "yalnız bu makinede"), "makine")
        self.assertEqual(kalip.kapsam_ata(self.ayar, "Eski ders", "ekosistem", "ortak araçta çıktı"), "ekosistem")
        self.assertEqual(self.beyin_durumu(), once, "BEYİN'e yazım yok")

    def test_kapsam_ata_kimlik_ve_gecmis_korunur(self) -> None:
        p = self.ders("Eski ders")
        govde = p.read_text(encoding="utf-8")
        with self.assertRaises(YhHata):
            kalip.kapsam_ata(self.ayar, "Eski ders", "proje", "  ")  # gerekçesiz sınıflama yok
        with self.assertRaises(YhHata):
            kalip.kapsam_ata(self.ayar, "Eski ders", "belirsiz", "x")
        with self.assertRaises(YhHata):
            kalip.kapsam_ata(self.ayar, "Yok", "proje", "x")
        self.assertEqual(kalip.kapsam_ata(self.ayar, "Eski ders", "proje", "yalnız bu projede geçer"), "proje")
        self.assertEqual(kalip.kapsam_ata(self.ayar, "Eski ders", "genel-aday", "başka projede de çıktı"), "genel-aday")
        self.assertTrue(p.is_file(), "dosya adı (kimlik) aynı")
        yeni = p.read_text(encoding="utf-8")
        self.assertTrue(yeni.endswith(govde), "başlık ve gövde birebir korunur")
        ust = kalip.ust_bilgi(yeni)
        self.assertEqual(ust["kapsam"], "genel-aday")
        self.assertIn("belirsiz>proje", ust["kapsam_gecmisi"])
        self.assertIn("proje>genel-aday", ust["kapsam_gecmisi"])
        olaylar = [k for k in olay.oku(self.ayar.durum_dizini) if k["olay"] == kalip.KAPSAM_OLAY]
        self.assertEqual([(k["eski"], k["yeni"]) for k in olaylar], [("belirsiz", "proje"), ("proje", "genel-aday")])
        # var olan ön bilgi alanları korunur
        q = self.ders("Taslaklı", "taslak: evet\netiket: surec\nkalip: ret|x")
        kalip.kapsam_ata(self.ayar, "Taslaklı", "proje", "dosyaya bağlı çıktı")
        ust = kalip.ust_bilgi(q.read_text(encoding="utf-8"))
        self.assertEqual((ust["taslak"], ust["etiket"], ust["kalip"], ust["kapsam"]), ("evet", "surec", "ret|x", "proje"))

    def test_eskime_onerisi(self) -> None:
        bugun = date.today()
        once = (bugun - timedelta(days=400)).isoformat()
        self.ders("Eski", "kapsam: proje", tarih=once)
        self.ders("Eski ama anıldı", "kapsam: proje", tarih=once)
        self.ders("Yeni", "kapsam: proje", tarih=(bugun - timedelta(days=30)).isoformat())
        self.ders("Eski taslak", "taslak: evet", tarih=once)
        (self.hafiza / "Tarihsiz.md").write_text("# Tarihsiz\n", encoding="utf-8", newline="\n")
        olay.yaz(self.ayar.durum_dizini, "ders_doldu", ders="Eski ama anıldı")
        icerik = (self.hafiza / "Eski.md").read_bytes()
        o = kalip.eskime_onerileri(self.ayar, bugun=bugun, gun=180)
        self.assertEqual([a for a, _ in o], ["Eski"])
        self.assertIn("400 gündür anılmadı", o[0][1])
        self.assertEqual((self.hafiza / "Eski.md").read_bytes(), icerik, "öneri yalnız öneri, ders değişmez")
        self.assertEqual(kalip.eskime_onerileri(self.ayar, bugun=bugun - timedelta(days=300), gun=180), [])

    def test_katman_kapsamlari(self) -> None:
        self.ders("Eski ders")
        self.ders("Proje dersi", "kapsam: proje\nmotor/x.py")
        k = katman.ders_kapsamlari(self.ayar)
        ada = {Path(g).stem: v for g, v in k.items()}
        self.assertEqual(ada, {"genel kural": "genel", "Eski ders": "belirsiz", "Proje dersi": "proje"})
        # eski önbellek (kapsam alanı yok) yeniden okunur
        on = katman.onbellek_dizini(self.ayar) / "ders-baglari.json"
        veri = katman._oku_json(on)
        for v in veri["notlar"].values():
            v.pop("kapsam")
        katman._yaz_json(on, veri)
        self.assertEqual({Path(g).stem: v for g, v in katman.ders_kapsamlari(self.ayar).items()}, ada)
