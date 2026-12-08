from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay
from yolharitasi.ayar import Ayar


class KosTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.iki = islem.ekle(self.ayar, "BE-KOS", "İkinci iş", bagimli=[self.bir])
        self.kisi = islem.ekle(self.ayar, "BE-KOS", "Kişinin eli", alanlar={"kisi": "el"})
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        self.ev = Path(ev.name)  # sahte ~/.claude: gerçek oturum kaydı testlere karışmaz
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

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
        self.assertTrue(kos.devret(self.ayar, baslat=baslat, canli=lambda pid: True).startswith("ZATEN SÜRÜYOR"))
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

    def _transcript(self, oturum: str, tokenler: list[int]) -> Path:
        """Sahte Claude Code oturum kaydı: her token sayısı bir asistan iletisi (usage)."""
        klasor = self.ev / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.ayar.kok))
        klasor.mkdir(parents=True, exist_ok=True)
        yol = klasor / f"{oturum}.jsonl"
        with yol.open("a", encoding="utf-8") as f:
            for t in tokenler:
                f.write(json.dumps({"type": "user", "message": {"content": "x"}}) + "\n")
                u = {"input_tokens": 2, "cache_read_input_tokens": t - 102, "cache_creation_input_tokens": 50}
                u["output_tokens"] = 50
                f.write(json.dumps({"type": "assistant", "isSidechain": False, "message": {"usage": u}}) + "\n")
                yan = {"type": "assistant", "isSidechain": True, "message": {"usage": {"input_tokens": 190_000}}}
                f.write(json.dumps(yan) + "\n")
        return yol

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

    def test_esik_sonrasi_ilk_madde_bitince_devret(self) -> None:
        """Kişinin istediği uçtan uca: eşik altında madde yürür; madde sırasında eşik geçilir; madde biter (kaydet),
        sonraki çağrı DEVRET; devret sürücüyü başlatır; sürücü ana oturumun bağlamına bakmadan kalan maddeyi bitirir."""
        t = self.kok / ".yolharitasi.toml"  # R-05: pencere sessiz varsayılmaz, ayardan
        t.write_text(t.read_text(encoding="utf-8") + "\n[kos]\nbaglam_token = 200000\n", encoding="utf-8", newline="\n")
        ortam = {"CLAUDE_CONFIG_DIR": str(self.ev), "CLAUDE_CODE_SESSION_ID": "orkestra"}
        with mock.patch.dict(os.environ, ortam):
            self._transcript("orkestra", [60_000])
            p = kos.sonraki(self.ayar)
            self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
            self._transcript("orkestra", [150_000])  # madde sırasında %75
            islem.bitti(self.ayar, self.bir, "test 1/1")
            self.assertTrue(kos.kaydet(self.ayar, self.bir, "durum: bitti").startswith("TAMAM"))
            d = kos.sonraki(self.ayar)
            self.assertTrue(d.startswith("DEVRET bağlam %75"), d)
            self.assertEqual(self.harita().madde(self.iki).kutu, " ", "DEVRET maddeyi başlatmaz")
            komutlar: list[list[str]] = []
            s = kos.devret(self.ayar, baslat=lambda k, g: komutlar.append(k) or 77)
            self.assertTrue(s.startswith("DEVREDİLDİ pid 77"), s)

            def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
                islem.bitti(ayar, self.iki, "test 1/1")
                return 0, "durum: bitti"

            son = kos.sur(self.ayar, calistir=sahte)
        self.assertNotIn("bağlam", son)
        self.assertEqual(self.harita().madde(self.iki).kutu, "x")

    def test_gozetimsiz_kapili_maddeyi_sorar_digerine_gecer(self) -> None:
        normal = kos.sonraki(self.ayar, baslat=False)
        self.assertTrue(normal.startswith(f"PAKET {self.kod(self.bir)}"), "kapılı madde zaten atlanır")
        self.assertEqual(self.harita().madde(self.kisi).kutu, "?", "sohbet koşusu da kişi kapısını askıya alır")
        p = kos.sonraki(self.ayar, gozetimsiz=True)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
        self.assertEqual(self.harita().madde(self.kisi).kutu, "?")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        kos.kaydet(self.ayar, self.bir, "durum: bitti")
        iki = kos.sonraki(self.ayar, gozetimsiz=True)
        self.assertTrue(iki.startswith(f"PAKET {self.kod(self.iki)}"), iki)
        islem.bitti(self.ayar, self.iki, "test 1/1")
        dur = kos.sonraki(self.ayar, gozetimsiz=True)
        self.assertTrue(dur.startswith("DUR") and "1 soru bekliyor" in dur, dur)
        self.assertEqual(kos.askiya_al(self.ayar), [], "ikinci kez sorulmaz")

    def test_aciklama_isci_satirindan(self) -> None:
        """MOT-KOS-38: `durum: bitti · …` satırından düz açıklama; yalnız `durum: bitti` boş."""
        self.assertEqual(kos.aciklama("durum: bitti · Testler artık takılmıyor"), "Testler artık takılmıyor")
        self.assertEqual(kos.aciklama("durum: bitti — kurulum Linux'ta da çalışır"), "kurulum Linux'ta da çalışır")
        self.assertEqual(kos.aciklama("durum: bitti"), "")

    def test_biten_maddeler_aciklamayla_durumda_ve_raporda(self) -> None:
        """MOT-KOS-38: biten her madde `yh kos durum`da ve gece raporunda `KOD: açıklama` satırıyla görünür."""

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti · Birinci iş bitti, çıktı artık doğru" if kimlik == self.bir else "durum: bitti"

        self.assertIn("Bitince açıklama", kos.SOZLESME)
        kos.sur(self.ayar, calistir=sahte)
        r = kos.rapor_yolu(self.ayar).read_text(encoding="utf-8")
        self.assertIn(f"  - {self.kod(self.bir)}: Birinci iş bitti, çıktı artık doğru", r)
        self.assertIn(f"  - {self.kod(self.iki)}: İkinci iş", r, "açıklama yoksa başlık")
        d = kos.durum_metni(self.ayar)
        self.assertIn(f"biten {self.kod(self.bir)}: Birinci iş bitti, çıktı artık doğru", d)

    def test_yalniz_bakis_canli_kayit_yazmaz(self) -> None:
        """MOT-HRT-38: bekçi ve --baslatma sonraki(baslat=False) çağırır; panel sahte "çalışıyor" göstermesin."""
        self.assertTrue(kos.sonraki(self.ayar, baslat=False).startswith("PAKET"))
        self.assertEqual(kos.canli_oku(self.ayar), {})

    def test_bitti_canli_kaydi_kapandi_isaretler(self) -> None:
        """MOT-KOS-38: `kos kaydet` denmeden `yh bitti` ile kapanan madde başka sohbeti engellemez; ölçüm başlangıcı kalır."""
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "aaaa1111-oturum"}):
            kos.sonraki(self.ayar)
        bas = kos.canli_oku(self.ayar)["madde"]["baslangic"]
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bbbb2222-oturum"}):
            self.assertIn("başka sohbette sürüyor", kos.baska_zincir(self.ayar) or "")
            islem.bitti(self.ayar, self.bir, "test 1/1")
            self.assertIsNone(kos.baska_zincir(self.ayar), "kapanan madde engellemez")
        m = kos.canli_oku(self.ayar)["madde"]
        self.assertTrue(m["kapandi"])
        self.assertEqual(m["baslangic"], bas)
        self.assertTrue(kos.kaydet(self.ayar, self.bir, "durum: bitti").startswith("TAMAM"))
        self.assertEqual(kos.canli_oku(self.ayar), {}, "kaydet kaydı temizler")

    def test_aciklama_kurali_belgelerde(self) -> None:
        kok = Path(kos.__file__).resolve().parents[2]
        for yol in ("skills/yh/reference/kos.md", ".claude/agents/yh-isci.md"):
            metin = re.sub(r"\s+", " ", (kok / yol).read_text(encoding="utf-8"))
            self.assertIn("Bitince açıklama: `durum: bitti · <ne yapıldı, ne kazandırdı>`", metin, yol)

    def test_yuklenmeyen_ajan_tipi_yedegi_belgede(self) -> None:
        # Önlem: oturum içinde yazılan .claude/agents tipi o oturumda yüklenmez; yedek yol belgede kalmalı.
        kok = Path(kos.__file__).resolve().parents[2]
        metin = re.sub(r"\s+", " ", (kok / "skills/yh/reference/kos.md").read_text(encoding="utf-8"))
        self.assertIn("Tip yüklü değilse", metin)
        self.assertIn("general-purpose + paket", metin)

    def test_sur_gece_raporu(self) -> None:
        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertIn("soru bekliyor", son)
        r = kos.rapor_yolu(self.ayar).read_text(encoding="utf-8")
        self.assertIn(f"Biten (2): {self.kod(self.bir)}, {self.kod(self.iki)}", r)
        self.assertIn(f"askıya alınan: {self.kod(self.kisi)}", r)
        self.assertIn("Sabah: kişiye sorular", r)
        self.assertIn(self.kod(self.kisi), r.split("Sabah")[1])
        ilk = r.splitlines()[0]
        self.assertTrue(ilk.startswith("Bekleyen soru: 1 · ilk: "), ilk)
        self.assertIn(self.kod(self.kisi), ilk)

    def test_sur_kapanmayan_madde_tekrar_sonra_durur(self) -> None:
        modeller: list[str] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            modeller.append(model)
            return 0, "durum: kapanmadı"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertEqual(modeller, ["sonnet", "opus", "opus"], "2 deneme + teşhis turu")
        self.assertIn("deneme kapanmadı", son)
        self.assertIn("teşhis satırı tanınmadı", son)

    def test_sur_limit_durur_madde_acik_kalir(self) -> None:
        son = kos.sur(self.ayar, calistir=lambda *a: (1, "Claude usage limit reached"))
        self.assertIn("DUR limit", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, "/")

    def olay_satiri(self, tur: str, u: float, sifirla: int) -> str:
        return json.dumps(
            {"type": "rate_limit_event", "rate_limit_info": {"rateLimitType": tur, "utilization": u, "resetsAt": sifirla}}
        )

    def test_limit_ayikla_toleransli(self) -> None:
        cikti = "\n".join(
            [
                "{bozuk",
                json.dumps({"type": "rate_limit_event"}),
                self.olay_satiri("five_hour", 0.5, 2000),
                self.olay_satiri("seven_day", 99.5, 3000),
                json.dumps({"type": "result", "result": "durum: bitti"}),
            ]
        )
        r = kos.limit_ayikla(cikti)
        self.assertEqual(r["five_hour"], {"utilization": 50.0, "resetsAt": 2000.0})
        self.assertEqual(r["seven_day"]["utilization"], 99.5)
        self.assertEqual(kos.limit_ayikla("düz metin"), {})
        self.assertEqual(kos._sonuc_metni(cikti), "{bozuk\ndurum: bitti")

    def test_sonraki_limit_esiginde_durur(self) -> None:
        kos.limit_yaz(self.ayar, {"seven_day": {"utilization": 99.0, "resetsAt": 5000.0}}, 1.0)
        self.assertTrue((self.ayar.durum_dizini / "limit.json").exists())
        son = kos.sonraki(self.ayar, saat=lambda: 1000.0)
        self.assertIn("DUR limit: hafta limiti", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, " ")
        self.assertTrue(kos.sonraki(self.ayar, saat=lambda: 6000.0).startswith("PAKET"))

    def test_limit_hesap_basina_ve_eski_bicim(self) -> None:
        yol = self.ayar.durum_dizini / "limit.json"
        yol.parent.mkdir(parents=True, exist_ok=True)
        eski = {"seven_day": {"utilization": 99.0, "resetsAt": 5000.0}}
        yol.write_text(json.dumps({"okundu": 1.0, "limitler": eski}), encoding="utf-8")
        ana, ikinci = self.ev / ".claude", self.ev / ".claude-ikinci"
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ana)}):
            self.assertEqual(kos.limit_doldu(self.ayar, 1000.0), ("seven_day", 5000.0))  # eski → varsayılan hesap
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ikinci)}):
            self.assertIsNone(kos.limit_doldu(self.ayar, 1000.0), "eski kayıt öbür hesaba sızmaz")
            kos.limit_yaz(self.ayar, {"five_hour": {"utilization": 10.0, "resetsAt": 9000.0}}, 2.0)
            self.assertIsNone(kos.limit_doldu(self.ayar, 1000.0))
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ana)}):
            self.assertEqual(kos.limit_doldu(self.ayar, 1000.0), ("seven_day", 5000.0), "üstüne yazılmadı")
        veri = json.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual(set(veri["hesaplar"]), {".claude", ".claude-ikinci"})
        self.assertNotIn("@", yol.read_text(encoding="utf-8"))

    def test_limit_satirlari_iki_hesap_iki_satir_bayat(self) -> None:
        ana, ikinci = self.ev / ".claude", self.ev / ".claude-ikinci"
        simdi = 100000.0
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ana)}):
            kos.limit_yaz(self.ayar, {"five_hour": {"utilization": 40.0, "resetsAt": simdi + 3600}}, simdi - 600)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ikinci)}):
            kos.limit_yaz(self.ayar, {"seven_day": {"utilization": 12.0, "resetsAt": simdi + 9000}}, simdi - 6 * 3600)
        sat = kos.limit_satirlari(self.ayar, simdi)
        self.assertEqual(len(sat), 2)
        self.assertTrue(sat[0].startswith(".claude · 5 saat %40 (sıfırlanma "))
        self.assertNotIn("bayat", sat[0])
        self.assertTrue(sat[1].startswith(".claude-ikinci · hafta %12"))
        self.assertIn("bayat (okundu", sat[1])
        d = kos.durum_metni(self.ayar, saat=lambda: simdi)
        self.assertIn("\nlimit .claude · 5 saat %40", d)
        self.assertIn("\nlimit .claude-ikinci · hafta %12", d)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ana)}):
            kos.limit_yaz(self.ayar, {"five_hour": {"utilization": 41.0, "resetsAt": time.time() + 3600}}, time.time())
        self.assertIn("- Limit .claude · 5 saat %41", kos.rapor_yaz(self.ayar, 0, "x"))

    def test_limit_tazele_her_hesabi_ayri_yazar(self) -> None:
        ayar = self.ayar
        pencere = {
            "unifiedWindows": {
                "five_hour": {"utilization": 0.5, "resetsAt": 9000},
                "seven_day": {"utilization": 0.1, "resetsAt": 9500},
            }
        }
        cikti = json.dumps({"type": "rate_limit_event", "rate_limit_info": pencere})
        ana, ikinci = self.ev / ".claude", self.ev / ".claude-ikinci"
        for d in (ana, ikinci):
            d.mkdir()
            (d / ".credentials.json").write_text("{}", encoding="utf-8")
        ayar.ham.setdefault("kos", {})["hesaplar"] = [str(ana), str(ikinci)]
        gelen: list[Path | None] = []

        def sahte(d: Path | None) -> str:
            gelen.append(d)
            return cikti

        r = kos.limit_tazele(ayar, 5.0, sahte)
        self.assertEqual(gelen, [ana, ikinci])
        self.assertEqual(set(r), {".claude", ".claude-ikinci"})
        self.assertEqual(r[".claude"]["five_hour"], {"utilization": 50.0, "resetsAt": 9000.0})
        veri = json.loads((ayar.durum_dizini / "limit.json").read_text(encoding="utf-8"))
        self.assertEqual(set(veri["hesaplar"]), set(r))
        self.assertEqual(kos.limit_tazele(ayar, 6.0, lambda d: "çıktı yok"), {}, "okunamayan hesap eski kaydı bozmaz")

    def test_uyku_engeli_sur_boyunca_acik_sonra_birakilir(self) -> None:
        bayraklar: list[int] = []

        def sahte(b: int) -> int:
            bayraklar.append(b)
            return 1

        with self.assertRaises(RuntimeError), kos.uyku_engeli(sahte):
            self.assertEqual(bayraklar, [0x80000001])
            raise RuntimeError("tur patladı")
        self.assertEqual(bayraklar, [0x80000001, 0x80000000], "hatada da bırakılır")

    def test_bildirim_konu_yoksa_sessiz_varsa_durunca_gider(self) -> None:
        ayar = self.ayar
        gelen: list[tuple[str, str]] = []
        kos.sur(ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1, bildir=lambda b, m: gelen.append((b, m)))
        self.assertEqual(gelen, [], "ntfy_konu yok: sessiz")
        self.assertFalse(kos.ntfy_gonder(ayar, "b", "m"), "konu yok: ağa çıkılmaz")
        ayar.ham.setdefault("kos", {})["ntfy_konu"] = "yh-deneme"
        kos.sur(ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1, bildir=lambda b, m: gelen.append((b, m)))
        self.assertEqual(len(gelen), 1, gelen)
        self.assertIn("durdu", gelen[0][0])
        self.assertTrue(gelen[0][1].startswith("DUR"), gelen)

    def test_bildirim_gonderici_hatasi_surucuyu_bozmaz(self) -> None:
        ayar = self.ayar
        ayar.ham.setdefault("kos", {})["ntfy_konu"] = "yh-deneme"

        def patlak(b: str, m: str) -> None:
            raise OSError("ağ yok")

        d = kos.sur(ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1, bildir=patlak)
        self.assertTrue(d.startswith("DUR"), d)

    def test_bildirim_soru_acilinca_gider(self) -> None:
        from yolharitasi.suzgec import suz

        ayar = self.ayar
        ayar.ham.setdefault("kos", {})["ntfy_konu"] = "yh-deneme"
        gelen: list[tuple[str, str]] = []

        def soran(_a: object, istem: str, model: str, efor: str) -> tuple[int, str]:
            suz(self.ayar, "Çıktı biçimi ne olsun?", self.kod(self.bir), ["json", "metin"], "json", geri_donussuz=True)
            return 0, "durum: soru"

        kos.sur(ayar, calistir=soran, azami=1, dal_ac=False, bildir=lambda b, m: gelen.append((b, m)))
        self.assertTrue(any("soru" in b for b, _ in gelen), gelen)

    def test_sur_uyku_engelini_sarar(self) -> None:
        bayraklar: list[int] = []
        def sahte(b: int) -> int:
            bayraklar.append(b)
            return 1

        kos.sur(self.ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1, uyku_engeli_cagri=sahte)
        self.assertEqual(bayraklar[0], 0x80000001)
        self.assertEqual(bayraklar[-1], 0x80000000)

    def test_sur_limitte_bekler_ve_ayni_maddeden_surer(self) -> None:
        simdi = [1000.0]
        uykular: list[float] = []
        cagri = [0]

        def uyu(sn: float) -> None:
            uykular.append(sn)
            simdi[0] += sn

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            cagri[0] += 1
            if cagri[0] == 1:
                return 1, self.olay_satiri("five_hour", 1.0, 4000)  # 1.0 = %100
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        son = kos.sur(self.ayar, calistir=sahte, uyku=uyu, saat=lambda: simdi[0])
        self.assertEqual(len(uykular), 1)
        self.assertGreaterEqual(uykular[0], 3000)
        self.assertEqual(self.harita().madde(self.bir).kutu, "x")
        self.assertEqual(self.harita().madde(self.iki).kutu, "x")
        self.assertNotIn("limit", son)
        adlar = [k.get("olay") for k in __import__("yolharitasi.olay", fromlist=["x"]).oku(self.ayar.durum_dizini)]
        self.assertIn("kos_limit_bekle", adlar)
        self.assertIn("devir", adlar)

    def _iki_hesap(self, ayar: Ayar) -> tuple[Path, Path]:
        a, b = self.ev / "hesapA", self.ev / "hesapB"
        for d in (a, b):
            d.mkdir()
            (d / ".credentials.json").write_text("{}", encoding="utf-8")
        ayar.ham.setdefault("kos", {})["hesaplar"] = [str(a), str(b)]
        return a, b

    def _gecis_kos(self, ayar: Ayar, b: Path, simdi: list[float], uykular: list[float], b_dolu: float | None) -> list[str]:
        import time

        if b_dolu is not None:
            kos.limit_yaz(ayar, {"five_hour": {"utilization": 100.0, "resetsAt": b_dolu}}, simdi[0], "hesapB")
        envler: list[str] = []

        def uyu(sn: float) -> None:
            uykular.append(sn)
            simdi[0] += sn

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            envler.append(os.environ.get("CLAUDE_CONFIG_DIR", ""))
            if len(envler) == 1:
                return 1, self.olay_satiri("five_hour", 1.0, int(time.time()) + 3000)
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(ayar, calistir=sahte, uyku=uyu, saat=lambda: simdi[0])
        return envler

    def test_sur_limitte_dolmamis_hesaba_gecer(self) -> None:
        import time

        ayar = self.ayar
        a, b = self._iki_hesap(ayar)
        uykular: list[float] = []
        envler = self._gecis_kos(ayar, b, [time.time()], uykular, None)
        self.assertEqual(envler[:2], [str(a), str(b)])  # ilk çağrı A, limit dolunca B
        self.assertEqual(uykular, [], "öbür hesap boşken bekleme yok")
        self.assertEqual(self.harita().madde(self.bir).kutu, "x", "yarıda kalan madde yeni hesapla sürdü")
        olaylar = __import__("yolharitasi.olay", fromlist=["x"]).oku(self.ayar.durum_dizini)
        g = [k for k in olaylar if k.get("olay") == "kos_hesap_gecis"]
        self.assertEqual([(k["kimden"], k["kime"]) for k in g], [("hesapA", "hesapB")])
        self.assertNotIn("kos_limit_bekle", [k.get("olay") for k in olaylar])
        self.assertIn("Hesap   hesapA → hesapB", (self.ayar.durum_dizini / "devir.md").read_text(encoding="utf-8"))

    def test_sur_hepsi_doluysa_en_erken_sifirlanani_bekler(self) -> None:
        import time

        ayar = self.ayar
        a, b = self._iki_hesap(ayar)
        simdi = [time.time()]
        uykular: list[float] = []
        envler = self._gecis_kos(ayar, b, simdi, uykular, simdi[0] + 500)
        self.assertEqual(envler[:2], [str(a), str(b)])
        self.assertEqual(len(uykular), 1)
        self.assertTrue(500 <= uykular[0] < 600, uykular)  # A'nın 3000 sn'sini değil B'nin 500 sn'sini bekler
        olaylar = __import__("yolharitasi.olay", fromlist=["x"]).oku(self.ayar.durum_dizini)
        self.assertEqual([k["hesap"] for k in olaylar if k.get("olay") == "kos_limit_bekle"], ["hesapB"])
        self.assertEqual(self.harita().madde(self.bir).kutu, "x")

    def test_sur_limit_bekleme_kapali_durur(self) -> None:
        sahte = lambda *a: (1, self.olay_satiri("seven_day", 100.0, 4000))  # noqa: E731
        son = kos.sur(self.ayar, calistir=sahte, saat=lambda: 1000.0, bekle=False)
        self.assertIn("DUR limit: hafta limiti", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, "/")

    def test_canli_sonraki_yazar_kaydet_temizler(self) -> None:
        self.assertEqual(kos.canli_oku(self.ayar), {})
        kos.sonraki(self.ayar, saat=lambda: 1000.0)
        v = kos.canli_oku(self.ayar)
        m = v["madde"]
        self.assertEqual(m["kod"], self.kod(self.bir))
        self.assertEqual((m["model"], m["efor"], m["yer"], m["baslangic"]), ("sonnet", "medium", "alt ajan", 1000.0))
        kos.sonraki(self.ayar, saat=lambda: 1500.0)
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["baslangic"], 1000.0, "aynı madde sürerse başlangıç korunur")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        kos.kaydet(self.ayar, self.bir, "durum: bitti")
        self.assertFalse(kos.canli_yolu(self.ayar).exists(), "kaydet temizler (sürücü yoksa dosya kalmaz)")
        kos.sonraki(self.ayar, oturum="sonnet")
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["yer"], "bu sohbet")

    def test_canli_surucu_pid_arac_madde_temizlenince_kalir(self) -> None:
        kos.canli_surucu(self.ayar, 4242, lambda: 10.0)
        with mock.patch.object(kos.os, "getpid", return_value=4242):  # sürücü süreci kendi kaydını engel saymaz
            kos.sonraki(self.ayar, saat=lambda: 11.0)
        kos.canli_yer(self.ayar, "sürücü", lambda: 12.0)
        kos.canli_arac(self.ayar, "Bash", lambda: 13.0)
        v = kos.canli_oku(self.ayar)
        self.assertEqual(v["madde"]["yer"], "sürücü")
        self.assertEqual((v["surucu"]["pid"], v["surucu"]["arac"], v["surucu"]["arac_zaman"]), (4242, "Bash", 13.0))
        kos.kaydet(self.ayar, self.bir, "durum: kapanmadı")
        v = kos.canli_oku(self.ayar)
        self.assertNotIn("madde", v)
        self.assertEqual(v["surucu"]["pid"], 4242, "sürücü bölümü kaydetten sonra da kalır")
        kos.canli_bitir(self.ayar)
        self.assertEqual(kos.canli_oku(self.ayar), {})

    def test_tek_zincir_kilidi(self) -> None:
        """MOT-KOS-30: yaşayan başka sürücü ya da başka hesabın taze maddesi varken sonraki DUR; bayat kayıt engellemez."""
        kos.canli_surucu(self.ayar, 999999, lambda: 100.0)
        with mock.patch.object(kos, "yasiyor", return_value=True):
            p = kos.sonraki(self.ayar, saat=lambda: 101.0)
        self.assertTrue(p.startswith("DUR zincir gece sürücüsünde (pid 999999"), p)
        self.assertEqual(self.harita().madde(self.bir).kutu, " ", "madde başlatılmadı")
        with mock.patch.object(kos, "yasiyor", return_value=False):
            self.assertIn("PAKET", kos.sonraki(self.ayar, saat=lambda: 102.0), "ölü sürücü engellemez")
        kos.canli_bitir(self.ayar)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(Path.home() / ".claude-hesap-ikinci")}):
            kos.sonraki(self.ayar, saat=lambda: 200.0)
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["hesap"], ".claude-ikinci")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
            p = kos.sonraki(self.ayar, saat=lambda: 201.0)
            self.assertIn("başka hesabın sohbetinde sürüyor (.claude-ikinci)", p)
            sn = int(self.ayar.ham.get("kos", {}).get("oturum_sn", 3600))
            self.assertIn("PAKET", kos.sonraki(self.ayar, saat=lambda: 200.0 + sn + 1), "bayat kayıt engellemez")

    def test_ayni_hesapta_ikinci_sohbet_kilitli(self) -> None:
        """MOT-KOS-31: aynı hesapta başka oturumun taze maddesi varken sonraki DUR; --zorla devralır."""
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "aaaa1111-oturum"}):
            kos.sonraki(self.ayar, saat=lambda: 100.0)
            self.assertIn("PAKET", kos.sonraki(self.ayar, saat=lambda: 101.0), "aynı oturum sürer")
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["oturum"], "aaaa1111-oturum")
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bbbb2222-oturum"}):
            p = kos.sonraki(self.ayar, saat=lambda: 102.0)
            self.assertIn("başka sohbette sürüyor (oturum aaaa1111)", p)
            self.assertIn("--zorla", p)
            self.assertIn("PAKET", kos.sonraki(self.ayar, saat=lambda: 103.0, zorla=True))
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["oturum"], "bbbb2222-oturum", "zorla devralır")

    def test_yazma_kancasi(self) -> None:
        """MOT-KOS-31: PreToolUse yazma kancası; yaşayan sürücü ya da başka oturumun maddesi varken reddeder."""
        from yolharitasi import kanca

        girdi = {"cwd": str(self.kok), "session_id": "bbbb2222-oturum", "tool_name": "Edit"}
        self.assertIsNone(kanca.yazma(girdi), "kayıt yok: geçer")
        kos.canli_surucu(self.ayar, 999999)
        with mock.patch.object(kos, "yasiyor", return_value=True):
            r = kanca.yazma(girdi)
            assert r is not None
            self.assertEqual(r["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertIn("gece sürücüsü çalışıyor (pid 999999", r["hookSpecificOutput"]["permissionDecisionReason"])
            with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
                self.assertIsNone(kanca.yazma(girdi), "sürücünün alt oturumu geçer")
        with mock.patch.object(kos, "yasiyor", return_value=False):
            self.assertIsNone(kanca.yazma(girdi), "ölü sürücü engellemez")
        kos.canli_bitir(self.ayar)
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "aaaa1111-oturum"}):
            kos.sonraki(self.ayar)
        r = kanca.yazma(girdi)
        assert r is not None
        self.assertIn("başka sohbette sürüyor", r["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(kanca.yazma({**girdi, "session_id": "aaaa1111-oturum"}), "zinciri yürüten sohbet geçer")
        self.assertIsNone(kanca.yazma({"cwd": str(self.ev)}), "yh projesi değil: geçer")

    def test_yazma_kancasi_kok_disi_gecer(self) -> None:
        """MOT-KOS-33: yalnız proje kökü altındaki yol reddedilir; kök dışı (geçici klasör) geçer."""
        from yolharitasi import kanca

        kos.canli_surucu(self.ayar, 999999)
        with mock.patch.object(kos, "yasiyor", return_value=True):
            temel = {"cwd": str(self.kok), "session_id": "bbbb2222-oturum", "tool_name": "Write"}
            ic = {**temel, "tool_input": {"file_path": str(self.kok / "a" / "x.md")}}
            r = kanca.yazma(ic)
            assert r is not None
            self.assertEqual(r["hookSpecificOutput"]["permissionDecision"], "deny", "kök içi ret")
            goreli = {**temel, "tool_input": {"file_path": "a/x.md"}}
            self.assertIsNotNone(kanca.yazma(goreli), "göreli yol kök içi: ret")
            dis = {**temel, "tool_input": {"file_path": str(self.ev / "gecici.txt")}}
            self.assertIsNone(kanca.yazma(dis), "kök dışı geçer")

    def test_canli_bayatlik(self) -> None:
        self.assertIsNone(kos.canli_bayat(self.ayar), "dosya yok: bayat değil")
        kos.sonraki(self.ayar, saat=lambda: 1000.0)
        sn = int(self.ayar.ham.get("kos", {}).get("oturum_sn", 3600))
        self.assertIsNone(kos.canli_bayat(self.ayar, saat=lambda: 1000.0 + sn))
        self.assertIn("güncellenmedi", kos.canli_bayat(self.ayar, saat=lambda: 1000.0 + sn + 1) or "")
        kos.canli_surucu(self.ayar, 777, lambda: 2000.0)
        self.assertIsNone(kos.canli_bayat(self.ayar, saat=lambda: 2001.0, canli=lambda p: True))
        ol = kos.canli_bayat(self.ayar, saat=lambda: 2001.0, canli=lambda p: False)
        self.assertIn("yaşamıyor", ol or "")
        self.assertIn("777", ol or "")
        kos.canli_yolu(self.ayar).write_text("{bozuk", encoding="utf-8")
        self.assertIsNone(kos.canli_bayat(self.ayar), "bozuk dosya boş sayılır")

    def test_durum_satiri(self) -> None:
        bos = kos.durum_satiri(self.ayar, saat=lambda: 1000.0)
        self.assertIn("%", bos)
        self.assertNotIn(chr(10), bos)
        kos.sonraki(self.ayar, saat=lambda: 1000.0)
        kos.canli_surucu(self.ayar, 777, lambda: 1000.0)
        kos.canli_arac(self.ayar, "Bash", lambda: 1100.0)
        t = kos.durum_satiri(self.ayar, saat=lambda: 1120.0, canli=lambda p: True)
        self.assertTrue(t.startswith("kos ▶ "), t)
        self.assertIn("2 dk", t)
        self.assertTrue(t.endswith("Bash"), t)
        self.assertNotIn(chr(10), t)
        olu = kos.durum_satiri(self.ayar, saat=lambda: 1120.0, canli=lambda p: False)
        self.assertTrue(olu.startswith("kos ✖ durdu"), olu)
        self.assertIn("777", olu)

    def test_durum_metni_canli_dosyayi_kullanir(self) -> None:
        self.assertNotIn("sürücü", kos.durum_metni(self.ayar, saat=lambda: 1000.0))
        kos.sonraki(self.ayar, saat=lambda: 1000.0)
        kos.canli_surucu(self.ayar, 777, lambda: 1000.0)
        t = kos.durum_metni(self.ayar, saat=lambda: 1120.0, canli=lambda p: True)
        self.assertIn("sürücü canlı · madde ", t)
        self.assertIn("2 dk", t)
        olu = kos.durum_metni(self.ayar, saat=lambda: 1120.0, canli=lambda p: False)
        self.assertIn("sürücü durdu", olu)
        self.assertIn("777", olu)

    def test_adim_notu_madde_adimlarini_yazar_sinirli_kalir(self) -> None:
        kos.canli_surucu(self.ayar, 4242, lambda: 10.0)
        with mock.patch.object(kos.os, "getpid", return_value=4242):
            kos.sonraki(self.ayar, saat=lambda: 11.0)
        kos.canli_arac(self.ayar, "Read", lambda: 12.0, ayrinti="kos.py")
        kos.canli_arac(self.ayar, "Bash", lambda: 13.0, ayrinti="Testleri koş")
        v = kos.canli_oku(self.ayar)
        self.assertEqual((v["madde"]["adim"], v["surucu"]["ayrinti"]), (2, "Testleri koş"))
        not_ = kos.adim_notu_yolu(self.ayar).read_text(encoding="utf-8")
        self.assertIn("# Şimdi yürüyen: " + v["madde"]["kod"], not_)
        self.assertIn("**Read** · kos.py", not_)
        self.assertLess(not_.index("**Read**"), not_.index("**Bash**"))
        for i in range(kos.ADIM_SINIRI + 5):
            kos.canli_arac(self.ayar, "Grep", lambda: 14.0, ayrinti=f"d{i}")
        satir = [s for s in kos.adim_notu_yolu(self.ayar).read_text(encoding="utf-8").splitlines() if s.startswith("- ")]
        self.assertEqual(len(satir), kos.ADIM_SINIRI + 1, "son N adım + atıldı işareti")
        self.assertTrue(satir[0].startswith("- … "))
        self.assertIn(f"d{kos.ADIM_SINIRI + 4}", satir[-1])

    def test_arac_ayrintisi_kisa_parca(self) -> None:
        self.assertEqual(kos._arac_ayrintisi({"command": "ls -la", "description": "Dosyaları listele"}), "Dosyaları listele")
        self.assertEqual(kos._arac_ayrintisi({"file_path": r"C:\a\b\kos.py"}), "kos.py")
        self.assertEqual(kos._arac_ayrintisi({"pattern": "def x"}), "def x")
        self.assertEqual(len(kos._arac_ayrintisi({"command": "x" * 200})), 80)
        self.assertEqual(kos._arac_ayrintisi(None), "")
        cagri = {"type": "tool_use", "name": "Read", "input": {"file_path": "/a/b.md"}}
        sat = json.dumps({"type": "assistant", "message": {"content": [cagri]}})
        self.assertEqual(kos._satir_adimlari(sat), [("Read", "b.md")])

    def test_canli_arac_satirdan_ayiklanir(self) -> None:
        icerik = [{"type": "text", "text": "x"}, {"type": "tool_use", "name": "Read"}, {"type": "tool_use", "name": "Edit"}]
        sat = json.dumps({"type": "assistant", "message": {"content": icerik}})
        self.assertEqual(kos._satir_araci(sat), "Edit")
        self.assertIsNone(kos._satir_araci('{"type":"result","result":"tool_use"}'))
        self.assertIsNone(kos._satir_araci("düz satır"))

    def test_sur_canli_dosyayi_yazar_ve_bitince_siler(self) -> None:
        gorulen: list[dict] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            v = kos.canli_oku(ayar)
            gorulen.append(v)
            kos.canli_arac(ayar, "Bash")
            islem.bitti(ayar, self.harita().madde(v["madde"]["id"]).id, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(self.ayar, calistir=sahte, dal_ac=False)
        self.assertTrue(gorulen)
        self.assertEqual(gorulen[0]["madde"]["yer"], "sürücü")
        self.assertEqual(gorulen[0]["surucu"]["pid"], os.getpid())
        self.assertFalse(kos.canli_yolu(self.ayar).exists(), "sürücü çıkınca dosya kalkar")

    def test_claude_calistir_akista_son_araci_yazar(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            betik = Path(d) / "sahte.py"
            betik.write_text(
                "import json,sys\nsys.stdin.read()\n"
                "print(json.dumps({'type':'assistant','message':{'content':[{'type':'tool_use','name':'Grep'}]}}))\n"
                "print(json.dumps({'type':'result','result':'durum: bitti'}))\n",
                encoding="utf-8",
            )
            import sys

            with mock.patch.dict(os.environ, {"YH_CLAUDE": f'"{sys.executable}" "{betik}"'}):
                rc, cikti = kos.claude_calistir(self.ayar, "istem", "sonnet", "medium")
        self.assertEqual(rc, 0)
        self.assertIn("durum: bitti", kos._ozet(cikti))
        self.assertEqual(kos.canli_oku(self.ayar)["surucu"]["arac"], "Grep")

    def test_hafif_bayraklar_komutta(self) -> None:
        import sys

        ayar = self.ayar  # property: her çağrıda yeni nesne, tek örnek tut

        with tempfile.TemporaryDirectory() as d:
            betik = Path(d) / "sahte.py"
            betik.write_text("import sys\nsys.stdin.read()\nprint(' '.join(sys.argv[1:]))\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"YH_CLAUDE": f'"{sys.executable}" "{betik}"'}):
                rc, cikti = kos.claude_calistir(ayar, "i", "sonnet", "medium")
                self.assertEqual(rc, 0)
                self.assertIn("--strict-mcp-config", cikti)
                self.assertIn("--disable-slash-commands", cikti)
                self.assertIn("--tools Read,Edit,Write,Bash,Grep,Glob", cikti)
                self.assertNotIn("--bare", cikti)
                ayar.ham.setdefault("kos", {})["hafif"] = False
                rc, cikti = kos.claude_calistir(ayar, "i", "sonnet", "medium")
                self.assertNotIn("--strict-mcp-config", cikti)
                self.assertNotIn("--tools", cikti)

    def test_hesaplar_ayari_claude_o_dizinle_baslar(self) -> None:
        import contextlib
        import io
        import sys

        ayar = self.ayar
        ok, eksik_kimlik, yok = self.ev / "a", self.ev / "b", self.ev / "yok"
        ok.mkdir()
        (ok / ".credentials.json").write_text("{}", encoding="utf-8")
        eksik_kimlik.mkdir()
        ayar.ham.setdefault("kos", {})["hesaplar"] = [str(yok), str(eksik_kimlik), str(ok)]
        uygun, uyari = kos.hesap_dizinleri(ayar)
        self.assertEqual(uygun, [ok])
        self.assertEqual(len(uyari), 2)
        with tempfile.TemporaryDirectory() as d:
            betik = Path(d) / "sahte.py"
            betik.write_text(
                "import os,sys\nsys.stdin.read()\nprint(os.environ.get('CLAUDE_CONFIG_DIR'))\n",
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"YH_CLAUDE": f'"{sys.executable}" "{betik}"'}):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    rc, cikti = kos.claude_calistir(ayar, "i", "sonnet", "medium")
                self.assertEqual((rc, cikti.strip()), (0, str(ok)))
                self.assertIn("UYARI hesap atlandı", err.getvalue())
                del ayar.ham["kos"]["hesaplar"]  # ayar yok: bugünkü gibi, ortam olduğu gibi
                rc, cikti = kos.claude_calistir(ayar, "i", "sonnet", "medium")
                self.assertEqual(cikti.strip(), str(self.ev))
        ayar.ham["kos"]["hesaplar"] = [str(yok)]
        self.assertIsNone(kos.hesap_sec(ayar))

    def test_sur_gercek_surec_sahte_claude(self) -> None:
        import os
        import sys
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as d:
            gunluk = Path(d) / "args.txt"
            betik = Path(d) / "sahte.py"
            betik.write_text(
                "import sys\n"
                "g = sys.stdin.read()[:12].replace(chr(10), '~')\n"
                "open(sys.argv[1], 'a').write(' '.join(sys.argv[2:]) + '|' + g + chr(10))\n"
                "print('durum: kapanmadı')\n",
                encoding="utf-8",
            )
            eski = os.environ.get("YH_CLAUDE")
            os.environ["YH_CLAUDE"] = f'"{sys.executable}" "{betik}" "{gunluk}"'
            try:
                son = kos.sur(self.ayar)
            finally:
                if eski is None:
                    os.environ.pop("YH_CLAUDE")
                else:
                    os.environ["YH_CLAUDE"] = eski
            satir = gunluk.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(satir), 3, satir)  # 2 deneme + teşhis turu (MOT-KOS-43)
            self.assertTrue(
                satir[0].startswith(
                    "-p --output-format stream-json --verbose --model sonnet --effort medium --permission-mode auto "
                    "--strict-mcp-config --disable-slash-commands --tools Read,Edit,Write,Bash,Grep,Glob|[ctx:atla]~P"
                ),
                satir[0],
            )
            self.assertIn("deneme kapanmadı", son)

    def _git(self, *a: str) -> str:
        import subprocess

        r = subprocess.run(["git", *a], cwd=self.ayar.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def test_sur_gece_dali_madde_basi_commit(self) -> None:
        """MOT-KOS-13 (K-0036): kos sur yh/gece-TARİH dalı açar; her TAMAM madde tek commit (madde adı + kanıt), yalnız
        madde sırasında değişen dosyalar; önceden kirli dosya girmez; push yok; rapor dal + commit listesini verir."""
        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "ilk")
        (self.ayar.kok / "kirli.txt").write_text("önceden\n", encoding="utf-8")
        yazilan = {self.bir: "bir.txt", self.iki: "iki.txt"}

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            (ayar.kok / yazilan[kimlik]).write_text("iş\n", encoding="utf-8")
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(self.ayar, calistir=sahte, saat=lambda: 1_790_000_000.0)
        dal = self._git("rev-parse", "--abbrev-ref", "HEAD")
        self.assertTrue(dal.startswith("yh/gece-2026-"), dal)
        kayit = self._git("log", "--format=%s", "main..HEAD").splitlines()
        self.assertEqual(len(kayit), 2, kayit)
        self.assertIn(self.kod(self.bir), kayit[1])
        self.assertIn("kanıt: test 1/1", self._git("log", "-1", "--format=%B", "HEAD~1"))
        ilk = self._git("show", "--name-only", "--format=", "HEAD~1").splitlines()
        self.assertIn("bir.txt", ilk)
        self.assertNotIn("iki.txt", ilk)
        tum = self._git("diff", "--name-only", "main", "HEAD").splitlines()
        self.assertNotIn("kirli.txt", tum, "madde öncesi değişiklik commit'e girmez")
        self.assertIn("kirli.txt", self._git("status", "--porcelain"))
        self.assertEqual(self._git("remote"), "", "push yok")
        rapor = kos.rapor_yolu(self.ayar).read_text(encoding="utf-8")
        self.assertIn(f"Gece dalı: {dal}", rapor)
        self.assertEqual(rapor.count("- Commit: "), 2)
        kos.sur(self.ayar, calistir=sahte)
        self.assertEqual(self._git("rev-parse", "--abbrev-ref", "HEAD"), dal, "gece dalındaysa yeni dal açılmaz")

    def test_sur_commit_yalniz_isci_yazi_kaydi(self) -> None:
        """MOT-KOS-32a (F-0014): sürücü ortamında yazma kancası işçinin yolunu kaydeder; madde commit'i yalnız onu alır,
        aynı aralıkta dışarıdan yazılan dosya girmez. Kayıt yoksa fark yöntemi (commit_yollari)."""
        from yolharitasi import kanca

        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "ilk")

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            (ayar.kok / "isci.txt").write_text("iş\n", encoding="utf-8")
            (ayar.kok / "dis.txt").write_text("başka sohbet\n", encoding="utf-8")
            girdi = {"cwd": str(ayar.kok), "tool_input": {"file_path": str(ayar.kok / "isci.txt")}}
            with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
                self.assertIsNone(kanca.yazma(girdi))
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(self.ayar, calistir=sahte, azami=1, saat=lambda: 1_790_000_000.0)
        ilk = self._git("show", "--name-only", "--format=", "HEAD").splitlines()
        kod = [y for y in ilk if not y.lstrip('"').startswith("yol-haritasi/")]  # MOT-KOS-50e: harita kasası da girer
        self.assertEqual(kod, ["isci.txt"], ilk)
        self.assertIn("dis.txt", self._git("status", "--porcelain"))
        self.assertIsNone(kos.yazi_kaydi(self.ayar, self.bir), "commit sonrası kayıt silinir")
        self.assertEqual(kos.commit_yollari(self.ayar, self.bir, ["a", "b"]), ["a", "b"], "kayıt yok: fark yöntemi")
        kos.yazi_kaydet(self.ayar, self.bir, "a")
        self.assertEqual(kos.commit_yollari(self.ayar, self.bir, ["a", "b"]), ["a"])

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


class BayrakOlayTesti(KosTesti):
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
