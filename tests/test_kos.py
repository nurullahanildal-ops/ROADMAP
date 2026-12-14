from __future__ import annotations

import json
import os
import re
import unittest
from pathlib import Path
from unittest import mock

from tests.kos_taban import KosTabani
from yolharitasi import islem, kos, olay


class KosTesti(KosTabani):
    def test_grupla_kucuk_esleri_tek_pakette_verir(self) -> None:
        a = islem.ekle(self.ayar, "BE-KOS", "Grup A", alanlar={"dosyalar": "a1.py"})
        b = islem.ekle(self.ayar, "BE-KOS", "Grup B", alanlar={"dosyalar": "b1.py"})
        c = islem.ekle(self.ayar, "BE-KOS", "Grup C", alanlar={"dosyalar": "a1.py"})  # dosya çakışır: girmez
        islem.bitti(self.ayar, self.bir, "test 1/1")
        islem.bitti(self.ayar, self.iki, "test 1/1")
        p = kos.sonraki(self.ayar, grupla=3)
        self.assertTrue(p.startswith("GRUP"), p)
        self.assertEqual(p.count("PAKET "), 2, p)
        self.assertIn(self.kod(a), p)
        self.assertIn(self.kod(b), p)
        self.assertEqual(self.harita().madde(b).kutu, " ", "tek [/] kuralı: eş başlatılmaz")
        islem.bitti(self.ayar, b, "test 1/1")
        self.assertEqual(self.harita().madde(b).kutu, "x")
        self.assertEqual(self.harita().madde(c).kutu, " ")
        for x in (a, b):  # biri öbürünün dosyasına yazsa da ihlal sayılmaz
            self.assertEqual(kos.yazma_ihlali(self.ayar, self.harita().madde(x)), [])

    def test_grupla_es_yoksa_tek_paket(self) -> None:
        p = kos.sonraki(self.ayar, grupla=3)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)

    def test_sonraki_paket_baslatir_kapilar_durdurur(self) -> None:
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
        self.assertIn("model: sonnet · efor: medium", p)
        self.assertIn("kabul: çıktı doğru", p)
        self.assertLessEqual(len(p.encode("utf-8")), kos.PAKET_SINIRI)
        self.assertEqual(self.harita().madde(self.bir).kutu, "/", "paket maddeyi başlatır")
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.bir)}"), "aynı [/] sürer")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        self.assertTrue(kos.kaydet(self.ayar, self.bir, "durum: bitti").startswith("TAMAM"))
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.iki)}"))
        islem.bitti(self.ayar, self.iki, "test 1/1")
        dur = kos.sonraki(self.ayar)
        self.assertTrue(dur.startswith("DUR"), dur)
        self.assertNotIn("plan bitti", dur, "kişi kapısındaki iş açık kalır")

    def test_bagimliligi_acik_yarim_madde_geri_birakilir(self) -> None:
        from yolharitasi import olay, sahiplik

        islem._kutu(self.ayar, self.iki, "/")  # bağımlılığı (bir) açıkken başlamış: eski koşu artığı
        olay.yaz(self.ayar.durum_dizini, "basla", id=self.iki, oturum=sahiplik.kimlik())
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
        self.assertEqual(self.harita().madde(self.iki).kutu, " ")
        self.assertEqual(self.harita().madde(self.bir).kutu, "/")

    def test_kaydet_deneme_tekrar_sonra_sorun(self) -> None:
        kos.sonraki(self.ayar)
        t = kos.kaydet(self.ayar, self.bir, "durum: kapanmadı, test kırık")
        self.assertTrue(t.startswith("TEKRAR"), t)
        self.assertIn("model: opus · efor: high", t, "tekrar efor +1")
        self.assertTrue(t.endswith("devam: yeni ajan"), "model değişti: yeni ajan")
        self.assertIn("deneme: 2.", kos.sonraki(self.ayar))
        t2 = kos.kaydet(self.ayar, self.bir, "durum: yine kapanmadı")
        self.assertTrue(t2.startswith("TEŞHİS"), "2. başarısızlıkta DUR yerine teşhis turu: " + t2)
        self.assertEqual([s for s in self.harita().sorunlar.values() if s.madde == self.bir], [], "teşhisten önce sorun açılmaz")
        p = kos.sonraki(self.ayar)
        self.assertIn(f"görev: TEŞHİS {self.kod(self.bir)}", p)
        self.assertIn("deneme 2: durum: yine kapanmadı", p, "teşhis paketi deneme özetlerini taşır")
        d = kos.kaydet(self.ayar, self.bir, "durum: kapanmadı")  # teşhis satırı yok: eski yol
        self.assertTrue(d.startswith("DUR") and "teşhis satırı tanınmadı" in d and "sorun açıldı" in d, d)
        self.assertEqual(self.harita().madde(self.bir).kutu, "!")
        self.assertTrue(kos.sonraki(self.ayar).startswith("DUR"), "engelli madde ve bağımlısı yürümez")
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, "sorun_kapandi", sorun="S-1", id=self.bir)
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 0, "sorun kapanınca deneme sayacı sıfırlanır")

    def test_tekrar_model_ayniysa_ayni_ajan(self) -> None:
        from unittest import mock

        from yolharitasi.devir import Efor

        kos.sonraki(self.ayar)
        with mock.patch.object(kos, "efor_sec", return_value=Efor("opus-high", "test")):
            t = kos.kaydet(self.ayar, self.bir, "durum: kapanmadı")
        self.assertIn("model: opus · efor: xhigh · devam: aynı ajan", t, t)

    def test_soru_ve_baglam_durdurur(self) -> None:
        from yolharitasi.suzgec import suz

        kos.sonraki(self.ayar)
        suz(self.ayar, "Çıktı biçimi ne olsun?", self.kod(self.bir), ["json", "metin"], "json", geri_donussuz=True)
        self.assertIn("soru bekliyor", kos.kaydet(self.ayar, self.bir, "durum: soru"))
        dur = kos.sonraki(self.ayar)
        self.assertIn("kişi: 2 soru bekliyor", dur)
        self.assertIn("1 madde atlandı", dur, "İkinci iş birinci soruya bağlı: atlanan sayısı DUR metninde")
        from yolharitasi.suzgec import cevap

        cevap(self.ayar, self.bir, "json")
        devam = kos.sonraki(self.ayar)
        self.assertTrue(devam.startswith(f"PAKET {self.kod(self.bir)}"), "cevaptan sonra zincir kaldığı yerden sürer")
        (self.ayar.durum_dizini / "baglam.json").write_text(json.dumps({"yuzde": 75}), encoding="utf-8")
        self.assertIn("bağlam %75 ≥ %70", kos.sonraki(self.ayar))

    def _sinirli(self, sonra: dict[str, str]) -> str:
        """Taban {a.py: h1, eski.py: h1}; kaydet anında `sonra`. Dönüş: ilk kaydet sonucu."""
        from unittest import mock

        kim = islem.ekle(self.ayar, "BE-KOS", "Sınırlı", alanlar={"dosyalar": "src/a.py, pkg"})
        taban = {"eski.py": "h1", "src/a.py": "h1"}
        with mock.patch.object(kos, "_anlik", return_value=taban):
            kos.taban_al(self.ayar, kim)
        self.kim = kim
        with mock.patch.object(kos, "_anlik", return_value=sonra):
            return kos.kaydet(self.ayar, kim, "durum: bitti")

    def test_yazma_siniri_icerde_kalinca_sorun_yok(self) -> None:
        sonra = {
            "eski.py": "h1",
            "src/a.py": "h2",
            "pkg/x/b.py": "?h3",
            "tests/test_yeni.py": "?h4",
            "tests/test_a.py": "h7",  # maddenin src/a.py'sinin mevcut testi
            "yol-haritasi/SIMDI.md": "h5",
            ".obsidian/app.json": "?h6",
        }
        t = self._sinirli(sonra)
        self.assertTrue(t.startswith("TEKRAR") and "kapanmadı" in t, t)  # sınır tamam, madde kapanmadı
        self.assertNotIn("yazma sınırı", t)

    def test_yazma_siniri_asilinca_tekrar_sonra_sorun(self) -> None:
        from unittest import mock

        # MOT-KOS-91: ilk ihlal bir kez genişletilir (test_sinir_genislet_91); burada genişleme hakkı yok sayılır
        with mock.patch.object(kos, "_sinir_genislet", return_value=[]):
            t = self._sinirli({"eski.py": "h2", "src/a.py": "h1", "tests/test_eski.py": "h9"})
            self.assertTrue(t.startswith("TEKRAR") and "eski.py" in t and "yazma sınırı" in t, t)
            self.assertIn("tests/test_eski.py", t, "izlenen (yeni olmayan) test dosyası serbest değil")
            with mock.patch.object(kos, "_anlik", return_value={"eski.py": "h2"}):
                d = kos.kaydet(self.ayar, self.kim, "durum: yine")
        self.assertTrue(d.startswith("DUR") and "yazma sınırı" in d and "sorun açıldı" in d, d)
        self.assertEqual(self.harita().madde(self.kim).kutu, "!")

    def test_soruda_taban_silinir(self) -> None:
        """Madde soruda ([?]) beklerken başka iş yapılır; cevaptan sonra madde taze tabanla sürer, aradaki iş ihlal değil."""
        kim = islem.ekle(self.ayar, "BE-KOS", "Sorulu", alanlar={"dosyalar": "src/a.py"})
        with mock.patch.object(kos, "_anlik", return_value={"src/a.py": "h1"}):
            kos.taban_al(self.ayar, kim)
        islem.sorun(self.ayar, kim, "Hangisi?", "karar")
        self.assertEqual(self.harita().madde(kim).kutu, "?")
        with mock.patch.object(kos, "_anlik", return_value={"src/a.py": "h1"}):
            self.assertTrue(kos.kaydet(self.ayar, kim, "durum: soru").startswith("DUR kişi"))
        self.assertNotIn(kim, kos._taban_oku(self.ayar))

    def test_yazma_siniri_git_yoksa_sessiz(self) -> None:
        from unittest import mock

        kim = islem.ekle(self.ayar, "BE-KOS", "Gitsiz", alanlar={"dosyalar": "a.py"})
        with mock.patch.object(kos, "_anlik", return_value=None):
            kos.taban_al(self.ayar, kim)
            t = kos.kaydet(self.ayar, kim, "durum: bitti")
        self.assertNotIn("yazma sınırı", t)
        self.assertFalse(kos.yazma_ihlali(self.ayar, self.harita().madde(kim)))

    def test_yazma_siniri_motor_onbellegini_saymaz(self) -> None:
        from unittest import mock

        kim = islem.ekle(self.ayar, "BE-KOS", "Onbellekli", alanlar={"dosyalar": "a.py"})
        with mock.patch.object(kos, "_anlik", return_value={"a.py": "h"}):
            kos.taban_al(self.ayar, kim)
        simdi = {"a.py": "h", ".yolharitasi/onbellek/profil.json": "?x", "b.py": "?y"}
        with mock.patch.object(kos, "_anlik", return_value=simdi):
            self.assertEqual(kos.yazma_ihlali(self.ayar, self.harita().madde(kim)), ["b.py"])

    def test_sonraki_taban_alir_tamamda_siler(self) -> None:
        from unittest import mock

        with mock.patch.object(kos, "_anlik", return_value={"a.py": "h"}):
            kos.sonraki(self.ayar)
        self.assertEqual(kos._taban_oku(self.ayar), {self.bir: {"a.py": "h"}})
        islem.bitti(self.ayar, self.bir, "test 1/1")
        with mock.patch.object(kos, "_anlik", return_value={"a.py": "h"}):
            self.assertTrue(kos.kaydet(self.ayar, self.bir, "ok").startswith("TAMAM"))
        self.assertEqual(kos._taban_oku(self.ayar), {})

    def test_alt_ajan_ic_ice_ajan_baslatmaz_onlemi(self) -> None:
        # Ders: alt ajanın iç içe Agent çağrısı kanca yüzünden auto modda düşer; zincir tek düzey.
        sozlesme = re.sub(r"\s+", " ", kos.SOZLESME)
        self.assertIn("başka ajan başlatma", sozlesme)
        kos_md = (Path(__file__).resolve().parent.parent / "skills/yh/reference/kos.md").read_text(encoding="utf-8")
        self.assertIn("zincir tek düzey kurulur", kos_md)
        self.assertIn("[ctx:atla]", kos_md)

    def test_sur_alt_ajanla_plani_bitirir(self) -> None:
        cagrilar: list[tuple[str, str]] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            cagrilar.append((model, efor))
            self.assertTrue(istem.startswith("[ctx:atla]\nPAKET"))
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti\nkanıt: test 1/1"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertEqual(cagrilar, [("sonnet", "medium"), ("sonnet", "medium")])
        self.assertTrue(son.startswith("DUR"), son)
        self.assertIn(son, kos.durum_metni(self.ayar))

    def test_sur_kod_degisince_yeni_surecte_yeniden_baslar(self) -> None:
        cagrilar: list[str] = []
        baslatilan: list[list[str]] = []
        izler = iter(["a", "b", "b"])  # başlangıç a, tur 1 sonu b

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            cagrilar.append(kimlik)
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti\nkanıt: test 1/1"

        def baslat(komut, gunluk):  # type: ignore[no-untyped-def]
            baslatilan.append(komut)
            return 4242

        son = kos._sur(self.ayar, calistir=sahte, azami=5, iz=lambda: next(izler), baslat=baslat)
        self.assertTrue(son.startswith("YENİDEN DEVREDİLDİ pid 4242"), son)
        self.assertEqual(len(cagrilar), 1)  # eski kodla ikinci tur sürülmedi
        self.assertEqual(len(baslatilan), 1)
        self.assertEqual(baslatilan[0][-2:], ["--azami", "4"])

    def test_sur_kod_degisse_de_dur_istegi_varsa_yeniden_baslamaz(self) -> None:
        """Kişi Durdur dedi, eldeki madde motor kodunu değiştirdi: yeni süreç dur işaretini silip sürmesin, koşu dursun."""
        baslatilan: list[object] = []
        izler = iter(["a", "b", "b"])

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            kos.dur_iste(ayar)  # madde sürerken kişi yazdı
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti\nkanıt: test 1/1"

        son = kos._sur(
            self.ayar, calistir=sahte, azami=5, iz=lambda: next(izler), baslat=lambda k, g: baslatilan.append(k) or 1, kip="kos"
        )
        self.assertIn("dur isteği", son)
        self.assertEqual(baslatilan, [])

    def test_kod_degisip_yeniden_baslayan_surec_dur_istegini_silmez(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden="motor kodu değişti: sürücü yeni süreçte yeniden başlıyor")
        kos.dur_iste(self.ayar)
        cagri: list[str] = []
        son = kos._sur(self.ayar, calistir=lambda *a: cagri.append("x") or (0, ""), azami=3, kip="kos")  # type: ignore[func-returns-value]
        self.assertIn("dur isteği", son)
        self.assertEqual(cagri, [])

    def test_satir_sonuc_mu_ve_arac_bitti(self) -> None:
        sonuc = '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"x","content":"ok"}]}}'
        self.assertTrue(kos._satir_sonuc_mu(sonuc))
        self.assertFalse(kos._satir_sonuc_mu('{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash"}]}}'))
        self.assertFalse(kos._satir_sonuc_mu("düz metin tool_result"))
        kos.canli_surucu(self.ayar, 1, lambda: 100.0, "kos")
        kos.canli_arac(self.ayar, "Bash", lambda: 110.0, "unittest")
        kos.canli_arac_bitti(self.ayar, lambda: 150.0)
        s = kos.canli_oku(self.ayar)["surucu"]
        self.assertEqual((s["arac_zaman"], s["arac_bitti"]), (110.0, 150.0))

    def test_sur_kod_ayniysa_yeniden_baslamaz(self) -> None:
        baslatilan: list[object] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti\nkanıt: test 1/1"

        son = kos._sur(self.ayar, calistir=sahte, iz=lambda: "a", baslat=lambda k, g: baslatilan.append(k) or 1)
        self.assertTrue(son.startswith("DUR"), son)
        self.assertEqual(baslatilan, [])

    def test_sur_soru_sonrasi_sonraki_maddeye_gecer(self) -> None:
        """MOT-KOS-19: alt ajan soru açınca madde [?] kalır, sürücü durmaz, başka hazır maddeyle sürer."""
        from yolharitasi.suzgec import suz

        bagimsiz = islem.ekle(self.ayar, "BE-KOS", "Bağımsız iş", alanlar={"kabul": "çıktı doğru"})
        sirali: list[str] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            if f"PAKET {self.kod(self.bir)}" in istem:
                sirali.append("bir")
                suz(ayar, "Çıktı biçimi ne olsun?", self.kod(self.bir), ["json", "metin"], "json", geri_donussuz=True)
                return 0, "durum: soru"
            sirali.append("bagimsiz")
            islem.bitti(ayar, bagimsiz, "test 1/1")
            return 0, "durum: bitti"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertEqual(sirali, ["bir", "bagimsiz"])
        self.assertEqual(self.harita().madde(self.bir).kutu, "?")
        self.assertEqual(self.harita().madde(bagimsiz).kutu, "x")
        self.assertTrue(son.startswith("DUR") and "soru bekliyor" in son, son)

    def test_sur_ana_oturum_baglamina_bakmaz(self) -> None:
        """Sürücünün her maddesi yeni `claude -p` oturumu: ana sohbetin baglam.json'u onu durdurmaz."""
        (self.ayar.durum_dizini / "baglam.json").write_text(json.dumps({"yuzde": 100}), encoding="utf-8")
        self.assertIn("bağlam %100", kos.sonraki(self.ayar, baslat=False))

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertNotIn("bağlam", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, "x")

    def test_yurut_ayni_model_sohbette_farkli_model_alt_ajan(self) -> None:
        """K-0024: model aynıysa madde bu sohbette yapılır (alt ajan yok); farklıysa alt ajan o modelle."""
        p = kos.sonraki(self.ayar, baslat=False, oturum="sonnet")
        self.assertIn("yürüt: bu sohbet", p)
        p = kos.sonraki(self.ayar, baslat=False, oturum="opus")
        self.assertIn("yürüt: alt ajan · model: sonnet · efor: medium", p)
        self.assertIn("yürüt: alt ajan", kos.sonraki(self.ayar, baslat=False))
        self.assertEqual(kos.yurut(self.ayar, self.kod(self.bir), "sonnet"), f"{self.kod(self.bir)} yürüt: bu sohbet")
        self.assertIn("alt ajan", kos.yurut(self.ayar, self.kod(self.bir), "opus"))

    def test_kucuk_madde_model_farkli_olsa_da_sohbette(self) -> None:
        """MOT-KOS-24: tahmini ≤ 3 araç (`arac:: N` ya da son ölçüm) → bu sohbet; büyükse ya da oturum yoksa alt ajan."""
        kucuk = islem.ekle(self.ayar, "BE-KOS", "Küçük iş", alanlar={"arac": "2"})
        buyuk = islem.ekle(self.ayar, "BE-KOS", "Orta iş", alanlar={"arac": "9"})
        h = self.harita()
        self.assertTrue(kos.kucuk_mu(self.ayar, h.madde(kucuk)))
        self.assertFalse(kos.kucuk_mu(self.ayar, h.madde(buyuk)))
        self.assertFalse(kos.kucuk_mu(self.ayar, h.madde(self.bir)))
        self.assertEqual(kos.yurut(self.ayar, kucuk, "opus"), f"{self.kod(kucuk)} yürüt: bu sohbet")
        self.assertIn("alt ajan", kos.yurut(self.ayar, buyuk, "opus"))
        self.assertIn("alt ajan", kos.yurut(self.ayar, kucuk, ""))
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, "kos_kaydet", id=self.bir, arac=3)
        self.assertTrue(kos.kucuk_mu(self.ayar, self.harita().madde(self.bir)))

    def test_baglam_esiginde_devret(self) -> None:
        """K-0024: bağlam eşiği DUR değil DEVRET; devret sürücüyü ayrı süreçte bir kez başlatır."""
        (self.ayar.durum_dizini / "baglam.json").write_text(json.dumps({"yuzde": 80}), encoding="utf-8")
        self.assertTrue(kos.sonraki(self.ayar).startswith("DEVRET bağlam %80"))
        baslatilan: list[list[str]] = []

        def baslat(komut, gunluk):  # type: ignore[no-untyped-def]
            baslatilan.append(komut)
            return 4242

        s = kos.devret(self.ayar, azami=5, baslat=baslat)
        self.assertTrue(s.startswith("DEVREDİLDİ pid 4242"), s)
        self.assertEqual(baslatilan[0][-6:], ["kos", "sur", "--kip", "gece", "--azami", "5"])
        self.assertIn(str(self.ayar.kok), baslatilan[0])
        # sahte pid'in kimliği gerçek sisteme sorulmaz (CI'da 4242 başka bir süreç olabiliyor, P28 CI 3.11)
        self.assertTrue(
            kos.devret(self.ayar, baslat=baslat, canli=lambda pid: True, dogum=lambda pid: None).startswith("ZATEN SÜRÜYOR")
        )
        self.assertEqual(len(baslatilan), 1)
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden="DUR plan bitti")
        self.assertTrue(kos.devret(self.ayar, baslat=baslat).startswith("DEVREDİLDİ"))

    def test_olu_surucu_zorla_istemez(self) -> None:
        """MOT-KOS-20c: kayıttaki sürücü yaşamıyorsa devret ölü kaydı kapatıp yeniden başlatır."""
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, "kos_devret", pid=999999, azami=5)
        pidler = iter([111, 222])
        s = kos.devret(self.ayar, baslat=lambda k, g: next(pidler), canli=lambda pid: False)
        self.assertTrue(s.startswith("DEVREDİLDİ pid 111"), s)
        self.assertTrue(any("ölü sürücü" in str(o.get("neden")) for o in olay.oku(self.ayar.durum_dizini)))
        self.assertTrue(kos.devret(self.ayar, baslat=lambda k, g: 0, canli=lambda pid: pid == 111).startswith("ZATEN"))
        self.assertFalse(kos.yasiyor(0))
        self.assertTrue(kos.yasiyor(os.getpid()))

    def test_baglam_canli_olcum_oturuma_bagli(self) -> None:
        """MOT-KOS-20a: bağlam bu oturumun kaydından (token) okunur; tur içinde güncel; başka oturumun baglam.json'u
        yanlış DEVRET vermez; sıkıştırma sonrası düşüş görülür."""
        t = self.kok / ".yolharitasi.toml"  # R-05: pencere sessiz varsayılmaz, ayardan
        t.write_text(t.read_text(encoding="utf-8") + "\n[kos]\nbaglam_token = 200000\n", encoding="utf-8", newline="\n")
        (self.ayar.durum_dizini / "baglam.json").write_text(json.dumps({"yuzde": 89, "oturum": "baska-oturum"}), encoding="utf-8")
        ortam = {"CLAUDE_CONFIG_DIR": str(self.ev), "CLAUDE_CODE_SESSION_ID": "bu-oturum"}
        with mock.patch.dict(os.environ, ortam):
            self.assertIsNone(kos.baglam_oku(self.ayar), "başka oturumun değeri sayılmaz")
            self.assertTrue(kos.sonraki(self.ayar, baslat=False).startswith("PAKET"))
            yol = self._transcript("bu-oturum", [40_000, 100_000])
            self.assertEqual(kos.baglam_oku(self.ayar), 50, "yan zincir (alt ajan) sayılmaz")
            self.assertTrue(kos.sonraki(self.ayar, baslat=False).startswith("PAKET"))
            self._transcript("bu-oturum", [141_000])
            self.assertTrue(kos.sonraki(self.ayar).startswith("DEVRET bağlam %70"), "tur bitmeden görülür")
            self._transcript("bu-oturum", [30_000])
            self.assertEqual(kos.baglam_oku(self.ayar), 15, "sıkıştırma sonrası son değer")
            with yol.open("a", encoding="utf-8") as f:
                f.write('{"type": "assistant", "message": {"usa')  # yarım satır (yazılırken okundu)
            self.assertEqual(kos.baglam_oku(self.ayar), 15)
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": ""}):
            self.assertEqual(kos.baglam_oku(self.ayar), 89, "oturum bilinmiyorsa (terminal) baglam.json")


class KosGrupBayragiTesti(unittest.TestCase):
    def test_grupla_varsayilan_1_ve_kos_sonrakiye_gecer(self) -> None:
        from yolharitasi import cli

        p = cli._ayristirici()
        self.assertEqual(p.parse_args(["kos", "sonraki"]).grupla, 1)
        a = p.parse_args(["kos", "sonraki", "--grupla", "3"])
        self.assertEqual(a.grupla, 3)
        with mock.patch.object(kos, "sonraki", return_value="x") as m, mock.patch("builtins.print"):
            cli._calistir(a, mock.sentinel.ayar)
        self.assertEqual(m.call_args.kwargs["grupla"], 3)


if __name__ == "__main__":
    unittest.main()


class BayrakAyirTesti(unittest.TestCase):
    """MOT-KOS-63a (F-0044): işçi çıkışında isteğe bağlı `bayrak: bulgu|uyum <not>`."""

    def test_bayraksiz_satir_aynen(self) -> None:
        self.assertEqual(kos.bayrak_ayir("durum: bitti · iş tamam"), ("durum: bitti · iş tamam", "", ""))
        self.assertEqual(kos.bayrak_ayir(""), ("", "", ""))

    def test_bayrak_ve_not_ayrilir(self) -> None:
        self.assertEqual(
            kos.bayrak_ayir("durum: bitti · iş tamam · bayrak: bulgu eski varsayım yanlış"),
            ("durum: bitti · iş tamam", "bulgu", "eski varsayım yanlış"),
        )
        self.assertEqual(kos.bayrak_ayir("durum: bitti · bayrak: uyum")[1:], ("uyum", ""))

    def test_not_80_karakter_ve_bilinmeyen_bayrak_yok_sayilir(self) -> None:
        self.assertEqual(len(kos.bayrak_ayir("durum: bitti · bayrak: bulgu " + "a" * 200)[2]), 80)
        self.assertEqual(kos.bayrak_ayir("durum: bitti · bayrak: bulgusal x")[1], "")


class BayrakOlayTesti(KosTabani):
    def test_bayrak_olay_gunlugune_yazilir_ozet_temiz(self) -> None:
        from yolharitasi import olay

        kos.sonraki(self.ayar)
        islem.bitti(self.ayar, self.bir, "test 1/1")
        self.assertTrue(
            kos.kaydet(self.ayar, self.bir, "durum: bitti · bayrak: bulgu varsayım değişti").startswith("TAMAM")
        )
        k = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_kaydet" and o.get("sonuc") == "tamam"][-1]
        self.assertEqual((k["bayrak"], k["bayrak_not"], k["ozet"]), ("bulgu", "varsayım değişti", "durum: bitti"))

    def test_bayraksiz_olayda_alan_yok(self) -> None:
        from yolharitasi import olay

        kos.sonraki(self.ayar)
        islem.bitti(self.ayar, self.bir, "test 1/1")
        kos.kaydet(self.ayar, self.bir, "durum: bitti")
        k = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_kaydet"][-1]
        self.assertNotIn("bayrak", k)


class PanelElleOturumTesti(KosTabani):
    """MOT-KOS-143: panelde "elle oturuma izin veriyorum" denen madde ağsız işçiye gitmez."""

    CEVAP = "Elle oturuma izin veriyorum: masaüstünden dizüstüne bağlanıp kaydetsin (panelden, 2026-12-10)"

    def test_cevap_maddeyi_ana_oturuma_verir(self) -> None:
        from yolharitasi import bilgi

        k = bilgi.karar_yaz(self.ayar, "Kaydı kim eşitlesin?", self.CEVAP, "madde", self.bir)
        islem._alan(self.ayar, self.bir, "karar", k.id)  # `oturum:: elle` yazılmamış eski cevap
        kod = self.kod(self.bir)
        self.assertEqual(kos.yurut(self.ayar, self.bir, "opus"), f"{kod} {kos.ANA_SSH}")
        p = kos.sonraki(self.ayar, gozetimsiz=True, baglam_denetle=False)
        self.assertNotIn(f"PAKET {kod}\n", p)
        self.assertEqual(self.harita().madde(self.bir).deger("oturum"), "elle")
