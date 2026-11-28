from __future__ import annotations

import json
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import beyin, cizim, devir, gorunum, islem, katman
from yolharitasi.cizim import GEN, Kutu, yerlesim
from yolharitasi.sira import havuzda, tam_sira


def satir_bul(metin: str, parca: str) -> str:
    for s in metin.splitlines():
        if parca in s:
            return s.strip()
    raise AssertionError(f"yok: {parca}")


class RoadmapTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        # her durumdan bir madde: [/], [x], [?], [!], [-], yeni, bekleyen
        islem.basla(self.ayar, "be-ses-2")
        islem.sorun(self.ayar, "ui-ajn-2b", "veri yok", "dis", bekle="veri")
        islem.ekle(self.ayar, "BE-SES", "Yeni eklenen iş")
        islem.ekle(self.ayar, "BE-SES", "İptal edilecek")
        islem.iptal(self.ayar, "be-ses-7", "gerek kalmadı")

    def roadmap(self) -> str:
        gorunum.uret(self.ayar)
        return (self.kok / "yol-haritasi" / "Roadmap.md").read_text(encoding="utf-8")

    def test_isaretler(self) -> None:
        r = self.roadmap()
        self.assertIn("▶ **[[Ses yolu#^be-ses-2|2 Node yolunu kapat]]** · sıra 1", r)
        self.assertEqual(satir_bul(r, "|1 Mikrofon kaydı"), "- ~~[[Ses yolu#^be-ses-1|1 Mikrofon kaydı ağ geçidine]]~~")
        self.assertEqual(satir_bul(r, "|2a Ayrıntıda"), '- ❓ [[Ajanlar ekranı#^ui-ajn-2a|2a Ayrıntıda "işi durdur" düğmesi]]')
        self.assertTrue(satir_bul(r, "|2b Ayrıntıda geçmiş").startswith("- ⛔ [[Ajanlar ekranı#^ui-ajn-2b|"))
        self.assertIn("· sıra —", satir_bul(r, "|2b Ayrıntıda geçmiş"))
        self.assertTrue(satir_bul(r, "|6 Yeni eklenen iş").startswith("- ★ "))
        self.assertRegex(satir_bul(r, "|6 Yeni eklenen iş"), r"· sıra \d+$")
        self.assertTrue(satir_bul(r, "|7 İptal edilecek").endswith("~~ (iptal)"))
        self.assertEqual(
            satir_bul(r, "|1 Tüm ajanlar"), "- -- [[Ajanlar ekranı#^ui-ajn-1|1 Tüm ajanlar kart olarak sıralanır]] · sıra 2"
        )
        self.assertRegex(satir_bul(r, "|1b Kartın üstünde ajan görseli"), r"^- \[\[.*\]\] · sıra 2$")
        self.assertIn("|5 Kişinin eli gereken iş]] · sıra —", r)
        self.assertIn("<!-- yh:roadmap -->", r)
        self.assertIn("```mermaid", r)
        self.assertIn("**Bekleyen sorular (1):**", r)

    def test_alan_bitince_cizilir_ve_kisi_metni_kalir(self) -> None:
        yol = self.kok / "yol-haritasi" / "Roadmap.md"
        self.roadmap()
        yol.write_text("Kişinin notu.\n\n" + yol.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        for k in ("be-ses-2", "be-ses-6"):
            islem.bitti(self.ayar, k, "test 1/1")
        for k in ("be-ses-3", "be-ses-4", "be-ses-5"):
            islem.iptal(self.ayar, k, "x")
        r = self.roadmap()
        self.assertTrue(r.startswith("Kişinin notu."))
        self.assertIn("- ~~[[Ses yolu|Ses yolu]]~~", r)
        self.assertEqual(r.count("<!-- yh:roadmap -->"), 1)

    def test_tam_sira(self) -> None:
        s = tam_sira(self.harita())
        self.assertEqual(s["be-ses-2"], 1)
        self.assertEqual(s["ui-ajn-1b"], 2, "be-ses-2 bitince açılır")
        self.assertNotIn("ui-ajn-2a-1", s)
        self.assertNotIn("be-ses-3", s, "kapı")


class CanvasTesti(KasaTesti):
    def test_ust_kutu_cocuklarin_ortasinda(self) -> None:
        kok = Kutu(
            "r",
            "text",
            "kök",
            cocuklar=[
                Kutu("a", "text", "a", cocuklar=[Kutu("a1", "text", ""), Kutu("a2", "text", ""), Kutu("a3", "text", "")]),
                Kutu("b", "text", "b"),
            ],
        )
        kutular = {k.id: k for k in yerlesim(kok)}
        orta = lambda k: k.x + GEN / 2  # noqa: E731
        self.assertAlmostEqual(orta(kutular["a"]), (orta(kutular["a1"]) + orta(kutular["a3"])) / 2)
        self.assertAlmostEqual(orta(kutular["r"]), (orta(kutular["a"]) + orta(kutular["b"])) / 2)
        self.assertGreater(kutular["a1"].y, kutular["a"].y)
        self.assertLess(kutular["a1"].x, kutular["a2"].x)

    def test_harita_canvas(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        gorunum.uret(self.ayar)
        c = cizim.canvas(self.ayar, self.harita())  # soy ağacı (agac.json ile aynı yerleşim)
        dugum = {n["id"]: n for n in c["nodes"]}
        self.assertEqual(dugum["roadmap"]["file"], "yol-haritasi/Roadmap.md")
        ses = next(n for n in c["nodes"] if n.get("file", "").endswith("Ses yolu.md"))
        self.assertEqual(ses["color"], "5", "şimdi = mavi")
        self.assertTrue(any(e.get("label") == "bekler" for e in c["edges"]), "alanlar arası bağımlılık oku")
        kat = [n for n in c["nodes"] if n["id"].startswith("k") and "a" not in n["id"][1:]]
        self.assertTrue(all(k["y"] > dugum["roadmap"]["y"] for k in kat))

    def test_varsayilan_uretimde_canvas_yok_istenirse_var(self) -> None:
        """K-0071: Obsidian isteğe bağlı. Kurulum listesi: varsayılan üretim Harita.canvas yazmaz, ayar açınca yazar."""
        canvas = self.kok / "yol-haritasi" / "Harita.canvas"
        yollar = gorunum.uret(self.ayar)
        self.assertFalse(canvas.exists())
        self.assertNotIn(canvas, yollar)
        self.assertTrue((self.kok / "yol-haritasi" / "Roadmap.md").is_file(), "md görünümler kalır")
        self.obsidian_ac()
        self.assertIn(canvas, gorunum.uret(self.ayar))
        self.assertTrue(canvas.is_file())

    def test_sade_canvas(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        self.obsidian_ac()
        gorunum.uret(self.ayar)
        c = json.loads((self.kok / "yol-haritasi" / "Harita.canvas").read_text(encoding="utf-8"))
        self.assertTrue(all(n["type"] == "text" for n in c["nodes"]), "not kutusu yok, sade metin kutusu")
        self.assertEqual(sum(1 for n in c["nodes"] if "Buradasın" in n["text"]), 1)
        ids = {n["id"] for n in c["nodes"]}
        self.assertEqual(len(ids), len(c["nodes"]))
        self.assertTrue(all(e["fromNode"] in ids and e["toNode"] in ids for e in c["edges"]))
        self.assertTrue(any("Renk anahtarı" in n["text"] for n in c["nodes"]))
        self.assertTrue(any("█" in n["text"] or "░" in n["text"] for n in c["nodes"]), "ilerleme çubuğu")
        self.assertTrue(any(n.get("color") == "5" for n in c["nodes"]), "şimdi rengi")
        self.assertTrue(any(e.get("label") == "bekler" for e in c["edges"]), "bağımlılık oku")
        gen = max(n["x"] + n["width"] for n in c["nodes"]) - min(n["x"] for n in c["nodes"])
        yuk = max(n["y"] + n["height"] for n in c["nodes"]) - min(n["y"] for n in c["nodes"])
        self.assertLessEqual(gen / yuk, 3.0, "tek sıraya yayılmaz")
        self.assertLess(gen, 2000)

    def test_sade_canvas_cok_dal_oran(self) -> None:
        h = self.harita()
        s = cizim.sade_canvas(self.ayar, h, maddeler=True)
        gen = max(n["x"] + n["width"] for n in s["nodes"])
        yuk = max(n["y"] + n["height"] for n in s["nodes"])
        self.assertLessEqual(gen / yuk, 3.0)
        self.assertEqual(sum(1 for n in s["nodes"] if "Buradasın" in n["text"]), 1 if cizim.imlec(h) else 0)

    def test_agac_json_canvas_ile_ayni_yerlesim(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        gorunum.uret(self.ayar)
        c = cizim.canvas(self.ayar, self.harita())  # soy ağacı (agac.json ile aynı yerleşim)
        a = json.loads((self.ayar.durum_dizini / "agac.json").read_text(encoding="utf-8"))
        kanvas = {n["id"]: n for n in c["nodes"]}
        dugum = {d["id"]: d for d in a["dugumler"]}
        self.assertEqual(set(dugum), set(kanvas))
        for kimlik, d in dugum.items():
            self.assertEqual((d["x"], d["y"]), (kanvas[kimlik]["x"], kanvas[kimlik]["y"]))
            self.assertEqual(d["renk"], kanvas[kimlik].get("color", ""))
        self.assertEqual(dugum["roadmap"]["duzey"], 0)
        ses = next(d for d in a["dugumler"] if d["not"].endswith("Ses yolu.md"))
        self.assertEqual((ses["ad"], ses["duzey"], ses["renk"]), ("Ses yolu", 2, "5"))
        self.assertIn({"ust": "roadmap", "alt": "k0"}, a["cizgiler"])
        self.assertTrue(all(d["duzey"] == 0 or d["y"] > dugum["roadmap"]["y"] for d in a["dugumler"]))

    def test_agac_json_sunum_verisi(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        gorunum.uret(self.ayar)
        a = json.loads((self.ayar.durum_dizini / "agac.json").read_text(encoding="utf-8"))
        # eski eklenti alanları korunur
        self.assertIn("dugumler", a)
        self.assertIn("cizgiler", a)
        for d in a["dugumler"]:
            for alan in ("id", "ad", "not", "x", "y", "duzey", "kod", "renk"):
                self.assertIn(alan, d)
        s = a["sunum"]
        h = self.harita()
        # yüzde devir kartıyla aynı sayım
        yap = [m for m in h.maddeler.values() if m.yaprak and m.kutu != "-" and not havuzda(h, m)]
        biten = sum(1 for m in yap if m.kutu == "x")
        self.assertEqual((s["proje"]["biten"], s["proje"]["toplam"]), (biten, len(yap)))
        self.assertEqual(s["proje"]["yuzde"], 100 * biten // len(yap))
        self.assertIn(f"%{s['proje']['yuzde']} ({biten} / {len(yap)})", devir.kart(self.ayar, baglam=10, yaz=False))
        for km in s["kilometreler"]:
            self.assertEqual((km["biten"], km["toplam"]), devir.kilometre_yuzde(h, km["ad"]))
        # ana dal > alan > madde toplamı projeyle tutarlı; şu anki madde işaretli
        self.assertEqual(sum(d["toplam"] for d in s["anadallar"]), s["proje"]["toplam"])
        alanlar = [al for d in s["anadallar"] for al in d["alanlar"]]
        self.assertEqual(sorted(al["kod"] for al in alanlar), sorted(n.kod for n in h.notlar))
        maddeler = {m["id"]: m for al in alanlar for m in al["maddeler"]}
        self.assertEqual(s["simdi"]["kod"], h.madde("be-ses-2").kod)
        self.assertTrue(maddeler["be-ses-2"]["simdi"])
        self.assertEqual(maddeler["be-ses-2"]["durum"], "yapiliyor")
        self.assertEqual(maddeler["be-ses-1"]["durum"], "bitti")
        self.assertEqual(sum(1 for d in s["anadallar"] if d["simdi"]), 1)
        adlar = [k["ad"] for k in s["kilometreler"]]
        self.assertEqual([k["durum"] for k in s["kilometreler"]].count("simdi"), 1 if s["simdi"]["kilometre"] in adlar else 0)

    def test_anlasilir_ad_kod_degil(self) -> None:
        h = self.harita()
        m = h.madde("be-ses-2")
        m.baslik = "Gece sürücüsü: kos sur, limitte bekler"
        self.assertEqual(cizim.anlasilir_ad(m), "Gece sürücüsü")
        m.baslik = "Başlıkta iki nokta yok, kırkı geçen uzun bir madde başlığı"
        self.assertEqual(cizim.anlasilir_ad(m), m.baslik[:40].strip() if m.baslik[:40].strip() else m.kod)
        self.assertNotIn(m.kod, cizim._link(m, cizim.anlasilir_ad(m)).split("|")[1])


class DigerGorunumTesti(KasaTesti):
    def test_bitis_ve_tanitim(self) -> None:
        gorunum.uret(self.ayar)
        b = (self.kok / "yol-haritasi" / "Bitiş.md").read_text(encoding="utf-8")
        self.assertIn("gantt", b)
        self.assertIn("Güven: düşük", b)
        self.assertRegex(b, r"Ajanlar ekranı :a\d+, after a\d+")
        t = (self.kok / "yol-haritasi" / "00 Proje Tanıtımı.md").read_bytes()
        self.assertLessEqual(len(t), 3072)

    def test_bitis_taslara_gore(self) -> None:
        """YAY-HER-1l: çubuk = (alan, taş); taş maddeden okunur, bir alan iki taşa bölünür; sıralı taş öncekinden sonra."""
        from yolharitasi import yeniden

        islem.kilometre_ac(self.ayar, "M1 Ses hazır", "ses", "test", sira=1, kapi="sirali")
        islem.kilometre_ac(self.ayar, "M2 Ekran", "ekran", "kişi", sira=2, kapi="sirali")
        yeniden.ayarla(self.ayar, "be-ses-2", "kilometre", "[[M1 Ses hazır]]", "faz 1")
        yeniden.ayarla(self.ayar, "be-ses-3", "kilometre", "[[M2 Ekran]]", "faz 2")
        yeniden.ayarla(self.ayar, "ui-ajn-2", "kilometre", "[[M2 Ekran]]", "faz 2")
        b = "\n".join(cizim.bitis_md(self.ayar, self.harita()))
        bolumler = [s.strip() for s in b.splitlines() if s.strip().startswith("section ")]
        self.assertEqual(bolumler, ["section M1 Ses hazır", "section M2 Ekran", "section Kilometre taşı yok"])
        m1 = b.split("section M1 Ses hazır")[1].split("section M2 Ekran")[0]
        m2 = b.split("section M2 Ekran")[1].split("section Kilometre taşı yok")[0]
        self.assertRegex(m1, r"Ses yolu :a0, \d{4}-\d\d-\d\d, 1d")
        self.assertRegex(m2, r"Ses yolu :a[12], after a0,", "aynı alan ikinci taşta ayrı çubuk, faz kapısıyla sonra")
        self.assertRegex(m2, r"Ajanlar ekranı :a[12], after a0,")
        self.assertIn("- M1 Ses hazır: 0 / 1 madde · kalan ~1 gün (sıra 1, sıralı)", b)
        self.assertIn("- M2 Ekran: 0 / 3 madde", b)
        islem.basla(self.ayar, "be-ses-2")
        islem.bitti(self.ayar, "be-ses-2", "test 1/1")
        b = "\n".join(cizim.bitis_md(self.ayar, self.harita()))
        self.assertIn("- ~~M1 Ses hazır~~: 1 / 1 madde · bitti", b)
        self.assertNotIn("section M1", b, "biten taşın çubuğu kalmaz")
        self.assertNotRegex(b.split("section M2 Ekran")[1].split("section Kilometre")[0], r"after", "önceki taş bitti")

    def test_obsidian_url(self) -> None:
        u = cizim.obsidian_url(self.ayar)
        self.assertTrue(u.startswith("obsidian://open?vault=proje%20k%C3%B6k%C3%BC&file="))
        self.assertTrue(u.endswith("yol-haritasi/Roadmap"))

    def test_agac_ac(self) -> None:
        with mock.patch.object(cizim, "obsidian_ac") as ac:
            m = cizim.agac_ac(self.ayar)
        ac.assert_called_once()
        self.assertTrue(ac.call_args[0][0].startswith("obsidian://yh-agac?vault="))
        self.assertIn("harita açıldı", m)

    def test_agac_ac_acma(self) -> None:
        with mock.patch.object(cizim, "obsidian_ac") as ac:
            m = cizim.agac_ac(self.ayar, acma=True, dal="UI")
        ac.assert_not_called()
        self.assertIn("&dal=UI", m)

    def test_agac_ac_hata_dusurmez(self) -> None:
        with mock.patch.object(cizim, "obsidian_ac", side_effect=OSError("yok")):
            m = cizim.agac_ac(self.ayar)
        self.assertIn("açılamadı", m)
        self.assertIn("obsidian://yh-agac", m)


class KatmanTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        plan = self.kok / "docs" / "plans"
        plan.mkdir(parents=True)
        (plan / "R-001-ses.md").write_text(
            "# R-001 Ses planı\n\nSes yolunu taşımak. **Şerit** sesli cevap hattıdır.\n\n## Geçiş\n\nÖnce **Şerit** açılır.\n",
            encoding="utf-8",
        )
        (plan / "R-002-arayuz.md").write_text("# R-002 Arayüz\n\nYeni arayüz.\n", encoding="utf-8")
        (self.kok / "pyproject.toml").write_text(
            '[project]\nname="x"\ndependencies=["requests"]\n[tool.ruff]\n', encoding="utf-8"
        )
        (self.kok / "tests").mkdir()
        (self.kok / "a.py").write_text("print(1)\n", encoding="utf-8")
        (self.kok / ".env").write_text("GIZLI=1\n", encoding="utf-8")

    def test_belge_dizini_yalniz_degiseni_yeniler(self) -> None:
        d = katman.belge_dizini(self.ayar)
        self.assertEqual(d["yenilenen"], 2)
        self.assertEqual(katman.belge_dizini(self.ayar)["yenilenen"], 0)
        p = self.kok / "docs" / "plans" / "R-002-arayuz.md"
        p.write_text(p.read_text(encoding="utf-8") + "\n## Ek\n\nyeni bölüm.\n", encoding="utf-8")
        d = katman.belge_dizini(self.ayar)
        self.assertEqual(d["yenilenen"], 1)
        b = d["dosyalar"]["docs/plans/R-002-arayuz.md"]["bolumler"]
        self.assertEqual([x["baslik"] for x in b], ["R-002 Arayüz", "Ek"])
        self.assertEqual(b[0]["ozet"], "Yeni arayüz.")

    def test_profil_karmayla(self) -> None:
        p = katman.profil(self.ayar)
        self.assertIn("Python", p["diller"])
        self.assertIn(".env", p["gizli_adaylar"])
        self.assertEqual(p["komutlar"]["lint"], "uvx ruff check .")
        self.assertEqual(katman.profil(self.ayar)["zaman"], p["zaman"], "manifest değişmedi: yeniden hesaplanmaz")

    def test_sozluk_nedir(self) -> None:
        katman.sozluk_yaz(self.ayar, katman.sozluk_kur(self.ayar))
        self.assertIn("Şerit", beyin.sor(self.ayar, "nedir şerit"))
        self.assertIn("R-001 Ses planı", beyin.sor(self.ayar, "R-001 ne demek?"))
        yol = self.kok / "yol-haritasi" / "Sözlük.md"
        yol.write_text(
            yol.read_text(encoding="utf-8").replace(
                "bloğun dışına: `- **terim**: tanım`.\n", "bloğun dışına: `- **terim**: tanım`.\n- **Şerit**: kişinin tanımı\n"
            ),
            encoding="utf-8",
        )
        self.assertEqual(katman.nedir(self.ayar, "Şerit"), "Şerit: kişinin tanımı")
        katman.sozluk_yaz(self.ayar, katman.sozluk_kur(self.ayar))
        self.assertEqual(katman.nedir(self.ayar, "Şerit"), "Şerit: kişinin tanımı", "kişinin satırı korunur")

    def test_tarif_nasil(self) -> None:
        islem.ekle(self.ayar, "BE-SES", "doğrulamalı", alanlar={"dogrulama": "python -m unittest discover -s tests -t ."})
        self.assertIn("uvx ruff check .", beyin.sor(self.ayar, "Lint nasıl çalıştırılır?"))
        self.assertIn("unittest", katman.nasil(self.ayar, "testleri nasıl çalıştırırım"))
        self.assertIn("tarif yok", katman.nasil(self.ayar, "uzaya roket"))
        katman.tarif_yaz(self.ayar)
        self.assertIn(
            "| lint | `uvx ruff check .` | profil |", (self.kok / "yol-haritasi" / "Tarif.md").read_text(encoding="utf-8")
        )

    def test_ders_baglari(self) -> None:
        beyin_kok = self.kok / "BEYIN"
        (beyin_kok / "Hatalar").mkdir(parents=True)
        (beyin_kok / "Hatalar" / "ses-kopma.md").write_text(
            "# Ses kopma\n\n`uygulama/ses/aec.py` ıraksıyordu. #ses\n", encoding="utf-8"
        )
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(
            yol.read_text(encoding="utf-8") + f'\n[baglayicilar]\nbeyin = "{beyin_kok.as_posix()}"\n', encoding="utf-8"
        )
        d = katman.dersler(self.ayar, ["uygulama/ses/aec.py"])
        self.assertEqual(len(d), 1)
        self.assertTrue(d[0].endswith("ses-kopma.md"))
        self.assertEqual(katman.dersler(self.ayar, [], ["ses"]), d)
        islem.ekle(self.ayar, "BE-SES", "AEC", alanlar={"dosyalar": "uygulama/ses/aec.py"})
        h = self.harita()
        self.assertIn("ders: ", gorunum.goster(h, h.madde("be-ses-6")))

    def test_hafiza_goreli_yol_ve_benzer(self) -> None:
        from yolharitasi import beyin

        hafiza = self.kok / "yol-haritasi" / "hafiza"
        hafiza.mkdir(parents=True)
        (hafiza / "heredoc-ters-bolu.md").write_text(
            "# Heredoc ters bölü\n\n`motor/yolharitasi/cli.py` yolu yarılanıyordu. #kabuk\n", encoding="utf-8"
        )
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n', encoding="utf-8")
        ayar = self.ayar
        self.assertEqual(ayar.baglayici("hafiza"), self.kok / "yol-haritasi" / "hafiza")
        self.assertIsNone(ayar.baglayici("beyin"))
        d = katman.dersler(ayar, ["motor/yolharitasi/cli.py"])
        self.assertEqual(len(d), 1)
        self.assertTrue(d[0].endswith("heredoc-ters-bolu.md"))
        self.assertIn("hafıza heredoc-ters-bolu.md", beyin.sor(ayar, "benzer heredoc ters bolu"))

    def test_ders_ekle_beyinsiz(self) -> None:
        from yolharitasi import bilgi
        from yolharitasi.hata import YhHata

        with self.assertRaisesRegex(YhHata, "hafiza"):
            bilgi.ders_yaz(self.ayar, "Ders", "b", "s", "c")
        beyin_kok = self.kok / "BEYIN"
        beyin_kok.mkdir()
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(
            yol.read_text(encoding="utf-8")
            + f'\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\nbeyin = "{beyin_kok.as_posix()}"\n',
            encoding="utf-8",
        )
        ayar = self.ayar
        n = bilgi.ders_yaz(
            ayar, "Write CRLF yazar", "Dosya CRLF çıkıyor", "Araç Windows'ta CRLF yazar", "LF'e çevir", "git diff --check"
        )
        self.assertEqual(n, self.kok / "yol-haritasi" / "hafiza" / "Write CRLF yazar.md")
        veri = n.read_bytes()
        self.assertNotIn(b"\r", veri)
        self.assertIn("## Nasıl yakalanır".encode(), veri)
        bilgi.ders_yaz(ayar, "İkinci ders", "belirti 2", "sebep 2", "çözüm 2")
        indeks = (n.parent / "00_INDEX.md").read_bytes()
        self.assertNotIn(b"\r", indeks)
        satirlar = indeks.decode("utf-8").splitlines()
        self.assertEqual(satirlar[-2:], ["- [[Write CRLF yazar]] — Dosya CRLF çıkıyor", "- [[İkinci ders]] — belirti 2"])
        with self.assertRaisesRegex(YhHata, "zaten var"):
            bilgi.ders_yaz(ayar, "Write CRLF yazar", "b", "s", "c")
        with self.assertRaisesRegex(YhHata, "çözüm gerekli"):
            bilgi.ders_yaz(ayar, "Boş", "b", "s", " ")
        self.assertEqual(list(beyin_kok.iterdir()), [], "BEYİN'e yazılmaz (K-0012)")
        self.assertTrue(katman.dersler(ayar, [], []) == [])

    def test_maliyet_baglam(self) -> None:
        self.assertEqual(katman.maliyet_yaz(self.ayar, 720_000, "o1"), 60)
        self.assertIn("bağlam %60", devir.kart(self.ayar, model="sonnet"))
        self.assertEqual(katman.maliyet_ozet(self.ayar)["oturum"], 1)


if __name__ == "__main__":
    unittest.main()
