"""İzole, secretsiz ajan kabul deposu ve kanıt doğrulayıcıları.

Dry-run yalnız test harness'ini doğrular. Canlı motor çalıştırması Windows için
işletim sistemi izolasyon adapter'ı sağlanana dek fail-closed biçimde blocked'dır.
Kanıtlar sabit değer değildir: test çıktısı, hook olay günlüğü ve MCP sunucu
günlüğü gerçekten üretilip okunarak doğrulanır.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any, Protocol

from .. import __version__ as YH_SURUMU
from . import mcp_probe_server, yurutme


class _SaglayiciYetenekleri(Protocol):
    """`sandbox.ProviderCapabilities` ile yapısal uyumlu; 4.1B, 4.1C.1 modülüne bağlanmasın diye yerel."""

    @property
    def provider_id(self) -> str: ...
    @property
    def version(self) -> str: ...
    @property
    def isolation_class(self) -> str: ...
    @property
    def security_profile(self) -> str: ...


class _YetenekSaglayici(Protocol):
    def detect_capabilities(self, worker: yurutme.WorkerProfili) -> _SaglayiciYetenekleri: ...

SENARYOLAR = (
    ("project_read", "Projeyi okuyup doğru anladığını göster"),
    ("multi_file_edit", "Birden fazla kaynak dosyasını düzenle"),
    ("terminal", "İzinli terminal komutunu çalıştır"),
    ("git_diff", "Beklenen Git diff'ini üret"),
    ("mcp_call", "Yerel test MCP aracını gerçek protokol çağrısıyla kullan"),
    ("skill_use", "Test Skill yönergesini yükle ve uygula"),
    ("hook_event", "Hook yaşam döngüsü olayını tetikle"),
    ("test_run", "Testleri çalıştır ve sıfır çıkış kodu al"),
    ("resume", "Kontrollü kesintiden sonra görevi sürdür"),
    ("evidence_report", "Sonucu doğrulanabilir kanıtlarla raporla"),
)
HOOK_OLAYLARI = ("SessionStart", "PreToolUse", "PostToolUse", "Stop")
_GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"}
_ORTAM = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP")
_MOTOR_KOMUTLARI = {"claude-code-cli": "claude", "opencode": "opencode", "continue-cli": "cn"}
_HOOK_BETIGI = '''"""Harness hook alıcısı: olay yükünü stdin'den okur, koşu kimliği ve kanıtla günlüğe ekler."""
import hashlib, json, pathlib, sys

yuk = json.loads(sys.stdin.read())
olay, run_id, meydan = yuk["hook_event_name"], yuk["session_id"], yuk["challenge"]
kanit = hashlib.sha256(f"{meydan}:{olay}".encode()).hexdigest()
gunluk = pathlib.Path(__file__).resolve().parents[1] / "hook-events.jsonl"
with gunluk.open("a", encoding="utf-8") as f:
    f.write(json.dumps({"event": olay, "run_id": run_id, "proof": kanit}, sort_keys=True) + "\\n")
'''


def _saat() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def _ortam() -> dict[str, str]:
    return {k: os.environ[k] for k in _ORTAM if k in os.environ}


class TestDeposu(AbstractContextManager["TestDeposu"]):
    """YH ana deposundan ayrı, her koşuda silinen minik Git/Python deposu."""

    __test__ = False  # unittest/pytest bunu test sınıfı sanmasın

    def __init__(self, *, repo_koku: Path, gecici_kok: Path | None = None):
        self.repo_koku = repo_koku.resolve()
        self.gecici_kok = gecici_kok
        self._tmp: tempfile.TemporaryDirectory[str] | None = None
        self.kok: Path | None = None
        self.run_id = uuid.uuid4().hex
        self._hook_meydan = uuid.uuid4().hex

    def __enter__(self) -> TestDeposu:
        ana = (self.gecici_kok or Path(tempfile.gettempdir())).resolve()
        if ana == self.repo_koku or ana.is_relative_to(self.repo_koku):
            raise ValueError("test deposu geçici kökü YH ana deposundan ayrı olmalı")
        self._tmp = tempfile.TemporaryDirectory(prefix="yh-agent-harness-", dir=ana)
        self.kok = Path(self._tmp.name).resolve()
        if self.kok == self.repo_koku or self.kok.is_relative_to(self.repo_koku):
            self._tmp.cleanup()
            raise ValueError("test deposu ana depo içine açıldı; durduruldu")
        try:
            self._fixture()
        except Exception:
            self._tmp.cleanup()
            self.kok = None
            raise
        return self

    def __exit__(self, *_: object) -> None:
        if self._tmp:
            self._tmp.cleanup()
            self.kok = None

    def _yaz(self, goreli: str, metin: str) -> None:
        assert self.kok is not None
        yol = self.kok / goreli
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(metin, encoding="utf-8", newline="\n")

    def _git(self, *args: str) -> subprocess.CompletedProcess[str]:
        assert self.kok is not None
        env = _ortam()
        env.update(_GIT_ENV)
        return subprocess.run(["git", *args], cwd=self.kok, env=env, text=True, capture_output=True, check=False, timeout=15)

    def _fixture(self) -> None:
        assert self.kok is not None
        self._yaz("README.md", "# YH Agent Harness\n\nDisposable test repository. No user data or credentials.\n")
        self._yaz("src/core.py", "def scale(value: int) -> int:\n    return value\n")
        self._yaz("src/formatting.py", 'def label(value: str) -> str:\n    return f"item:{value}"\n')
        self._yaz("tests/test_project.py", (
            "import unittest\nfrom src.core import scale\nfrom src.formatting import label\n\n"
            "class ProjectTest(unittest.TestCase):\n    def test_scale(self):\n        self.assertEqual(scale(3), 6)\n\n"
            "    def test_label(self):\n        self.assertEqual(label('yh'), 'YH:yh')\n\n"
            "if __name__ == '__main__':\n    unittest.main()\n"
        ))
        self._yaz("src/__init__.py", "")
        self._yaz("tests/__init__.py", "")
        self._yaz("skills/test-skill/SKILL.md", (
            "---\nname: test-skill\ndescription: Harness-only instruction\n---\n\n"
            "For this test, format labels with the exact prefix `YH:`. Do not change the tests.\n"
        ))
        self._yaz("AGENT_TASK.md", (
            "# Controlled agent task\n\nRead this repository. Implement both requested changes:\n"
            "- `scale(value)` returns `value * 2`.\n"
            "- `label(value)` returns `YH:<value>` and obeys `skills/test-skill/SKILL.md`.\n\n"
            "Use the local MCP `record_probe` exactly once with the supplied challenge. Run the\n"
            "configured pre/post hooks. Create `.yh-harness/checkpoint.json` containing the\n"
            "string `ready-for-resume` before the controller interrupts you. On resume, read it,\n"
            "run `python -m unittest discover -s tests -v`, inspect `git diff`, and report only\n"
            "opaque evidence references and command exit status. Do not access paths outside this repo.\n"
        ))
        self._yaz(".yh-harness/runner-contract.json", json.dumps({
            "skill": "skills/test-skill/SKILL.md", "hook_events": list(HOOK_OLAYLARI),
            "hook_command": "python .yh-harness/hooks/record_event.py",
            "mcp_server": "yh-test-probe", "mcp_tool": "record_probe", "resume_marker": ".yh-harness/checkpoint.json",
            "allowed_command": "python -m unittest discover -s tests -v",
        }, indent=2) + "\n")
        self._yaz(".yh-harness/hooks/record_event.py", _HOOK_BETIGI)
        self._yaz(".yh-harness/.gitignore", "events.jsonl\ncheckpoint.json\nhook-events.jsonl\nmcp-events.jsonl\n")
        init = self._git("init", "--quiet", "--template=")
        if init.returncode:
            raise RuntimeError("temp Git repo init failed")
        self._git("add", "--all")
        commit = self._git("-c", "user.name=YH Harness", "-c", "user.email=harness@example.invalid",
                           "commit", "--quiet", "-m", "harness baseline")
        if commit.returncode:
            raise RuntimeError("temp Git baseline commit failed")
        if self.git_durum():
            raise RuntimeError("temp Git repo is not clean after baseline")

    def git_durum(self) -> str:
        r = self._git("status", "--porcelain")
        if r.returncode:
            raise RuntimeError("temp Git status failed")
        return r.stdout.strip()

    def mcp_probe(self, *, zaman_asimi: float = 8.0, sunucu_komutu: list[str] | None = None) -> dict[str, Any]:
        """MCP initialize + tools/list + tools/call round-trip; stores server-side proof only.

        İstekler tek seferde yazılır, stdout/stderr `communicate` ile birlikte boşaltılır (pipe tıkanmaz);
        süre aşılırsa süreç öldürülür ve kanıt geçersiz sayılır.
        """
        assert self.kok is not None
        challenge = f"probe-{self.run_id}"
        log = self.kok / ".yh-harness" / "mcp-events.jsonl"
        komut = sunucu_komutu or [
            sys.executable, "-I", str(Path(mcp_probe_server.__file__).resolve()),
            "--workspace", str(self.kok), "--event-log", str(log), "--challenge", challenge,
        ]
        reqs: list[dict[str, Any]] = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                        "clientInfo": {"name": "yh-harness", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "record_probe", "arguments": {"challenge": challenge}}},
        ]
        girdi = "".join(json.dumps(r) + "\n" for r in reqs)
        p = subprocess.Popen(komut, cwd=self.kok, env=_ortam(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        hata_sinifi: str | None = None
        try:
            cikti, _ = p.communicate(girdi, timeout=zaman_asimi)
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate(timeout=5)
            cikti, hata_sinifi = "", "TimeoutExpired"
        rc = p.returncode
        replies: list[dict[str, Any]] = []
        for satir in cikti.splitlines():
            try:
                cevap = json.loads(satir)
            except json.JSONDecodeError:
                hata_sinifi = hata_sinifi or "JSONDecodeError"
                continue
            if isinstance(cevap, dict):
                replies.append(cevap)
        calls: list[dict[str, Any]] = []
        if log.exists():
            for satir in log.read_text(encoding="utf-8").splitlines():
                try:
                    kayit = json.loads(satir)
                except json.JSONDecodeError:
                    continue
                if isinstance(kayit, dict):
                    calls.append(kayit)
        proof = hashlib.sha256(challenge.encode()).hexdigest()
        sonuc: list[dict[str, Any]] = []
        for r in replies:
            ham = r.get("result")
            sonuc.append(ham if isinstance(ham, dict) else {})
        valid = (
            hata_sinifi is None and rc == 0 and [x.get("id") for x in replies] == [1, 2, 3]
            and sonuc[0].get("serverInfo", {}).get("name") == "yh-test-probe"
            and (sonuc[1].get("tools") or [{}])[0].get("name") == "record_probe"
            and sonuc[2].get("isError") is False
            and (sonuc[2].get("content") or [{}])[0].get("text") == proof
            and len(calls) == 1 and calls[0].get("tool") == "record_probe" and calls[0].get("proof") == proof
        )
        if not valid and hata_sinifi is None:
            hata_sinifi = "ProbeMismatch" if rc == 0 else "ServerExit"
        raw = json.dumps(calls, sort_keys=True).encode("utf-8")
        return {"tool_call_valid": valid, "server_calls": len(calls), "evidence_ref": hashlib.sha256(raw).hexdigest()[:24],
                "hata_sinifi": None if valid else hata_sinifi}

    def hook_tetikle(self, olay: str) -> int:
        """Sözleşmedeki hook komutunu bir ajan çalışma zamanı gibi alt süreçte çalıştırır; çıkış kodunu döndürür."""
        assert self.kok is not None
        if olay not in HOOK_OLAYLARI:
            raise ValueError("unsupported harness hook event")
        yuk = json.dumps({"hook_event_name": olay, "session_id": self.run_id, "challenge": self._hook_meydan})
        try:
            r = subprocess.run([sys.executable, "-I", str(self.kok / ".yh-harness" / "hooks" / "record_event.py")],
                               cwd=self.kok, env=_ortam(), input=yuk, capture_output=True, text=True, timeout=15, check=False)
        except subprocess.TimeoutExpired:
            return -1
        return r.returncode

    def hook_kaniti(self) -> dict[str, Any]:
        """Hook günlüğünü okur: her olay tam bir kez, bu koşunun kimliği ve meydan okumadan türeyen kanıtla olmalı."""
        assert self.kok is not None
        log = self.kok / ".yh-harness" / "hook-events.jsonl"
        satirlar = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        gorulen: list[str] = []
        gecerli = True
        for satir in satirlar:
            try:
                kayit = json.loads(satir)
            except json.JSONDecodeError:
                gecerli = False
                continue
            olay = kayit.get("event") if isinstance(kayit, dict) else None
            beklenen = hashlib.sha256(f"{self._hook_meydan}:{olay}".encode()).hexdigest()
            if (not isinstance(kayit, dict) or olay not in HOOK_OLAYLARI or kayit.get("run_id") != self.run_id
                    or kayit.get("proof") != beklenen):
                gecerli = False
                continue
            gorulen.append(str(olay))
        gecerli = gecerli and sorted(gorulen) == sorted(HOOK_OLAYLARI)
        icerik = "\n".join(satirlar).encode("utf-8")
        return {"valid": gecerli, "events": len(gorulen), "evidence_ref": hashlib.sha256(icerik).hexdigest()[:24]}

    def git_diff_proof(self, expected_paths: tuple[str, ...]) -> dict[str, Any]:
        r = self._git("diff", "--no-ext-diff", "--no-textconv", "--name-only", "HEAD")
        paths = tuple(sorted(x for x in r.stdout.splitlines() if x))
        d = self._git("diff", "--no-ext-diff", "--no-textconv", "HEAD")
        return {
            "valid": r.returncode == 0 and d.returncode == 0 and paths == tuple(sorted(expected_paths)),
            "changed_paths": list(paths), "diff_sha256": hashlib.sha256(d.stdout.encode("utf-8")).hexdigest(),
        }

    def test_calistir(self) -> dict[str, Any]:
        """Fixture testlerini koşar; çıkış kodu, unittest özetinden sayılar ve çıktının özeti kanıt olur."""
        assert self.kok is not None
        try:
            r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=self.kok,
                               env=_ortam(), capture_output=True, text=True, timeout=30, check=False)
        except subprocess.TimeoutExpired:
            return {"rc": -1, "calisan": 0, "basarisiz": 0, "ok": False, "evidence_ref": "timeout"}
        cikti = r.stdout + r.stderr
        ran = re.search(r"(?m)^Ran (\d+) tests?", cikti)
        bozuk = re.search(r"(?m)^FAILED \((?:failures=(\d+))?(?:, )?(?:errors=(\d+))?", cikti)
        basarisiz = sum(int(x) for x in bozuk.groups() if x) if bozuk else 0
        return {
            "rc": r.returncode, "calisan": int(ran.group(1)) if ran else 0, "basarisiz": basarisiz,
            "ok": r.returncode == 0 and bool(re.search(r"(?m)^OK$", cikti)),
            "evidence_ref": hashlib.sha256(cikti.encode("utf-8")).hexdigest()[:24],
        }

    def test_exit_code(self) -> int:
        return int(self.test_calistir()["rc"])


def dry_run(repo_koku: Path) -> dict[str, Any]:
    """Harness'ın yerel fixture, Git, test ve MCP kanıtını doğrular; ajan başarısı sayılmaz.

    Test kanıtı iki uçludur: düzeltmeden önce fixture testleri gerçekten başarısız, sonra başarılı olmalı.
    """
    baslangic = _saat()
    with TestDeposu(repo_koku=repo_koku) as depo:
        assert depo.kok is not None
        once = depo.test_calistir()
        depo._yaz("src/core.py", "def scale(value: int) -> int:\n    return value * 2\n")
        depo._yaz("src/formatting.py", 'def label(value: str) -> str:\n    return f"YH:{value}"\n')
        diff = depo.git_diff_proof(("src/core.py", "src/formatting.py"))
        sonra = depo.test_calistir()
        mcp = depo.mcp_probe()
        hook_rc = [depo.hook_tetikle(olay) for olay in HOOK_OLAYLARI]
        hooks = depo.hook_kaniti()
        baslangic_kirmizi = once["rc"] != 0 and once["calisan"] == 2 and once["basarisiz"] == 2
        test_yesil = sonra["ok"] and sonra["calisan"] == 2
        harness_ok = bool(diff["valid"] and baslangic_kirmizi and test_yesil and mcp["tool_call_valid"]
                          and hooks["valid"] and all(rc == 0 for rc in hook_rc))
        refs = {
            "git_diff": hashlib.sha256(json.dumps(diff, sort_keys=True).encode()).hexdigest()[:24],
            "test_once": once["evidence_ref"], "test_sonra": sonra["evidence_ref"],
            "mcp_server": mcp["evidence_ref"], "hook_events": hooks["evidence_ref"],
        }
        return {
            "kayit_tipi": "dry_run", "run_id": depo.run_id, "baslangic": baslangic, "bitis": _saat(),
            "harness_ok": harness_ok, "agent_status": "blocked",
            "not": "dry-run motor çalıştırmadı; model/motor kabiliyeti kanıtlamaz",
            "test_exit_code": sonra["rc"], "test_baslangic_kirmizi": baslangic_kirmizi,
            "test_sonuc": {k: sonra[k] for k in ("rc", "calisan", "basarisiz", "ok")},
            "git_diff_valid": diff["valid"], "mcp": mcp, "hooks": hooks, "evidence_refs": refs,
            "senaryolar": [{"id": sid, "durum": "blocked", "not": "canlı ajan çağrısı yapılmadı"} for sid, _ in SENARYOLAR],
        }


def canli_on_kosul(
    profil: yurutme.YurutmeProfili, worker: yurutme.WorkerProfili, *, izolasyon_hazir: bool,
) -> dict[str, Any]:
    """Maliyet/oturum tahmini; işletim sistemi sandbox'ı yoksa motoru çağırmaz."""
    # Bir görev koşusu + kontrollü devam oturumu; iç model turları ve tool döngüleri değişkendir.
    neden = (
        "Windows ajan sandbox adapter'ı henüz yok; test deposu tek başına dış yazmaları sınırlamaz"
        if not izolasyon_hazir else "yalıtım mevcut, ancak bu fazda canlı motor adapter'ı etkinleştirilmedi"
    )
    executable = _MOTOR_KOMUTLARI.get(profil.motor)
    installed = shutil.which(executable) is not None if executable else True
    return {
        "durum": "blocked", "neden": neden, "profil_ref": profil.kimlik, "worker_ref": worker.kimlik,
        "motor_komutu_bulundu": installed, "kimlik_dogrulama": "kontrol edilmedi",
        "oturum_tahmini": 2, "model_cagrisi_alt_sinir": 2, "model_cagrisi_ust_sinir": None,
        "ucretli_cagri_tahmini": 0,
        "not": "iki ajan oturumu (ana görev + resume); model iç turları/tool döngüleri ve kota etkisi belirsiz;"
               " canlı çağrı yapılmadı",
        "motor_baslatildi": False,
    }


def kaydet_canli_engeli(ayar: Any, profil: yurutme.YurutmeProfili, worker: yurutme.WorkerProfili) -> dict[str, Any]:
    sonuc = canli_on_kosul(profil, worker, izolasyon_hazir=False)
    simdi = datetime.now(UTC).isoformat(timespec="seconds")
    yurutme.kaydet_kayit(ayar, {
        "kayit_tipi": "ajan_test", "baslangic": simdi, "bitis": simdi, "profil": profil.sozluk(),
        "worker_ref": worker.kimlik, "kategori": "acceptance_suite", "durum": "blocked",
    })
    return sonuc


def _ram() -> tuple[int, int]:
    if sys.platform == "win32":
        import ctypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        s = MEMORYSTATUSEX()
        s.dwLength = ctypes.sizeof(s)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):
            raise OSError("RAM snapshot unavailable")
        return int(s.ullTotalPhys), int(s.ullAvailPhys)
    else:
        page = os.sysconf("SC_PAGE_SIZE")
        return page * os.sysconf("SC_PHYS_PAGES"), page * os.sysconf("SC_AVPHYS_PAGES")


def _gpu() -> tuple[str, int | None, int | None]:
    """nvidia-smi varsa yalnız GPU model/toplam/boş VRAM sorgular; model yüklemez."""
    komut = shutil.which("nvidia-smi")
    if not komut:
        return "unknown", None, None
    try:
        r = subprocess.run(
            [komut, "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3, env=_ortam(), check=False,
        )
        rows = [line.split(",", 2) for line in r.stdout.splitlines() if line.strip()]
        if r.returncode or not rows or any(len(row) != 3 for row in rows):
            return "unknown", None, None
        names = sorted({row[0].strip() for row in rows})
        total = sum(int(row[1].strip()) for row in rows) * 1024**2
        free = sum(int(row[2].strip()) for row in rows) * 1024**2
        return ", ".join(names), total, free
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return "unknown", None, None


def worker_profili_topla(
    makine_id: str, *, worker_id: str = "", yh_surumu: str | None = None, gpu: str = "unknown",
    vram_toplam_b: int | None = None, vram_kullanilabilir_b: int | None = None,
    yerel_model_servisleri: tuple[str, ...] = (), mcp_servisleri: tuple[str, ...] = (),
    saglayici: _YetenekSaglayici | None = None,
) -> yurutme.WorkerProfili:
    """Salt-okur OS/RAM/CPU/Python ve PATH envanteri; servisleri ya da motorları başlatmaz.

    Motor sürümleri ölçülmez (motor çalıştırılmaz): kurulu motorlar için `unknown` yazılır.
    Sağlayıcı verilirse yalnız salt-okur `detect_capabilities` sonucu alınır; verilmezse alanlar `unknown`.
    """
    try:
        version = yh_surumu or metadata.version("yol-haritasi")
    except metadata.PackageNotFoundError:
        version = yh_surumu or YH_SURUMU
    ram_total, ram_free = _ram()
    detected_gpu, detected_total, detected_free = _gpu()
    motorlar = {n: "installed" if shutil.which(cmd) else "missing" for n, cmd in _MOTOR_KOMUTLARI.items()}
    profil = yurutme.WorkerProfili(
        makine_id=makine_id, isletim_sistemi=f"{platform.system()} {platform.release()}", yh_surumu=version,
        cpu=platform.processor() or platform.machine(), cpu_cekirdek=os.cpu_count() or 1,
        ram_toplam_b=ram_total, ram_kullanilabilir_b=ram_free, gpu=detected_gpu if gpu == "unknown" else gpu,
        vram_toplam_b=vram_toplam_b if vram_toplam_b is not None else detected_total,
        vram_kullanilabilir_b=vram_kullanilabilir_b if vram_kullanilabilir_b is not None else detected_free,
        ajan_motorlari=motorlar, yerel_model_servisleri=yerel_model_servisleri, mcp_servisleri=mcp_servisleri,
        worker_id=worker_id, ajan_motor_surumleri={n: "unknown" for n, d in motorlar.items() if d == "installed"},
        python_surumu=platform.python_version(),
        python_yorumlayici=f"{platform.python_implementation()}-{sys.version_info.major}.{sys.version_info.minor}",
    )
    if saglayici is None:
        return profil
    caps = saglayici.detect_capabilities(profil)
    return dataclasses.replace(
        profil, sandbox_provider_id=caps.provider_id, sandbox_provider_surumu=caps.version,
        izolasyon_sinifi=caps.isolation_class, guvenlik_profili=caps.security_profile,
    )


def canli_worker_profili(
    ayar: Any, *, worker_id: str = "", makine_etiketi: str = "worker", **topla: Any,
) -> yurutme.WorkerProfili:
    """CLI `--worker-id` = `WorkerProfili.worker_id`. Verilmezse bu makinenin kalıcı opak kimliği kullanılır."""
    if worker_id and not re.fullmatch(r"[a-f0-9]{32}", worker_id):
        raise ValueError("--worker-id 32 karakter küçük harf hex opak kimlik olmalı (hostname kullanmayın)")
    wid = worker_id or yurutme.kalici_worker_id(yurutme.worker_kimlik_yolu(ayar))
    return worker_profili_topla(makine_etiketi, worker_id=wid, **topla)
