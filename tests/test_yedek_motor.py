"""P04: Claude limiti ≥ %95 iken yedek motor. Ayar yoksa davranış aynen; S/M + ağaç içi + yeterli model yedekle koşar;
L/XL bekler; yeterli model yoksa S/M de bekler, kutuya bir kez bilgi; yedekte doğrulaması düşen madde `claude_bekler`
olur ve bir daha yedeğe gitmez; `motor_gecis` olayı. Gerçek claude / opencode çağrılmaz."""

from __future__ import annotations

import json
import os
import sys
from unittest import mock

from tests.kos_taban import KosTabani
from yolharitasi import ajan_motoru, degerlendirme, islem, kos, kutu, olay, yedek_motor
from yolharitasi.harita import Harita

SIMDI = 1_000_000.0
MODEL = "omniroute/gemma-yeterli"


class YedekTabani(KosTabani):
    def setUp(self) -> None:
        super().setUp()
        islem._alan(self.ayar, self.bir, "boyut", "S")
        islem._alan(self.ayar, self.bir, "dosyalar", "motor/a.py, tests/test_a.py")
        ev = mock.patch.dict(os.environ, {"YH_EV": str(self._gecici / "kutu-ev")})
        ev.start()
        self.addCleanup(ev.stop)

    def yedek_ac(self) -> None:
        self.ayar_ham = {"yedek_motor": "opencode"}

    @property
    def a(self):  # type: ignore[no-untyped-def]
        ayar = self.ayar
        ayar.ham.setdefault("kos", {}).update(getattr(self, "ayar_ham", {}))
        return ayar

    def limit(self, yuzde: float) -> None:
        kos.limit_yaz(self.ayar, {"five_hour": {"utilization": yuzde, "resetsAt": SIMDI + 3600}}, SIMDI - 1)

    def yeterli(self, model: str = MODEL) -> None:
        sonuc = {"motor": "opencode", "model": model, "tarih": "2026-12-13T10:00:00", "dosya": "x.json",
                 "gorevler": [{"ad": f"a{i}", "tur": "arac", "boy": "arac", "gecti": True, "sure": 1, "token": 1}
                              for i in range(10)]
                 + [{"ad": "k1", "tur": "kod", "boy": "kucuk", "gecti": True, "sure": 1, "token": 1}]}
        sonuc["ozet"] = degerlendirme.ozet(sonuc["gorevler"])
        self.assertTrue(degerlendirme.yeterlilik_yaz(self.ayar, sonuc)[0])

    def madde(self, kimlik: str):  # type: ignore[no-untyped-def]
        return Harita.yukle(self.ayar).madde(kimlik)

    def olaylar(self, ad: str) -> list[dict]:  # type: ignore[type-arg]
        return [x for x in olay.oku(self.ayar.durum_dizini) if x.get("olay") == ad]


class KararTesti(YedekTabani):
    def test_ayar_yoksa_karar_yok(self) -> None:
        self.limit(99.5)
        self.yeterli()
        self.assertIsNone(yedek_motor.karar(self.a, self.madde(self.bir), SIMDI))
        self.assertEqual(yedek_motor.bekleme_limiti(self.a, SIMDI), ("five_hour", SIMDI + 3600))

    def test_esigin_altinda_claude(self) -> None:
        self.yedek_ac()
        self.limit(94)
        self.yeterli()
        self.assertIsNone(yedek_motor.karar(self.a, self.madde(self.bir), SIMDI))

    def test_s_agac_ici_yeterli_model_yedek(self) -> None:
        self.yedek_ac()
        self.limit(95)
        self.yeterli()
        k = yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
        self.assertEqual((k.yedek, k.model), (True, MODEL))
        kayit = json.loads((self.ayar.durum_dizini / yedek_motor.KAYIT).read_text(encoding="utf-8"))
        self.assertEqual(kayit["maddeler"][self.bir]["model"], MODEL)
        g = self.olaylar("motor_gecis")
        self.assertEqual((g[0]["id"], g[0]["motor"], g[0]["model"]), (self.bir, "opencode", MODEL))

    def test_bakista_yan_etki_yok(self) -> None:
        self.yedek_ac()
        self.limit(97)
        self.yeterli()
        self.assertTrue(yedek_motor.karar(self.a, self.madde(self.bir), SIMDI, baslat=False).yedek)
        self.assertFalse((self.ayar.durum_dizini / yedek_motor.KAYIT).exists())
        self.assertEqual(self.olaylar("motor_gecis"), [])

    def test_l_xl_ve_boyutsuz_bekler(self) -> None:
        self.yedek_ac()
        self.limit(99.5)
        self.yeterli()
        for boyut in ("L", "XL"):
            islem._alan(self.ayar, self.bir, "boyut", boyut)
            k = yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
            self.assertFalse(k.yedek)
            self.assertIn(f"boyut {boyut}", k.neden)
        k = yedek_motor.karar(self.a, self.madde(self.iki), SIMDI)
        self.assertEqual((k.yedek, k.neden), (False, "boyut yok (yedek yalnız S / M)"))

    def test_yalitim_yokken_agac_disi_bekler(self) -> None:
        self.yedek_ac()
        self.limit(96)
        self.yeterli()
        for dosyalar, neden in (("../baska/x.py", "ağaç dışı yol"), ("C:/Windows/x.py", "ağaç dışı yol"),
                                ("/etc/x", "ağaç dışı yol"), ("~/x.py", "ağaç dışı yol")):
            islem._alan(self.ayar, self.bir, "dosyalar", dosyalar)
            k = yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
            self.assertFalse(k.yedek, dosyalar)
            self.assertIn(neden, k.neden)
        islem._alan(self.ayar, self.iki, "boyut", "M")
        k = yedek_motor.karar(self.a, self.madde(self.iki), SIMDI)
        self.assertIn("dosyalar:: yazılmamış", k.neden)
        islem._alan(self.ayar, self.bir, "dosyalar", "motor/a.py")
        islem._alan(self.ayar, self.bir, "tur", "dis_eylem")
        self.assertIn("dış eylem", yedek_motor.karar(self.a, self.madde(self.bir), SIMDI).neden)

    def test_yalitim_varsa_dosyalar_gerekmez(self) -> None:
        self.yedek_ac()
        self.limit(96)
        self.yeterli()
        islem._alan(self.ayar, self.iki, "boyut", "M")
        with mock.patch.object(yedek_motor, "yalitim_var", return_value=True):
            self.assertTrue(yedek_motor.karar(self.a, self.madde(self.iki), SIMDI).yedek)

    def test_yeterli_model_yoksa_bekler_kutuya_bir_kez(self) -> None:
        self.yedek_ac()
        self.limit(99.5)
        for _ in range(3):
            k = yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
            self.assertFalse(k.yedek)
            self.assertIn("yeterli model yok", k.neden)
        self.assertEqual(len(self.olaylar("yedek_model_yok")), 1)
        bekleyen = [x for x in kutu.bekleyenler() if "yedek motor" in x["soru"]]
        self.assertEqual(len(bekleyen), 1)
        self.assertEqual(bekleyen[0]["oneri"], yedek_motor.KUTU_SECENEKLERI[0])
        # başka motorun yeterli modeli sayılmaz
        sonuc = {"motor": "claude", "model": "cl/x", "tarih": "t", "gorevler": [
            {"ad": f"a{i}", "tur": "arac", "boy": "arac", "gecti": True, "sure": 1, "token": 1} for i in range(10)]
            + [{"ad": "k", "tur": "kod", "boy": "kucuk", "gecti": True, "sure": 1, "token": 1}]}
        degerlendirme.yeterlilik_yaz(self.ayar, sonuc)
        self.assertFalse(yedek_motor.karar(self.a, self.madde(self.bir), SIMDI).yedek)

    def test_claude_bekler_yedege_gitmez(self) -> None:
        self.yedek_ac()
        self.limit(97)
        self.yeterli()
        islem._alan(self.ayar, self.bir, yedek_motor.CLAUDE_BEKLER, "evet")
        k = yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
        self.assertFalse(k.yedek)
        self.assertIn("Claude bekleniyor", k.neden)


class SonuctaTesti(YedekTabani):
    def _yedekte(self) -> None:
        self.yedek_ac()
        self.limit(97)
        self.yeterli()
        self.assertTrue(yedek_motor.karar(self.a, self.madde(self.bir), SIMDI).yedek)

    def test_dogrulama_duserse_claude_bekler(self) -> None:
        self._yedekte()
        satir = yedek_motor.sonuc_isle(self.a, self.bir, "DENEME 1: kanıt yok")
        self.assertIn("Claude'u bekler", satir[0])
        self.assertEqual(self.madde(self.bir).deger(yedek_motor.CLAUDE_BEKLER), "evet")
        self.assertFalse(yedek_motor.yedekte_mi(self.a, self.bir))
        gecis = self.olaylar("motor_gecis")
        self.assertEqual([g["motor"] for g in gecis], ["opencode", "claude"])
        k = yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
        self.assertFalse(k.yedek, "ikinci kez yedeğe gitmez")

    def test_tamamsa_iz_kalmaz(self) -> None:
        self._yedekte()
        self.assertEqual(yedek_motor.sonuc_isle(self.a, self.bir, "TAMAM X"), [])
        self.assertIsNone(self.madde(self.bir).deger(yedek_motor.CLAUDE_BEKLER))
        self.assertEqual(len(self.olaylar("yedek_tamam")), 1)

    def test_yedekte_olmayan_madde_dokunulmaz(self) -> None:
        self.assertEqual(yedek_motor.sonuc_isle(self.a, self.bir, "DUR x"), [])
        self.assertIsNone(self.madde(self.bir).deger(yedek_motor.CLAUDE_BEKLER))

    def test_oto_yedek_kod_isinde_codex_secer_ve_dusunce_digerine_yukseltir(self) -> None:
        self.ayar_ham = {"yedek_motor": "oto", "motor": "oto"}
        self.limit(99.0)
        islem._alan(self.ayar, self.bir, "boyut", "L")
        k1 = yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
        assert k1 is not None
        self.assertTrue(k1.yedek)
        kayit1 = json.loads((self.ayar.durum_dizini / yedek_motor.KAYIT).read_text(encoding="utf-8"))
        ilk_motor = kayit1["maddeler"][self.bir]["motor"]
        self.assertEqual(ilk_motor, "codex")
        # Codex doğrulamadan düşerse claude_bekler yerine denenen_motorlar yazılır ve Gemini'ye geçilir
        uyari = yedek_motor.sonuc_isle(self.a, self.bir, "DENEME 1: test düştü")
        self.assertIn("sıradaki sağlayıcı", uyari[0])
        self.assertIsNone(self.madde(self.bir).deger(yedek_motor.CLAUDE_BEKLER))
        self.assertIn("codex", str(self.madde(self.bir).deger(yedek_motor.DENENEN_MOTORLAR)))
        k2 = yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
        assert k2 is not None
        self.assertTrue(k2.yedek)
        kayit2 = json.loads((self.ayar.durum_dizini / yedek_motor.KAYIT).read_text(encoding="utf-8"))
        self.assertEqual(kayit2["maddeler"][self.bir]["motor"], "gemini")


class SonrakiTesti(YedekTabani):
    def test_ayarsiz_eski_davranis(self) -> None:
        self.ayar_ham = {"motor": "claude"}
        self.limit(97)
        self.assertTrue(kos.sonraki(self.a, baslat=False, saat=lambda: SIMDI).startswith("PAKET"))
        self.limit(99.5)
        self.assertIn("DUR limit: 5 saat limiti ≥ %99", kos.sonraki(self.a, baslat=False, saat=lambda: SIMDI))

    def test_yedekle_paket_ve_l_bekler(self) -> None:
        self.yedek_ac()
        self.limit(99.5)
        self.yeterli()
        p = kos.sonraki(self.a, saat=lambda: SIMDI)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
        self.assertTrue(yedek_motor.yedekte_mi(self.a, self.bir))
        islem._alan(self.ayar, self.bir, "boyut", "L")
        islem._kutu(self.ayar, self.bir, " ")
        p = kos.sonraki(self.a, baslat=False, saat=lambda: SIMDI)
        self.assertTrue(p.startswith("DUR limit: 5 saat limiti ≥ %95"), p)
        self.assertIn("boyut L", p)

    def test_suruc_bekleme_limiti_yedek_esiginde(self) -> None:
        self.yedek_ac()
        self.limit(96)
        self.assertEqual(yedek_motor.bekleme_limiti(self.a, SIMDI), ("five_hour", SIMDI + 3600))
        self.ayar_ham = {}
        self.assertIsNone(yedek_motor.bekleme_limiti(self.a, SIMDI))


SAHTE = r'''
import json, sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps(sys.argv[2:]), encoding="utf-8")
print(json.dumps({"type": "text", "part": {"type": "text", "text": "durum: bitti"}}))
'''


class IsciTesti(YedekTabani):
    def test_kayittaki_madde_yedek_motorla(self) -> None:
        self.yedek_ac()
        self.limit(97)
        self.yeterli()
        self.assertTrue(yedek_motor.karar(self.a, self.madde(self.bir), SIMDI).yedek)
        kod = self.kod(self.bir)
        motor, model = yedek_motor.isci_motoru(self.a, f"[ctx:atla]\nPAKET {kod} · iş\n", "sonnet")
        self.assertEqual((motor.ad, model), ("opencode", MODEL))
        motor, model = yedek_motor.isci_motoru(self.a, "PAKET BAŞKA-1 · iş", "sonnet")
        self.assertEqual((motor.ad, model), ("claude", "sonnet"))

    def test_claude_calistir_uctan_uca(self) -> None:
        self.yedek_ac()
        self.limit(97)
        self.yeterli()
        yedek_motor.karar(self.a, self.madde(self.bir), SIMDI)
        betik, kayit = self._gecici / "oc.py", self._gecici / "argv.json"
        betik.write_text(SAHTE, encoding="utf-8")
        with mock.patch.dict(os.environ, {"YH_OPENCODE": f'"{sys.executable}" "{betik}" "{kayit}"'}):
            rc, cikti = kos.claude_calistir(self.a, f"PAKET {self.kod(self.bir)} · iş", "sonnet", "medium")
        self.assertEqual(rc, 0, cikti)
        argv = json.loads(kayit.read_text(encoding="utf-8"))
        self.assertEqual(argv[0], "run")
        self.assertEqual(argv[argv.index("--model") + 1], MODEL)
        self.assertIn("durum: bitti", kos._ozet(cikti))

    def test_motor_adla_bilinmeyen_yedek(self) -> None:
        self.assertEqual(ajan_motoru.motor_adla("opencode", "[kos] yedek_motor").ad, "opencode")
