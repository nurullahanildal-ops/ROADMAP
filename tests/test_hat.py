from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path

from tests.ornek import KasaTesti, elle_yaz
from yolharitasi import hat, islem, kanit, yeniden
from yolharitasi.cli import calistir
from yolharitasi.hata import YhHata
from yolharitasi.sira import imlec


class HatTesti(KasaTesti):
    def hat_kur(self, dal: str = "") -> list[str]:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        return hat.kur(self.ayar, "BE-HAT", dal=dal)

    def asamalari_bitir(self, ids: list[str]) -> None:
        for i in ids[1:]:
            m = self.harita().madde(i)
            if m.deger("kapi"):
                yeniden.ayarla(self.ayar, i, "onay", "kişi", "plan kapanışı onaylandı")
            if m.cocuklar:
                continue  # üst aşama çocukları bitince kendiliğinden biter
            islem.basla(self.ayar, i)
            islem.bitti(self.ayar, i, "kişi: aşama tamam")

    def test_kur_zincir_ve_durum(self) -> None:
        ids = self.hat_kur()
        h = self.harita()
        cocuk = [h.madde(i) for i in ids[1:]]
        self.assertEqual([m.deger("asama") for m in cocuk][:2], ["amac", "skill"])
        self.assertEqual(cocuk[-1].deger("asama"), "kapanis")
        self.assertEqual(cocuk[-1].deger("kapi"), "kod")
        self.assertEqual(cocuk[1].bagimli, [cocuk[0].id], "aşamalar sıralı")
        d = hat.durum(self.ayar)
        self.assertIn("▶", d.split("\n")[1], "ilk aşama sırada")
        self.assertIn("kod kapısı: kapalı", d)
        with self.assertRaisesRegex(YhHata, "zaten kurulu"):
            hat.kur(self.ayar, "BE-HAT")

    def test_plan_bitmeden_kod_baslamaz(self) -> None:
        ids = self.hat_kur()
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            islem.basla(self.ayar, "ui-ajn-2b")
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            islem.bitti(self.ayar, "ui-ajn-2b", "test 1/1")
        m = imlec(self.harita())
        self.assertIsNotNone(m)
        assert m is not None
        self.assertEqual(m.deger("asama"), "amac", "imleç yalnız hattı önerir")
        self.asamalari_bitir(ids)
        self.assertIn("kod kapısı: AÇIK", hat.durum(self.ayar))
        self.assertEqual(islem.basla(self.ayar, "ui-ajn-2b").kutu, "/")

    def test_dal_kapisi_yalniz_o_kategori(self) -> None:
        self.hat_kur(dal="UI")
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            islem.basla(self.ayar, "ui-ajn-2b")
        self.assertEqual(islem.basla(self.ayar, "be-ses-2").kutu, "/", "BE kapı dışında")

    def test_dal_basina_kapi_tam_dal_surer_eksik_bekler(self) -> None:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ui = hat.kur(self.ayar, "BE-HAT", "UI hattı", dal="ui")
        be = hat.kur(self.ayar, "BE-HAT", "BE hattı", dal="BE-SES")
        with self.assertRaisesRegex(YhHata, "zaten kurulu.*UI"):
            hat.kur(self.ayar, "BE-HAT", "çakışan", dal="UI,XX")
        with self.assertRaisesRegex(YhHata, "zaten kurulu"):
            hat.kur(self.ayar, "BE-HAT", "dalsız")
        self.assertIn("dallar: UI: bekler · BE-SES: bekler", hat.durum(self.ayar))
        with self.assertRaisesRegex(YhHata, "kod kapısı: BE-SES dalı"):
            islem.basla(self.ayar, "be-ses-2")
        self.asamalari_bitir(be)
        self.assertIn("UI: bekler · BE-SES: kod sürer", hat.durum(self.ayar))
        self.assertEqual(islem.basla(self.ayar, "be-ses-2").kutu, "/", "planı tam dal (alan kodu) kod sürer")
        islem.bitti(self.ayar, "be-ses-2", "test 1/1")
        with self.assertRaisesRegex(YhHata, "kod kapısı: UI dalı"):
            islem.basla(self.ayar, "ui-ajn-2b")
        m = imlec(self.harita())
        assert m is not None
        self.assertTrue(m.deger("asama") or not m.kod.startswith("UI"), "imleç eksik dalın kodunu önermez")
        self.asamalari_bitir(ui)
        self.assertEqual(islem.basla(self.ayar, "ui-ajn-2b").kutu, "/")

    def test_sonradan_dal_kisa_hat_bitmeden_kod_yok(self) -> None:
        ids = self.hat_kur()
        dallar = next(i for i in ids if self.harita().madde(i).deger("asama") == "dallar")
        d = islem.ekle(self.ayar, None, "Dal: BE-SES Ses", ust=dallar, alanlar={"anadal": "BE-SES"})
        islem.bitti(self.ayar, d, "kişi: onay")
        g = islem.ekle(self.ayar, None, "Dal: GUV-ONY Onay", ust=dallar, alanlar={"anadal": "GUV-ONY"})
        islem.iptal(self.ayar, g, "kişi istemedi")
        self.asamalari_bitir(ids)
        with self.assertRaisesRegex(YhHata, "yeni dal GUV-ONY planı yok"):
            islem.basla(self.ayar, "guv-ony-1")
        with self.assertRaisesRegex(YhHata, "yeni dal UI-AJN planı yok"):
            islem.basla(self.ayar, "ui-ajn-2b")
        self.assertEqual(islem.basla(self.ayar, "be-ses-2").kutu, "/", "planlı dal kod sürer")
        islem.bitti(self.ayar, "be-ses-2", "test 1/1")
        self.assertIn("yeni dal, planı yok (kodu bekler): UI-AJN", hat.durum(self.ayar))
        with self.assertRaisesRegex(YhHata, "kod başladı"):
            hat.kur(self.ayar, "BE-HAT")
        with self.assertRaisesRegex(YhHata, "dal zaten planda: BE-SES"):
            hat.kur(self.ayar, "BE-HAT", dal="BE-SES")
        with self.assertRaisesRegex(YhHata, "dal zaten planda: BE"):
            hat.kur(self.ayar, "BE-HAT", dal="BE")
        kisa = hat.kur(self.ayar, "BE-HAT", dal="UI-AJN")
        h = self.harita()
        self.assertEqual([h.madde(i).deger("asama") for i in kisa[1:]], ["dallar", "maddeler", "kapanis"], "kısa hat")
        self.assertEqual(h.madde(kisa[0]).deger("hat"), "dal")
        self.assertIn("kısa hat, dal: UI-AJN", hat.durum(self.ayar))
        with self.assertRaisesRegex(YhHata, "kod kapısı: UI-AJN dalı planı bitmedi"):
            islem.basla(self.ayar, "ui-ajn-2b")
        with self.assertRaisesRegex(YhHata, "zaten kurulu.*UI"):
            hat.kur(self.ayar, "BE-HAT", dal="UI")
        with self.assertRaisesRegex(YhHata, "yalnız kendi dalını"):
            hat.dal_ekle(self.ayar, "Yeni", "BE-YENI")
        self.assertEqual(hat.dal_sablondan(self.ayar), [], "şablon önerileri dal dışında")
        self.asamalari_bitir(kisa)
        self.assertEqual(islem.basla(self.ayar, "ui-ajn-2b").kutu, "/", "kısa hat bitince yeni dal kod sürer")
        self.assertIn("yeni dal, planı yok (kodu bekler): GUV-ONY · kısa hat", hat.durum(self.ayar), "UI-AJN listeden çıktı")

    def test_dal_hatti_kapaninca_hatsiz_dal_beklemez(self) -> None:
        be = self.hat_kur(dal="BE-SES")
        self.asamalari_bitir(be)
        self.assertEqual(islem.basla(self.ayar, "ui-ajn-2b").kutu, "/", "yarım projede hatsız dal yeni dal sayılmaz")
        self.assertEqual(len(hat.kur(self.ayar, "BE-HAT", dal="UI")), 16, "bütün proje planı yok: tam hat")

    def test_hat_yoksa_etkisiz(self) -> None:
        self.assertIn("kurulu değil", hat.durum(self.ayar))
        self.assertEqual(islem.basla(self.ayar, "ui-ajn-2b").kutu, "/")


class KilometreTesti(KasaTesti):
    def test_madde_duzeyi_ve_faz_kapisi(self) -> None:
        from yolharitasi import devir

        islem.kilometre_ac(self.ayar, "M1 Ses hazır", "ses yolu çalışır", "test", sira=1, kapi="sirali")
        islem.kilometre_ac(self.ayar, "M2 Ekran", "ajan ekranı", "kişi", sira=2, kapi="sirali")
        with self.assertRaisesRegex(YhHata, "--sira"):
            islem.kilometre_ac(self.ayar, "M3 x", "y", "", kapi="sirali")
        yeniden.ayarla(self.ayar, "be-ses-2", "kilometre", "[[M1 Ses hazır]]", "faz 1")
        yeniden.ayarla(self.ayar, "ui-ajn-2", "kilometre", "[[M2 Ekran]]", "faz 2")
        h = self.harita()
        self.assertEqual(h.kilometre(h.madde("ui-ajn-2b")), "M2 Ekran", "üst maddeden miras")
        self.assertEqual(list(h.kilometre_bilgi())[:2], ["M1 Ses hazır", "M2 Ekran"], "sıraya göre")
        self.assertEqual(devir.kilometre_yuzde(h, "M1 Ses hazır"), (0, 1))
        with self.assertRaisesRegex(YhHata, "faz kapısı: M1"):
            islem.basla(self.ayar, "ui-ajn-2b")
        islem.basla(self.ayar, "be-ses-2")
        islem.bitti(self.ayar, "be-ses-2", "test 1/1")
        self.assertEqual(islem.basla(self.ayar, "ui-ajn-2b").kutu, "/", "M1 bitti, M2 açıldı")

    def test_serbest_kapi_beklemez(self) -> None:
        islem.kilometre_ac(self.ayar, "M1 a", "a", "", sira=1, kapi="sirali")
        islem.kilometre_ac(self.ayar, "M2 b", "b", "", sira=2, kapi="serbest")
        yeniden.ayarla(self.ayar, "be-ses-2", "kilometre", "[[M1 a]]", "x")
        yeniden.ayarla(self.ayar, "ui-ajn-2b", "kilometre", "[[M2 b]]", "x")
        self.assertEqual(islem.basla(self.ayar, "ui-ajn-2b").kutu, "/")

    def test_ekle_kilometre_bagi(self) -> None:
        """MOT-BAS-21: `yh ekle --kilometre` maddeyi taşa bağlar (tekil önek yeter); yok / belirsiz ad reddedilir."""
        from yolharitasi import devir

        islem.kilometre_ac(self.ayar, "M1 Ses hazır", "ses", "test", sira=1)
        islem.kilometre_ac(self.ayar, "M2 Ekran", "ekran", "kişi", sira=2)
        islem.kilometre_ac(self.ayar, "M2x Yedek", "yedek", "kişi", sira=3)
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            argv = ["--kok", str(self.kok), "ekle", "BE-SES", "Taşlı alt dal", "--kilometre", "M1", "--sade", "Taşlı alt dal"]
            self.assertEqual(calistir(argv), 0)
        kod = cikti.getvalue().split()[1].lower()
        h = self.harita()
        self.assertEqual(h.madde(kod).deger("kilometre"), "[[M1 Ses hazır]]")
        self.assertEqual(h.kilometre(h.madde(kod)), "M1 Ses hazır")
        self.assertEqual(devir.kilometre_yuzde(h, "M1 Ses hazır"), (0, 1), "plan sonunda 0/0 değil")
        self.assertEqual(islem.kilometre_adi(self.ayar, "[[M2 Ekran]]"), "M2 Ekran")
        with self.assertRaisesRegex(YhHata, "kilometre taşı yok"):
            islem.kilometre_adi(self.ayar, "M9")
        islem.kilometre_ac(self.ayar, "M2 Ekran ikinci", "x", "x", sira=4)
        with self.assertRaisesRegex(YhHata, "belirsiz"):
            islem.kilometre_adi(self.ayar, "M2")

    def skill_yaz(self, kok: Path, ad: str, on: str) -> None:
        d = kok / ad
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(on, encoding="utf-8", newline="\n")

    def test_skill_tara(self) -> None:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        ev = self.kok / "ev"
        self.skill_yaz(ev / "skills", "pdf", "---\nname: pdf\ndescription: PDF dosyası okuma ve form doldurma\n---\n")
        self.skill_yaz(
            ev / "cache" / "eklenti" / "skills", "grafik", "---\nname: grafik\ndescription: >\n  Veri grafiği çizimi\n---\n"
        )
        self.skill_yaz(ev / "skills", "bos", "on bilgi yok\n")
        koklar = [ev / "skills", ev / "cache", ev / "yok"]
        self.assertEqual({s.ad for s in hat.kurulu_skiller(koklar)}, {"pdf", "grafik", "bos"})
        cikti = hat.skill_tara(self.ayar, "pdf form doldurma", koklar)
        self.assertIn("kurulu: 3 skill, eşleşen 1", cikti)
        self.assertIn("pdf · PDF dosyası", cikti)
        self.assertIn('npx skills find "pdf form doldurma"', cikti)
        self.assertIn("önce kişiye sor", cikti, "varsayılan ag = sor")
        self.assertIn(f"--dugum {self.harita().madde(ids[2]).kod}", cikti, "soru skill aşamasına bağlanır")
        # MOT-BAS-19: önerilen kapanış kanıtı yh bitti'de tanınır (ölçüm)
        satir = next(s for s in cikti.splitlines() if s.startswith("aday yoksa kapanış:"))
        self.assertIn("kullanılır: pdf", satir)
        onerilen = satir.split("--kanit ", 1)[1].strip('"')
        self.assertEqual(kanit.denetle(onerilen, self.kok), ["ölçüm"])
        self.assertIn("grafik", hat.skill_tara(self.ayar, "grafik çizimi", koklar), "blok açıklama okunur")
        with self.assertRaisesRegex(YhHata, "sorgu yok"):
            hat.skill_tara(self.ayar, "", koklar)

    def test_skill_puani_esik(self) -> None:
        # MOT-BAS-6: tek ortak sözcük (text, notes) ilgisiz skill'i eşlemez; İngilizce dolgu sözcüğü sayılmaz
        sorgu = "obsidian notes ile proje haritası, text kartları"
        self.assertEqual(hat.skill_puani(sorgu, "pptx Create slides with speaker notes for the user"), 0.0)
        self.assertEqual(hat.skill_puani(sorgu, "docx Edit text documents"), 0.0, "tek kök yetmez")
        self.assertGreater(hat.skill_puani(sorgu, "obsidian Work with Obsidian notes and canvas"), 0.0)
        self.assertEqual(hat.skill_puani("use the skill when", "use the skill when asked"), 0.0, "yalnız dolgu")
        self.assertEqual(hat.skill_puani("pdf", "pdf PDF reading"), 1.0, "tek kökli sorguda bir kök yeter")
        ev = self.kok / "ev"
        self.skill_yaz(ev / "skills", "pptx", "---\nname: pptx\ndescription: Create slides with speaker notes\n---\n")
        cikti = hat.skill_tara(self.ayar, sorgu, [ev / "skills"])
        self.assertIn("eşleşen 0", cikti)

    def test_benzer_fikir_karti(self) -> None:
        from yolharitasi import bilgi, fikir

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        with self.assertRaisesRegex(YhHata, "amaç kararı yok"):
            hat.benzer(self.ayar)
        bilgi.karar_yaz(self.ayar, "Amaç ne?", "Sesli asistan masaüstü uygulaması", kapsam="proje", konu="amac")
        cikti = hat.benzer(self.ayar)
        asama = self.harita().madde(ids[3])
        self.assertEqual(asama.deger("asama"), "benzer")
        fid = str(asama.deger("fikir"))
        k = fikir.kart_bul(self.ayar, fid)
        self.assertEqual((k.durum, k.boyut), ("taslak", "L"))
        self.assertIn("Sesli asistan", k.yol.read_text(encoding="utf-8"))
        self.assertIn("--tur tersine", cikti, "tersine mühendislik yalnız önerilir, kişiye sorulur")
        self.assertIn("en az 5 depo", cikti)
        self.assertEqual(hat.benzer(self.ayar).split("\n")[0], cikti.split("\n")[0], "ikinci çağrı yeni kart açmaz")
        self.assertEqual(len(fikir.kartlar(self.ayar)), 1)
        from yolharitasi.dogrula import dogrula

        hat_uyari = [b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)]
        self.assertEqual(hat_uyari, [], "hat alanları (hat, asama, kapi, fikir) bilinir")
        fikir._durum_yaz(k, "kanitli")
        self.assertIn(f'--kanit "fikir: {fid} kanitli"', hat.benzer(self.ayar))

    def test_indirme_onayla_iner_yeri_yh_yer(self) -> None:
        from yolharitasi import dosya, suzgec

        ayar_yolu = self.kok / ".yolharitasi.toml"
        ayar_yolu.write_text(ayar_yolu.read_text(encoding="utf-8") + '\n[dosya]\nkok = "veri"\n', encoding="utf-8")
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        asama = self.harita().madde(ids[4])
        self.assertEqual(asama.deger("asama"), "indirme")
        self.assertIn("liste boş", hat.indirme_listesi(self.ayar))
        with self.assertRaisesRegex(YhHata, "indirme türü"):
            hat.indirme_ekle(self.ayar, "Vosk", "program", "https://ornek/vosk.zip")
        model = hat.indirme_ekle(self.ayar, "Vosk modeli", "model", "https://ornek/vosk-tr.zip")
        paket = hat.indirme_ekle(self.ayar, "numpy", "paket", "numpy==2.1")
        red = hat.indirme_ekle(self.ayar, "Büyük veri", "dosya", "https://ornek/veri.bin")
        h = self.harita()
        self.assertEqual([h.madde(k).kutu for k in (model, paket, red)], ["?", "?", "?"], "her indirme kişiye sorulur")
        self.assertIn("kişi onayı bekliyor", hat.indirme_listesi(self.ayar))
        with self.assertRaisesRegex(YhHata, "kişi onayı yok"):
            hat.indirme_kaydet(self.ayar, model, kanit="ölçüm: 1 dosya")
        suzgec.cevap(self.ayar, model, "indir")
        suzgec.cevap(self.ayar, paket, "evet, indir")
        suzgec.cevap(self.ayar, red, "indirilmesin")
        liste = hat.indirme_listesi(self.ayar)
        yer = dosya.motor(self.ayar).yer("indirme", model)
        self.assertEqual(yer, self.kok / "veri" / "10-projeler" / self.ayar.kod.lower() / "indirilen" / model)
        self.assertIn(f"buraya indir {yer}", liste)
        self.assertIn("kapat ile iptal edilir", liste, "istenmeyen toplu kapanışta iptal edilir")
        disari = self.kok / "disari.zip"
        disari.write_bytes(b"x")
        with self.assertRaisesRegex(YhHata, "yer dışında"):
            hat.indirme_kaydet(self.ayar, model, str(disari))
        (yer / "am").mkdir(parents=True)
        (yer / "am" / "final.mdl").write_bytes(b"model" * 10)
        (yer / "README").write_bytes(b"oku")
        cikti = hat.indirme_kaydet(self.ayar, model, str(yer))
        self.assertIn("53 bayt · 2 dosya", cikti)
        m = self.harita().madde(model)
        self.assertNotIn(m.kutu, ("x", "-"), "kaydet kapatmaz; kapanış toplu")
        self.assertEqual(len(str(m.deger("ozet"))), 64)
        with self.assertRaisesRegex(YhHata, f"bekleyen kayıt: {paket}"):
            hat.indirme_kapat(self.ayar)
        self.assertNotIn(self.harita().madde(model).kutu, ("x", "-"), "bekleyen varsa hiçbirine dokunulmaz")
        with self.assertRaisesRegex(YhHata, "paket için --kanit"):
            hat.indirme_kaydet(self.ayar, paket)
        hat.indirme_kaydet(self.ayar, paket, kanit="ölçüm: numpy 2.1.0 kurulu")
        self.assertIn("liste hazır", hat.indirme_listesi(self.ayar))
        self.assertIn("3 kayıt kapandı", hat.indirme_kapat(self.ayar))
        h = self.harita()
        self.assertEqual([h.madde(k).kutu for k in (model, paket, red)], ["x", "x", "-"])
        self.assertIn("sha256", str(h.madde(model).deger("kanit")))
        self.assertIn(h.etkin(h.madde(asama.id)), ("x", "-"), "toplu kapanışla aşama kapanır")
        from yolharitasi.dogrula import dogrula

        self.assertEqual([b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)], [])

    def test_indirme_ilk_kayit_asamayi_erken_kapatmaz(self) -> None:
        from yolharitasi import suzgec

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        asama = ids[4]
        with self.assertRaisesRegex(YhHata, "liste boş"):
            hat.indirme_kapat(self.ayar)
        ilk = hat.indirme_ekle(self.ayar, "numpy", "paket", "numpy==2.1")
        suzgec.cevap(self.ayar, ilk, "indir")
        hat.indirme_kaydet(self.ayar, ilk, kanit="ölçüm: numpy 2.1.0 kurulu")
        h = self.harita()
        self.assertNotIn(h.etkin(h.madde(asama)), ("x", "-"), "tek kayıt kaydedilince aşama açık kalır")
        ikinci = hat.indirme_ekle(self.ayar, "Vosk modeli", "model", "https://ornek/vosk-tr.zip")
        self.assertEqual(self.harita().madde(ikinci).ust.id, asama, "sonradan eklenen aynı aşamaya")
        suzgec.cevap(self.ayar, ikinci, "indirilmesin")
        hat.indirme_kapat(self.ayar)
        h = self.harita()
        self.assertEqual([h.madde(k).kutu for k in (ilk, ikinci)], ["x", "-"])
        self.assertIn(h.etkin(h.madde(asama)), ("x", "-"))
        with self.assertRaisesRegex(YhHata, "açık `indirme` aşaması yok"):
            hat.indirme_ekle(self.ayar, "pandas", "paket", "pandas==2.2")
        with self.assertRaisesRegex(YhHata, "zaten kapalı"):
            hat.indirme_kaydet(self.ayar, ilk, kanit="ölçüm: yeniden")

    def test_dallar_sablon_onay_alan_notlari(self) -> None:
        from yolharitasi import suzgec
        from yolharitasi.ayar import yukle
        from yolharitasi.dogrula import dogrula

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        asama = self.harita().madde(ids[5])
        self.assertEqual(asama.deger("asama"), "dallar")
        bos = hat.dal_listesi_metni(self.ayar)
        self.assertIn("liste boş", bos)
        self.assertIn("ALT-DIL Altyapı ve dil", bos)
        self.assertIn("(yeni kategori Altyapı)", bos, "kategori yoksa adı şablondan")
        self.assertIn("UI-BRK UI-UX ve Brandkit [yuzey, sürekli]", bos, "öneri evresiyle gelir")
        with self.assertRaisesRegex(YhHata, "dal önerisi yok"):
            hat.dal_sor(self.ayar)
        self.assertEqual(hat.dal_sablondan(self.ayar), [f"{asama.kod}-{n}" for n in range(1, 5)])
        self.assertEqual(hat.dal_sablondan(self.ayar), [], "ikinci kez eklenmez")
        with self.assertRaisesRegex(YhHata, "kategori yok: DON"):
            hat.dal_ekle(self.ayar, "Elektronik", "DON-ELK")
        with self.assertRaisesRegex(YhHata, "KAT-ALAN"):
            hat.dal_ekle(self.ayar, "Elektronik", "elektronik")
        don = hat.dal_ekle(self.ayar, "Elektronik", "DON-ELK", "kart, sensör", kategori_ad="Donanım")
        with self.assertRaisesRegex(YhHata, "zaten önerili"):
            hat.dal_ekle(self.ayar, "Yine", "don-elk", kategori_ad="Donanım")
        h0 = self.harita()
        self.assertNotIn(h0.etkin(h0.madde(asama.id)), ("x", "-"), "dal önerileri tek tek eklenince aşama açık kalır")
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(yok\)"):
            hat.dal_uygula(self.ayar)
        hat.dal_sor(self.ayar)
        self.assertEqual(self.harita().madde(asama.id).kutu, "?", "liste tek soruda kişiye")
        self.assertIn("onay: bekliyor", hat.dal_listesi_metni(self.ayar))
        ui = next(c for c in self.harita().madde(asama.id).cocuklar if c.deger("anadal") == "UI-BRK")
        self.assertEqual(ui.deger("evre"), "yuzey")
        suzgec.cevap(self.ayar, asama.id, "TST-OLC çıkar")
        self.assertIn("onay: red", hat.dal_listesi_metni(self.ayar))
        tst = next(c for c in self.harita().madde(asama.id).cocuklar if c.deger("anadal") == "TST-OLC")
        islem.iptal(self.ayar, tst.id, "kişi: çıkar")
        self.assertIn("onay: degisti", hat.dal_listesi_metni(self.ayar), "liste değişince eski cevap geçmez")
        with self.assertRaisesRegex(YhHata, "degisti"):
            hat.dal_uygula(self.ayar)
        hat.dal_sor(self.ayar)
        suzgec.cevap(self.ayar, asama.id, "onayla")
        self.assertIn("yh hat dallar uygula", hat.dal_listesi_metni(self.ayar))
        cikti = hat.dal_uygula(self.ayar)
        self.assertIn("4 alan (UI-BRK, BE-CEK, ALT-DIL, DON-ELK)", cikti)
        self.assertEqual([k.kod for k in self.ayar.kategoriler], ["UI", "BE", "GUV", "ALT", "DON"])
        self.assertTrue((self.ayar.harita / "kategoriler" / "Donanım.md").is_file())
        evre = {k.kod: k.evre for k in yukle(self.ayar.kok).kategoriler}
        self.assertEqual((evre["UI"], evre["BE"], evre["ALT"]), ("yuzey", "cekirdek", "temel"), "uygula evreyi yazar")
        h = self.harita()
        self.assertEqual({n.kod for n in h.notlar if n.kod} >= {"UI-BRK", "BE-CEK", "ALT-DIL", "DON-ELK"}, True)
        elk = next(n for n in h.notlar if n.kod == "DON-ELK")
        self.assertEqual(elk.yol.parent.name, "Donanım")
        self.assertIn("Amaç: kart, sensör", elk.yol.read_text(encoding="utf-8"))
        self.assertIn("kişi: onay K-", str(h.madde(don).deger("kanit")))
        self.assertEqual(h.etkin(h.madde(asama.id)), "x", "öneriler bitince aşama kapanır")
        self.assertEqual([b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)], [])

    def test_amac_sorgusu_yalniz_cevaplar_ilki_amac(self) -> None:
        from yolharitasi import bilgi

        self.assertEqual(hat.amac_sorgusu(self.ayar), "", "amaç kararı yoksa boş")
        bilgi.karar_yaz(self.ayar, "Projenin amacı bu tek cümle mi?", "Sesli not defteri.", "proje", konu="amac")
        bilgi.karar_yaz(self.ayar, "Hangi dil?", "Python", "proje", konu="dil")
        bilgi.karar_yaz(self.ayar, "Kim kullanır?", "Saha  ekibi", "proje", konu="amac")
        bilgi.karar_yaz(self.ayar, "Amaç yine?", "sesli not defteri", "proje", konu="amac")
        sorgu = hat.amac_sorgusu(self.ayar)
        self.assertEqual(sorgu, "Sesli not defteri; Saha ekibi", "yalnız cevaplar, ilki amaç, tekrar yok")
        self.assertNotIn("?", sorgu)
        self.assertIn("Ürün ve amaç: Sesli not defteri; Saha ekibi", hat.tasarim_istemi(self.ayar))

    def test_kararlar_onerili_soru_brandkit_istemi(self) -> None:
        from yolharitasi import bilgi, suzgec
        from yolharitasi.dogrula import dogrula

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        asama = self.harita().madde(ids[6])
        self.assertEqual(asama.deger("asama"), "kararlar")
        bilgi.karar_yaz(self.ayar, "Ürün ne işe yarar?", "Sesli not defteri", "proje", konu="amac")
        liste = hat.kararlar_listesi(self.ayar)
        for konu in ("dil", "altyapi", "tasarim"):
            self.assertIn(f"eksik {konu}", liste)
        self.assertIn("brandkit yok", liste)
        self.assertIn("Sesli not defteri", hat.tasarim_istemi(self.ayar), "istem amaçtan beslenir")
        with self.assertRaisesRegex(YhHata, "en az 2 --secenek"):
            hat.karar_ekle(self.ayar, "dil", "Hangi dil?", ["Python"], "Python")
        bilgi.karar_yaz(self.ayar, "Bütün projelerde dil ne?", "Python", "proje", konu="dil")
        cikti = hat.karar_ekle(self.ayar, "dil", "Hangi programlama dili?", ["Python", "Go"], "Python", "stdlib yeter")
        self.assertIn("CEVAP: Python", cikti, "önceki karar sorulmaz")
        alt = hat.karar_ekle(self.ayar, "altyapi", "Veri nerede saklansın?", ["SQLite", "dosya"], "SQLite")
        kod = alt.split()[0]
        self.assertEqual(self.harita().madde(kod).kutu, "?")
        with self.assertRaisesRegex(YhHata, "konu zaten açık"):
            hat.karar_ekle(self.ayar, "altyapi", "Yine?", ["a", "b"], "a")
        with self.assertRaisesRegex(YhHata, "şablon konusu eksik: tasarim"):
            hat.karar_kapat(self.ayar)
        (self.kok / "marka").mkdir()
        (self.kok / "marka" / "renkler.md").write_text("# renkler", encoding="utf-8")
        self.assertIn("brandkit izi: marka", hat.kararlar_listesi(self.ayar))
        hat.karar_gec(self.ayar, "tasarim", "kişi: arayüz yok, komut satırı")
        with self.assertRaisesRegex(YhHata, f"cevapsız konu: {kod}"):
            hat.karar_kapat(self.ayar)
        self.assertNotEqual(self.harita().etkin(self.harita().madde(asama.id)), "x", "konular kapat'a kadar açık")
        suzgec.cevap(self.ayar, kod, "SQLite")
        self.assertIn("cevaplandı", hat.kararlar_listesi(self.ayar))
        self.assertIn("altyapi", {k.konu for k in bilgi.kararlar(self.ayar)}, "konu cevap kararına geçer")
        self.assertIn("aşama kapandı", hat.karar_kapat(self.ayar))
        h = self.harita()
        self.assertEqual(h.etkin(h.madde(asama.id)), "x")
        self.assertTrue(str(h.madde(kod).deger("kanit")).startswith("kişi: karar K-"))
        tas = next(c for c in h.madde(asama.id).cocuklar if c.deger("konu") == "tasarim")
        self.assertEqual(h.etkin(tas), "-", "geçilen konu iptal")
        self.assertEqual([b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)], [])

    def test_yon_secimi_amactan_uc_yon_tek_soru(self) -> None:
        from yolharitasi import bilgi
        from yolharitasi.cli import main

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        bilgi.karar_yaz(self.ayar, "Ürün ne işe yarar?", "Saha ekibi için sesli not defteri", "proje", konu="amac")
        istem = hat.tasarim_istemi(self.ayar)
        self.assertIn("Saha ekibi için sesli not defteri", istem, "istem amaçtan beslenir")
        for n in (1, 2, 3):
            self.assertIn(f"YÖN {n}:", istem, "her yön tek satır, seçenek olarak kopyalanır")
        self.assertIn("yh hat kararlar yon", istem)
        self.assertIn("hat kararlar yon", hat.kararlar_listesi(self.ayar))
        with self.assertRaisesRegex(YhHata, "tam 3 ayrı"):
            hat.yon_sec(self.ayar, ["Sakin — yumuşak", "Teknik — net"])
        with self.assertRaisesRegex(YhHata, "tam 3 ayrı"):
            hat.yon_sec(self.ayar, ["A — x", "a — x", "B — y"])
        with self.assertRaisesRegex(YhHata, "öneri seçeneklerden"):
            hat.yon_sec(self.ayar, ["A — x", "B — y", "C — z"], oneri="D")
        yonler = ["YÖN 1: Saha — sağlam, büyük dokunma", "YÖN 2: Sakin — yumuşak", "YÖN 3: Oyunsu — canlı"]
        cikti = hat.yon_sec(self.ayar, yonler, oneri="YÖN 2: Sakin — yumuşak")
        self.assertIn("[?] kişiye: Tasarım dili hangi yönde olsun?", cikti, "tek soru kişiye gider")
        self.assertIn("öneri Sakin — yumuşak", cikti, "YÖN öneki atılır, öneri seçilen")
        kod = cikti.split()[0]
        m = self.harita().madde(kod)
        self.assertEqual((m.kutu, m.deger("konu")), ("?", "tasarim"))
        with self.assertRaisesRegex(YhHata, "konu zaten açık: tasarim"):
            hat.yon_sec(self.ayar, yonler)
        self.assertEqual(main(["--kok", str(self.kok), "hat", "kararlar", "yon", "--secenek", "a"]), 2, "CLI eksik yön reddi")

    def test_yon_secimi_brandkit_varsa_uretilmez(self) -> None:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        (self.kok / "brand").mkdir()
        with self.assertRaisesRegex(YhHata, "brandkit izi var: brand"):
            hat.yon_sec(self.ayar, ["A — x", "B — y", "C — z"])

    def test_maddeler_dal_sirayla_onay_harita_sayfasi(self) -> None:
        from unittest import mock

        from yolharitasi import cizim, gorunum, harita_sayfa, suzgec
        from yolharitasi.dogrula import dogrula

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        asama = self.harita().madde(ids[12])
        self.assertEqual(asama.deger("asama"), "maddeler")
        self.assertIn("Onaylı ana dallar: yok", hat.maddeler_listesi(self.ayar))
        with self.assertRaisesRegex(YhHata, "ana dal yok"):
            hat.maddeler_ac(self.ayar)
        self.assertFalse(cizim.agac_maddeli(self.harita()), "aşama başlamadan canvas alt dal taşımaz")
        dal = self.harita().madde(ids[5])
        hat.dal_ekle(self.ayar, "Brandkit", "UI-BRK", "renk, yazı")
        hat.dal_ekle(self.ayar, "Çekirdek", "BE-CEK")
        hat.dal_sor(self.ayar)
        suzgec.cevap(self.ayar, dal.id, "onayla")
        hat.dal_uygula(self.ayar)
        with self.assertRaisesRegex(YhHata, "alan notu yok: XX-YOK"):
            hat.maddeler_ac(self.ayar, "XX-YOK")
        self.assertEqual(hat.maddeler_ac(self.ayar), ["UI-BRK", "BE-CEK"], "onaylı dallar not sırasıyla")
        self.assertEqual(hat.maddeler_ac(self.ayar), [], "ikinci kez açılmaz")
        ui, be = self.harita().madde(asama.id).cocuklar
        self.assertEqual(be.bagimli, [ui.id], "dallar sırayla")
        self.assertTrue(cizim.agac_maddeli(self.harita()))
        with self.assertRaisesRegex(YhHata, "UI-BRK dalında alt dal yok"):
            hat.maddeler_sor(self.ayar)
        renk = islem.ekle(self.ayar, "UI-BRK", "Renk paleti")
        acik = islem.ekle(self.ayar, None, "Açık tema renkleri", ust=renk)
        islem.ekle(self.ayar, "BE-CEK", "Veri modeli", alanlar={"dosyalar": "model.py"})
        liste = hat.maddeler_listesi(self.ayar)
        self.assertIn("UI-BRK: 1 alt dal, 1 madde · sırada · onay: yok", liste)
        self.assertIn("BE-CEK: 1 alt dal, 0 madde · bekler", liste, "sonraki dal öncekinden önce sorulmaz")
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(yok\)"):
            hat.maddeler_kapat(self.ayar, ac=False)
        # MOT-BAS-110b: dosya listesi olmayan yaprak varken soru açılmaz; eksik yaprak ve tahmin söylenir
        with self.assertRaises(YhHata) as ctx:
            hat.maddeler_sor(self.ayar)
        hata = str(ctx.exception)
        self.assertIn("1 yaprakta dosya listesi yok, onay sorusu açılmadı", hata)
        self.assertIn("Açık tema renkleri: dosya listesi yok, tahmin", hata, "yaprak ve tahmin")
        self.assertNotIn("Renk paleti:", hata, "alt maddesi olan üst yaprak sayılmaz")
        self.assertNotEqual(self.harita().madde(ui.id).kutu, "?", "soru açılmadı")
        from yolharitasi.bicim import alan_yaz

        m = self.harita().madde(acik)
        alan_yaz(m.alan.satirlar, m, "dosyalar", "tema.py")
        elle_yaz(m.alan.yol, m.alan.satirlar)
        cikti = hat.maddeler_sor(self.ayar)
        self.assertNotIn("uyarı:", cikti, "tek yaprakta sıra uyarısı yok")
        self.assertIn("dal genişliği: tavan", cikti, "MOT-BAS-112a: onayda ajan sayısı")
        self.assertIn("file:///", cikti)
        self.assertEqual(self.harita().madde(ui.id).kutu, "?", "dal ağacı tek soruda kişiye")
        with self.assertRaisesRegex(YhHata, "zaten kişide"):
            hat.maddeler_sor(self.ayar)
        suzgec.cevap(self.ayar, ui.id, "değiştir: koyu tema da olsun")
        self.assertIn("onay: red", hat.maddeler_listesi(self.ayar))
        islem.ekle(self.ayar, None, "Koyu tema renkleri", ust=renk, alanlar={"dosyalar": "tema.py"})
        self.assertIn("onay: degisti", hat.maddeler_listesi(self.ayar), "ağaç değişince eski cevap geçmez")
        cikti = hat.maddeler_sor(self.ayar)
        self.assertIn("uyarı: UI-BRK-1b Koyu tema renkleri: kardeş sırası yok", cikti, "sırasız kardeş uyarısı")
        suzgec.cevap(self.ayar, ui.id, "onayla")
        cikti = hat.maddeler_kapat(self.ayar, ac=False)
        self.assertIn("sıradaki dal BE-CEK", cikti)
        self.assertIn("kişi: onay K-", str(self.harita().madde(ui.id).deger("kanit")))
        self.assertIn("1 alt dal, 2 madde", str(self.harita().madde(ui.id).deger("kanit")))
        gorunum.uret(self.ayar)  # her durum değişikliğindeki üretim
        self.assertFalse((self.ayar.harita / "Harita.canvas").exists(), "canvas üretilmez")
        self.assertIn("Renk paleti", (self.ayar.durum_dizini / "Harita.html").read_text(encoding="utf-8"), "sayfada alt dal")
        hat.maddeler_sor(self.ayar)
        suzgec.cevap(self.ayar, be.id, "onayla")
        with mock.patch.object(harita_sayfa, "ACICI") as ac, mock.patch.dict("os.environ", {"YH_TARAYICI": "1"}):
            cikti = hat.maddeler_kapat(self.ayar)
        ac.assert_called_once()
        self.assertIn("Harita.html", ac.call_args.args[0])
        self.assertIn("aşama kapandı", cikti)
        self.assertEqual(self.harita().etkin(self.harita().madde(asama.id)), "x", "son dal kapanınca aşama biter")
        self.assertEqual([b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)], [])

    def duzen_asamasi(self) -> str:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        asama = next(i for i in ids[1:] if self.harita().madde(i).deger("asama") == "duzen")
        return asama

    def test_duzen_klasor_iskeleti_claude_md_onayli_yazim(self) -> None:
        from yolharitasi import bilgi, suzgec
        from yolharitasi.dogrula import dogrula
        from yolharitasi.saglik import BLOK_BAS

        asama = self.duzen_asamasi()
        liste = hat.duzen_listesi(self.ayar)
        self.assertIn("Şablon önerileri", liste)
        self.assertIn("src/ · kaynak kod", liste)
        for kotu, neden in [
            ("../dis", "göreli"),
            ("C:/x", "göreli"),
            ("/kok", "göreli"),
            (".git/hooks", ".git"),
            ("yol-haritasi/ek", "kasasında"),
            ("çekirdek/alt", "korunan yol"),
        ]:
            with self.assertRaisesRegex(YhHata, neden):
                hat.duzen_ekle(self.ayar, kotu)
        self.assertEqual(len(hat.duzen_sablondan(self.ayar)), 4)
        self.assertEqual(hat.duzen_sablondan(self.ayar), [], "ikinci kez eklenmez")
        hat.duzen_ekle(self.ayar, "motor\\yolharitasi", "Python paketi")
        with self.assertRaisesRegex(YhHata, "zaten önerili"):
            hat.duzen_ekle(self.ayar, "motor/yolharitasi/")
        with self.assertRaisesRegex(YhHata, "taslağı yok"):
            hat.duzen_sor(self.ayar)
        bilgi.karar_yaz(self.ayar, "Hangi dil?", "Python 3.12, yalnız stdlib", kapsam="proje", konu="dil")
        bilgi.karar_yaz(self.ayar, "Amaç?", "Tek cümle amaç", kapsam="proje", konu="amac")
        cikti = hat.duzen_taslak(self.ayar)
        self.assertNotIn("CLAUDE.md var", cikti)
        with self.assertRaisesRegex(YhHata, "taslak var"):
            hat.duzen_taslak(self.ayar)
        t = next(c for c in self.harita().madde(asama).cocuklar if c.deger("taslak"))
        taslak = self.kok / str(t.deger("taslak"))
        metin = taslak.read_text(encoding="utf-8")
        for parca in [
            "Amaç: Tek cümle amaç",
            "**Dil:** Python 3.12",
            "`motor/yolharitasi/` Python paketi",
            "**Sınır:**",
            BLOK_BAS,
        ]:
            self.assertIn(parca, metin)
        self.assertNotIn("Sıradaki iş:", metin, "skill'in işi CLAUDE.md'de tekrar edilmez (§12)")
        self.assertIn("onay: yok", hat.duzen_listesi(self.ayar))
        self.assertIn("[?] onay sorusu", hat.duzen_sor(self.ayar))
        self.assertEqual(self.harita().madde(asama).kutu, "?", "her zaman kişiye")
        with self.assertRaisesRegex(YhHata, "zaten kişide"):
            hat.duzen_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        self.assertIn("onay: onay", hat.duzen_listesi(self.ayar))
        taslak.write_text(metin.replace("<!-- taslak:bitir -->", "- Ek kural.\n<!-- taslak:bitir -->"), encoding="utf-8")
        self.assertIn("onay: degisti", hat.duzen_listesi(self.ayar), "taslak onaydan sonra değişince onay geçmez")
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(degisti\)"):
            hat.duzen_uygula(self.ayar)
        self.assertFalse((self.kok / "src").exists(), "onaysız klasör açılmaz")
        self.assertFalse((self.kok / "CLAUDE.md").exists(), "onaysız CLAUDE.md yazılmaz")
        hat.duzen_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        cikti = hat.duzen_uygula(self.ayar)
        self.assertIn("5 klasör açıldı", cikti)
        self.assertTrue((self.kok / "src" / ".gitkeep").is_file())
        self.assertTrue((self.kok / "motor" / "yolharitasi").is_dir())
        claude = (self.kok / "CLAUDE.md").read_bytes()
        self.assertNotIn(b"\r\n", claude, "LF")
        self.assertTrue(claude.decode("utf-8").startswith("# Örnek: depo kuralları"))
        self.assertIn("- Ek kural.", claude.decode("utf-8"), "kişinin düzenlediği taslak yazılır")
        h = self.harita()
        self.assertEqual(h.etkin(h.madde(asama)), "x", "aşama kendiliğinden kapanır")
        self.assertIn("CLAUDE.md yazıldı", str(h.madde(t.id).deger("kanit")))
        self.assertEqual([b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)], [])

    def test_duzen_var_olan_claude_md_ustune_yazilmaz(self) -> None:
        from yolharitasi import suzgec
        from yolharitasi.saglik import BLOK_BAS

        (self.kok / "CLAUDE.md").write_text("# Eski kurallar\n\n## 1. Sınır\n- push sorulur\n", encoding="utf-8")
        (self.kok / "src").mkdir()
        asama = self.duzen_asamasi()
        hat.duzen_ekle(self.ayar, "src", "kaynak")
        self.assertIn("CLAUDE.md var", hat.duzen_taslak(self.ayar))
        hat.duzen_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        cikti = hat.duzen_uygula(self.ayar)
        self.assertIn("0 klasör açıldı", cikti)
        self.assertFalse((self.kok / "src" / ".gitkeep").exists(), "var olan klasöre dokunulmaz")
        metin = (self.kok / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("# Eski kurallar", metin)
        self.assertIn("- push sorulur", metin)
        self.assertIn(BLOK_BAS, metin)
        self.assertNotIn("depo kuralları", metin, "taslağın geri kalanı elle taşınır")
        kanitlar = [str(c.deger("kanit")) for c in self.harita().madde(asama).cocuklar]
        self.assertTrue(any("klasör vardı src/" in k for k in kanitlar))

    # --- test aşaması (MOT-BAS-1l) ---

    def hat_test_asamasi(self) -> tuple[list[str], str]:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        return ids, next(i for i in ids[1:] if self.harita().madde(i).deger("asama") == "test")

    def kalan_asamalari_bitir(self, ids: list[str]) -> None:
        for i in ids[1:]:
            m = self.harita().madde(i)
            if self.harita().etkin(m) in "x-":
                continue
            if m.deger("kapi"):
                yeniden.ayarla(self.ayar, i, "onay", "kişi", "plan kapanışı onaylandı")
            islem.basla(self.ayar, i)
            islem.bitti(self.ayar, i, "kişi: aşama tamam")

    def test_test_komutlar_bitti_tanimi_onay_tarif_iskelet(self) -> None:
        from yolharitasi import bilgi, suzgec
        from yolharitasi.ayar import yukle
        from yolharitasi.dogrula import dogrula
        from yolharitasi.sira import sirala

        ids, asama = self.hat_test_asamasi()
        self.assertIn("öneri de yok", hat.test_listesi(self.ayar), "dil kararı yokken şablon önerisi yok")
        bilgi.karar_yaz(self.ayar, "Hangi dil?", "Python 3.12, yalnız stdlib", kapsam="proje", konu="dil")
        liste = hat.test_listesi(self.ayar)
        self.assertIn("test: `python -m unittest discover -s tests -t .` (şablon (python))", liste)
        self.assertNotIn("npm test", liste, "başka dilin komutu önerilmez")
        with self.assertRaisesRegex(YhHata, "küçük harf"):
            hat.test_ekle(self.ayar, "Test Adı", "x")
        with self.assertRaisesRegex(YhHata, "komut boş"):
            hat.test_ekle(self.ayar, "test", " `` ")
        with self.assertRaisesRegex(YhHata, "komut önerisi yok"):
            hat.test_sor(self.ayar)
        self.assertEqual(len(hat.test_sablondan(self.ayar)), 3)
        self.assertEqual(hat.test_sablondan(self.ayar), [], "ikinci kez eklenmez")
        with self.assertRaisesRegex(YhHata, "zaten önerili"):
            hat.test_ekle(self.ayar, "lint", "ruff check motor")
        liste = hat.test_listesi(self.ayar)
        for parca in ["3 komut", "onay: yok", "bitti tanımı (ayar", "Kabul ölçütü", "`test N/N`", "BE-HAT alanında"]:
            self.assertIn(parca, liste)
        self.assertIn("2 madde", hat.test_tanim(self.ayar, "- Kabul sınandı; test N/N kanıtı maddede"))
        self.assertIn("bitti tanımı (aşama", hat.test_listesi(self.ayar))
        self.assertIn("iskelet BE-SES", hat.test_sor(self.ayar, alan="BE-SES"))
        self.assertEqual(self.harita().madde(asama).kutu, "?", "her zaman kişiye")
        with self.assertRaisesRegex(YhHata, "zaten kişide"):
            hat.test_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        self.assertIn("onay: onay", hat.test_listesi(self.ayar))
        hat.test_tanim(self.ayar, "Kabul sınandı; test N/N kanıtı maddede; lint temiz")
        self.assertIn("onay: degisti", hat.test_listesi(self.ayar), "bitti tanımı onaydan sonra değişince onay geçmez")
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(degisti\)"):
            hat.test_uygula(self.ayar)
        self.assertNotIn("[tarif]", (self.kok / ".yolharitasi.toml").read_text(encoding="utf-8"), "onaysız yazılmaz")
        hat.test_sor(self.ayar)  # iskelet yeri sorulan alanda kalır
        suzgec.cevap(self.ayar, asama, "onayla")
        cikti = hat.test_uygula(self.ayar)
        for parca in ["[tarif] 3 komut", "bitti tanımı 3 madde", "aşama kapandı"]:
            self.assertIn(parca, cikti)
        ayar = yukle(self.kok)
        self.assertEqual(ayar.ham["tarif"]["test"], "python -m unittest discover -s tests -t .")
        self.assertEqual(ayar.ham["tarif"]["tip"], "mypy src")
        self.assertIn("- lint temiz", ayar.bitti_tanimi)
        self.assertNotIn(b"\r\n", (self.kok / ".yolharitasi.toml").read_bytes())
        h = self.harita()
        self.assertEqual(h.etkin(h.madde(asama)), "x", "aşama kendiliğinden kapanır")
        isk = next(m for m in h.maddeler.values() if m.deger("iskelet") == "test")
        self.assertEqual(isk.alan.kod, "BE-SES")
        self.assertEqual(isk.deger("oncelik"), "P0")
        self.assertEqual(isk.alanlar["dogrulama"][0], "python -m unittest discover -s tests -t .", "test komutu önde")
        self.assertEqual(len(isk.alanlar["dogrulama"]), 3)
        self.assertIn(f"iskelet {isk.kod}", str(h.madde(asama).cocuklar[0].deger("kanit")))
        self.assertEqual([b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)], [])
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            islem.basla(self.ayar, isk.id)
        self.kalan_asamalari_bitir(ids)
        self.assertEqual(sirala(self.harita())[0].id, isk.id, "kod kapısı açılınca ilk iş test iskeleti")

    def test_test_iskelet_komutlar_gecmeden_kapanmaz_toml_korunur(self) -> None:
        import sys

        from yolharitasi import suzgec
        from yolharitasi.ayar import yukle

        ayar_yolu = self.kok / ".yolharitasi.toml"
        ayar_yolu.write_text(
            ayar_yolu.read_text(encoding="utf-8")
            + '\n[tarif]\ntest = "eski"\ncalistir = "py app.py"\n\n[bitti]\ntanim = """\n- eski\n"""\nzaman_asimi = 60\n',
            encoding="utf-8",
            newline="\n",
        )
        ids, asama = self.hat_test_asamasi()
        self.assertIn("test: `eski` (ayar)", hat.test_listesi(self.ayar), "projede bilinen komut önerilir")
        komut = f'"{sys.executable}" -c "import pathlib,sys; sys.exit(0 if pathlib.Path(\'tests\').is_dir() else 1)"'
        hat.test_ekle(self.ayar, "test", komut)
        hat.test_tanim(self.ayar, "Komutlar geçti")
        hat.test_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        self.assertIn("iskelet BE-HAT", hat.test_uygula(self.ayar), "TST alanı yoksa hattın alanı")
        ayar = yukle(self.kok)
        self.assertEqual(ayar.ham["tarif"], {"test": komut, "calistir": "py app.py"}, "öteki anahtarlar kalır")
        self.assertEqual(ayar.bitti_tanimi, "- Komutlar geçti\n")
        self.assertEqual(ayar.zaman_asimi, 60, "çok satırlı değerin ardındaki anahtar bozulmaz")
        with self.assertRaisesRegex(YhHata, "TOML bozulurdu"):
            hat._toml_bolum_yaz(ayar, "tarif", {"test": "x", "calistir = 1\n[": "y"})
        self.assertEqual(yukle(self.kok).ham["tarif"]["test"], komut, "bozuk yazımda dosyaya dokunulmaz")
        self.kalan_asamalari_bitir(ids)
        isk = next(m for m in self.harita().maddeler.values() if m.deger("iskelet") == "test")
        islem.basla(self.ayar, isk.id)
        with self.assertRaisesRegex(YhHata, "doğrulama geçmedi"):
            islem.bitti(self.ayar, isk.id, "test 1/1")
        (self.kok / "tests").mkdir()
        islem.bitti(self.ayar, isk.id, "test 1/1")
        self.assertEqual(self.harita().etkin(self.harita().madde(isk.id)), "x")

    # --- hesap aşaması (MOT-BAS-1m) ---

    def hat_hesap_asamasi(self) -> tuple[list[str], str]:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        return ids, next(i for i in ids[1:] if self.harita().madde(i).deger("asama") == "hesap")

    def test_hesap_kalemler_gizli_lisans_onay_env(self) -> None:
        from yolharitasi import suzgec
        from yolharitasi.ayar import yukle
        from yolharitasi.dogrula import dogrula

        (self.kok / ".env").write_text("OPENAI_API_KEY=gercek-deger\n", encoding="utf-8")
        (self.kok / ".env.example").write_text("# örnek\nDB_URL=\n", encoding="utf-8", newline="\n")
        ids, asama = self.hat_hesap_asamasi()
        liste = hat.hesap_listesi(self.ayar)
        for parca in ["0 kalem", "Kontrol listesi", "anahtar: API", ".env git dışı: hayır", "kalemsiz: DB_URL", "öneri MIT"]:
            self.assertIn(parca, liste)
        self.assertNotIn("OPENAI_API_KEY", liste, ".env okunmaz")
        with self.assertRaisesRegex(YhHata, "hesap türü"):
            hat.hesap_ekle(self.ayar, "OpenAI", "kart", "0")
        with self.assertRaisesRegex(YhHata, "değer yazılmaz: OPENAI_API_KEY$"):
            hat.hesap_ekle(self.ayar, "OpenAI", "anahtar", "0", gizli="OPENAI_API_KEY=sk-gizli")
        with self.assertRaisesRegex(YhHata, "BÜYÜK_HARF"):
            hat.hesap_ekle(self.ayar, "OpenAI", "anahtar", "0", gizli="openai_key")
        with self.assertRaisesRegex(YhHata, "maliyet gerekli"):
            hat.hesap_ekle(self.ayar, "OpenAI", "anahtar", " ")
        hat.hesap_ekle(self.ayar, "OpenAI API", "anahtar", "20 USD/ay", gizli="OPENAI_API_KEY")
        hat.hesap_ekle(self.ayar, "Postgres (Neon)", "barindirma", "0 (ücretsiz katman)", gizli="DB_URL,OPENAI_API_KEY")
        with self.assertRaisesRegex(YhHata, "kalem zaten var"):
            hat.hesap_ekle(self.ayar, "openai api", "anahtar", "0")
        with self.assertRaisesRegex(YhHata, "lisans önerisi yok"):
            hat.hesap_sor(self.ayar)
        with self.assertRaisesRegex(YhHata, "SPDX"):
            hat.hesap_lisans(self.ayar, "MIT lisansı")
        hat.hesap_lisans(self.ayar, "MIT")
        with self.assertRaisesRegex(YhHata, "zaten önerili: MIT"):
            hat.hesap_lisans(self.ayar, "Apache-2.0")
        liste = hat.hesap_listesi(self.ayar)
        for parca in ["2 kalem", "onay: yok", "ücretli: anahtar: OpenAI API (20 USD/ay)", "gizli adlar: OPENAI_API_KEY, DB_URL"]:
            self.assertIn(parca, liste)
        self.assertNotIn("Neon", liste.split("ücretli:")[1].split("\n")[0], "0 maliyet ücretli sayılmaz")
        self.assertIn("1 ücretli, 2 gizli ad, lisans MIT", hat.hesap_sor(self.ayar))
        self.assertEqual(self.harita().madde(asama).kutu, "?", "her zaman kişiye")
        with self.assertRaisesRegex(YhHata, "zaten kişide"):
            hat.hesap_sor(self.ayar)
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(bekliyor\)"):
            hat.hesap_uygula(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        self.assertIn("onay: onay", hat.hesap_listesi(self.ayar))
        hat.hesap_ekle(self.ayar, "Alan adı", "alanadi", "12 USD/yıl")
        self.assertIn("onay: degisti", hat.hesap_listesi(self.ayar), "kalem onaydan sonra eklenince onay geçmez")
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(degisti\)"):
            hat.hesap_uygula(self.ayar)
        self.assertFalse((self.kok / ".gitignore").exists(), "onaysız yazılmaz")
        hat.hesap_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        cikti = hat.hesap_uygula(self.ayar)
        for parca in [".env.example +1 ad", ".gitignore +.env", "[proje] lisans MIT", "LICENSE maddesi", "aşama kapandı"]:
            self.assertIn(parca, cikti)
        ornek = (self.kok / ".env.example").read_bytes()
        self.assertEqual(ornek.decode("utf-8"), "# örnek\nDB_URL=\nOPENAI_API_KEY=\n", "yalnız eksik ad, değer yok, LF")
        self.assertTrue(hat.env_yok_sayiliyor(self.kok))
        self.assertEqual((self.kok / ".env").read_text(encoding="utf-8"), "OPENAI_API_KEY=gercek-deger\n", ".env'e dokunulmaz")
        ayar = yukle(self.kok)
        self.assertEqual(ayar.ham["proje"]["lisans"], "MIT")
        self.assertEqual(ayar.ham["proje"]["kod"], "ÖR", "öteki anahtarlar kalır")
        h = self.harita()
        self.assertEqual(h.etkin(h.madde(asama)), "x", "aşama kendiliğinden kapanır")
        lic = next(m for m in h.maddeler.values() if m.deger("iskelet") == "lisans")
        self.assertEqual(lic.alan.kod, "BE-HAT", "BEL alanı yoksa hattın alanı")
        self.assertIn("kişi: onay", str(h.madde(asama).cocuklar[0].deger("kanit")))
        self.assertEqual([b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)], [])
        with self.assertRaisesRegex(YhHata, "kod kapısı"):
            islem.basla(self.ayar, lic.id)
        self.kalan_asamalari_bitir(ids)
        islem.basla(self.ayar, lic.id)
        (self.kok / "LICENSE").write_text("MIT License\n", encoding="utf-8")
        islem.bitti(self.ayar, lic.id, "dosya: LICENSE")

    def test_hesap_kalemsiz_kapali_lisans_var_olan_gitignore(self) -> None:
        from yolharitasi import suzgec

        (self.kok / ".gitignore").write_text("node_modules/\n.env*\n!.env.example\n", encoding="utf-8")
        self.assertTrue(hat.env_yok_sayiliyor(self.kok), "desen + olumsuz satır")
        (self.kok / "LICENSE").write_text("Apache License\nVersion 2.0, January 2004\n", encoding="utf-8")
        self.assertEqual(hat.lisans_bul(self.kok), ("LICENSE", "Apache-2.0"))
        _, asama = self.hat_hesap_asamasi()
        self.assertIn("öneri Apache-2.0", hat.hesap_listesi(self.ayar), "var olan lisans önerilir")
        hat.hesap_lisans(self.ayar, "Kapalı")
        self.assertIn("0 kalem, 0 ücretli, 0 gizli ad, lisans kapali", hat.hesap_sor(self.ayar))
        suzgec.cevap(self.ayar, asama, "onayla")
        cikti = hat.hesap_uygula(self.ayar)
        self.assertIn("[proje] lisans kapali", cikti)
        self.assertNotIn(".gitignore", cikti, "gizli ad yoksa dokunulmaz")
        self.assertNotIn("LICENSE maddesi", cikti)
        self.assertFalse((self.kok / ".env.example").exists())
        self.assertEqual(self.harita().etkin(self.harita().madde(asama)), "x")
        self.assertTrue(hat.ucretsiz("Ücretsiz") and hat.ucretsiz("0,00 TL") and not hat.ucretsiz("10 USD/ay"))

    # --- risk aşaması (MOT-BAS-1n) ---

    def hat_risk_asamasi(self) -> tuple[list[str], str]:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        asama = next(i for i in ids[1:] if self.harita().madde(i).deger("asama") == "risk")
        for i in ids[1 : ids.index(asama)]:
            islem.basla(self.ayar, i)
            islem.bitti(self.ayar, i, "kişi: aşama tamam")
        return ids, asama

    def test_risk_deneme_kanitla_karar_olur_asama_kapanir(self) -> None:
        from yolharitasi.bilgi import kararlar_bul
        from yolharitasi.dogrula import dogrula
        from yolharitasi.sira import kod_kapisi

        ids, asama = self.hat_risk_asamasi()
        liste = hat.risk_listesi(self.ayar)
        for parca in ["0 deneme", "Kontrol listesi", "basarim: hız", "risk yok --neden"]:
            self.assertIn(parca, liste)
        with self.assertRaisesRegex(YhHata, "tek sözcük"):
            hat.risk_ekle(self.ayar, "ses tanıma", "Vosk Türkçe yeter mi?", "WER < %15")
        with self.assertRaisesRegex(YhHata, "--olcut gerekli"):
            hat.risk_ekle(self.ayar, "ses", "Vosk Türkçe yeter mi?", " ")
        with self.assertRaisesRegex(YhHata, "zaman kutusu"):
            hat.risk_ekle(self.ayar, "ses", "Vosk Türkçe yeter mi?", "WER < %15", sure="biraz")
        ses = hat.risk_ekle(self.ayar, "ses", "Vosk Türkçe yeter mi?", "10 kayıtta WER < %15", sure="2sa")
        db = hat.risk_ekle(self.ayar, "db", "SQLite 100k not FTS < 50 ms mi?", "arama < 50 ms")
        with self.assertRaisesRegex(YhHata, "zaten açık: ses"):
            hat.risk_ekle(self.ayar, "ses", "başka soru", "x")
        h = self.harita()
        self.assertIsNone(kod_kapisi(h, h.madde(ses)), "deneme aşamanın altında: kod kapısına takılmaz")
        self.assertIn("ölçüt: 10 kayıtta WER < %15 · süre 2sa", hat.risk_listesi(self.ayar))
        with self.assertRaisesRegex(YhHata, "deneme maddesi var"):
            hat.risk_yok(self.ayar, "gerek yok")
        with self.assertRaisesRegex(YhHata, "açık deneme"):
            hat.risk_kapat(self.ayar)
        with self.assertRaisesRegex(YhHata, "yalnız kişi"):
            hat.risk_sonuc(self.ayar, ses, "evet: Vosk", "kişi: bence olur")
        with self.assertRaisesRegex(YhHata, "kanıt dosyası yok"):
            hat.risk_sonuc(self.ayar, ses, "evet: Vosk", "dosya: deneme/ses.txt")
        with self.assertRaisesRegex(YhHata, "deneme maddesi değil"):
            hat.risk_sonuc(self.ayar, asama, "evet", "ölçüm WER 9")
        self.assertEqual(self.harita().etkin(self.harita().madde(ses)), " ", "geçersiz kanıtta madde açık kalır")
        self.assertEqual(list((self.kok / "yol-haritasi").rglob("K-*.md")), [], "geçersiz kanıtta karar yazılmaz")
        cikti = hat.risk_sonuc(self.ayar, ses, "evet: Vosk küçük Türkçe model kullanılır", "ölçüm: 10 kayıtta WER 9")
        self.assertIn("1 deneme açık", cikti)
        m = self.harita().madde(ses)
        k = kararlar_bul(self.ayar, str(m.deger("karar")))
        self.assertEqual((k.kaynak, k.konu), ("deneme", "ses"))
        self.assertIn("Vosk küçük", k.cevap)
        self.assertIn("ölçüm: 10 kayıtta WER 9 · karar K-", str(m.deger("kanit")))
        with self.assertRaisesRegex(YhHata, "zaten kapandı"):
            hat.risk_sonuc(self.ayar, ses, "x", "ölçüm 1")
        self.assertIn("aşama kapandı", hat.risk_sonuc(self.ayar, db, "evet: SQLite FTS5", "ölçüm: 100k notta 12 ms"))
        h = self.harita()
        self.assertEqual(h.etkin(h.madde(asama)), "x", "son deneme kapanınca aşama kendiliğinden")
        self.assertEqual([b for b in dogrula(self.ayar) if "bilinmeyen alan" in str(b)], [])
        self.assertEqual(h.madde(ids[ids.index(asama) + 1]).deger("asama"), "maddeler", "sonra plan sürer")

    def test_risk_yok_kisiye_sorulur_onayla_kapanir_red_deneme_ister(self) -> None:
        from yolharitasi import suzgec

        _, asama = self.hat_risk_asamasi()
        with self.assertRaisesRegex(YhHata, "risk yok kararı da yok"):
            hat.risk_kapat(self.ayar)
        with self.assertRaisesRegex(YhHata, "--neden gerekli"):
            hat.risk_yok(self.ayar, " ")
        self.assertIn("[?] kişiye", hat.risk_yok(self.ayar, "yalnız stdlib, hepsi önceki projede denendi"))
        self.assertEqual(self.harita().madde(asama).kutu, "?")
        with self.assertRaisesRegex(YhHata, "kişide bekliyor"):
            hat.risk_ekle(self.ayar, "ses", "soru", "ölçüt")
        with self.assertRaisesRegex(YhHata, "cevabı bekliyor"):
            hat.risk_kapat(self.ayar)
        suzgec.cevap(self.ayar, asama, "deneme ekle: ses tanımayı dene")
        self.assertIn("red", hat.risk_listesi(self.ayar))
        with self.assertRaisesRegex(YhHata, "kişi deneme istedi"):
            hat.risk_kapat(self.ayar)
        ses = hat.risk_ekle(self.ayar, "ses", "Vosk yeter mi?", "WER < %15")
        with self.assertRaisesRegex(YhHata, "açık deneme"):
            hat.risk_kapat(self.ayar)
        hat.risk_sonuc(self.ayar, ses, "evet", "ölçüm WER 9")
        self.assertEqual(self.harita().etkin(self.harita().madde(asama)), "x")

    def test_risk_yok_onayla_denemesiz_kapanir(self) -> None:
        from yolharitasi import suzgec

        _, asama = self.hat_risk_asamasi()
        hat.risk_yok(self.ayar, "belirsiz karar yok")
        suzgec.cevap(self.ayar, asama, "onayla")
        self.assertIn("risk yok: belirsiz karar yok · onay", hat.risk_listesi(self.ayar))
        self.assertIn("deneme gerekmedi", hat.risk_kapat(self.ayar))
        m = self.harita().madde(asama)
        self.assertEqual(self.harita().etkin(m), "x")
        self.assertIn("kişi: karar K-", str(m.deger("kanit")))

    # --- kapanış aşaması (MOT-BAS-1o) ---

    def hat_kapanis_asamasi(self) -> tuple[list[str], str]:
        from yolharitasi import suzgec

        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        for i in ids[1:-1]:
            islem.basla(self.ayar, i)
            islem.bitti(self.ayar, i, "kişi: aşama tamam")
        suzgec.cevap(self.ayar, "UI-AJN-2a", "evet")  # örnek kasada kişide bekleyen soru: kapanış engeli
        return ids, ids[-1]

    def test_kapanis_engel_varken_sorulmaz(self) -> None:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        ids = hat.kur(self.ayar, "BE-HAT")
        for i in ids[1:-2]:
            islem.basla(self.ayar, i)
            islem.bitti(self.ayar, i, "kişi: aşama tamam")
        yeniden.ayarla(self.ayar, ids[-1], "onay", "kişi", "elle")  # elle onay bağımlılığı aşmaz
        with self.assertRaisesRegex(YhHata, "açık `kapanis`|bağımlılığı bitmemiş"):
            islem.bitti(self.ayar, ids[-1], "kişi: tamam")
        liste = hat.kapanis_listesi(self.ayar)
        self.assertIn("aşama bitmedi: sorgu", liste)
        self.assertIn("kişide bekleyen soru: UI-AJN-2a", liste)
        with self.assertRaisesRegex(YhHata, "plan kapanmaz: aşama bitmedi: sorgu"):
            hat.kapanis_sor(self.ayar)
        islem.basla(self.ayar, ids[-2])
        islem.bitti(self.ayar, ids[-2], "kişi: aşama tamam")
        kirik = "---\ntur: alan\nkod: BE-KIR\n---\n# Kırık\n\n- [ ] **1** Bağımlı [id:: be-kir-1] [dependsOn:: yok-1]\n"
        self.not_yaz("alanlar/Backend-Çekirdek/Kırık.md", kirik)
        liste = hat.kapanis_listesi(self.ayar)
        self.assertRegex(liste, r"yh dogrula: [1-9]\d* hata")
        self.assertIn("engel (kişiye sorulmaz)", liste)
        with self.assertRaisesRegex(YhHata, "yh dogrula: [1-9]"):
            hat.kapanis_sor(self.ayar)
        self.assertNotEqual(self.harita().madde(ids[-1]).kutu, "?", "engelde soru açılmaz")

    def test_kapanis_onayla_kod_kapisi_acilir_agac_degisirse_onay_gecmez(self) -> None:
        from yolharitasi import suzgec
        from yolharitasi.sira import kod_kapisi

        ids, asama = self.hat_kapanis_asamasi()
        kod = islem.ekle(self.ayar, "BE-SES", "Kod işi")
        h = self.harita()
        self.assertIsNotNone(kod_kapisi(h, h.madde(kod)), "kapanmadan kod kapalı")
        liste = hat.kapanis_listesi(self.ayar)
        self.assertIn("yh kapsam: boş", liste)
        self.assertIn("BE-SES:", liste)
        self.assertIn("hat kapanis sor", liste)
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(yok\)"):
            hat.kapanis_uygula(self.ayar)
        self.assertIn("[?] onay sorusu kişiye", hat.kapanis_sor(self.ayar))
        self.assertEqual(self.harita().madde(asama).kutu, "?")
        with self.assertRaisesRegex(YhHata, "zaten kişide"):
            hat.kapanis_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        islem.ekle(self.ayar, "BE-SES", "Sonradan eklenen iş")
        self.assertIn("onay: degisti", hat.kapanis_listesi(self.ayar))
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(degisti\)"):
            hat.kapanis_uygula(self.ayar)
        hat.kapanis_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "onayla")
        kod_kodu = str(self.harita().madde(kod).kod)
        suzgec.suz(self.ayar, "Kod işi hangi kitaplıkla?", kod_kodu, ["a", "b"], "a", geri_donussuz=True)
        with self.assertRaisesRegex(YhHata, f"onaydan sonra.*kişide bekleyen soru: {kod_kodu}"):
            hat.kapanis_uygula(self.ayar)
        suzgec.cevap(self.ayar, kod_kodu, "a")
        self.assertIn("kod kapısı AÇIK", hat.kapanis_uygula(self.ayar))
        h = self.harita()
        m = h.madde(asama)
        self.assertEqual(h.etkin(m), "x")
        self.assertRegex(str(m.deger("onay")), r"^kişi K-\d+ \d{4}-\d\d-\d\d$")
        self.assertIn("yh dogrula 0 hata · yh kapsam boş", str(m.deger("kanit")))
        self.assertIsNone(kod_kapisi(h, h.madde(kod)), "onaylı kapanışla kod kapısı açık")

    def test_kapanis_red_degisiklik_ister(self) -> None:
        from yolharitasi import suzgec

        _, asama = self.hat_kapanis_asamasi()
        islem.ekle(self.ayar, "BE-SES", "Kod işi")
        hat.kapanis_sor(self.ayar)
        suzgec.cevap(self.ayar, asama, "değiştir: API dalı eksik")
        self.assertIn("kişi değişiklik istedi", hat.kapanis_listesi(self.ayar))
        with self.assertRaisesRegex(YhHata, r"onaylı değil \(red\)"):
            hat.kapanis_uygula(self.ayar)
        self.assertNotIn(self.harita().etkin(self.harita().madde(asama)), "x-")


class CokluHatTesti(KasaTesti):
    """MOT-BAS-11: iki kısa hat aynı anda açık; aşama komutları ilk açık hattı seçer, --hat ötekini."""

    hat_kur = HatTesti.hat_kur
    asamalari_bitir = HatTesti.asamalari_bitir

    def yh(self, *argv: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(calistir(["--kok", str(self.kok), *argv]), 0)
        return cikti.getvalue()

    def iki_kisa_hat(self) -> tuple[list[str], list[str]]:
        ids = self.hat_kur()
        dallar = next(i for i in ids if self.harita().madde(i).deger("asama") == "dallar")
        d = islem.ekle(self.ayar, None, "Dal: BE-SES Ses", ust=dallar, alanlar={"anadal": "BE-SES"})
        islem.bitti(self.ayar, d, "kişi: onay")
        self.asamalari_bitir(ids)
        return hat.kur(self.ayar, "BE-HAT", dal="UI-AJN"), hat.kur(self.ayar, "BE-HAT", dal="GUV-ONY")

    def test_ilk_acik_hat_ve_hat_secimi(self) -> None:
        ui, guv = self.iki_kisa_hat()
        h = self.harita()
        self.assertEqual(hat._asama(h, "dallar").ust.id, ui[0], "seçim yok: ilk açık hat")
        d = hat.durum(self.ayar)
        self.assertIn("birden çok açık hat", d)
        self.assertIn(h.madde(guv[0]).kod, d.split("birden çok açık hat")[1], "öteki hat --hat için listelenir")
        with self.assertRaisesRegex(YhHata, "yalnız kendi dalını"):
            hat.dal_ekle(self.ayar, "Onay", "GUV-ONY")  # ilk hat UI-AJN
        with hat.secili_hat(self.ayar, guv[0]):
            self.assertEqual(hat._asama(self.harita(), "dallar").id, guv[1])
            self.assertEqual(hat._asama(self.harita(), "kapanis").id, guv[3])
        with hat.secili_hat(self.ayar, guv[2]):
            self.assertEqual(hat._asama(self.harita(), "maddeler").id, guv[2], "aşama ID'si de hattı seçer")
        self.assertEqual(hat._asama(self.harita(), "dallar").id, ui[1], "seçim blok dışına taşmaz")
        with self.assertRaisesRegex(YhHata, "hat değil"), hat.secili_hat(self.ayar, "be-ses-2"):
            pass

    def test_cli_hat_secimi(self) -> None:
        ui, guv = self.iki_kisa_hat()
        guv_kod = self.harita().madde(guv[0]).kod
        self.yh("hat", "dallar", "ekle", "Onay", "--kod", "GUV-ONY", "--hat", guv_kod)
        h = self.harita()
        self.assertEqual([c.deger("anadal") for c in h.madde(guv[1]).cocuklar], ["GUV-ONY"], "dal seçilen hatta")
        self.assertFalse(h.madde(ui[1]).cocuklar, "ilk hatta dokunulmadı")
        self.assertIn("GUV-ONY", self.yh("hat", "dallar", "--hat", guv_kod))
        self.assertNotIn("GUV-ONY", self.yh("hat", "dallar"), "seçimsiz: ilk açık hat (UI-AJN)")


if __name__ == "__main__":
    unittest.main()
