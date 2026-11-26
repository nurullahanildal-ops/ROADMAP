from __future__ import annotations

import json
import shutil
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, kos


class KosTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.iki = islem.ekle(self.ayar, "BE-KOS", "İkinci iş", bagimli=[self.bir])
        self.kisi = islem.ekle(self.ayar, "BE-KOS", "Kişinin eli", alanlar={"kisi": "el"})

    def kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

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

    def test_kaydet_deneme_tekrar_sonra_sorun(self) -> None:
        kos.sonraki(self.ayar)
        t = kos.kaydet(self.ayar, self.bir, "durum: kapanmadı, test kırık")
        self.assertTrue(t.startswith("TEKRAR"), t)
        self.assertIn("model: opus · efor: high", t, "tekrar efor +1")
        self.assertIn("deneme: 2.", kos.sonraki(self.ayar))
        d = kos.kaydet(self.ayar, self.bir, "durum: yine kapanmadı")
        self.assertTrue(d.startswith("DUR") and "sorun açıldı" in d, d)
        self.assertEqual(self.harita().madde(self.bir).kutu, "!")
        self.assertTrue(kos.sonraki(self.ayar).startswith("DUR"), "engelli madde ve bağımlısı yürümez")

    def test_soru_ve_baglam_durdurur(self) -> None:
        from yolharitasi.suzgec import suz

        kos.sonraki(self.ayar)
        suz(self.ayar, "Çıktı biçimi ne olsun?", self.kod(self.bir), ["json", "metin"], "json", geri_donussuz=True)
        self.assertIn("soru bekliyor", kos.kaydet(self.ayar, self.bir, "durum: soru"))
        self.assertIn("kişi: 1 soru bekliyor", kos.sonraki(self.ayar))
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
            "yol-haritasi/SIMDI.md": "h5",
            ".obsidian/app.json": "?h6",
        }
        t = self._sinirli(sonra)
        self.assertTrue(t.startswith("TEKRAR") and "kapanmadı" in t, t)  # sınır tamam, madde kapanmadı
        self.assertNotIn("yazma sınırı", t)

    def test_yazma_siniri_asilinca_tekrar_sonra_sorun(self) -> None:
        t = self._sinirli({"eski.py": "h2", "src/a.py": "h1", "tests/test_eski.py": "h9"})
        self.assertTrue(t.startswith("TEKRAR") and "eski.py" in t and "yazma sınırı" in t, t)
        self.assertIn("tests/test_eski.py", t, "izlenen (yeni olmayan) test dosyası serbest değil")
        from unittest import mock

        with mock.patch.object(kos, "_anlik", return_value={"eski.py": "h2"}):
            d = kos.kaydet(self.ayar, self.kim, "durum: yine")
        self.assertTrue(d.startswith("DUR") and "yazma sınırı" in d and "sorun açıldı" in d, d)
        self.assertEqual(self.harita().madde(self.kim).kutu, "!")

    def test_yazma_siniri_git_yoksa_sessiz(self) -> None:
        from unittest import mock

        kim = islem.ekle(self.ayar, "BE-KOS", "Gitsiz", alanlar={"dosyalar": "a.py"})
        with mock.patch.object(kos, "_anlik", return_value=None):
            kos.taban_al(self.ayar, kim)
            t = kos.kaydet(self.ayar, kim, "durum: bitti")
        self.assertNotIn("yazma sınırı", t)
        self.assertFalse(kos.yazma_ihlali(self.ayar, self.harita().madde(kim)))

    def test_sonraki_taban_alir_tamamda_siler(self) -> None:
        from unittest import mock

        with mock.patch.object(kos, "_anlik", return_value={"a.py": "h"}):
            kos.sonraki(self.ayar)
        self.assertEqual(kos._taban_oku(self.ayar), {self.bir: {"a.py": "h"}})
        islem.bitti(self.ayar, self.bir, "test 1/1")
        with mock.patch.object(kos, "_anlik", return_value={"a.py": "h"}):
            self.assertTrue(kos.kaydet(self.ayar, self.bir, "ok").startswith("TAMAM"))
        self.assertEqual(kos._taban_oku(self.ayar), {})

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
        self.assertEqual(baslatilan[0][-4:], ["kos", "sur", "--azami", "5"])
        self.assertIn(str(self.ayar.kok), baslatilan[0])
        self.assertTrue(kos.devret(self.ayar, baslat=baslat).startswith("ZATEN SÜRÜYOR"))
        self.assertEqual(len(baslatilan), 1)
        from yolharitasi import olay

        olay.yaz(self.ayar.durum_dizini, "kos_sur_bitti", neden="DUR plan bitti")
        self.assertTrue(kos.devret(self.ayar, baslat=baslat).startswith("DEVREDİLDİ"))

    def test_gozetimsiz_kapili_maddeyi_sorar_digerine_gecer(self) -> None:
        normal = kos.sonraki(self.ayar, baslat=False)
        self.assertTrue(normal.startswith(f"PAKET {self.kod(self.bir)}"), "kapılı madde zaten atlanır")
        self.assertEqual(self.harita().madde(self.kisi).kutu, " ", "gözetimli kip [?] yazmaz")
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

    def test_sur_kapanmayan_madde_tekrar_sonra_durur(self) -> None:
        modeller: list[str] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            modeller.append(model)
            return 0, "durum: kapanmadı"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertEqual(modeller, ["sonnet", "opus"])
        self.assertIn("deneme kapanmadı", son)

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

    def test_sur_limit_bekleme_kapali_durur(self) -> None:
        sahte = lambda *a: (1, self.olay_satiri("seven_day", 100.0, 4000))  # noqa: E731
        son = kos.sur(self.ayar, calistir=sahte, saat=lambda: 1000.0, bekle=False)
        self.assertIn("DUR limit: hafta limiti", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, "/")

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
            self.assertEqual(len(satir), 2, satir)
            self.assertTrue(
            satir[0].startswith("-p --output-format stream-json --verbose --model sonnet --effort medium|[ctx:atla]~P"),
            satir[0],
        )
            self.assertIn("deneme kapanmadı", son)


if __name__ == "__main__":
    unittest.main()
