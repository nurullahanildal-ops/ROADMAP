from __future__ import annotations

import json
import os
import re
from pathlib import Path
from unittest import mock

from tests.kos_taban import KosTabani
from yolharitasi import ara, islem, kos


class KosTestiD(KosTabani):
    def _akis(self, tokenli: bool = True) -> str:
        satir = [
            {"type": "system", "subtype": "init"},
            {
                "type": "assistant",
                "message": {
                    "id": "m1",
                    "usage": {
                        "input_tokens": 10,
                        "cache_read_input_tokens": 100,
                        "cache_creation_input_tokens": 5,
                        "output_tokens": 9,
                    },
                    "content": [{"type": "tool_use", "id": "t1", "name": "Read"}],
                },
            },
            {
                "type": "assistant",
                "message": {
                    "id": "m1",
                    "usage": {"input_tokens": 10, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 5},
                    "content": [{"type": "tool_use", "id": "t2", "name": "Bash"}],
                },
            },
            {
                "type": "assistant",
                "message": {
                    "id": "m2",
                    "usage": {"input_tokens": 20, "cache_read_input_tokens": 200, "cache_creation_input_tokens": 0},
                    "content": [{"type": "text", "text": "x"}],
                },
            },
        ]
        if tokenli:
            satir.append(
                {
                    "type": "result",
                    "result": "durum: bitti",
                    "usage": {
                        "input_tokens": 30,
                        "cache_read_input_tokens": 300,
                        "cache_creation_input_tokens": 5,
                        "output_tokens": 99,
                    },
                }
            )
        return "\n".join(json.dumps(o) for o in satir) + "\n"

    def test_kullanim_ayikla_stream_json(self) -> None:
        self.assertEqual(
            kos.kullanim_ayikla(self._akis()), {"arac": 2, "token": 335}, "result.usage toplamı, aynı araç kimliği bir kez"
        )
        self.assertEqual(
            kos.kullanim_ayikla(self._akis(False)), {"arac": 2, "token": 335}, "result yoksa ileti kimliğiyle tekil toplam"
        )
        self.assertIsNone(kos.kullanim_ayikla("düz metin\nçıktı"), "okunamazsa None, uydurma yok")
        self.assertIsNone(kos.kullanim_ayikla('{"type": "result", "result": "x"}\n'), "asistan iletisi yok: ölçülemedi")

    def test_sur_olcumu_olaya_durum_ve_rapora_yazar(self) -> None:
        from yolharitasi import olay

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            m = self.harita().madde(self.bir)
            if m.kutu == "/":
                islem.bitti(self.ayar, self.bir, "test 1/1")
                return 0, self._akis()
            return 0, "olcum yok"

        kos.sur(self.ayar, calistir=sahte, dal_ac=False, azami=1)
        k = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_kaydet" and o.get("id") == self.bir][0]
        self.assertEqual((k["arac"], k["token"]), (2, 335))
        self.assertIn("2 araç çağrısı · 335 girdi token", kos.durum_metni(self.ayar))
        self.assertIn(
            f"- Ölçüm {self.kod(self.bir)}: 2 araç çağrısı · 335", kos.rapor_yolu(self.ayar).read_text(encoding="utf-8")
        )

    def test_kaydet_olculemezse_yazar_uydurmaz(self) -> None:
        from yolharitasi import olay

        kos.sonraki(self.ayar)
        islem.bitti(self.ayar, self.bir, "test 1/1")
        kos.kaydet(self.ayar, self.bir, "durum: bitti")
        k = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_kaydet"][-1]
        self.assertEqual(k.get("olcum"), "ölçülemedi")
        self.assertNotIn("arac", k)
        self.assertNotIn("token", k)
        self.assertIn("ölçülemedi", kos.durum_metni(self.ayar))

    def test_kaydet_alt_ajan_jsonl_okur(self) -> None:
        from yolharitasi import olay

        proje = self.ev / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.ayar.kok))
        (proje / "oturum1" / "subagents").mkdir(parents=True)
        (proje / "oturum1.jsonl").write_text("{}\n", encoding="utf-8")
        kos.sonraki(self.ayar)
        (proje / "oturum1" / "subagents" / "agent-a.jsonl").write_text(self._akis(False), encoding="utf-8")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "oturum1"}):
            kos.kaydet(self.ayar, self.bir, "durum: bitti")
        k = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_kaydet"][-1]
        self.assertEqual((k["arac"], k["token"]), (2, 335))

    def test_sozlesme_okuma_kurallari_kos_md_ile_ayni(self) -> None:
        md = (Path(kos.__file__).resolve().parents[2] / "skills" / "yh" / "reference" / "kos.md").read_text(encoding="utf-8")
        md = re.sub(r"\s+", " ", md)
        sozlesme = re.sub(r"\s+", " ", kos.SOZLESME)
        for parca in (
            "fikir / alan notu cat edilmez (`yh goster`)",
            "önce `grep -n`, sonra en çok 60 satır `sed`",
            "300 satırdan büyük dosya bütün okunmaz",
            "test çıktısı `-q | tail -20`",
        ):
            self.assertIn(parca, sozlesme)
            self.assertIn(parca, md)

    def test_sur_gece_dali_kapali_ya_da_git_yok(self) -> None:
        self.assertIsNone(kos.gece_dali(self.ayar), "git deposu değil: sessiz")
        self._git("init", "-q", "-b", "main")
        self.assertIsNone(kos.gece_dali(self.ayar), "commit yok (HEAD yok): sessiz")

    def test_paket_baglami_fikir_tasarim_ve_fonksiyon_yeri(self) -> None:
        (self.ayar.harita / "fikirler").mkdir(exist_ok=True)
        (self.ayar.harita / "fikirler" / "F-0900 Örnek fikir.md").write_text(
            "# Örnek fikir\n\nBu fikir paketleri hızlandırır. Bkz. §3 ve §3.\n", encoding="utf-8"
        )
        (self.ayar.kok / "docs").mkdir(exist_ok=True)
        (self.ayar.kok / "docs" / "TASARIM.md").write_text(
            "# T\n\n## 3. Örnek bölüm\n\nÜçüncü bölümün özeti budur.\n\n## 4. Öteki\n\nBaşka.\n", encoding="utf-8"
        )
        (self.ayar.kok / "modul.py").write_text("import os\n\n\ndef paketle():\n    return 1\n", encoding="utf-8")
        kimlik = islem.ekle(
            self.ayar,
            "BE-KOS",
            "Paketle işi",
            alanlar={"kaynak": "[[F-0900 Örnek fikir]]", "dosyalar": "modul.py", "kabul": "paketle çalışır"},
        )
        h = self.harita()
        satirlar = kos.baglam(self.ayar, h, h.madde(kimlik))
        metin = "\n".join(satirlar)
        self.assertIn("fikir: Örnek fikir", metin)
        self.assertIn("TASARIM §3: 3. Örnek bölüm", metin)
        self.assertNotIn("§4", metin)
        self.assertIn("modul.py:4 paketle", metin)
        p = kos.sonraki(self.ayar)  # önce gelen madde başka; bağlam satırı pakete girer
        self.assertLessEqual(len(p.encode("utf-8")), kos.PAKET_SINIRI)
        self.assertEqual(kos.PAKET_SINIRI, 4096)
        self.assertLessEqual(sum(len(s.encode("utf-8")) + 1 for s in satirlar), kos.BAGLAM_SINIRI)
        self.assertIn("kapanış: yh bitti", kos.paket(self.ayar, h, h.madde(kimlik)), "kapanış satırı kesilmez")
        self.assertIn("bağlam fikir:", kos.paket(self.ayar, h, h.madde(kimlik)))

    def test_paket_proje_kokunu_tasir(self) -> None:
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Kök taşı", alanlar={"kabul": "kök satırı var"})
        h = self.harita()
        p = kos.paket(self.ayar, h, h.madde(kimlik))
        self.assertIn(f"kök: {self.ayar.kok}", p)
        self.assertIn(f"--kok {self.ayar.kok.as_posix()}", p)  # MOT-BAS-85: ters bölü yok

    def test_buyuk_madde_once_bolunur(self) -> None:
        from yolharitasi import olay

        buyuk = islem.ekle(
            self.ayar, "BE-KOS", "Büyük iş", alanlar={"boyut": "L", "kabul": "hepsi çalışır", "dosyalar": "a.py,b.py"}
        )
        islem.bitti(self.ayar, self.bir, "test 1/1")
        islem.bitti(self.ayar, self.iki, "test 1/1")
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {self.kod(buyuk)}"), p)
        self.assertIn("BÖL", p)
        self.assertIn("kabul: hepsi çalışır", p)
        self.assertIn("dosyalar: a.py,b.py", p)
        self.assertIn("--ust", p)
        self.assertEqual(self.harita().madde(buyuk).kutu, " ", "bölme paketi maddeyi başlatmaz")
        self.assertEqual(sum(1 for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kos_bol"), 1)

    def test_bol_nedeni_boyut_olcum_ve_tek_sefer(self) -> None:
        from yolharitasi import olay

        h = self.harita()
        self.assertIsNone(kos.bol_nedeni(self.ayar, h.madde(self.bir)))
        olay.yaz(self.ayar.durum_dizini, "kos_deneme", id=self.bir, arac=kos.ARAC_SINIRI)
        self.assertIsNone(kos.bol_nedeni(self.ayar, h.madde(self.bir)), "sınırın kendisi bölmez")
        olay.yaz(self.ayar.durum_dizini, "kos_deneme", id=self.bir, arac=kos.ARAC_SINIRI + 1)
        self.assertIn("26 araç", str(kos.bol_nedeni(self.ayar, h.madde(self.bir))))
        olay.yaz(self.ayar.durum_dizini, "kos_bol", id=self.bir, neden="x")
        self.assertIsNone(kos.bol_nedeni(self.ayar, h.madde(self.bir)), "bir kez denenir")

    def test_bolme_sonucu_bolundu_ya_da_bolunmedi(self) -> None:
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, "kos_bol", id=self.bir, neden="boyut L")
        k = kos.kaydet(self.ayar, self.bir, "durum: bolunmedi", {"arac": 3, "token": 10})
        self.assertTrue(k.startswith("BÖLÜNMEDİ"), k)
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 0, "bölünmeme deneme sayılmaz")
        olay.yaz(self.ayar.durum_dizini, "kos_bol", id=self.bir, neden="boyut L")
        a = islem.ekle(self.ayar, "BE-KOS", "Alt a", ust=self.bir, alanlar={"kabul": "a ölçülür", "dosyalar": "a.py"})
        islem.ekle(self.ayar, "BE-KOS", "Alt b", ust=self.bir, bagimli=[a])
        k = kos.kaydet(self.ayar, self.bir, "bölündü", {"arac": 3, "token": 10})
        self.assertTrue(k.startswith("BÖLÜNDÜ"), k)
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 0)
        self.assertEqual(self.harita().madde(a).alanlar.get("kabul"), ["a ölçülür"], "alt madde kabul taşır")
        self.assertEqual(self.harita().madde(a).alanlar.get("dosyalar"), ["a.py"])

    def _teshise_kadar(self) -> str:
        """İki deneme kapanmaz; dönüş: teşhis paketi."""
        kos.sonraki(self.ayar)
        kos.kaydet(self.ayar, self.bir, "durum: kapanmadı · test kırık")
        kos.sonraki(self.ayar)
        self.assertTrue(kos.kaydet(self.ayar, self.bir, "durum: kapanmadı · yine kırık").startswith("TEŞHİS"))
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
        self.assertIn("Maddeyi YAPMA, kod / dosya yazma", p)
        self.assertIn("sınıflar: kapı", p)
        self.assertLessEqual(len(p.encode("utf-8")), kos.PAKET_SINIRI)
        self.assertEqual(kos.sonraki(self.ayar), p, "kaydetmeden yinelenen sonraki aynı teşhis paketini verir")
        from yolharitasi import olay

        sayi = sum(1 for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kos_teshis_paket")
        self.assertEqual(sayi, 1)
        return p

    def _sorun(self) -> tuple[str, str]:
        """Tek açık sorunun (kimlik, not metni)."""
        acik = [s for s in self.harita().sorunlar.values() if s.durum == "acik" and s.madde == self.bir]
        self.assertEqual(len(acik), 1, acik)
        return acik[0].id, acik[0].yol.read_text(encoding="utf-8")

    def test_teshis_ayikla(self) -> None:
        t = kos.teshis_ayikla("TEŞHİS: Bağımlılık · neden: önce şema gerek · bagla: BE-KOS-9")
        self.assertEqual(t, {"sinif": "bagimlilik", "neden": "önce şema gerek", "bagla": "BE-KOS-9"})
        t = kos.teshis_ayikla("x\nteşhis: kapı · neden: onay · soru: Yayınlansın mı? · secenek: Evet | Bekle · oneri: Evet")
        beklenen = ("kapi", "Yayınlansın mı?", "Evet | Bekle", "Evet")
        self.assertEqual(t and (t["sinif"], t["soru"], t["secenek"], t["oneri"]), beklenen)
        self.assertEqual((kos.teshis_ayikla("teshis: dış · neden: ağ") or {}).get("sinif"), "dis")
        self.assertIsNone(kos.teshis_ayikla("teşhis: bilinmez · neden: x"))
        self.assertIsNone(kos.teshis_ayikla("durum: kapanmadı"))

    def _is_dali(self, esdeger: bool) -> str:
        """`yh/is/X-1` dalı; `esdeger` ise yaması ana dala ayrı commit'le (ata ilişkisi olmadan) girer."""
        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        (self.ayar.kok / "a.txt").write_text("a", encoding="utf-8")
        self._git("add", "a.txt")
        self._git("commit", "-qm", "taban")
        self._git("switch", "-qc", "yh/is/XY-KOS-1")
        (self.ayar.kok / "b.txt").write_text("b", encoding="utf-8")
        self._git("add", "b.txt")
        self._git("commit", "-qm", "is")
        self._git("switch", "-q", "main")
        if esdeger:
            self._git("cherry-pick", "--no-commit", "yh/is/XY-KOS-1")
            self._git("commit", "-qm", "ayni yama, ayri commit")
        return "teşhis: bağımlılık · neden: XY-KOS-1 kodu kendi dalında ama ana dala birleşmedi"

    def test_teshis_bayat_dal_sahte_engel_acmaz(self) -> None:
        satir = self._is_dali(esdeger=True)
        self._teshise_kadar()
        k = kos.kaydet(self.ayar, self.bir, satir)
        self.assertIn("sahte engel: yh/is/XY-KOS-1", k)
        # ara kaydı madde KİMLİĞİYLE adlanır (paket `ara.oku(ayar, m.id)` ile okur); kodla yazılırsa Linux'ta okunmaz,
        # Windows harf ayırmadığından görünmez: dizinde kimlik adlı tek dosya olmalı
        self.assertEqual(sorted(p.name for p in ara.ara_dizini(self.ayar).iterdir()), [ara.ara_yolu(self.ayar, self.bir).name])
        self.assertEqual([s for s in self.harita().sorunlar.values() if s.madde == self.bir], [])
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 0)
        self.assertIn("zaten kaydedildi", kos.kaydet(self.ayar, self.bir, satir), "çift kayıt yeniden işlenmez")
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}") and "engel sahte" in p, p)
        for _ in range(2):
            kos.kaydet(self.ayar, self.bir, "durum: kapanmadı")
            p = kos.sonraki(self.ayar)
        self.assertIn("Maddeyi YAPMA", p)
        self.assertIn("çözüm maddesi", kos.kaydet(self.ayar, self.bir, satir), "ikinci kez olağan yol: döngü olmaz")

    def test_teshis_birlesmemis_dal_gercek_engel(self) -> None:
        satir = self._is_dali(esdeger=False)
        self._teshise_kadar()
        self.assertIn("çözüm maddesi", kos.kaydet(self.ayar, self.bir, satir))
        self._sorun()

    def test_teshis_hata_cozum_maddesi_acar_zincir_surer(self) -> None:
        self._teshise_kadar()
        k = kos.kaydet(self.ayar, self.bir, "teşhis: hata · neden: ayrıştırıcı boş satırda çöküyor")
        self.assertTrue(k.startswith("TEŞHİS") and "çözüm maddesi" in k, k)
        sid, metin = self._sorun()
        self.assertIn("sinif: hata", metin, "sınıf sorun kaydına yazılır")
        self.assertIn("ayrıştırıcı boş satırda çöküyor", metin)
        h = self.harita()
        self.assertEqual(h.madde(self.bir).kutu, "!")
        cozum = h.sorunlar[sid].cozum
        self.assertTrue(cozum and h.madde(cozum).deger("oncelik") == "P0", cozum)
        self.assertIn(cozum, h.kenarlar().get(self.bir, []), "madde çözüm maddesine bağlanır")
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {h.madde(cozum).kod}"), "zincir çözüm maddesiyle sürer: " + p)
        k2 = kos.kaydet(self.ayar, self.bir, "teşhis: hata · neden: tekrar")
        self.assertIn("zaten kaydedildi", k2, "çift kayıt ikinci sorun açmaz")
        self.assertEqual(sum(s.madde == self.bir for s in self.harita().sorunlar.values()), 1)
        islem.bitti(self.ayar, cozum, "test 1/1")
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 0, "çözüm bitince madde taze denemeyle başlar")
        self.assertEqual(kos.teshis_durumu(self.ayar, self.bir), ("", False))
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.bir)}"))

    def test_teshis_bagimlilik_bagla(self) -> None:
        on = islem.ekle(self.ayar, "BE-KOS", "Şema önce")
        self._teshise_kadar()
        k = kos.kaydet(self.ayar, self.bir, f"teşhis: bağımlılık · neden: şema yok · bagla: {self.kod(on)}")
        self.assertIn(f"önce {self.kod(on)}", k)
        sid, metin = self._sorun()
        self.assertIn("sinif: bagimlilik", metin)
        h = self.harita()
        self.assertEqual(h.sorunlar[sid].cozum, on)
        self.assertIn(on, h.kenarlar().get(self.bir, []))
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(on)}"))

    def test_teshis_bagimlilik_hedefsizse_cozum_maddesi(self) -> None:
        self._teshise_kadar()
        k = kos.kaydet(self.ayar, self.bir, f"teşhis: bağımlılık · neden: döngü · bagla: {self.kod(self.iki)}")
        self.assertIn("çözüm maddesi", k, "kendine bağlı maddeye bağlanmak döngü: çözüm maddesine düşer")
        self.assertIn("sinif: hata", self._sorun()[1])

    def test_teshis_buyuk_bolmeye_alir(self) -> None:
        self._teshise_kadar()
        k = kos.kaydet(self.ayar, self.bir, "teşhis: büyük · neden: üç ayrı modül tek oturuma sığmıyor")
        self.assertIn("bölmeye alındı", k)
        s = [x for x in self.harita().sorunlar.values() if x.madde == self.bir]
        self.assertEqual([(x.durum, x.tur) for x in s], [("kapali", "engel")], "kayıt var, madde bekletilmez")
        self.assertIn("sinif: buyuk", s[0].yol.read_text(encoding="utf-8"))
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 0)
        self.assertEqual(kos.bol_nedeni(self.ayar, self.harita().madde(self.bir)), "teşhis: büyük")
        p = kos.sonraki(self.ayar)
        self.assertIn(f"görev: BÖL {self.kod(self.bir)}", p)
        self.assertIn("bölme: teşhis: büyük", p)

    def test_teshis_dis_bekler(self) -> None:
        self._teshise_kadar()
        k = kos.kaydet(self.ayar, self.bir, "teşhis: dış · neden: API anahtarı yok · bekle: hesap anahtarı")
        self.assertIn("dış: bekliyor (hesap anahtarı)", k)
        sid, metin = self._sorun()
        self.assertIn("sinif: dis", metin)
        m = self.harita().madde(self.bir)
        self.assertEqual((m.kutu, m.deger("bekle")), ("!", "hesap anahtarı"))
        self.assertEqual(self.harita().sorunlar[sid].tur, "dis")

    def test_teshis_kapi_yalniz_o_zaman_kisiye_sorar(self) -> None:
        self._teshise_kadar()
        satir = "teşhis: kapı · neden: yayın onayı · soru: Paket yayınlansın mı? · secenek: Evet, yayınla | Bekle · oneri: Bekle"
        k = kos.kaydet(self.ayar, self.bir, satir)
        self.assertTrue(k.startswith("DUR kişi:"), k)
        m = self.harita().madde(self.bir)
        self.assertEqual(m.kutu, "?")
        self.assertEqual(m.deger("soru"), "Paket yayınlansın mı?")
        self.assertEqual(m.alanlar.get("secenek"), ["Evet, yayınla", "Bekle"])
        self.assertEqual(m.deger("oneri"), "Bekle")
        self.assertIn("sinif: kapi", self._sorun()[1])

    def test_teshis_turunda_dosya_yazilirsa_kabul_edilmez(self) -> None:
        with mock.patch.object(kos, "_anlik", return_value={"a.py": "h1"}):
            self._teshise_kadar()
        with mock.patch.object(kos, "_anlik", return_value={"a.py": "h2"}):
            k = kos.kaydet(self.ayar, self.bir, "teşhis: hata · neden: x")
        self.assertTrue(k.startswith("DUR") and "teşhis turu dosya yazdı (a.py)" in k, k)
        self.assertNotIn("sinif:", self._sorun()[1])
        taban = json.loads((self.ayar.durum_dizini / kos.TABAN_DOSYASI).read_text(encoding="utf-8"))
        self.assertNotIn(f"{self.bir}#teshis", taban)

    def test_sur_teshis_sonrasi_zincir_surer(self) -> None:
        istemler: list[str] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            istemler.append(istem)
            if "görev: TEŞHİS" in istem:
                return 0, "teşhis: hata · neden: test verisi eksik"
            if "Çözüm:" in istem:
                kod = re.search(r"PAKET (\S+)", istem)
                assert kod
                islem.bitti(ayar, kod.group(1), "test 1/1")
                return 0, "durum: bitti"
            return 0, "durum: kapanmadı"

        son = kos.sur(self.ayar, calistir=sahte, azami=5)
        self.assertEqual(sum("görev: TEŞHİS" in i for i in istemler), 1, son)
        self.assertTrue(any("Çözüm:" in i for i in istemler), "zincir teşhisten sonra çözüm maddesiyle sürdü")
        self.assertNotIn("teşhis satırı tanınmadı", son)

    def test_bolme_cift_kaydi_deneme_ve_sorun_acmaz(self) -> None:
        """MOT-KOS-42: işçi + sürücü aynı bölme turunu iki kez kaydeder; önceki deneme varken sahte 2. deneme / sorun açılmaz."""
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, "kos_deneme", id=self.bir, ozet="ilk deneme kapanmadı", arac=29)
        olay.yaz(self.ayar.durum_dizini, "kos_bol", id=self.bir, neden="29 araç")
        a = islem.ekle(self.ayar, "BE-KOS", "Alt a", ust=self.bir)
        islem.ekle(self.ayar, "BE-KOS", "Alt b", ust=self.bir, bagimli=[a])
        k1 = kos.kaydet(self.ayar, self.bir, "bölündü: a, b", {"arac": 3, "token": 10})
        k2 = kos.kaydet(self.ayar, self.bir, "durum: bitti · bölündü", {"arac": 4, "token": 10})
        self.assertTrue(k1.startswith("BÖLÜNDÜ"), k1)
        self.assertTrue(k2.startswith("BÖLÜNDÜ"), k2)
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 1, "ikinci kayıt deneme sayılmaz")
        self.assertEqual(self.harita().sorunlar, {}, "sahte '2 deneme kapanmadı' sorunu yok")
        self.assertNotEqual(self.harita().madde(self.bir).kutu, "!")
        sayi = sum(1 for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kos_kaydet" and k.get("sonuc") == "bolundu")
        self.assertEqual(sayi, 1, "bölme sonucu bir kez yazılır")

    def test_bolunmedi_cift_kaydi_deneme_saymaz_basladiktan_sonra_sayar(self) -> None:
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, "kos_bol", id=self.bir, neden="boyut L")
        self.assertTrue(kos.kaydet(self.ayar, self.bir, "x", {"arac": 2, "token": 1}).startswith("BÖLÜNMEDİ"))
        self.assertTrue(kos.kaydet(self.ayar, self.bir, "x", {"arac": 2, "token": 1}).startswith("BÖLÜNMEDİ"))
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 0)
        islem.basla(self.ayar, self.bir)
        k = kos.kaydet(self.ayar, self.bir, "kapanmadı", {"arac": 2, "token": 1})
        self.assertTrue(k.startswith("TEKRAR"), k)
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 1, "maddenin kendi denemesi normal sayılır")

    def test_bolme_paketi_iscive_kaydet_dedirtmez(self) -> None:
        h = self.harita()
        p = kos.bol_paketi(self.ayar, h, h.madde(self.bir), "boyut L")
        self.assertIn("BÖL", p)
        self.assertNotIn("yh kos kaydet", p.replace("yh kos kaydet DEĞİL", ""))

    def test_transkript_baska_koktaki_oturumda_da_bulunur(self) -> None:
        import os
        import tempfile
        from pathlib import Path
        from unittest import mock

        from yolharitasi import devir

        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "projects" / "c--baska-kok" / "abc123.jsonl"
            yol.parent.mkdir(parents=True)
            yol.write_text("{}", encoding="utf-8")
            with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": d}):
                self.assertEqual(devir.transcript_yolu(self.ayar, "abc123"), yol)
                self.assertIsNone(devir.transcript_yolu(self.ayar, "yok-oturum-xyz"))
