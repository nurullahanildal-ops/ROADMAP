"""Çok platform başlatıcı (YAY-HER-1e): Windows `py -3`, Linux / macOS `python3`; kanca ve yh komutu ikisinde de çalışır."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import kur_kullanici

KOK = Path(__file__).resolve().parent.parent


def _kanca_komutlari() -> dict[str, str]:
    h = json.loads((KOK / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    return {olay: g[0]["hooks"][0]["command"] for olay, g in h["hooks"].items()}


class BaslaticiSecimiTesti(unittest.TestCase):
    def test_platforma_gore_secer(self) -> None:
        self.assertEqual(kur_kullanici.baslatici(windows=False), "python3")
        self.assertEqual(kur_kullanici.baslatici(windows=False, py_var=True), "python3", "Linux'ta py olsa da python3")
        self.assertEqual(kur_kullanici.baslatici(windows=True, py_var=True), "py -3")
        self.assertEqual(kur_kullanici.baslatici(windows=True, py_var=False), "python", "Windows'ta python3 seçilmez")
        self.assertNotIn("3.12", kur_kullanici.YH)

    def test_kos_paket_satiri_kurulumla_ayni_baslaticiyi_verir(self) -> None:
        from yolharitasi import kos

        self.assertEqual(kos._baslatici(), kur_kullanici.baslatici(), "YAY-HER-7: paket satırı da sürüm sabitlemez")
        self.assertNotIn("3.12", kos._baslatici())

    def test_hooks_json_iki_platform(self) -> None:
        komutlar = _kanca_komutlari()
        self.assertEqual(
            set(komutlar),
            {"SessionStart", "Stop", "UserPromptSubmit", "SessionEnd", "PreCompact", "PreToolUse", "PostToolUse"},
        )
        for olay, komut in komutlar.items():
            self.assertNotIn("3.12", komut, olay)
            ilk, yedek = komut.split(" || ")
            self.assertTrue(ilk.startswith("py -3 "), olay)
            self.assertTrue(yedek.startswith("python3 "), olay)
            self.assertEqual(ilk.removeprefix("py -3 "), yedek.removeprefix("python3 "), "iki dal aynı kancayı çağırır")

    def test_skill_yer_tutucusu_kurulumda_tam_degisir(self) -> None:
        for ad in ("yh", "yh-kur"):
            metin = (KOK / "skills" / ad / "SKILL.md").read_text(encoding="utf-8")
            self.assertNotIn("py -3.12", metin, ad)
            self.assertIn(kur_kullanici.YER_TUTUCU, metin, ad)
        for py in ("python3", "py -3"):
            bek = kur_kullanici.beklenen(KOK, py)
            for rel in ("skills/yh/SKILL.md", "skills/yh-kur/SKILL.md"):
                self.assertNotIn("<bu skill'in iki üst klasörü>", bek[rel], rel)
                self.assertNotIn("(Windows: `py -3`)", bek[rel], rel)
                self.assertIn(f"`{py} {KOK.as_posix()}/yh.py", bek[rel], rel)

    def test_kur_secilen_baslaticiyi_yazar_eski_kancayi_cift_eklemez(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            cl = Path(d)
            eski = f'py -3.12 "{KOK.as_posix()}/hooks/yh_kanca.py" baslangic'
            ayar = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": eski}]}]}}
            (cl / "settings.json").write_text(json.dumps(ayar), encoding="utf-8")
            kur_kullanici.kur(KOK, cl, py="python3")
            hooks = json.loads((cl / "settings.json").read_text(encoding="utf-8"))["hooks"]
            self.assertEqual(len(hooks["SessionStart"]), 1, "eski başlatıcıyla kurulu kanca yeniden eklenmez")
            self.assertEqual(hooks["Stop"][0]["hooks"][0]["command"], f'python3 "{KOK.as_posix()}/hooks/yh_kanca.py" bitis')
            skill = (cl / "skills" / "yh" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"`python3 {KOK.as_posix()}/yh.py <komut>`", skill)
            self.assertEqual(kur_kullanici.durum(KOK, cl, "python3"), ([], [], []))


def _calistir(komut: str, kabuk: list[str] | None, env: dict[str, str], girdi: str, cwd: str) -> subprocess.CompletedProcess[str]:
    if kabuk is None:
        return subprocess.run(komut, shell=True, input=girdi, capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=env, cwd=cwd, timeout=60)
    return subprocess.run([*kabuk, komut], input=girdi, capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env, cwd=cwd, timeout=60)


class KancaCalisirTesti(unittest.TestCase):
    """hooks.json satırı gerçekten çalışır: yerel kabukta ve `py` olmayan (Linux / macOS gibi) POSIX kabukta."""

    def test_yerel_kabukta_kanca_ve_yh(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, "CLAUDE_PLUGIN_ROOT": KOK.as_posix()}
            for olay, komut in _kanca_komutlari().items():
                komut = komut.replace("${CLAUDE_PLUGIN_ROOT}", KOK.as_posix())
                r = _calistir(komut, None, env, json.dumps({"cwd": d}), d)
                self.assertEqual(r.returncode, 0, f"{olay}: {r.stderr[-300:]}")
                self.assertNotIn("Traceback", r.stderr, olay)
            r = _calistir(f"{kur_kullanici.YH} --help", None, env, "", d)
            self.assertEqual(r.returncode, 0, r.stderr[-300:])
            self.assertIn("usage", r.stdout.lower())

    @unittest.skipUnless(shutil.which("sh"), "POSIX kabuk yok")
    def test_py_olmayan_posix_kabukta_python3_yedegi(self) -> None:
        sh = shutil.which("sh")
        assert sh is not None
        with tempfile.TemporaryDirectory() as d:
            shim = Path(d) / "bin"
            shim.mkdir()
            exe = Path(sys.executable).as_posix()
            (shim / "python3").write_text(f'#!/bin/sh\nYH_SHIM=python3 exec "{exe}" "$@"\n', encoding="utf-8", newline="\n")
            (shim / "python3").chmod(0o755)
            # PATH'te yalnız python3 benzeri ve kabuk araçları: `py` yok (Linux / macOS durumu)
            yol = os.pathsep.join([str(shim), str(Path(sh).parent)])
            env = {**os.environ, "PATH": yol, "CLAUDE_PLUGIN_ROOT": KOK.as_posix()}
            for olay, komut in _kanca_komutlari().items():
                r = _calistir(komut, [sh, "-c"], env, json.dumps({"cwd": d}), d)
                self.assertEqual(r.returncode, 0, f"{olay}: {r.stderr[-300:]}")
                self.assertNotIn("Traceback", r.stderr, olay)
            # yedeğin gerçekten python3'e düştüğü: aynı satır, kancanın yerine sürüm yazan betik
            sahte = Path(d) / "kok"
            (sahte / "hooks").mkdir(parents=True)
            (sahte / "hooks" / "yh_kanca.py").write_text(
                "import os, sys\n"
                "print('kanca', os.environ.get('YH_SHIM'), sys.argv[1], sys.version_info >= (3, 11), sys.stdin.read())\n",
                encoding="utf-8",
            )
            komut = _kanca_komutlari()["SessionStart"].replace("${CLAUDE_PLUGIN_ROOT}", sahte.as_posix())
            r = _calistir(komut, [sh, "-c"], env, "girdi", d)
            self.assertEqual(r.returncode, 0, r.stderr[-300:])
            self.assertEqual(r.stdout.strip(), "kanca python3 baslangic True girdi", "py yoksa python3 çalışır, stdin ona ulaşır")
            r = _calistir(f"python3 {KOK.as_posix()}/yh.py --help", [sh, "-c"], env, "", d)
            self.assertEqual(r.returncode, 0, r.stderr[-300:])
            self.assertIn("usage", r.stdout.lower())


if __name__ == "__main__":
    unittest.main()
