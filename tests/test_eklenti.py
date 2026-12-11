from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import textwrap
import tomllib
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import beyin, islem, kanca, kesif, saglik
from yolharitasi.cli import kaynak_bolumu
from yolharitasi.dosya import gecici_sil

KOK = Path(__file__).resolve().parent.parent


def agac(kok: Path) -> dict[str, int]:
    return {p.relative_to(kok).as_posix(): p.stat().st_size for p in kok.rglob("*") if p.is_file()}


class KesifTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-keşif-"))
        self.ev = self.d / "ev"
        self.proje = self.d / "yarım proje"
        (self.proje / "paket").mkdir(parents=True)
        (self.proje / "web" / "src").mkdir(parents=True)
        (self.proje / "paket" / "__init__.py").write_text("", encoding="utf-8")
        (self.proje / "paket" / "cekirdek.py").write_text("X = 1\n", encoding="utf-8")
        (self.proje / "paket" / "ses.py").write_text("from . import cekirdek\nfrom paket.cekirdek import X\n", encoding="utf-8")
        (self.proje / "paket" / "arayuz.py").write_text("import paket.ses\n# TODO: düğme\n", encoding="utf-8")
        (self.proje / "paket" / "baska.py").write_text("from paket import cekirdek\n", encoding="utf-8")
        (self.proje / "web" / "src" / "a.ts").write_text("import { b } from './b'\n", encoding="utf-8")
        (self.proje / "web" / "src" / "b.ts").write_text("export const b = 1\n", encoding="utf-8")
        (self.proje / "ROADMAP.md").write_text("# Yol\n\n- [ ] bir\n- [ ] iki\n", encoding="utf-8")
        (self.proje / "CLAUDE.md").write_text("# Kurallar\n", encoding="utf-8")
        (self.proje / ".env").write_text("GIZLI=1\n", encoding="utf-8")
        (self.proje / "pyproject.toml").write_text('[project]\nname = "p"\n', encoding="utf-8")
        self.ortam = mock.patch.dict(os.environ, {"USERPROFILE": str(self.ev), "HOME": str(self.ev)})
        self.ortam.start()

    def tearDown(self) -> None:
        self.ortam.stop()
        gecici_sil(self.d)

    def test_kesif_projeye_yazmaz(self) -> None:
        once = agac(self.proje)
        ozet = kesif.kesif(self.proje)
        self.assertEqual(agac(self.proje), once, "keşif projeye hiçbir dosya yazmadı")
        self.assertLessEqual(len(ozet.encode("utf-8")), 3072)
        for parca in ("**Kimlik:**", "Python", "açık kutucuk 2", "TODO/FIXME/HACK 1", "CLAUDE.md", ".env", "ROADMAP.md"):
            self.assertIn(parca, ozet)
        self.assertNotIn("GIZLI=1", ozet, "gizli dosyanın içeriği okunmaz")
        self.assertTrue((self.ev / ".yolharitasi" / "onbellek" / "yarım_proje" / "kesif.json").is_file())

    def test_kod_haritasi_ve_etki(self) -> None:
        a = kesif.gecici_ayar(self.proje)
        kh = kesif.kod_haritasi(a)
        m = kh["moduller"]
        self.assertEqual(m["paket/ses.py"]["import"], ["paket/cekirdek.py"])
        self.assertEqual(m["paket/arayuz.py"]["import"], ["paket/ses.py"])
        self.assertEqual(m["web/src/a.ts"]["import"], ["web/src/b.ts"])
        self.assertEqual(kh["onem"][0], "paket/cekirdek.py")
        self.assertEqual(kesif.kod_haritasi(a)["yenilenen"], 0, "karma değişmedi")
        e = kesif.etki(a, "paket/cekirdek.py")
        self.assertIn("3 dolaylı etkilenen", e)
        self.assertIn("paket/arayuz.py", e)

    def test_kod_haritasi_src_duzeni(self) -> None:
        """PYTHONPATH kökü altındaki paket (`motor/yolharitasi`, `src/`) adıyla içe aktarma çözülür (EKL-KUR-4)."""

        def yaz(g: str, metin: str = "") -> None:
            (self.proje / g).parent.mkdir(parents=True, exist_ok=True)
            (self.proje / g).write_text(metin, encoding="utf-8")

        yaz("motor/yh/__init__.py")
        yaz("motor/yh/ayar.py", "A = 1\n")
        yaz("motor/yh/alt/__init__.py")
        yaz("motor/yh/alt/is_.py", "from yh.ayar import A\nfrom ..ayar import A as B\n")
        yaz("motor/yh/cli.py", "from yh import ayar\nimport yh.alt.is_\nfrom yh.alt import is_\nimport json\n")
        yaz("tests/__init__.py")
        yaz("tests/test_cli.py", "from yh.cli import main\nfrom yh import ayar\nimport yh\n")
        yaz("src/ad/alani/mod.py", "M = 1\n")  # __init__.py'siz ad alanı paketi: son ek eşleşmesi
        yaz("src/kul.py", "from alani.mod import M\n")
        yaz("iki/a/ortak/__init__.py")
        yaz("iki/a/ortak/x.py")
        yaz("iki/b/ortak/__init__.py")
        yaz("iki/b/ortak/x.py")
        yaz("iki/kul.py", "from ortak import x\nimport ortak.x\n")  # iki kökte aynı ad: belirsiz, kenar yok
        yaz("betik/json.py")  # paketsiz gevşek betik std adını çalmaz
        m = kesif.kod_haritasi(kesif.gecici_ayar(self.proje), zorla=True)["moduller"]
        self.assertEqual(m["motor/yh/cli.py"]["import"], ["motor/yh/alt/is_.py", "motor/yh/ayar.py"])
        self.assertEqual(m["motor/yh/alt/is_.py"]["import"], ["motor/yh/ayar.py"])
        self.assertEqual(m["tests/test_cli.py"]["import"], ["motor/yh/__init__.py", "motor/yh/ayar.py", "motor/yh/cli.py"])
        self.assertEqual(m["src/kul.py"]["import"], ["src/ad/alani/mod.py"])
        self.assertEqual(m["iki/kul.py"]["import"], [])
        self.assertEqual(m["paket/ses.py"]["import"], ["paket/cekirdek.py"], "kökten tam ad bozulmadı")

    def test_taban_onay_ister(self) -> None:
        with self.assertRaises(PermissionError):
            kesif.taban(kesif.gecici_ayar(self.proje), onay=False)


class SaglikTesti(KasaTesti):
    def test_uyarilar(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/Ajanlar ekranı.md",
            self.not_metni("alanlar/UI-UX/Ajanlar ekranı.md").replace("    - kanit:: test 4/4\n", ""),
        )
        islem.basla(self.ayar, "be-ses-2")
        yol = self.ayar.durum_dizini / "olaylar.jsonl"
        eski = (datetime.now().astimezone() - timedelta(days=5)).isoformat(timespec="seconds")
        satirlar = [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines()]
        for s in satirlar:
            if s["olay"] == "basla":
                s["zaman"] = eski
        yol.write_text("\n".join(json.dumps(s, ensure_ascii=False) for s in satirlar) + "\n", encoding="utf-8")
        u = " | ".join(saglik.saglik(self.ayar))
        self.assertIn("kanıtsız [x]: UI-AJN-1a", u)
        self.assertIn("uzun yarım: BE-SES-2 5 gündür", u)

    def test_kaynak_kaymasi_ve_kirik(self) -> None:
        plan = self.kok / "docs" / "plans" / "R-001-ses.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("# R-001\n\n## Geçiş\n\nÖnce A.\n\n## Son\n\nbitti.\n", encoding="utf-8")
        islem.ekle(self.ayar, "BE-SES", "Geçiş", alanlar={"kaynak": "[[R-001-ses#Geçiş]] [[Yok-plan#x]]"})
        u = saglik.saglik(self.ayar)
        self.assertIn("kırık bağlantı: BE-SES-6: Yok-plan#x", u)
        self.assertFalse(any("kayması" in x for x in u))
        plan.write_text("# R-001\n\n## Geçiş\n\nÖnce B, sonra A.\n\n## Son\n\nbitti.\n", encoding="utf-8")
        self.assertIn("kaynak kayması (yeniden doğrula): BE-SES-6: R-001-ses#Geçiş", saglik.saglik(self.ayar))
        bolum = kaynak_bolumu(self.ayar, "be-ses-6")
        self.assertIn("Önce B, sonra A.", bolum)
        self.assertNotIn("bitti.", bolum, "yalnız bağlı bölüm")

    def test_ctx_yamasi_denetimi(self) -> None:
        ev = Path(tempfile.mkdtemp(prefix="yh-ev-"))
        self.addCleanup(gecici_sil, ev)
        self.assertEqual(saglik.ctx_yamasi(ev), [], "eklenti yoksa uyarı yok")
        r = ev / ".claude" / "plugins" / "cache" / "context-mode" / "context-mode" / "1.0.1" / "hooks" / "core" / "routing.mjs"
        r.parent.mkdir(parents=True)
        r.write_text("if (x) return updated;", encoding="utf-8")
        u = saglik.ctx_yamasi(ev)
        self.assertEqual(len(u), 1)
        self.assertIn("context-mode yaması yok (1.0.1", u[0])
        r.write_text('if (prompt.includes("[ctx:atla]")) return null;', encoding="utf-8")
        self.assertEqual(saglik.ctx_yamasi(ev), [])
        with mock.patch.object(saglik, "ctx_yamasi", return_value=["context-mode yaması yok (deneme)"]):
            self.assertIn("context-mode yaması yok (deneme)", saglik.saglik(self.ayar))

    def test_cift_kural_ve_uyarla(self) -> None:
        cmd = self.kok / "CLAUDE.md"
        cmd.write_text("# Proje\n\n## 1. Kaynak\n\nx\n\n## 2d. SONRAKİ ADIM kartı\n\ny\n", encoding="utf-8", newline="\n")
        self.assertTrue(any("SONRAKİ ADIM kartı" in c for c in saglik.cift_kural(self.ayar)))
        once = cmd.read_bytes()
        toml = self.kok / ".yolharitasi.toml"
        toml.write_text(
            toml.read_text(encoding="utf-8") + '\n[uyarla.tasinacak]\n"2d" = "kart skill"\n',
            encoding="utf-8",
            newline="\n",
        )
        fark, yol = saglik.uyarla(self.ayar)
        self.assertEqual(cmd.read_bytes(), once, "uyarla CLAUDE.md'ye dokunmaz")
        self.assertIn("+<!-- yh:basla -->", fark)
        self.assertIn("§2d", yol.read_text(encoding="utf-8"))
        saglik.uyarla_uygula(self.ayar)
        saglik.uyarla_uygula(self.ayar)
        metin = cmd.read_text(encoding="utf-8")
        self.assertEqual(metin.count("<!-- yh:basla -->"), 1, "iki kez uygulanınca blok bir kez")
        blok = metin[metin.index("<!-- yh:basla -->") : metin.index("<!-- yh:bitir -->")].splitlines()
        self.assertLessEqual(len(blok) + 1, 6)
        self.assertTrue(any("`yh ders ekle`" in s for s in blok), "hafıza kuralı blokta")


class KancaTesti(KasaTesti):
    def calistir(self, olay_adi: str, girdi: dict[str, object]) -> dict[str, object] | None:
        cikti = io.BytesIO()
        with (
            mock.patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(girdi).encode()))),
            mock.patch.object(sys, "stdout", io.TextIOWrapper(cikti, encoding="utf-8")) as so,
        ):
            self.assertEqual(kanca.main([olay_adi]), 0)
            so.flush()
        return json.loads(cikti.getvalue().decode("utf-8")) if cikti.getvalue() else None

    def pencere_ayarla(self, token: int = 200_000) -> None:
        """R-05: pencere sessiz varsayılmaz; testte ayardan verilir."""
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + f"\n[kos]\nbaglam_token = {token}\n", encoding="utf-8", newline="\n")

    def test_baslangic(self) -> None:
        v = self.calistir("baslangic", {"cwd": str(self.kok / "yol-haritasi")})
        assert v is not None
        baglam = v["hookSpecificOutput"]["additionalContext"]  # type: ignore[index]
        self.assertLessEqual(len(str(baglam).splitlines()) - 1, 3)
        self.assertIn("yh:", str(v["systemMessage"]))
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ", "kanca durum değiştirmez")

    def test_proje_disinda_sessiz(self) -> None:
        self.assertIsNone(self.calistir("baslangic", {"cwd": str(self.kok.parent.parent)}))

    def test_bitis_baglam_ve_yarim(self) -> None:
        konusma = self.kok / "konusma.jsonl"
        konusma.write_bytes(b"x" * 700_000)
        islem.basla(self.ayar, "be-ses-2")
        v = self.calistir("bitis", {"cwd": str(self.kok), "transcript_path": str(konusma), "session_id": "o1"})
        assert v is not None
        self.assertIn("BE-SES-2 hâlâ [/]", str(v["systemMessage"]))
        # R-05: kayıtta usage yok, pencere yok: bayttan yüzde uydurulmaz, YENİ sohbet önerilmez
        self.assertNotIn("bağlam", str(v["systemMessage"]))
        self.assertIsNone(json.loads((self.ayar.durum_dizini / "baglam.json").read_text(encoding="utf-8"))["yuzde"])

    def test_bitis_token_olcer_surucu_yazmaz(self) -> None:
        """MOT-KOS-20a: kayıtta usage varsa yüzde token'dan; sürücü alt oturumu (YH_KOS_SURUCU=1) baglam.json yazmaz."""
        self.pencere_ayarla()
        konusma = self.kok / "konusma.jsonl"
        u = {"input_tokens": 1, "cache_read_input_tokens": 99_999, "output_tokens": 0}
        konusma.write_text(json.dumps({"type": "assistant", "message": {"usage": u}}) + "\n", encoding="utf-8")
        girdi = {"cwd": str(self.kok), "transcript_path": str(konusma), "session_id": "o2"}
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
            self.calistir("bitis", girdi)
        self.assertFalse((self.ayar.durum_dizini / "baglam.json").exists())
        self.calistir("bitis", girdi)
        v = json.loads((self.ayar.durum_dizini / "baglam.json").read_text(encoding="utf-8"))
        self.assertEqual((v["yuzde"], v["oturum"]), (50, "o2"))

    def test_bitis_buyuk_transcript_kucuk_usage(self) -> None:
        """MOT-KOS-9: JSONL baytı değil son ana-zincir assistant usage'ı sayılır; sidechain atlanır."""
        self.pencere_ayarla()
        konusma = self.kok / "konusma.jsonl"
        kucuk = {"input_tokens": 10, "cache_read_input_tokens": 19_990, "output_tokens": 0}
        yan = {"input_tokens": 190_000, "output_tokens": 0}
        satirlar = [
            json.dumps({"type": "user", "message": "x" * 1_500_000}),
            json.dumps({"type": "assistant", "message": {"usage": kucuk}}),
            json.dumps({"type": "assistant", "isSidechain": True, "message": {"usage": yan}}),
        ]
        konusma.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
        self.calistir("bitis", {"cwd": str(self.kok), "transcript_path": str(konusma), "session_id": "o3"})
        v = json.loads((self.ayar.durum_dizini / "baglam.json").read_text(encoding="utf-8"))
        self.assertEqual(v["yuzde"], 10, "bayt tahmini olsa %100 çıkardı")


class EtkiNiyetiTesti(KasaTesti):
    def test_etki_maddeyi_bulur(self) -> None:
        (self.kok / "çekirdek").mkdir()
        (self.kok / "çekirdek" / "ses.py").write_text("X = 1\n", encoding="utf-8")
        (self.kok / "kullanan.py").write_text("import çekirdek.ses\n", encoding="utf-8")
        islem.basla(self.ayar, "be-ses-3", zorla=True)
        islem.bitti(self.ayar, "be-ses-3", "test 1/1")
        s = beyin.sor(self.ayar, "etki çekirdek/ses.py")
        self.assertIn("kullanan.py", s)
        self.assertIn("1 biten madde yeniden doğrulanmalı: BE-SES-3", s)
        self.assertEqual(beyin.niyet_bul("Bu dosyayı değiştirirsem ne etkilenir?"), "etki")


class EklentiDosyalariTesti(unittest.TestCase):
    def test_manifestler(self) -> None:
        p = json.loads((KOK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(p["name"], "yh")
        m = json.loads((KOK / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(m["plugins"][0]["name"], "yh")
        h = json.loads((KOK / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        for olay_adi in ("SessionStart", "Stop", "SessionEnd"):
            komut = h["hooks"][olay_adi][0]["hooks"][0]["command"]
            self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/yh_kanca.py", komut)
        self.assertTrue((KOK / "hooks" / "yh_kanca.py").is_file())

    def test_skill_ve_komutlar(self) -> None:
        for yol in ("skills/yh/SKILL.md", "skills/yh-kur/SKILL.md"):
            metin = (KOK / yol).read_text(encoding="utf-8")
            self.assertRegex(metin, r"^---\nname: [a-z-]+\ndescription: .+\n---\n")
        skill = (KOK / "skills" / "yh" / "SKILL.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(skill.encode("utf-8")), 6 * 1024, "SKILL.md kısa kalır; ayrıntı reference/")
        self.assertIn("efor:: <model>-<efor>", skill, "SKILL kuralı: madde eklerken efor yaz (MOT-KOS-16)")
        for ad in ("bicim", "siralama", "beyin", "devir", "dosya", "fikir"):
            self.assertTrue((KOK / "skills" / "yh" / "reference" / f"{ad}.md").is_file())
        for niyet in beyin.NIYETLER:
            self.assertIn(f"`{niyet}", skill, f"SKILL.md niyet listesi: {niyet}")
        self.assertFalse((KOK / "commands" / "yh-agir.md").exists(), "K-0024: model seçimi /yh içinde, ayrı komut yok")
        self.assertIn("yh kos yurut", skill)
        self.assertTrue((KOK / "commands" / "yh.md").is_file())
        self.assertIn("--konu fikir", (KOK / "commands" / "yh-fikir.md").read_text(encoding="utf-8"))

    def test_yh_kur_kaydola_doner(self) -> None:
        """EKO-CKR-7b: "projeme kur" projeye tam yh kurmaz; kaydeder, projeye yalnız hafif kimlik yazar."""
        from yolharitasi.cli import _ayristirici

        s = (KOK / "skills" / "yh-kur" / "SKILL.md").read_text(encoding="utf-8")
        duz = " ".join(s.split())
        for parca in ("yh her projeye kurulmaz", "yalnız hafif `.yolharitasi.toml`", "kod_dizini", "eski düzen"):
            self.assertIn(parca, duz)
        for komut in ("init --ad", "proje ekle <H>", "proje kaydol <proje yolu>"):
            self.assertIn(komut, duz)
        # EKO-CKR-17: motor hafif kimliği izler (EKO-CKR-15); rehber eski uyarıyı taşımaz
        self.assertIn("proje klasöründen bayraksız verilen `yh …` komutu bağlı haritayı", duz)
        self.assertNotIn("henüz kendisi izlemez", duz)
        self.assertNotIn("bayraksız çalıştırma", duz)
        ayristirici = _ayristirici()
        for argv in (
            ["--kok", "H", "init", "--ad", "a", "--sablon", "yazilim"],
            ["--kok", "D", "proje", "ekle", "H", "--ad", "a"],
            ["--kok", "D", "proje", "kaydol", "P", "--ad", "a", "--tur", "t", "--aciklama", "x"],
        ):
            ayristirici.parse_args(argv)
        kimlik = tomllib.loads(textwrap.dedent(re.search(r"```toml\n(.*?)```", s, re.S).group(1)))  # type: ignore[union-attr]
        self.assertEqual(set(kimlik), {"proje", "baglanti"})
        self.assertEqual(set(kimlik["proje"]), {"ad", "kod"})

    def test_yh_fikir_cok_isli_not_boler(self) -> None:
        komut = (KOK / "commands" / "yh-fikir.md").read_text(encoding="utf-8")
        self.assertIn("Çok işli not", komut)
        self.assertIn("tek soru", komut)
        self.assertIn("var olan maddeye ek", komut)
        self.assertIn("Çok işli not", (KOK / "skills" / "yh" / "reference" / "fikir.md").read_text(encoding="utf-8"))
        self.assertIn("Çok işli not", (KOK / "docs" / "TASARIM.md").read_text(encoding="utf-8"))

    def test_yh_fikir_oneri_once_soru_sonra(self) -> None:
        """Araştırmadan sonra önce sonuçlar + sıralı öneriler listelenir; sorular yalnız seçilen önerilere göre sorulur."""
        komut = (KOK / "commands" / "yh-fikir.md").read_text(encoding="utf-8")
        for secenek in ("`kullan`", "`uyarla`", "`kendimiz`"):
            self.assertIn(secenek, komut)
        self.assertIn("En çok 4 soru", komut)
        self.assertIn("seçilen öneri", komut)
        oneri, soru, plan = komut.index("Öneri listesi"), komut.index("Soru turu (seçilen"), komut.index("ExitPlanMode` ile sun")
        self.assertLess(komut.index("3. Merdiven"), oneri, "öneri listesi araştırmadan sonra")
        self.assertLess(oneri, soru, "öneri listesi sorudan önce")
        self.assertLess(soru, plan, "soru turu plandan önce")
        self.assertNotIn("Son soru turu", komut, "eski ikinci tur kalktı")
        self.assertIn("Öneri listesi", (KOK / "skills" / "yh" / "reference" / "fikir.md").read_text(encoding="utf-8"))
        self.assertIn("Öneri listesi", (KOK / "docs" / "TASARIM.md").read_text(encoding="utf-8"))

    def test_kur_kullanici_yh_kos_koyar_var_olana_dokunmaz(self) -> None:
        import tempfile

        import kur_kullanici

        with tempfile.TemporaryDirectory() as d:
            cl = Path(d)
            (cl / "commands").mkdir()
            (cl / "commands" / "yh.md").write_text("eski", encoding="utf-8")
            yazilan = kur_kullanici.kur(KOK, cl)
            self.assertEqual((cl / "commands" / "yh.md").read_text(encoding="utf-8"), "eski", "var olana dokunmaz")
            self.assertIn(cl / "commands" / "yh-kos.md", yazilan)
            self.assertIn("yh kos devret --kip gece", (cl / "commands" / "yh-kos.md").read_text(encoding="utf-8"))
            self.assertIn("yh kos devret --kip gece", (cl / "commands" / "yh-gece.md").read_text(encoding="utf-8"))
            self.assertTrue((cl / "skills" / "yh" / "reference" / "kos.md").is_file())
            self.assertEqual(kur_kullanici.kur(KOK, cl), [], "ikinci kurulum bir şey yazmaz")
            hooks = json.loads((cl / "settings.json").read_text(encoding="utf-8"))["hooks"]
            sayi = {k: len(v) for k, v in hooks.items()}
            beklenen = {"SessionStart": 1, "Stop": 1, "SessionEnd": 1, "UserPromptSubmit": 1, "PreToolUse": 2, "PostToolUse": 2}
            self.assertEqual(sayi, beklenen, "kanca bir kez (PreToolUse: git MOT-KOS-50b + duraklat MOT-HRT-37b)")
            git_kanca = hooks["PreToolUse"][0]
            self.assertEqual(git_kanca["matcher"], "Bash|PowerShell")
            self.assertTrue(git_kanca["hooks"][0]["command"].endswith(" git"))
            self.assertEqual(hooks["PreToolUse"][1]["matcher"], "*")
            self.assertTrue(hooks["PreToolUse"][1]["hooks"][0]["command"].endswith(" duraklat"))
            self.assertTrue(hooks["PostToolUse"][0]["hooks"][0]["command"].endswith(" duraklat_sonra"))
            okuma_kanca = hooks["PostToolUse"][1]
            self.assertEqual(okuma_kanca["matcher"], "Read|Grep|Bash")
            self.assertTrue(okuma_kanca["hooks"][0]["command"].endswith('/hooks/yh_kanca.py" okuma'))

    def test_kur_kullanici_durum_satiri_sorar_var_olani_ezmez(self) -> None:
        import tempfile

        import kur_kullanici

        sorular: list[str] = []

        def evet(soru: str) -> bool:
            if "statusLine" in soru:  # yazma kancası sorusu (MOT-VRM-4c) bu testin konusu değil
                sorular.append(soru)
            return True

        with tempfile.TemporaryDirectory() as d:
            cl = Path(d)
            kur_kullanici.kur(KOK, cl)
            self.assertNotIn("statusLine", json.loads((cl / "settings.json").read_text(encoding="utf-8")), "sorulmadan eklenmez")
            kur_kullanici.kur(KOK, cl, sor=lambda s: False)
            self.assertNotIn("statusLine", json.loads((cl / "settings.json").read_text(encoding="utf-8")), "hayır")
            kur_kullanici.kur(KOK, cl, sor=evet)
            sl = json.loads((cl / "settings.json").read_text(encoding="utf-8"))["statusLine"]
            self.assertTrue(sl["command"].endswith("yh.py durum-satiri"))
            self.assertEqual(len(sorular), 1)
        with tempfile.TemporaryDirectory() as d:
            cl = Path(d)
            ozel = {"statusLine": {"type": "command", "command": "benim"}}
            (cl / "settings.json").write_text(json.dumps(ozel), encoding="utf-8")
            kur_kullanici.kur(KOK, cl, sor=evet)
            self.assertEqual(json.loads((cl / "settings.json").read_text(encoding="utf-8"))["statusLine"], ozel["statusLine"])
            self.assertEqual(len(sorular), 1, "var olan için sorulmaz")

    def test_kur_kullanici_eski_komutu_bildirir_ezmez(self) -> None:
        import contextlib
        import io
        import tempfile

        import kur_kullanici

        with tempfile.TemporaryDirectory() as d:
            cl = Path(d)
            kur_kullanici.kur(KOK, cl, kancalar=False)
            yeni = cl / "commands" / "yh-kos.md"
            yeni.write_text("eski surum", encoding="utf-8")
            cikti = io.StringIO()
            with contextlib.redirect_stdout(cikti):
                kur_kullanici.kur(KOK, cl, kancalar=False)
            self.assertEqual(yeni.read_text(encoding="utf-8"), "eski surum", "üstüne yazmaz")
            self.assertIn("ESKİ komut", cikti.getvalue())
            self.assertIn("yh-kos.md", cikti.getvalue().split("ESKİ komut")[1])
            self.assertNotIn("yh-fikir.md", cikti.getvalue().split("ESKİ komut")[1], "güncel olan listelenmez")

    def test_kur_kullanici_eksik_eski_fazla_sorar_saglik_uyarir(self) -> None:
        import contextlib
        import io
        import tempfile

        import kur_kullanici

        with tempfile.TemporaryDirectory() as d:
            cl = Path(d)
            self.assertIsNone(kur_kullanici.kurulu_uyarisi(KOK, cl), "hiç kurulmamışsa sessiz")
            kur_kullanici.kur(KOK, cl, kancalar=False)
            self.assertEqual(kur_kullanici.durum(KOK, cl), ([], [], []))
            self.assertIsNone(kur_kullanici.kurulu_uyarisi(KOK, cl))
            # eksik
            (cl / "commands" / "yh-kos.md").unlink()
            # eski (komut + skill)
            (cl / "commands" / "yh-fikir.md").write_text("eski", encoding="utf-8")
            skill = next((cl / "skills" / "yh").rglob("kos.md"))
            skill.write_text("eski skill", encoding="utf-8")
            # fazla (komut + skill + yh-kur)
            (cl / "commands" / "yh-agir.md").write_text("x", encoding="utf-8")
            (cl / "skills" / "yh" / "eski.md").write_text("x", encoding="utf-8")
            (cl / "skills" / "yh-kur" / "yok.md").write_text("x", encoding="utf-8")
            baska = cl / "commands" / "baska.md"
            baska.write_text("benim", encoding="utf-8")
            eksik, eski, fazla = kur_kullanici.durum(KOK, cl)
            self.assertEqual([p.name for p in eksik], ["yh-kos.md"])
            self.assertEqual({p.name for p in eski}, {"yh-fikir.md", "kos.md"})
            self.assertEqual({p.name for p in fazla}, {"yh-agir.md", "eski.md", "yok.md"})
            uyari = kur_kullanici.kurulu_uyarisi(KOK, cl)
            assert uyari is not None
            self.assertIn("1 eksik, 2 eski, 3 fazla", uyari)
            self.assertNotIn("\n", uyari, "tek satır")
            # sor yok: yalnız bildirir
            with contextlib.redirect_stdout(io.StringIO()):
                kur_kullanici.kur(KOK, cl, kancalar=False)
            self.assertEqual((cl / "commands" / "yh-fikir.md").read_text(encoding="utf-8"), "eski")
            self.assertTrue((cl / "commands" / "yh-agir.md").is_file())
            self.assertTrue((cl / "commands" / "yh-kos.md").is_file(), "eksik sormadan kurulur")
            # hayır: dokunmaz
            with contextlib.redirect_stdout(io.StringIO()):
                kur_kullanici.kur(KOK, cl, kancalar=False, sor=lambda s: False)
            self.assertEqual((cl / "commands" / "yh-fikir.md").read_text(encoding="utf-8"), "eski")
            self.assertTrue((cl / "commands" / "yh-agir.md").is_file())
            # evet: günceller, kaldırır; yh ile başlamayan dosyaya dokunmaz
            with contextlib.redirect_stdout(io.StringIO()):
                kur_kullanici.kur(KOK, cl, kancalar=False, sor=lambda s: True)
            self.assertEqual(kur_kullanici.durum(KOK, cl), ([], [], []))
            self.assertTrue(baska.is_file())
            self.assertIsNone(kur_kullanici.kurulu_uyarisi(KOK, cl))

    def test_saglik_kurulu_kopya_tek_satir(self) -> None:
        import kur_kullanici

        with mock.patch.object(kur_kullanici, "kurulu_uyarisi", return_value="kurulu yh kopyası güncel değil (x)"):
            self.assertEqual(saglik.kurulu_kopya(), ["kurulu yh kopyası güncel değil (x)"])
        with mock.patch.object(kur_kullanici, "kurulu_uyarisi", return_value=None):
            self.assertEqual(saglik.kurulu_kopya(), [])

    def test_skill_komutlari_cli_da_var(self) -> None:
        from yolharitasi.cli import _ayristirici

        alt = next(a for a in _ayristirici()._actions if a.dest == "komut")
        komutlar = set(alt.choices)  # type: ignore[arg-type]
        skill = (KOK / "skills" / "yh" / "SKILL.md").read_text(encoding="utf-8")
        bolum = skill[skill.index("## Komutlar") :]
        for ad in re.findall(r"`([a-z]+)(?: [^`]*)?`", bolum):
            self.assertIn(ad, komutlar, ad)


if __name__ == "__main__":
    unittest.main()


class SaltOkumaTesti(KasaTesti):
    """MOT-CEK-6: başka projede saglik / sor kaldigimiz_yer durum, önbellek ve imleç yazmaz."""

    def test_saglik_yazmaz(self) -> None:
        ayar = self.ayar
        ayar.salt_okuma = True
        once = agac(self.kok)
        saglik.saglik(ayar)
        self.assertEqual(once, agac(self.kok))

    def test_kaldigimiz_yer_imlece_almaz(self) -> None:
        ayar = self.ayar
        ayar.salt_okuma = True
        once = agac(self.kok)
        beyin.sor(ayar, "kaldigimiz_yer")
        self.assertEqual(once, agac(self.kok))

    def test_baska_proje_kok_salt_okuma(self) -> None:
        from yolharitasi import ayar as ayar_modulu

        with mock.patch.dict(os.environ, {"YH_KOK": str(self.kok)}), mock.patch("pathlib.Path.cwd", return_value=KOK / "tests"):
            self.assertTrue(ayar_modulu.yukle().salt_okuma)
        with mock.patch.dict(os.environ, {"YH_KOK": str(KOK)}), mock.patch("pathlib.Path.cwd", return_value=KOK / "tests"):
            self.assertFalse(ayar_modulu.yukle().salt_okuma)
