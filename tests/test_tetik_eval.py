"""YAY-HER-16a: tetik eval kümeleri ve skill-creator sarmalayıcısı (`tests/e2e/tetik_olc.py`), Claude çağırmadan sınanır."""

from __future__ import annotations

import contextlib
import gc
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
_YOL = KOK / "tests" / "e2e" / "tetik_olc.py"
_SPEC = importlib.util.spec_from_file_location("tetik_olc", _YOL)
assert _SPEC and _SPEC.loader
tetik = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(tetik)


def _sonuc(*satir: tuple[str, bool, bool]) -> dict[str, object]:
    return {
        "results": [
            {"query": q, "should_trigger": t, "pass": g, "triggers": int(t == g), "runs": 1, "trigger_rate": float(t == g)}
            for q, t, g in satir
        ]
    }


class KumeTesti(unittest.TestCase):
    def test_kumeler_gecerli_ve_kaynagi_var(self) -> None:
        for ad, kaynak in tetik.KAYNAK.items():
            with self.subTest(ad=ad):
                self.assertTrue((KOK / kaynak).is_file(), kaynak)
                kume = json.loads((tetik.KUME_DIZINI / f"{ad}.json").read_text(encoding="utf-8"))
                self.assertEqual(tetik.kume_denetle(kume), [])
                self.assertGreaterEqual(sum(1 for o in kume if o["should_trigger"]), 10)
                self.assertGreaterEqual(sum(1 for o in kume if not o["should_trigger"]), 10)

    def test_klasorde_fazla_kume_yok(self) -> None:
        self.assertEqual(sorted(p.stem for p in tetik.KUME_DIZINI.glob("*.json")), sorted(tetik.KAYNAK))

    def test_denetle_bozuk_kumeyi_yakalar(self) -> None:
        self.assertEqual(tetik.kume_denetle({"query": "x"}), ["küme liste değil"])
        az = [{"query": f"istek {i} şu", "should_trigger": i % 2 == 0} for i in range(6)]
        self.assertTrue(any("en az 10" in s for s in tetik.kume_denetle(az)))
        yinelenen = [{"query": "Nerede kaldık?", "should_trigger": True}, {"query": "nerede  kaldık?", "should_trigger": True}]
        self.assertTrue(any("yinelenen" in s for s in tetik.kume_denetle(yinelenen)))
        alan = [{"query": "şu", "should_trigger": "evet"}, {"query": "şu", "beklenen": True}]
        self.assertEqual(len([s for s in tetik.kume_denetle(alan) if s.startswith(("0:", "1:"))]), 2)
        ingilizce = [{"query": f"where were we {i}", "should_trigger": i < 10} for i in range(20)]
        self.assertIn("isteklerin çoğu Türkçe olmalı", tetik.kume_denetle(ingilizce))

    def test_kume_denetle_secenegi_claude_cagirmaz(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(tetik.main(["--kume-denetle"]), 0)
        self.assertEqual(len(cikti.getvalue().splitlines()), len(tetik.KAYNAK))
        self.assertIn("yh-kos: 10 tetiklemeli + 10 tetiklememeli", cikti.getvalue())


class KaynakTesti(unittest.TestCase):
    def test_aciklama_skill_ve_komuttan_okunur(self) -> None:
        self.assertTrue(tetik.aciklama_oku("yh").startswith("Yol haritası (yh)."))
        self.assertTrue(tetik.aciklama_oku("yh-kos").startswith("Yol haritası — koşu"))
        self.assertTrue(tetik.aciklama_oku("yh-fikir").startswith("Yol haritası — yeni fikir"))

    def test_on_bilgi_blok_deger(self) -> None:
        metin = "---\nname: a\ndescription: |\n  birinci\n  ikinci\nmodel: x\n---\ngövde\n"
        self.assertEqual(tetik.on_bilgi(metin), {"name": "a", "description": "birinci ikinci", "model": "x"})
        self.assertEqual(tetik.govde(metin), "gövde\n")
        self.assertEqual(tetik.on_bilgi("ön bilgi yok"), {})

    def test_komuttan_skill_md_kurulur_dosya_degismez(self) -> None:
        once = (KOK / "commands" / "yh-fikir.md").read_bytes()
        md = tetik.skill_md("yh-fikir")
        self.assertTrue(md.startswith("---\nname: yh-fikir\ndescription: Yol haritası — yeni fikir"))
        self.assertEqual(tetik.on_bilgi(md)["name"], "yh-fikir")
        self.assertEqual((KOK / "commands" / "yh-fikir.md").read_bytes(), once)
        skill = (KOK / "skills" / "yh" / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(tetik.skill_md("yh"), skill.replace("\r\n", "\n"))


class UyumTesti(unittest.TestCase):
    def test_claude_komutu_tam_yol_ve_yalitim_alir(self) -> None:
        alt = tetik.AltSurec("C:/bin/claude.exe")
        self.assertEqual(alt.komut(["claude", "-p", "x"]), ["C:/bin/claude.exe", "-p", "x", *tetik.YALITIM])
        self.assertEqual(alt.komut(["git", "status"]), ["git", "status"])
        self.assertIn("--setting-sources", tetik.YALITIM)
        self.assertIs(alt.PIPE, subprocess.PIPE)

    def test_uyumla_yalniz_var_olan_adlari_degistirir(self) -> None:
        alt = tetik.AltSurec("claude")
        modul = types.SimpleNamespace(select=object(), ProcessPoolExecutor=object(), subprocess=object())
        tetik.uyumla(modul, alt)
        self.assertIs(modul.select.select, tetik.pipe_bekle)
        self.assertIs(modul.ProcessPoolExecutor, ThreadPoolExecutor)
        self.assertIs(modul.subprocess, alt)
        yalniz = types.SimpleNamespace(subprocess=object())
        tetik.uyumla(yalniz, alt)
        self.assertFalse(hasattr(yalniz, "select"))

    def test_skill_creator_bulunur(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            ev = Path(d)
            self.assertIsNone(tetik.skill_creator_bul({}, ev))
            sc = ev / ".claude/plugins/marketplaces/resmi/plugins/skill-creator/skills/skill-creator"
            (sc / "scripts").mkdir(parents=True)
            (sc / "scripts" / "run_eval.py").write_text("", encoding="utf-8")
            self.assertEqual(tetik.skill_creator_bul({}, ev), sc)
            self.assertEqual(tetik.skill_creator_bul({"YH_SKILL_CREATOR": str(sc)}, ev), sc)
            self.assertIsNone(tetik.skill_creator_bul({"YH_SKILL_CREATOR": str(ev)}, ev))

    def test_gecici_proje(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            proje = tetik.gecici_proje(Path(d))
            self.assertTrue((proje / ".claude" / "commands").is_dir())
            self.assertTrue((proje / ".yolharitasi.toml").is_file())

    def test_pipe_bekle_veri_ve_kapanis(self) -> None:
        kod = "import sys, time; time.sleep(0.4); sys.stdout.write('x'); sys.stdout.flush()"
        surec = subprocess.Popen([sys.executable, "-c", kod], stdout=subprocess.PIPE)
        try:
            assert surec.stdout is not None
            self.assertEqual(tetik.pipe_bekle([surec.stdout], [], [], 0.05)[0], [])
            self.assertEqual(tetik.pipe_bekle([surec.stdout], [], [], 10.0)[0], [surec.stdout])
            self.assertEqual(os.read(surec.stdout.fileno(), 8192), b"x")
            surec.wait(10)
            self.assertEqual(tetik.pipe_bekle([surec.stdout], [], [], 10.0)[0], [surec.stdout])
            self.assertEqual(os.read(surec.stdout.fileno(), 8192), b"")
        finally:
            if surec.poll() is None:
                surec.kill()
            surec.wait()
            if surec.stdout:
                surec.stdout.close()


SAHTE_CLAUDE = """
import json, pathlib, sys
argv = sys.argv[1:]
istek = argv[argv.index("-p") + 1]
if "--setting-sources" not in argv:
    sys.exit(3)
komut = next(pathlib.Path(".claude/commands").glob("*.md")).stem
def yaz(olay):
    print(json.dumps(olay), flush=True)
yaz({"type": "system", "subtype": "init"})
if "TETIK" in istek:
    blok = {"type": "tool_use", "name": "Skill"}
    yaz({"type": "stream_event", "event": {"type": "content_block_start", "content_block": blok}})
    parca = {"type": "input_json_delta", "partial_json": json.dumps({"skill": komut})}
    yaz({"type": "stream_event", "event": {"type": "content_block_delta", "delta": parca}})
else:
    yaz({"type": "stream_event", "event": {"type": "message_stop"}})
"""


class SahteClaude(tetik.AltSurec):
    """`claude` yerine yerel Python betiği: ağ yok, jeton yok."""

    def __init__(self, betik: Path) -> None:
        super().__init__("claude")
        self.betik = betik

    def komut(self, cmd: list[str]) -> list[str]:
        return [sys.executable, str(self.betik), *super().komut(cmd)[1:]]


@unittest.skipUnless(tetik.skill_creator_bul(), "skill-creator eklentisi bu makinede yok")
class SkillCreatorUyumTesti(unittest.TestCase):
    def test_gercek_run_eval_sahte_claude_ile_olcer(self) -> None:
        sc = tetik.skill_creator_bul()
        assert sc is not None
        onceki = set(sys.modules)
        sys.path.insert(0, str(sc))
        try:
            run_eval = importlib.import_module("scripts.run_eval")
            with tempfile.TemporaryDirectory() as d:
                betik = Path(d) / "sahte_claude.py"
                betik.write_text(SAHTE_CLAUDE, encoding="utf-8")
                tetik.uyumla(run_eval, SahteClaude(betik))
                proje = tetik.gecici_proje(Path(d) / "proje")
                kume = [
                    {"query": "TETIK nerede kaldık", "should_trigger": True},
                    {"query": "TETIK yol tarifi", "should_trigger": False},
                    {"query": "sıradaki iş", "should_trigger": True},
                    {"query": "sabah koşusu", "should_trigger": False},
                ]
                with warnings.catch_warnings():  # skill-creator Popen çıktısını kapatmıyor; uyarı bizim değil
                    warnings.simplefilter("ignore", ResourceWarning)
                    sonuc = run_eval.run_eval(
                        eval_set=kume, skill_name="yh", description=tetik.aciklama_oku("yh"), num_workers=1, timeout=30,
                        project_root=proje, runs_per_query=1, trigger_threshold=0.5, model=None,
                    )
                    gc.collect()
                self.assertEqual(list((proje / ".claude" / "commands").iterdir()), [])
            sonuc = tetik.sirala(sonuc, kume)
            self.assertEqual([r["triggers"] for r in sonuc["results"]], [1, 1, 0, 0])
            self.assertEqual(tetik.ozet(sonuc)["gecen"], 2)
        finally:
            sys.path.remove(str(sc))
            for ad in set(sys.modules) - onceki:
                if ad == "scripts" or ad.startswith("scripts."):
                    del sys.modules[ad]


class OnSinamaTesti(unittest.TestCase):
    INIT = {"type": "system", "subtype": "init", "model": "m", "claude_code_version": "9.9", "slash_commands": ["compact"]}

    def satirlar(self, init: dict[str, object], sonuc: dict[str, object] | None) -> list[bytes]:
        olaylar = [init] + ([sonuc] if sonuc else [])
        return [b"bozuk satir\n"] + [json.dumps(o).encode() + b"\n" for o in olaylar]

    def test_temiz_ortam_gecer(self) -> None:
        bilgi = tetik.on_sinama_coz(self.satirlar(self.INIT, {"type": "result", "is_error": False, "result": "tamam"}))
        self.assertEqual((bilgi["model"], bilgi["surum"], bilgi["adlar"]), ("m", "9.9", ["compact"]))
        self.assertIsNone(tetik.yalitim_sorunu(bilgi))

    def test_yuklu_yh_yarisi_yakalanir(self) -> None:
        init = dict(self.INIT, skills=["yh", {"name": "yh-kur"}], slash_commands=["/yh-kos", "eklenti:yh-fikir", "compact"])
        bilgi = tetik.on_sinama_coz(self.satirlar(init, {"type": "result", "is_error": False, "result": "tamam"}))
        sorun = tetik.yalitim_sorunu(bilgi)
        self.assertIsNotNone(sorun)
        self.assertIn("yh, yh-fikir, yh-kos, yh-kur", str(sorun))

    def test_cevapsiz_ve_hatali_oturum_durdurur(self) -> None:
        self.assertIn("cevap vermedi", str(tetik.yalitim_sorunu(tetik.on_sinama_coz(self.satirlar(self.INIT, None)))))
        hata = tetik.on_sinama_coz(self.satirlar(self.INIT, {"type": "result", "is_error": True, "result": "Not logged in"}))
        self.assertIn("Not logged in", str(tetik.yalitim_sorunu(hata)))


class RaporTesti(unittest.TestCase):
    def test_sirala_ve_ozet(self) -> None:
        kume = [{"query": q, "should_trigger": t} for q, t in (("a", True), ("b", False), ("c", True))]
        sonuc = tetik.sirala(_sonuc(("c", True, False), ("a", True, True), ("b", False, True)), kume)
        self.assertEqual([r["query"] for r in sonuc["results"]], ["a", "b", "c"])
        self.assertEqual(
            tetik.ozet(sonuc),
            {"gecen": 2, "toplam": 3, "tet_dogru": 1, "tet_toplam": 2, "tetme_dogru": 1, "tetme_toplam": 1},
        )

    def test_olcum_bolumu_ve_yerinde_guncelleme(self) -> None:
        bilgi = {"tarih": "2026-12-04 10:00", "model": "m", "surum": "1", "tekrar": 3, "esik": 0.5}
        bolum = tetik.olcum_bolumu({"yh": _sonuc(("nerede kaldık", True, False), ("yol tarifi", False, True))}, bilgi)
        self.assertIn("| yh | 1/2 | 0/1 | 1/1 |", bolum)
        self.assertIn("- tetiklenmedi (0/1): nerede kaldık", bolum)
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "r.md"
            yol.write_text(f"# Başlık\n\n{tetik.OLCUM_BAS}\neski\n{tetik.OLCUM_SON}\n\nson söz\n", encoding="utf-8")
            tetik.rapor_guncelle(yol, tetik.OLCUM_BAS, tetik.OLCUM_SON, bolum)
            tetik.rapor_guncelle(yol, tetik.OLCUM_BAS, tetik.OLCUM_SON, bolum)
            metin = yol.read_text(encoding="utf-8")
            self.assertEqual(metin.count(tetik.OLCUM_BAS), 1)
            self.assertNotIn("eski", metin)
            self.assertTrue(metin.startswith("# Başlık") and metin.endswith("son söz\n"))
            tetik.rapor_guncelle(yol, tetik.ONERI_BAS, tetik.ONERI_SON, tetik.oneri_bolumu({"yh": {"best_description": "yeni"}}))
            self.assertIn("- önerilen: yeni", yol.read_text(encoding="utf-8"))
            self.assertNotIn(b"\r\n", yol.read_bytes())

    def test_depodaki_rapor_isaretli_ve_dosya_yazmaz(self) -> None:
        metin = (KOK / "docs" / "TETIK-OLCUMU.md").read_text(encoding="utf-8")
        self.assertEqual(metin.count(tetik.OLCUM_BAS), 1)
        self.assertEqual(metin.count(tetik.OLCUM_SON), 1)
        self.assertIn("tests/e2e/tetik_olc.py", metin)


if __name__ == "__main__":
    unittest.main()
