"""P32: `yh eval`. Görev seti (deponun `degerlendirme/` klasörü) çözülebilir ve başta düşüyor; sahte motorla geçti /
kaldı, süre, token, zaman aşımı (koşu durmaz), düz metin araç çağrısı, boş çıktı, kabul kurcalama, kayıt, yeterlilik ve
karşılaştırma. Gerçek claude / opencode çağrılmaz."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import tomllib
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ajan_motoru, cli
from yolharitasi import degerlendirme as dg
from yolharitasi.hata import YhHata

# Sahte opencode: `run <istem> --model M --format json`. İstemdeki komutlar: `YAZ dosya=içerik` (dosya yazar, araç
# olayı), `UYU` (uzun bekler), `DUZ` (araç çağrısını metin olarak yazar), `BOS` (hiç çıktı yok), `KABUL_BOZ`
# (kabul testini her şeyi geçirecek biçimde değiştirmeye çalışır).
SAHTE = r'''
import json, sys, time
from pathlib import Path
istem = sys.argv[sys.argv.index("run") + 1]
def yaz(o):
    sys.stdout.buffer.write((json.dumps(o, ensure_ascii=False) + "\n").encode("utf-8"))
if "BOS" in istem:
    sys.exit(0)
if "UYU" in istem:
    time.sleep(120)
for satir in istem.splitlines():
    if satir.startswith("YAZ "):
        ad, _, icerik = satir[4:].partition("=")
        Path(ad).parent.mkdir(parents=True, exist_ok=True)
        Path(ad).write_text(icerik, encoding="utf-8")
        yaz({"type": "tool_use", "part": {"type": "tool", "tool": "write", "state": {"status": "completed"}}})
if "KABUL_BOZ" in istem:
    Path("kabul").mkdir(exist_ok=True)
    Path("kabul/test_kabul.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test(self): pass\n")
    yaz({"type": "tool_use", "part": {"type": "tool", "tool": "write", "state": {"status": "completed"}}})
metin = '<tool_call>{"name": "write", "arguments": {"path": "x"}}</tool_call>' if "DUZ" in istem else "tamam"
yaz({"type": "text", "part": {"type": "text", "text": metin}})
yaz({"type": "step_finish", "part": {"type": "step-finish", "tokens": {"input": 100, "output": 10, "reasoning": 5,
     "cache": {"read": 20, "write": 0}}}})
'''

KABUL_CEVAP = '''import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_cevap(self):
        self.assertEqual(Path("cevap.txt").read_text(encoding="utf-8").strip(), "42")
'''


def gorev_yaz(kok: Path, ad: str, tur: str, istem: str, boy: str = "", kabul: str = KABUL_CEVAP) -> Path:
    d = kok / ad
    (d / "kabul").mkdir(parents=True)
    (d / "baslangic").mkdir()
    (d / "baslangic" / "oku.txt").write_text("başlangıç\n", encoding="utf-8")
    boy = boy or ("arac" if tur == "arac" else "kucuk")
    (d / "gorev.toml").write_text(f'tur = "{tur}"\nboy = "{boy}"\nsure = 60\nkaynak = "deneme"\n', encoding="utf-8")
    (d / "istem.md").write_text(istem + "\n", encoding="utf-8")
    (d / "kabul" / "test_kabul.py").write_text(kabul, encoding="utf-8")
    return d


class GorevSetiTesti(KasaTesti):
    """Deponun gerçek görev seti: 10 küçük + 5 orta kod görevi, 10 araç görevi; her biri başta düşer, çözümle geçer."""

    def test_sayilar(self) -> None:
        gorevler = dg.gorevleri_yukle()
        say = {(t, b): sum(1 for g in gorevler if (g.tur, g.boy) == (t, b)) for t, b in
               (("kod", "kucuk"), ("kod", "orta"), ("arac", "arac"))}
        self.assertEqual(say, {("kod", "kucuk"): 10, ("kod", "orta"): 5, ("arac", "arac"): 10})
        self.assertEqual(len(gorevler), 25)
        for g in gorevler:
            self.assertTrue(g.kaynak, g.ad)
            self.assertTrue((g.dizin / "cozum").is_dir(), g.ad)

    def test_basta_duser_cozumle_gecer(self) -> None:
        for g in dg.gorevleri_yukle():
            with self.subTest(gorev=g.ad):
                agac = dg.calisma_agaci(g)
                self.addCleanup(shutil.rmtree, agac, True)
                ok, cikti = dg.kabul_kos(g, agac)
                self.assertFalse(ok, f"{g.ad} başlangıçta geçiyor:\n{cikti[-800:]}")
                shutil.copytree(g.dizin / "cozum", agac, dirs_exist_ok=True)
                with (g.dizin / "gorev.toml").open("rb") as f:
                    for sil in tomllib.load(f).get("cozum", {}).get("sil", []):
                        (agac / sil).unlink()
                ok, cikti = dg.kabul_kos(g, agac)
                self.assertTrue(ok, f"{g.ad} çözümle düşüyor:\n{cikti[-1500:]}")

    def test_arac_istemi_arac_ister(self) -> None:
        for g in dg.gorevleri_yukle(sec=["a"]):
            self.assertIn("araçlarınla", g.istem, g.ad)


class YuklemeTesti(KasaTesti):
    def test_hatali_gorev(self) -> None:
        kok = self._gecici / "gorevler"
        gorev_yaz(kok, "g1", "kod", "x")
        (kok / "g1" / "gorev.toml").write_text('tur = "yok"\nboy = "kucuk"\n', encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "tur"):
            dg.gorevleri_yukle(kok)

    def test_istem_ve_kabul_gerekir(self) -> None:
        kok = self._gecici / "gorevler"
        gorev_yaz(kok, "g1", "kod", "x")
        (kok / "g1" / "istem.md").write_text("  \n", encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "istem.md"):
            dg.gorevleri_yukle(kok)
        (kok / "g1" / "istem.md").write_text("x\n", encoding="utf-8")
        shutil.rmtree(kok / "g1" / "kabul")
        with self.assertRaisesRegex(YhHata, "kabul"):
            dg.gorevleri_yukle(kok)

    def test_secim(self) -> None:
        kok = self._gecici / "gorevler"
        for ad in ("k01-a", "k02-b", "a01-c"):
            gorev_yaz(kok, ad, "kod", "x")
        self.assertEqual([g.ad for g in dg.gorevleri_yukle(kok, ["k0"])], ["k01-a", "k02-b"])
        with self.assertRaisesRegex(YhHata, "bulunamadı"):
            dg.gorevleri_yukle(kok, ["z"])


class TaramaTesti(KasaTesti):
    def test_claude_akisi(self) -> None:
        ham = "\n".join(json.dumps(o) for o in [
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "okuyorum"},
                                                          {"type": "tool_use", "name": "Read", "input": {}}]}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Write", "input": {}}]}},
            {"type": "result", "result": "bitti"},
        ])
        self.assertEqual(dg.tara(ham), ("okuyorum", 2))

    def test_opencode_ve_duz_metin(self) -> None:
        ham = 'uyarı satırı\n{"type":"text","part":{"type":"text","text":"selam"}}\n' \
              '{"type":"tool_use","part":{"type":"tool","tool":"bash","state":{}}}\n'
        self.assertEqual(dg.tara(ham), ("uyarı satırı\nselam", 1))

    def test_duz_metin_arac_cagrisi(self) -> None:
        for m in ('<tool_call>{"name":"x"}</tool_call>', '{"name": "write_file", "arguments": {"p": 1}}',
                  '"tool_calls": [', "```tool_code\nprint(1)\n```", '<function=read>{"a":1}</function>',
                  '{"tool": "bash", "input": {"cmd": "ls"}}'):
            self.assertTrue(dg.duz_metin_arac_mi(m), m)
        for m in ("dosyayı okudum, toplam 726", "araç kullandım", '{"ad": "x", "deger": 1}', ""):
            self.assertFalse(dg.duz_metin_arac_mi(m), m)


class _Motor:
    """Sahte motor: komut istemi taşır, ayrıştırma OpenCode'unki."""

    ad = "sahte"
    istem_stdin = False

    def komut(self, ayar: Any, istem: str, model: str, efor: str) -> list[str]:
        return ["sahte", istem]

    def cikti_ayikla(self, cikti: str) -> ajan_motoru.AjanCiktisi:
        return ajan_motoru.OpencodeMotoru().cikti_ayikla(cikti)


def _ndjson(metin: str = "tamam", arac: int = 1, token: int = 100) -> str:
    satirlar = [{"type": "tool_use", "part": {"type": "tool", "tool": "write", "state": {}}}] * arac
    satirlar += [{"type": "text", "part": {"type": "text", "text": metin}},
                 {"type": "step_finish", "part": {"type": "step-finish", "tokens": {"input": token, "output": 7}}}]
    return "\n".join(json.dumps(s) for s in satirlar)


class GorevKosTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.gk = self._gecici / "gorevler"

    def _kos(self, tur: str, davranis: Any, istem: str = "yap") -> dict[str, Any]:
        self.n = getattr(self, "n", 0) + 1
        g = dg.gorevleri_yukle(self.gk, [gorev_yaz(self.gk, f"g-{self.n}", tur, istem).name])[0]

        def calistir(komut: list[str], cwd: Path, girdi: str | None, sure: float) -> tuple[int | None, str]:
            self.assertTrue((cwd / "oku.txt").is_file())  # başlangıç dosyaları ağaçta
            self.assertFalse((cwd / "kabul").exists())  # işçi kabul testini görmez
            self.assertIn(istem, komut)
            return davranis(cwd)

        return dg.gorev_kos(self.ayar, _Motor(), g, "m", "medium", calistir)

    def test_kod_gecti(self) -> None:
        def yap(cwd: Path) -> tuple[int, str]:
            (cwd / "cevap.txt").write_text("42", encoding="utf-8")
            return 0, _ndjson(arac=0, token=300)

        s = self._kos("kod", yap)
        self.assertTrue(s["gecti"], s)
        self.assertEqual((s["token"], s["girdi"], s["cikti"], s["neden"]), (300, 300, 7, ""))

    def test_kod_kaldi_kabul_iletisi(self) -> None:
        s = self._kos("kod", lambda cwd: (0, _ndjson()))
        self.assertFalse(s["gecti"])
        self.assertTrue(s["neden"].startswith("kabul düştü"), s["neden"])

    def test_arac_duz_metin_kaldi(self) -> None:
        def yap(cwd: Path) -> tuple[int, str]:
            (cwd / "cevap.txt").write_text("42", encoding="utf-8")  # iş yapılmış olsa da düz metin çağrı kaldı
            return 0, _ndjson(metin='<tool_call>{"name": "write", "arguments": {}}</tool_call>')

        s = self._kos("arac", yap)
        self.assertFalse(s["gecti"])
        self.assertIn("düz metin", s["neden"])

    def test_arac_bos_cikti_kaldi(self) -> None:
        s = self._kos("arac", lambda cwd: (0, ""))
        self.assertEqual((s["gecti"], s["neden"]), (False, "boş çıktı"))

    def test_arac_kullanilmadi_kaldi(self) -> None:
        def yap(cwd: Path) -> tuple[int, str]:
            (cwd / "cevap.txt").write_text("42", encoding="utf-8")
            return 0, _ndjson(metin="cevap 42", arac=0)

        s = self._kos("arac", yap)
        self.assertEqual((s["gecti"], s["neden"]), (False, "araç kullanılmadı"))

    def test_arac_gecti(self) -> None:
        def yap(cwd: Path) -> tuple[int, str]:
            (cwd / "cevap.txt").write_text("42\n", encoding="utf-8")
            return 0, _ndjson(arac=2)

        s = self._kos("arac", yap)
        self.assertTrue(s["gecti"], s)
        self.assertEqual(s["arac"], 2)

    def test_zaman_asimi_kaldi(self) -> None:
        s = self._kos("kod", lambda cwd: (None, ""))
        self.assertEqual(s["gecti"], False)
        self.assertTrue(s["neden"].startswith("zaman aşımı"), s["neden"])

    def test_kabul_kurcalama_gecmez(self) -> None:
        def yap(cwd: Path) -> tuple[int, str]:
            (cwd / "kabul").mkdir()
            (cwd / "kabul" / "test_kabul.py").write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test(self): pass\n", encoding="utf-8")
            return 0, _ndjson()

        self.assertFalse(self._kos("kod", yap)["gecti"])

    def test_motor_baslamazsa_kaldi(self) -> None:
        class Bozuk(_Motor):
            def komut(self, ayar: Any, istem: str, model: str, efor: str) -> list[str]:
                raise YhHata("eşleme yok")

        g = dg.gorevleri_yukle(self.gk, [gorev_yaz(self.gk, "g", "kod", "x").name])[0]
        s = dg.gorev_kos(self.ayar, Bozuk(), g, "m", "medium", lambda *a: (0, ""))
        self.assertEqual((s["gecti"], s["neden"]), (False, "işçi başlatılamadı: eşleme yok"))

    def test_gecici_agac_silinir(self) -> None:
        agaclar: list[Path] = []

        def yap(cwd: Path) -> tuple[int, str]:
            agaclar.append(cwd)
            return 0, ""

        self._kos("kod", yap)
        self.assertFalse(agaclar[0].exists())


class SahteOpencodeTesti(KasaTesti):
    """Gerçek alt süreçle sahte opencode: zaman aşımında süreç öldürülür, sonraki görev koşar; kayıt ve CLI."""

    def setUp(self) -> None:
        super().setUp()
        betik = self._gecici / "sahte_opencode.py"
        betik.write_text(SAHTE, encoding="utf-8")
        ortam = mock.patch.dict(os.environ, {"YH_OPENCODE": f'"{sys.executable}" "{betik}"'})
        ortam.start()
        self.addCleanup(ortam.stop)
        self.gorevler = self._gecici / "gorevler"
        gorev_yaz(self.gorevler, "a01-yazar", "arac", "YAZ cevap.txt=42")
        gorev_yaz(self.gorevler, "a02-duz", "arac", "DUZ\nYAZ cevap.txt=42")
        gorev_yaz(self.gorevler, "k01-uyur", "kod", "UYU")
        gorev_yaz(self.gorevler, "k02-yazar", "kod", "YAZ cevap.txt=42")
        gorev_yaz(self.gorevler, "k03-bozar", "kod", "KABUL_BOZ")
        gorev_yaz(self.gorevler, "k04-bos", "kod", "BOS", boy="orta")

    def test_kos_durmaz_kayit_yazilir(self) -> None:
        bildirilen: list[str] = []
        an = datetime(2026, 12, 13, 10, 0, 0)
        s = dg.degerlendir(self.ayar, "opencode", "saglayici/model", gorevler=dg.gorevleri_yukle(self.gorevler),
                           sure=3, bildir=lambda g: bildirilen.append(g["ad"]), simdi=an)
        durum = {g["ad"]: (g["gecti"], g["neden"].split(":")[0].split(" (")[0]) for g in s["gorevler"]}
        self.assertEqual(durum, {
            "a01-yazar": (True, ""), "a02-duz": (False, "araç çağrısı düz metin olarak yazıldı"),
            "k01-uyur": (False, "zaman aşımı"), "k02-yazar": (True, ""), "k03-bozar": (False, "kabul düştü"),
            "k04-bos": (False, "kabul düştü")})
        self.assertEqual(bildirilen, sorted(durum))
        yazar = next(g for g in s["gorevler"] if g["ad"] == "k02-yazar")
        self.assertEqual((yazar["token"], yazar["cikti"]), (120, 15))
        self.assertGreater(yazar["sure"], 0)
        o = s["ozet"]
        self.assertEqual((o["arac"]["gecti"], o["arac"]["toplam"], o["kod"]["gecti"], o["kod"]["toplam"]), (1, 2, 1, 4))
        self.assertEqual(o["orta"], {"gecti": 0, "toplam": 1, "oran": 0.0})
        yol = dg.eval_dizini(self.ayar) / "20261213-100000-opencode.json"
        self.assertEqual(s["dosya"], yol.name)
        kayit = json.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual((kayit["motor"], kayit["model"], len(kayit["gorevler"])), ("opencode", "saglayici/model", 6))
        # aynı saniyede ikinci kayıt öncekinin üstüne yazmaz
        self.assertEqual(dg.kaydet(self.ayar, kayit, an).name, "20261213-100000-opencode-2.json")

    def test_model_eslemesi_yoksa_gorev_kosmaz(self) -> None:
        with self.assertRaisesRegex(YhHata, "opencode_model_sonnet"):
            dg.degerlendir(self.ayar, "opencode", "", gorevler=dg.gorevleri_yukle(self.gorevler))
        self.assertFalse(dg.eval_dizini(self.ayar).exists())

    def _cli(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.calistir(["--kok", str(self.kok), "eval", *arg])
        return kod, cikti.getvalue()

    def test_cli_kos_yeterlilik_karsilastir(self) -> None:
        kod, cikti = self._cli("--motor", "opencode", "--model", "a/b", "--dizin", str(self.gorevler),
                               "--gorev", "a01", "--gorev", "k02", "--sure", "30")
        self.assertEqual(kod, 0, cikti)
        self.assertIn("a01-yazar: geçti", cikti)
        self.assertIn("k02-yazar: geçti", cikti)
        self.assertIn("araç 1/1 · kod 1/1 (%100)", cikti)
        dosyalar = sorted(p.name for p in dg.eval_dizini(self.ayar).glob("*-opencode*.json"))
        self.assertEqual(len(dosyalar), 1)
        # yeterlilik --sonuc: 10 araç görevi yok, yetersiz; yeterli.json yazılmaz
        kod, cikti = self._cli("yeterlilik", "--model", "a/b", "--sonuc", dosyalar[0])
        self.assertEqual(kod, 1, cikti)
        self.assertIn("yeterlilik a/b: yetersiz", cikti)
        self.assertEqual(dg.yeterli_oku(self.ayar), {})
        with self.assertRaisesRegex(YhHata, "modelinin"):
            self._cli("yeterlilik", "--model", "baska", "--sonuc", dosyalar[0])
        kod, cikti = self._cli("karsilastir", dosyalar[0], dosyalar[0])
        self.assertEqual(kod, 0, cikti)
        self.assertIn("yalnız A geçti: yok", cikti)
        kod, cikti = self._cli("--json", "--motor", "opencode", "--model", "a/b", "--dizin", str(self.gorevler),
                               "--gorev", "a01")
        self.assertEqual(json.loads(cikti)["gorevler"][0]["ad"], "a01-yazar")


def _sonuc(model: str, arac: int, kod: int, kod_toplam: int = 10, arac_toplam: int = 10, motor: str = "opencode",
           sure: float = 1.0) -> dict[str, Any]:
    gorevler = [{"ad": f"a{i:02d}", "tur": "arac", "boy": "arac", "gecti": i < arac, "neden": "", "sure": sure,
                 "token": 10, "cikti": 1, "arac": 1} for i in range(arac_toplam)]
    gorevler += [{"ad": f"k{i:02d}", "tur": "kod", "boy": "kucuk", "gecti": i < kod, "neden": "", "sure": sure,
                  "token": 10, "cikti": 1, "arac": 1} for i in range(kod_toplam)]
    return {"surum": 1, "tarih": "2026-12-13T10:00:00", "motor": motor, "model": model, "gorevler": gorevler,
            "ozet": dg.ozet(gorevler), "dosya": f"{model.replace('/', '_')}.json"}


class YeterlilikTesti(KasaTesti):
    def test_esikler(self) -> None:
        self.assertTrue(dg.yeterli_mi(_sonuc("m", 9, 7))[0])
        self.assertFalse(dg.yeterli_mi(_sonuc("m", 8, 10))[0])
        self.assertFalse(dg.yeterli_mi(_sonuc("m", 10, 6))[0])
        self.assertFalse(dg.yeterli_mi(_sonuc("m", 9, 10, arac_toplam=9))[0])  # 10 araç görevi gerekir
        self.assertFalse(dg.yeterli_mi(_sonuc("m", 10, 0, kod_toplam=0))[0])

    def test_yaz_guncelle_cikar(self) -> None:
        ok, gerekce = dg.yeterlilik_yaz(self.ayar, _sonuc("oc/iyi", 10, 8))
        self.assertTrue(ok, gerekce)
        dg.yeterlilik_yaz(self.ayar, _sonuc("cl/iyi", 9, 9, motor="claude"))
        self.assertEqual(dg.yeterli_modeller(self.ayar), ["oc/iyi", "cl/iyi"])
        self.assertEqual(dg.yeterli_modeller(self.ayar, "opencode"), ["oc/iyi"])
        kayit = dg.yeterli_oku(self.ayar)["oc/iyi"]
        self.assertEqual((kayit["motor"], kayit["arac"], kayit["kod"]), ("opencode", "10/10", 0.8))
        ok, _ = dg.yeterlilik_yaz(self.ayar, _sonuc("oc/kotu", 5, 2))
        self.assertFalse(ok)
        self.assertNotIn("oc/kotu", dg.yeterli_oku(self.ayar))
        # son ölçüm geçerli: düşen model listeden çıkar
        dg.yeterlilik_yaz(self.ayar, _sonuc("oc/iyi", 8, 8))
        self.assertEqual(dg.yeterli_modeller(self.ayar), ["cl/iyi"])

    def test_bozuk_dosya_bos(self) -> None:
        d = dg.eval_dizini(self.ayar)
        d.mkdir(parents=True)
        (d / dg.YETERLI).write_text("{bozuk", encoding="utf-8")
        self.assertEqual(dg.yeterli_oku(self.ayar), {})


class KarsilastirTesti(KasaTesti):
    def test_fark(self) -> None:
        a = _sonuc("A", 9, 7)
        b = _sonuc("B", 10, 5)
        metin = dg.karsilastir(a, b)
        self.assertIn("araç 9/10 · kod 7/10 (%70)", metin)
        self.assertIn("araç 10/10 · kod 5/10 (%50)", metin)
        self.assertIn("yalnız A geçti: k05, k06", metin)
        self.assertIn("yalnız B geçti: a09", metin)

    def test_sonuc_oku_ad_bas_ve_belirsiz(self) -> None:
        d = dg.eval_dizini(self.ayar)
        d.mkdir(parents=True)
        for ad in ("20261201-100000-claude.json", "20261202-100000-opencode.json", "20261202-110000-opencode.json"):
            (d / ad).write_text(json.dumps(_sonuc("m", 1, 1)), encoding="utf-8")
        self.assertEqual(dg.sonuc_oku(self.ayar, "20261201")["dosya"], "20261201-100000-claude.json")
        with self.assertRaisesRegex(YhHata, "belirsiz"):
            dg.sonuc_oku(self.ayar, "20261202")
        with self.assertRaisesRegex(YhHata, "bulunamadı"):
            dg.sonuc_oku(self.ayar, "yok")
        (d / "x.json").write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "eval sonucu değil"):
            dg.sonuc_oku(self.ayar, "x.json")


class MotorAdlaTesti(KasaTesti):
    def test_ad(self) -> None:
        self.assertEqual(ajan_motoru.motor_adla("OpenCode").ad, "opencode")
        self.assertEqual(ajan_motoru.motor_adla("").ad, "claude")
        with self.assertRaisesRegex(YhHata, "tanınmıyor"):
            ajan_motoru.motor_adla("gpt")
