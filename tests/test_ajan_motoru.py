"""P03: işçi ajan motoru (`[kos] motor = claude | opencode | codex | gemini | oto`).
Gerçek opencode çağrılmaz: komut biçimi, model eşlemesi, örnek NDJSON ayrıştırması ve `kos.claude_calistir` uçtan uca.

Örnek NDJSON'daki parça yapısı (step-finish `tokens{input, output, reasoning, cache{read, write}}`, text `text`) yerel
OpenCode 2.0.21 veritabanındaki gerçek parçaların alan adlarından alındı; olay sarmalayıcısı (`type`, `part`)
`opencode run --format json` akışıdır."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ajan_motoru, kos, saglayici
from yolharitasi.hata import YhHata

VERI = Path(__file__).resolve().parent / "veri" / "opencode_run.ndjson"
# örnek toplamlar: iki adım
GIRDI, CIKTI, CACHE_OKUMA, CACHE_YAZMA = 1200 + 1500, 40 + 10 + 80, 300 + 1200, 50 + 0


class MotorSecimiTesti(KasaTesti):
    def test_ayar_yokken_oto(self) -> None:
        a = self.ayar
        a.ham.setdefault("kos", {}).pop("motor", None)
        with mock.patch.object(ajan_motoru, "oto_motor_sec", return_value=ajan_motoru.GeminiMotoru()) as oto:
            secilen = ajan_motoru.motor_sec(a)
        oto.assert_called_once_with(a, istem="")
        self.assertIsInstance(secilen, ajan_motoru.GeminiMotoru)

    def test_limitli_claude_yedek_yoksa_claudea_geri_dusmez(self) -> None:
        from types import SimpleNamespace

        with (
            mock.patch.object(kos, "limit_doldu", return_value=("seven_day", 2000.0)),
            mock.patch("yh_ajan.rotala", return_value=SimpleNamespace(secilen=None, neden="uygun motor yok")) as rota,
            self.assertRaisesRegex(YhHata, "uygun yedek motor yok"),
        ):
            ajan_motoru.oto_motor_sec(self.ayar)
        self.assertIn("claude", rota.call_args.args[0].dislanacak_motorlar)

    def test_haftalik_yuzde_yuzde_gorev_turune_gore_secer(self) -> None:
        from yh_ajan import KotaDefteri

        simdi = time.time()
        kota = KotaDefteri(self._gecici / "kota.json")
        with mock.patch("yh_ajan.KotaDefteri", return_value=kota):
            kos.limit_yaz(self.ayar, {"seven_day": {"utilization": 100.0, "resetsAt": simdi + 3600}}, simdi, ".claude")
            self.assertEqual(kos.limit_doldu(self.ayar, simdi, esik=95), ("seven_day", simdi + 3600))
            self.assertEqual(ajan_motoru.motor_sec(self.ayar, "PAKET SO-1\ngörev: Python kodunu ve testini yaz").ad, "codex")
            self.assertEqual(
                ajan_motoru.motor_sec(self.ayar, "PAKET SO-2\ngörev: kaynakları araştır ve karşılaştır").ad,
                "gemini",
            )

    def test_opencode_secilir_bilinmeyen_reddedilir(self) -> None:
        a = self.ayar
        a.ham.setdefault("kos", {})["motor"] = "OpenCode"
        self.assertIsInstance(ajan_motoru.motor_sec(a), ajan_motoru.OpencodeMotoru)
        a.ham["kos"]["motor"] = "codex"
        self.assertIsInstance(ajan_motoru.motor_sec(a), ajan_motoru.CodexMotoru)
        a.ham["kos"]["motor"] = "gemini"
        self.assertIsInstance(ajan_motoru.motor_sec(a), ajan_motoru.GeminiMotoru)
        a.ham["kos"]["motor"] = "oto"
        self.assertIn(ajan_motoru.motor_sec(a).ad, ("claude", "gemini", "codex", "opencode"))
        a.ham["kos"]["motor"] = "bilinmeyen-motor"
        with self.assertRaisesRegex(YhHata, "tanınmıyor"):
            ajan_motoru.motor_sec(a)

    def test_claude_komutu_eskisiyle_ayni(self) -> None:
        a = self.ayar
        eski = saglayici.oturum_komutu(kos.claude_komutu(a), "sonnet", "medium", "auto", True)
        self.assertEqual(ajan_motoru.ClaudeMotoru().komut(a, "PAKET X", "sonnet", "medium"), eski)


class OpencodeKomutTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.a = self.ayar
        k = self.a.ham.setdefault("kos", {})
        k.update(motor="opencode", opencode="opencode-sahte", opencode_model_haiku="omniroute/kucuk",
                 opencode_model_sonnet="omniroute/orta", opencode_model_opus="omniroute/buyuk")

    def test_komut_opencode_run_ile_baslar(self) -> None:
        komut = ajan_motoru.motor_sec(self.a).komut(self.a, "PAKET BE-SES-1 iş", "sonnet", "high")
        self.assertEqual(komut, ["opencode-sahte", "run", "PAKET BE-SES-1 iş", "--model", "omniroute/orta", "--format", "json"])

    def test_model_eslemesi(self) -> None:
        m = ajan_motoru.OpencodeMotoru()
        for model, beklenen in (("haiku", "omniroute/kucuk"), ("opus", "omniroute/buyuk"),
                                ("claude-opus-5-5", "omniroute/buyuk"), ("lm-studio/gemma", "lm-studio/gemma")):
            with self.subTest(model=model):
                self.assertEqual(m.komut(self.a, "x", model, "low")[4], beklenen)

    def test_esleme_yoksa_neden_yazilir(self) -> None:
        del self.a.ham["kos"]["opencode_model_opus"]
        with self.assertRaisesRegex(YhHata, r"\[kos\] opencode_model_opus"):
            ajan_motoru.OpencodeMotoru().komut(self.a, "x", "opus", "low")
        with self.assertRaisesRegex(YhHata, "sınıfına düşmüyor"):
            ajan_motoru.OpencodeMotoru().komut(self.a, "x", "gpt", "low")

    def test_uzun_istem_reddedilir(self) -> None:
        with self.assertRaisesRegex(YhHata, "komut satırı sınırı"):
            ajan_motoru.OpencodeMotoru().komut(self.a, "x" * (ajan_motoru.ISTEM_SINIRI + 1), "sonnet", "low")

    def test_ortam_degiskeni_ayardan_once(self) -> None:
        with mock.patch.dict(os.environ, {"YH_OPENCODE": "oc-ortam"}):
            self.assertEqual(ajan_motoru.opencode_komutu(self.a)[0], "oc-ortam")


class NdjsonTesti(KasaTesti):
    def test_ozet_ve_token(self) -> None:
        c = ajan_motoru.OpencodeMotoru().cikti_ayikla(VERI.read_text(encoding="utf-8"))
        self.assertEqual(c.ozet, "kanıt: test 3/3")
        self.assertEqual(c.kullanim, {
            "girdi": GIRDI, "cikti": CIKTI, "cache_okuma": CACHE_OKUMA, "cache_yazma": CACHE_YAZMA, "arac": 2,
            "token": GIRDI + CACHE_OKUMA + CACHE_YAZMA,
        })
        self.assertEqual(c.araclar, ["read", "bash"])
        self.assertEqual(c.hata, "")

    def test_claude_bicimi_kos_ayristiricilariyla_okunur(self) -> None:
        ham = VERI.read_text(encoding="utf-8")
        cikti = ajan_motoru.claude_bicimi(ajan_motoru.OpencodeMotoru().cikti_ayikla(ham), ham)
        self.assertEqual(kos._ozet(cikti), "kanıt: test 3/3")
        olcum = kos.kullanim_ayikla(cikti, ayrinti=True)
        assert olcum is not None
        self.assertEqual((olcum["arac"], olcum["token"], olcum["cikti"]), (2, GIRDI + CACHE_OKUMA + CACHE_YAZMA, CIKTI))

    def test_hata_olayi_ve_bozuk_satir(self) -> None:
        ham = 'gürültü\n{bozuk\n{"type":"error","error":{"name":"APIError","data":{"message":"kota doldu"}}}\n'
        c = ajan_motoru.OpencodeMotoru().cikti_ayikla(ham)
        self.assertEqual((c.ozet, c.hata, c.kullanim), ("kota doldu", "kota doldu", None))

    def test_taninmayan_cikti_oldugu_gibi(self) -> None:
        self.assertEqual(ajan_motoru.claude_bicimi(ajan_motoru.OpencodeMotoru().cikti_ayikla("çöktü\n"), "çöktü\n"), "çöktü\n")


SAHTE_OPENCODE = """
import json, sys
from pathlib import Path
kayit = Path(sys.argv[1])
kayit.write_text(json.dumps({"argv": sys.argv[2:], "stdin": sys.stdin.read()}), encoding="utf-8")
sys.stdout.buffer.write(Path(sys.argv[2]).read_bytes())  # gerçek opencode gibi UTF-8 bayt
"""


class ClaudeCalistirTesti(KasaTesti):
    """`kos.claude_calistir` motoru `motor_sec`ten alır; opencode'da istem komut satırında, çıktı Claude sözleşmesinde."""

    def setUp(self) -> None:
        super().setUp()
        self.a = self.ayar
        self.betik = self._gecici / "sahte_opencode.py"
        self.betik.write_text(SAHTE_OPENCODE, encoding="utf-8")
        self.kayit = self._gecici / "kayit.json"
        # sahte opencode: python betik <kayıt> <veri>; ardından motorun eklediği run <istem> --model ... gelir
        self.a.ham.setdefault("kos", {}).update(
            motor="opencode", opencode_model_sonnet="omniroute/orta", oturum_sn=60,
            opencode=f'"{sys.executable}" "{self.betik}" "{self.kayit}" "{VERI}"',
        )

    def test_opencode_isci_ucdan_uca(self) -> None:
        rc, cikti = kos.claude_calistir(self.a, "PAKET BE-SES-1 sahte", "sonnet", "medium")
        self.assertEqual(rc, 0, cikti)
        kayit = json.loads(self.kayit.read_text(encoding="utf-8"))
        self.assertEqual(kayit["argv"][1:], ["run", "PAKET BE-SES-1 sahte", "--model", "omniroute/orta", "--format", "json"])
        self.assertEqual(kayit["stdin"], "")  # istem stdin'e yazılmaz
        self.assertEqual(kos._ozet(cikti), "kanıt: test 3/3")
        olcum = kos.kullanim_ayikla(cikti)
        self.assertEqual(olcum, {"arac": 2, "token": GIRDI + CACHE_OKUMA + CACHE_YAZMA})

    def test_esleme_yoksa_surec_baslamaz(self) -> None:
        del self.a.ham["kos"]["opencode_model_sonnet"]
        rc, cikti = kos.claude_calistir(self.a, "PAKET X", "sonnet", "medium")
        self.assertEqual(rc, 2)
        self.assertIn("işçi başlatılamadı", cikti)
        self.assertFalse(self.kayit.exists())
