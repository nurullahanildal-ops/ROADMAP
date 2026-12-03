from __future__ import annotations

import unittest
from pathlib import Path
from typing import Any

from tests.ornek import KasaTesti
from yolharitasi import bilgi, dosya, fikir, olay
from yolharitasi.hata import YhHata

GERCEK = {"octo/kart": "MIT", "acme/durum-ui": "Apache-2.0", "acme/canli": "MIT"}


def sahte_github(depo: str) -> dict[str, Any] | None:
    if depo == "ag/hatasi":
        return None
    if depo in GERCEK:
        return {"var": True, "yildiz": 100, "lisans": GERCEK[depo], "guncelleme": "2026-10-01"}
    return {"var": False}


def kart_doldur(yol: Path, depolar: list[str], yol_secimi: str = "kullan octo/kart", gerekce: str = "") -> None:
    t = yol.read_text(encoding="utf-8")
    t = t.replace("## Amaç\n\n", "## Amaç\n\nAjan kartlarında canlı durum görünsün.\n")
    t = t.replace("## Kabul\n\n", "## Kabul\n\n12 kartın 12'sinde durum.\n")
    t = t.replace("## Boyut gerekçesi\n\n", "## Boyut gerekçesi\n\nTek kategori, bağımlılık yok.\n")
    t = t.replace("## İç tarama\n\n", "## İç tarama\n\nUI-AJN-1 (kartlar var).\n")
    t = t.replace("|---|---|---|---|---|---|---|---|\n", "|---|---|---|---|---|---|---|---|\n" + "\n".join(depolar) + "\n")
    t = t.replace("## Sorgular\n\n", "## Sorgular\n\nagent status card\n")
    t = t.replace("## Seçilen yol\n\n", f"## Seçilen yol\n\n{yol_secimi}\n")
    if gerekce:
        t = t.replace("## Neden hazırı değil\n\n", f"## Neden hazırı değil\n\n{gerekce}\n")
    t = t.replace("## Lisans\n\n", "## Lisans\n\nMIT, uyumlu.\n")
    t = t.replace(
        "## Yapı taslağı\n\n", "## Yapı taslağı\n\nalan: UI-AJN\n- 4 Kartta canlı durum\n  - 4a Durum rengi\n  - 4b Durum metni\n"
    )
    t = t.replace("## Etki\n\n", "## Etki\n\n+2 oturum.\n")
    yol.write_text(t, encoding="utf-8", newline="\n")


IKI_DEPO = [
    "| octo/kart | 100 | 2026-10 | MIT | TS | 3 | kullan | iyi |",
    "| acme/durum-ui | 50 | 2026-09 | Apache-2.0 | TS | 1 | ilham | — |",
]


class FikirTesti(KasaTesti):
    def izinli(self) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + '\n[arastirma]\nag = "izinli"\n', encoding="utf-8", newline="\n")

    def test_asamalar_ve_otomatik_yerlesim(self) -> None:
        self.izinli()
        k = fikir.ac(self.ayar, "Ajan kartlarına canlı durum", boyut="S")
        self.assertEqual((k.id, k.durum), ("F-0001", "taslak"))
        self.assertEqual(fikir.arastir(self.ayar, "F-0001").durum, "arastiriliyor")
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertEqual(r["durum"], "arastiriliyor")
        self.assertTrue(any("bölüm: Amaç" in e for e in r["eksik"]))
        kart_doldur(k.yol, IKI_DEPO)
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertEqual((r["durum"], r["eksik"]), ("kanitli", []))
        self.assertEqual(fikir.adaylar(self.ayar, fikir.kart_bul(self.ayar, "F-0001"))[0][1], "UI-AJN")
        r = fikir.yerlestir(self.ayar, "F-0001")
        self.assertEqual(r["karar"], "OTONOM")
        self.assertEqual(r["maddeler"], ["UI-AJN-3", "UI-AJN-3a", "UI-AJN-3b"])
        self.assertIn("UI-AJN-3 ", r["genislik"][0], "MOT-BAS-112a: yerleşen dalın ajan sayısı")
        self.assertIsInstance(r["siralanan"], int)
        self.assertGreater(r["siralanan"], 0)
        self.assertIsNotNone(self.harita().madde("ui-ajn-3a").deger("oncelik"))
        m = self.harita().madde("ui-ajn-3a")
        self.assertEqual(m.deger("kaynak"), f"[[{k.yol.stem}]]")
        self.assertEqual(fikir.kart_bul(self.ayar, "F-0001").durum, "yerlesti")
        self.assertIn("fikir_yerlesti", [x["olay"] for x in olay.oku(self.ayar.durum_dizini)])

    def test_uydurma_depo_yakalanir(self) -> None:
        self.izinli()
        k = fikir.ac(self.ayar, "Uydurma", boyut="S")
        kart_doldur(k.yol, [*IKI_DEPO, "| hayal/depo | 999 | 2026-11 | MIT | Py | 3 | ilham | — |"])
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertIn("depo yok (uydurma?): hayal/depo", r["eksik"])
        self.assertEqual(r["durum"], "arastiriliyor")

    def test_liste_kaynakli_aday_github_den_dogrulanir(self) -> None:
        """Listede geçmek kanıt değil: awesome / public-apis adayı da GitHub'dan tek tek doğrulanır (F-0036)."""
        self.izinli()
        k = fikir.ac(self.ayar, "Liste adayı", boyut="S")
        liste = [
            "| octo/kart | 100 | 2026-10 | MIT | TS | 3 | kullan | liste kaynağı: awesome-ui |",
            "| acme/durum-ui | 50 | 2026-09 | GPL-3.0 | TS | 1 | ilham | liste kaynağı: public-apis |",
        ]
        kart_doldur(k.yol, liste)
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertEqual((r["durum"], r["eksik"], r["dogrulanmadi"]), ("kanitli", [], False))
        self.assertTrue(any("acme/durum-ui: lisans kartta GPL-3.0, GitHub Apache-2.0" in u for u in r["uyari"]))
        kart_doldur(k.yol, ["| hayal/liste | 999 | 2026-11 | MIT | Py | 3 | ilham | liste kaynağı: awesome-ui |"])
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertIn("depo yok (uydurma?): hayal/liste", r["eksik"])
        self.assertEqual(r["durum"], "arastiriliyor")

    def test_alt_maddesiz_taslak_reddedilir(self) -> None:
        self.izinli()
        k = fikir.ac(self.ayar, "Alt maddesiz", boyut="S")
        kart_doldur(k.yol, IKI_DEPO)
        t = k.yol.read_text(encoding="utf-8").replace("  - 4a Durum rengi\n  - 4b Durum metni\n", "")
        k.yol.write_text(t, encoding="utf-8", newline="\n")
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertTrue(any("alt maddesiz" in e for e in r["eksik"]))
        self.assertEqual(r["durum"], "arastiriliyor")

    def test_depo_sayisi_lisans_gerekce(self) -> None:
        self.izinli()
        k = fikir.ac(self.ayar, "Orta boy", boyut="M")
        kart_doldur(
            k.yol,
            [*IKI_DEPO, "| acme/canli | 5 | 2026-01 | ? | Py | 2 | uyarla | parça |"],
            yol_secimi="yaz: en küçük yeni yapı",
        )
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertIn("acme/canli: lisans satırı yok", r["eksik"])
        self.assertIn("yazılacak: `Neden hazırı değil` gerekçesi yok", r["eksik"])
        k2 = fikir.ac(self.ayar, "Büyük", boyut="L")
        kart_doldur(k2.yol, IKI_DEPO)
        self.assertTrue(any("depo sayısı 2 < 5" in e for e in fikir.dogrula(self.ayar, "F-0002", getir=sahte_github)["eksik"]))

    def test_merdiven_erken_durursa_depo_gerekmez(self) -> None:
        """Merdiven 1-2. basamakta durduysa (projede var / platform yapıyor) dış tarama zorunlu değil (fikir.md)."""
        k = fikir.ac(self.ayar, "Temizlik", boyut="L")
        kart_doldur(k.yol, [], yol_secimi="mevcut dosyalar temizlenir")
        t = k.yol.read_text(encoding="utf-8").replace("boyut: L\n", "boyut: L\nmerdiven: 2\n", 1)
        k.yol.write_text(t, encoding="utf-8", newline="\n")
        r = fikir.dogrula(self.ayar, "F-0001", ag="kapali")
        self.assertFalse(any("depo sayısı" in e for e in r["eksik"]), r["eksik"])
        self.assertEqual(r["durum"], "kanitli")
        k2 = fikir.ac(self.ayar, "Yeni yapı", boyut="L")
        kart_doldur(k2.yol, [])
        t = k2.yol.read_text(encoding="utf-8").replace("boyut: L\n", "boyut: L\nmerdiven: 3\n", 1)
        k2.yol.write_text(t, encoding="utf-8", newline="\n")
        self.assertTrue(any("depo sayısı 0 < 5" in e for e in fikir.dogrula(self.ayar, "F-0002", ag="sor")["eksik"]))

    def test_ag_kapali_ic_taramayla_kanitlanir(self) -> None:
        """MOT-BAS-20: ag = kapali iken L kart depo şartı olmadan kanıtlanır; doğrulanmamış sayılır, yerleştirme kişiye."""
        k = fikir.ac(self.ayar, "Ağsız büyük", boyut="L")
        kart_doldur(k.yol, [])
        r = fikir.dogrula(self.ayar, "F-0001", ag="kapali")
        self.assertFalse(any("depo sayısı" in e for e in r["eksik"]), r["eksik"])
        self.assertEqual(r["durum"], "kanitli")
        self.assertTrue(r["dogrulanmadi"])
        self.assertTrue(any("dış tarama yapılmadı" in u for u in r["uyari"]), r["uyari"])
        with self.assertRaisesRegex(YhHata, "kişi onayına"):
            fikir.yerlestir(self.ayar, "F-0001")

    def test_ag_yoksa_dogrulanmadi_kisiye_duser(self) -> None:
        k = fikir.ac(self.ayar, "Ağsız", boyut="S")
        kart_doldur(k.yol, IKI_DEPO)
        r = fikir.dogrula(self.ayar, "F-0001", ag="kapali")
        self.assertTrue(r["dogrulanmadi"])
        self.assertEqual(r["durum"], "kanitli")
        with self.assertRaisesRegex(YhHata, "kişi onayına"):
            fikir.yerlestir(self.ayar, "F-0001")
        self.assertEqual(fikir.yerlestir(self.ayar, "F-0001", alan="UI-AJN")["karar"], "KISI")

    def test_ajan_fikri_oneri_olur(self) -> None:
        self.izinli()
        k = fikir.ac(self.ayar, "Ajan önerisi", boyut="S", kaynak="ajan")
        kart_doldur(k.yol, IKI_DEPO)
        fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        r = fikir.yerlestir(self.ayar, "F-0001")
        self.assertEqual(r["karar"], "SOR")
        self.assertNotIn("ui-ajn-3", self.harita().maddeler)

    def test_reddet_karar_olur(self) -> None:
        fikir.ac(self.ayar, "Gereksiz şey")
        kid = fikir.reddet(self.ayar, "F-0001", "amaca bağlanmıyor")
        self.assertEqual(kid, "K-0001")
        self.assertEqual(fikir.kart_bul(self.ayar, "F-0001").durum, "reddedildi")
        self.assertIn("reddedildi: amaca bağlanmıyor", bilgi.kararlar(self.ayar)[0].cevap)


class DosyaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + '\n[dosya]\nkok = "veri"\n', encoding="utf-8", newline="\n")

    def test_yer(self) -> None:
        m = dosya.motor(self.ayar)
        self.assertEqual(m.yer("gecici", "BE-SES-2"), self.kok / "veri" / "80-gecici" / "BE-SES-2")
        self.assertEqual(
            m.yer("arastirma", "F-0001", "octo/kart"), self.kok / "veri" / "80-gecici" / "F-0001" / "depolar" / "octo__kart"
        )
        self.assertEqual(m.yer("is", "BE-SES-2", "sesci"), self.kok / "veri" / "10-projeler" / "ör" / "is" / "sesci" / "BE-SES-2")
        with self.assertRaises(YhHata):
            m.yer("arastirma", "F-0001", "../kaçak")

    def test_komut_adaptoru_ve_bilinmeyen_motor(self) -> None:
        yol = self.kok / ".yolharitasi.toml"
        eski = yol.read_text(encoding="utf-8")

        def yaz(ek: str) -> None:
            yol.write_text(eski.replace('kok = "veri"', ek + '\nkok = "veri"'), encoding="utf-8", newline="\n")

        for motor in ("komut", "bilinmeyen"):
            yaz(f'motor = "{motor}"')
            with self.assertRaises(YhHata):  # komut tanımsız / bilinmeyen motor
                dosya.motor(self.ayar)._komut()  # type: ignore[attr-defined]
        yaz('motor = "komut"\nkomut = ["py", "-3.12", "-c", "print(1)"]')
        self.assertIsInstance(dosya.motor(self.ayar), dosya.KomutAdaptor)

    def test_yayinla_ustune_yazmaz_ve_katalog(self) -> None:
        kaynak = self.kok / "render.png"
        kaynak.write_bytes(b"\x89PNG")
        m = dosya.motor(self.ayar)
        a = m.yayinla(kaynak, "BE-SES-2", "gorsel", "kask")
        b = m.yayinla(kaynak, "BE-SES-2", "gorsel", "kask")
        self.assertEqual((a.name, b.name), ("ör_kask_v001.png", "ör_kask_v002.png"))
        self.assertTrue(a.with_name(a.name + ".kayit.json").is_file())
        self.assertEqual(len(m.ara("BE-SES-2")), 2)
        with self.assertRaisesRegex(YhHata, "kişiye sorulur"):
            m.yayinla(kaynak, "BE-SES-2", "dis")

    def test_plan_rapor(self) -> None:
        yol, yeni = bilgi.plan_ac(self.ayar, "be-ses-2")
        self.assertTrue(yeni)
        self.assertEqual(bilgi.plan_ac(self.ayar, "be-ses-2"), (yol, False))
        self.assertIn("dugum: be-ses-2", yol.read_text(encoding="utf-8"))
        r = bilgi.rapor_ac(self.ayar, "ui-ajn-1")
        self.assertIn("## Alt maddeler", r.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
