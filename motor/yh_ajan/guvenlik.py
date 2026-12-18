"""Güvenli süreç çalıştırıcı, gizli bilgi taraması ve kurulu CLI otomatik bulucu.

Varez'in `scrubbed_env` / gizli değer korumasını ve YH'nin canlı akış + süreç ağacı
sonlandırma kurallarını tek modülde birleştirir (yalnız Python stdlib).
"""

from __future__ import annotations

import contextlib
import ctypes
import fnmatch
import hashlib
import os
import re
import shlex
import shutil
import signal
import subprocess
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

# İstemlere ve günlüklere sızmaması gereken gizli kalıplar (Varez + YH birleşik)
HASSAS_KALIPLAR: tuple[re.Pattern[str], ...] = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)(?:authorization\s*[:=]\s*bearer\s+\S{12,})"),
)

GIZLI_ORTAM_ADI = re.compile(
    r"(?i)(?:^|_)(?:API_KEY|SECRET|TOKEN|PASSWORD|PASSWD|PWD|PRIVATE_KEY|CREDENTIAL|AUTH_KEY)(?:$|_)"
)

VARSAYILAN_ORTAM_IZIN: tuple[str, ...] = (
    "PATH",
    "PATHEXT",
    "SYSTEMROOT",
    "SystemDrive",
    "WINDIR",
    "COMSPEC",
    "TEMP",
    "TMP",
    "USERPROFILE",
    "HOME",
    "HOMEDRIVE",
    "HOMEPATH",
    "LOCALAPPDATA",
    "APPDATA",
    "PROGRAMFILES",
    "PROGRAMFILES(X86)",
    "PROGRAMDATA",
    "PYTHONUTF8",
    "PYTHONIOENCODING",
    "NO_COLOR",
    "CLAUDE_CONFIG_DIR",
    "CLAUDE_CODE_SESSION_ID",
    "CODEX_HOME",
    "GEMINI_CONFIG_DIR",
    "OPENCODE_CONFIG",
    "OPENCODE_CONFIG_DIR",
    "OMNIROUTE_API_KEY",
    "YH_KOK",
    "YH_EV",
    "YH_KOS_SURUCU",
    "YH_OTOMATIK",
)


def gizli_icerir_mi(metin: str) -> bool:
    """Metinde gizli anahtar / token / özel anahtar kalıbı varsa True."""
    return any(p.search(metin) for p in HASSAS_KALIPLAR)


def temiz_ortam(
    ek: Mapping[str, str] | None = None,
    *,
    izinli: Sequence[str] = VARSAYILAN_ORTAM_IZIN,
    kaynak: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """İzinli değişkenleri geçirir; gizli ad kalıbına uyan istenmeyen ortam değişkenlerini sızdırmaz."""
    src = os.environ if kaynak is None else kaynak
    izin_set = {k.upper() for k in izinli}
    out: dict[str, str] = {}
    for k, v in src.items():
        if k.upper() in izin_set:
            out[k] = v
    out.setdefault("PYTHONIOENCODING", "utf-8")
    out.setdefault("NO_COLOR", "1")
    if ek:
        for k, v in ek.items():
            if v is None:
                out.pop(k, None)
            else:
                out[k] = str(v)
    return out


def komut_ayir(metin: str) -> list[str]:
    """Komut satırı dizgesini güvenli argüman listesine ayırır."""
    return [p.strip('"') for p in shlex.split(metin, posix=os.name != "nt") if p.strip('"')]


def _ilk_mevcut(adaylar: Sequence[Path]) -> str:
    for p in adaylar:
        try:
            if p.is_file():
                return str(p)
        except OSError:
            continue
    return ""


def arac_yolu_bul(motor: str, ozel_komut: str = "", *, ev: Path | None = None) -> tuple[list[str], str]:
    """Motor için çalıştırılabilir komut parçalarını ve alt türünü döndürür.

    PATH dışında bilinen kurulum yerlerini de (VS Code Codex uzantısı, `~/.gemini/bin/agy.exe`,
    `~/.opencode/bin/opencode.exe`, `~/.local/bin/claude.exe`) otomatik bulur.
    """
    if ozel_komut.strip():
        parca = komut_ayir(ozel_komut.strip())
        if parca:
            if len(parca) == 1 and (bul := shutil.which(parca[0])):
                parca[0] = bul
            alt = "agy" if Path(parca[0]).stem.lower() == "agy" else motor
            return parca, alt

    home = ev or Path.home()
    ad = motor.strip().lower()

    if ad == "claude":
        if bul := shutil.which("claude"):
            return [bul], "claude"
        if yol := _ilk_mevcut([home / ".local" / "bin" / "claude.exe", home / ".local" / "bin" / "claude"]):
            return [yol], "claude"
        return [], "claude"

    if ad == "gemini":
        # Öncelik: en güncel ~/.gemini/bin/agy.exe, sonra PATH agy, sonra resmi `gemini` CLI
        if yol := _ilk_mevcut([home / ".gemini" / "bin" / "agy.exe", home / ".gemini" / "bin" / "agy"]):
            return [yol], "agy"
        if bul := shutil.which("agy"):
            return [bul], "agy"
        if bul := shutil.which("gemini"):
            return [bul], "gemini"
        appdata = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
        if yol := _ilk_mevcut([appdata / "npm" / "gemini.cmd", appdata / "npm" / "gemini"]):
            return [yol], "gemini"
        return [], "gemini"

    if ad == "codex":
        if bul := shutil.which("codex"):
            return [bul], "codex"
        appdata = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
        if yol := _ilk_mevcut([appdata / "npm" / "codex.cmd", appdata / "npm" / "codex"]):
            return [yol], "codex"
        # VS Code Codex eklentisinin gömülü resmi ikili dosyası (en yeni sürüm önde)
        ekl_koku = home / ".vscode" / "extensions"
        adaylar: list[Path] = []
        with contextlib.suppress(OSError):
            if ekl_koku.is_dir():
                for d in sorted(ekl_koku.glob("openai.chatgpt-*"), reverse=True):
                    adaylar.append(d / "bin" / "windows-x86_64" / "codex.exe")
                    adaylar.append(d / "bin" / "codex")
        if yol := _ilk_mevcut(adaylar):
            return [yol], "codex"
        return [], "codex"

    if ad == "opencode":
        if bul := shutil.which("opencode"):
            return [bul], "opencode"
        appdata = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
        if yol := _ilk_mevcut(
            [
                home / ".opencode" / "bin" / "opencode.exe",
                home / ".opencode" / "bin" / "opencode",
                home / ".local" / "bin" / "opencode.exe",
                appdata / "npm" / "opencode.cmd",
            ]
        ):
            return [yol], "opencode"
        return [], "opencode"

    return [], ad


def surec_agaci_sonlandir(p: subprocess.Popen[str]) -> None:
    """Süreç ve alt süreçlerini temizce sonlandırır (Windows taskkill / POSIX süreç grubu)."""
    if p.poll() is not None:
        return
    if os.name == "nt":
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            subprocess.run(
                ["taskkill", "/PID", str(p.pid), "/T", "/F"],
                capture_output=True,
                timeout=10,
                check=False,
            )
    else:
        with contextlib.suppress(OSError):
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
    with contextlib.suppress(OSError):
        p.kill()


def _windows_job_ekle(pid: int) -> int | None:
    """Mümkünse Windows Job Object (KILL_ON_JOB_CLOSE) açar; başarısızsa None."""
    if os.name != "nt":
        return None
    try:
        k32 = ctypes.windll.kernel32
        job = k32.CreateJobObjectW(None, None)
        if not job:
            return None

        class _Basic(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", ctypes.c_uint32),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32),
            ]

        class _IO(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in ("r", "w", "o", "rt", "wt", "ot")]

        class _Ext(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", _Basic),
                ("IoInfo", _IO),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        info = _Ext()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        proc_h = k32.OpenProcess(0x0100 | 0x0400 | 0x0001, False, pid)
        if not proc_h:
            k32.CloseHandle(job)
            return None
        try:
            if not k32.AssignProcessToJobObject(job, proc_h):
                k32.CloseHandle(job)
                return None
        finally:
            k32.CloseHandle(proc_h)
        return int(job)
    except Exception:  # noqa: BLE001 — mevcut bir Job içindeyse sessiz yedek
        return None


def _windows_job_kapat(job: int | None) -> None:
    if job and os.name == "nt":
        with contextlib.suppress(Exception):
            ctypes.windll.kernel32.CloseHandle(job)


def guvenli_calistir(
    komut: Sequence[str],
    *,
    cwd: Path,
    env: Mapping[str, str],
    stdin_metin: str | None = None,
    zaman_asimi_sn: float = 3600.0,
    bosta_asimi_sn: float = 0.0,
    satir_cb: Callable[[str], None] | None = None,
    pid_cb: Callable[[int], None] | None = None,
    iptal_olayi: threading.Event | None = None,
    surec_baslatici: Callable[..., subprocess.Popen[str]] | None = None,
) -> tuple[int, str, str]:
    """Kabuksuz güvenli alt süreç çalıştırır. Dönüş: `(cikis_kodu, ham_cikti, kesme_nedeni)`.

    `kesme_nedeni`: `""` (normal bitiş) | `"zaman_asimi"` | `"bosta_asimi"` | `"iptal"`.
    """
    popen_kw: dict[str, Any] = {
        "stdin": subprocess.PIPE,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "cwd": str(cwd),
        "env": dict(env),
    }
    if os.name != "nt":
        popen_kw["start_new_session"] = True
    baslat = surec_baslatici or subprocess.Popen
    p = baslat(list(komut), **popen_kw)
    job = _windows_job_ekle(p.pid) if surec_baslatici is None else None
    if pid_cb is not None:
        with contextlib.suppress(Exception):
            pid_cb(p.pid)

    kesme = {"neden": ""}
    son_etkinlik = [time.monotonic()]
    bitti = threading.Event()

    def kes(neden: str) -> None:
        if not kesme["neden"]:
            kesme["neden"] = neden
        surec_agaci_sonlandir(p)

    def girdi_yaz() -> None:
        with contextlib.suppress(OSError, ValueError):
            if p.stdin is not None:
                if stdin_metin is not None:
                    p.stdin.write(stdin_metin)
                p.stdin.close()

    def bekci() -> None:
        bas = time.monotonic()
        while not bitti.wait(0.25):
            simdi = time.monotonic()
            if iptal_olayi is not None and iptal_olayi.is_set():
                kes("iptal")
                return
            if zaman_asimi_sn > 0 and simdi - bas >= zaman_asimi_sn:
                kes("zaman_asimi")
                return
            if bosta_asimi_sn > 0 and simdi - son_etkinlik[0] >= bosta_asimi_sn:
                kes("bosta_asimi")
                return

    threading.Thread(target=girdi_yaz, daemon=True).start()
    threading.Thread(target=bekci, daemon=True).start()

    satirlar: list[str] = []
    try:
        assert p.stdout is not None
        for satir in p.stdout:
            son_etkinlik[0] = time.monotonic()
            satirlar.append(satir)
            if satir_cb is not None:
                with contextlib.suppress(Exception):
                    satir_cb(satir)
        p.stdout.close()
        rc = p.wait()
    finally:
        bitti.set()
        _windows_job_kapat(job)

    if kesme["neden"] == "zaman_asimi":
        return 124, "".join(satirlar), "zaman_asimi"
    if kesme["neden"] == "bosta_asimi":
        return 124, "".join(satirlar), "bosta_asimi"
    if kesme["neden"] == "iptal":
        return 130, "".join(satirlar), "iptal"
    return int(rc), "".join(satirlar), ""


def _yasak_eslesir_mi(goreli_posix: str, desenler: Sequence[str]) -> bool:
    for d in desenler:
        temiz = d.replace("\\", "/").strip()
        if not temiz:
            continue
        if fnmatch.fnmatch(goreli_posix, temiz) or fnmatch.fnmatch(Path(goreli_posix).name, temiz):
            return True
        if temiz.endswith("/**") and (goreli_posix == temiz[:-3] or goreli_posix.startswith(temiz[:-2])):
            return True
    return False


class YasakYolBekcisi:
    """Sağlayıcıdan bağımsız yazma koruması: Codex/Gemini/OpenCode dahil yasak yollara dokunmayı yakalar ve geri alır."""

    def __init__(self, kok: Path, yasak_yollar: Sequence[str], *, azami_dosya_bayt: int = 2_000_000) -> None:
        self.kok = Path(kok).resolve()
        self.desenler = tuple(d.strip() for d in yasak_yollar if d and d.strip())
        self.azami_dosya_bayt = azami_dosya_bayt
        self._anlik: dict[str, tuple[str, bytes | None]] = {}  # rel_posix -> (sha256, icerik | None)

    def _tara(self) -> dict[str, Path]:
        bulunan: dict[str, Path] = {}
        if not self.desenler or not self.kok.is_dir():
            return bulunan
        for dirpath, dirnames, filenames in os.walk(self.kok):
            dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules", "__pycache__", ".venv", ".mypy_cache")]
            for fn in filenames:
                p = Path(dirpath) / fn
                try:
                    rel = p.relative_to(self.kok).as_posix()
                except ValueError:
                    continue
                if _yasak_eslesir_mi(rel, self.desenler):
                    bulunan[rel] = p
        return bulunan

    def anlik_al(self) -> None:
        self._anlik.clear()
        for rel, p in self._tara().items():
            try:
                ham = p.read_bytes()
            except OSError:
                continue
            ozet = hashlib.sha256(ham).hexdigest()
            self._anlik[rel] = (ozet, ham if len(ham) <= self.azami_dosya_bayt else None)

    def denetle_ve_geri_al(self) -> list[str]:
        """Değiştirilen, silinen veya yeni oluşturulan yasak yolları geri alır ve ihlal listesini döner."""
        if not self.desenler:
            return []
        sonra = self._tara()
        ihlaller: list[str] = []

        # 1) Yeni oluşturulan yasak dosyalar -> sil
        for rel, p in sorted(sonra.items()):
            if rel not in self._anlik:
                ihlaller.append(rel)
                with contextlib.suppress(OSError):
                    p.unlink()

        # 2) Değiştirilen veya silinen yasak dosyalar -> geri yükle
        for rel, (eski_sha, eski_bayt) in sorted(self._anlik.items()):
            p = self.kok / rel
            degisti = False
            if not p.is_file():
                degisti = True
            else:
                try:
                    yeni_sha = hashlib.sha256(p.read_bytes()).hexdigest()
                    degisti = yeni_sha != eski_sha
                except OSError:
                    degisti = True
            if degisti:
                ihlaller.append(rel)
                if eski_bayt is not None:
                    with contextlib.suppress(OSError):
                        p.parent.mkdir(parents=True, exist_ok=True)
                        p.write_bytes(eski_bayt)
        return ihlaller
