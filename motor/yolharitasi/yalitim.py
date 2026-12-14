"""İşçi yalıtımı (P37): işçi süreci (claude / opencode) sınırla başlar. Karar notu: `docs/karar-P37-isci-yalitimi.md`.

Windows (seçilen yol; yönetici izni, yeni kullanıcı ya da Windows özelliği gerekmez):

- Dosya: işçi bütünlük düzeyi Düşük (`S-1-16-4096`) bir ara süreçten başlar; Windows, Düşük düzeyli sürecin Orta düzeydeki
  her yere (depo kökü, ana dal, kullanıcı klasörleri, `%TEMP%`) yazmasını kendisi engeller. Yazılabilir yalnız Düşük
  etiketlenen klasörlerdir: işin kendi iş ağacı ve bu koşuya açılan geçici klasör (`icacls /setintegritylevel (OI)(CI)L`,
  yalnız bu iki klasörün izni; sistem ayarı değil).
- Sınır: ara süreç bir Job Object'e başlamadan (askıda) bağlanır: bellek (`JobMemoryLimit`), süreç sayısı
  (`ActiveProcessLimit`), iş kapanınca bütün ağaç ölür (`KILL_ON_JOB_CLOSE`). Süre aşılınca `TerminateJobObject` bütün
  süreç ağacını (torunlar dahil) kapatır.
- Ağ: uygulanmıyor. İzinli adres listesi (`[kos.yalitim] ag`) yalnız bildirilir; zorlamak Windows Güvenlik Duvarı kuralı ya
  da WFP ister (yönetici). `yalitim_durumu()` bunu `ag: False` ile söyler.

Başka sistem ya da Windows düzeneği kurulamazsa: `BekciArka` — süre sınırı (süreç grubu / ağaç öldürme) ve korunan
yerlerde değişiklik görülünce işi durduran bekçi (yazmayı önlemez, işi durdurur). Gerçek yalıtım sayılmaz:
`yalitim_var()` False döner.

Ayar: `[kos.yalitim] acik = true`, `bellek_mb` (4096), `surec` (64), `ag = ["127.0.0.1:20128", …]`, `yazilabilir_ek = […]`
(işçinin kendi ayar / önbellek klasörü; Düşük etiketlenir). Açıkken işçi yalnız bir
iş ağacında (`ayar.is_agaci`) başlar; iş ağacı yoksa başlamaz (depo kökü yazılabilir olurdu).
"""

from __future__ import annotations

import contextlib
import ctypes
import functools
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .hata import YhHata

DUSUK_SID = "S-1-16-4096"
ETIKET = "(OI)(CI)L"
BELLEK_MB, SUREC = 4096, 64
YOKSAY = frozenset({".git", "_durum", ".yh-is", "__pycache__", ".mypy_cache", ".ruff_cache"})
CREATE_SUSPENDED = 0x4
CIKIS_YALITIM = 125


@dataclass(frozen=True)
class Sinirlar:
    sure_sn: float
    bellek_mb: int | None = BELLEK_MB
    surec: int | None = SUREC
    yazilabilir: tuple[Path, ...] = ()
    korunan: tuple[Path, ...] = ()
    ag: tuple[str, ...] = ()


def _tablo(ayar: Any) -> dict[str, Any]:
    kos = ayar.ham.get("kos", {}) if ayar is not None else {}
    t = kos.get("yalitim", {}) if isinstance(kos, dict) else {}
    return t if isinstance(t, dict) else {}


def acik(ayar: Any) -> bool:
    return _tablo(ayar).get("acik") is True


def sinirlar(ayar: Any, is_agaci: Path, gecici: Path, sure_sn: float) -> Sinirlar:
    t = _tablo(ayar)

    def sayi(ad: str, varsayilan: int) -> int | None:
        v = t.get(ad, varsayilan)
        return v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else None

    ag = t.get("ag", [])
    ek = t.get("yazilabilir_ek", [])  # işçinin kendi ayar / önbellek klasörü (ör. ~/.claude); kişi bilerek yazar
    ekler = tuple(Path(str(x)).expanduser() for x in ek if str(x).strip()) if isinstance(ek, list) else ()
    return Sinirlar(
        sure_sn=float(sure_sn),
        bellek_mb=sayi("bellek_mb", BELLEK_MB),
        surec=sayi("surec", SUREC),
        yazilabilir=(is_agaci, gecici, *ekler),
        korunan=(ayar.kok,),
        ag=tuple(str(x) for x in ag) if isinstance(ag, list) else (),
    )


# --- işçi kulpu ------------------------------------------------------------------------------------------------------------


@dataclass
class Isci:
    surec: subprocess.Popen[str]
    _sonlandir: Callable[[], None]
    _kapat: Callable[[], None] = lambda: None
    neden: str = ""
    _kilit: threading.Lock = field(default_factory=threading.Lock)

    def sonlandir(self, neden: str) -> None:
        """Bütün süreç ağacını kapatır; ilk neden kalır."""
        with self._kilit:
            if not self.neden:
                self.neden = neden
        with contextlib.suppress(OSError):
            self._sonlandir()

    def kapat(self) -> None:
        with contextlib.suppress(OSError):
            self._kapat()


# --- Windows: Job Object + Düşük bütünlük düzeyi ------------------------------------------------------------------------------


DWORD, HANDLE = ctypes.c_uint32, ctypes.c_void_p


class _Temel(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", DWORD),
                ("SchedulingClass", DWORD)]


class _Gc(ctypes.Structure):
    _fields_ = [(ad, ctypes.c_ulonglong) for ad in ("a", "b", "c", "d", "e", "f")]


class _Genis(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    _fields_ = [("Basic", _Temel), ("Io", _Gc), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]


class _Sa(ctypes.Structure):  # SID_AND_ATTRIBUTES (TOKEN_MANDATORY_LABEL)
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", DWORD)]


def _win() -> tuple[Any, Any, Any]:
    """(kernel32, ntdll, advapi32); yalnız Windows'ta çağrılır."""
    dll = getattr(ctypes, "WinDLL")  # noqa: B009  Windows dışında yok; mypy her sistemde geçsin
    k32, nt, a32 = dll("kernel32", use_last_error=True), dll("ntdll"), dll("advapi32", use_last_error=True)
    k32.CreateJobObjectW.restype = HANDLE
    k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
    k32.SetInformationJobObject.argtypes = [HANDLE, ctypes.c_int, ctypes.c_void_p, DWORD]
    k32.AssignProcessToJobObject.argtypes = [HANDLE, HANDLE]
    k32.TerminateJobObject.argtypes = [HANDLE, ctypes.c_uint]
    k32.CloseHandle.argtypes = [HANDLE]
    k32.GetCurrentProcess.restype = HANDLE
    nt.NtResumeProcess.argtypes = [HANDLE]
    a32.OpenProcessToken.argtypes = [HANDLE, DWORD, ctypes.POINTER(HANDLE)]
    a32.ConvertStringSidToSidW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p)]
    a32.SetTokenInformation.argtypes = [HANDLE, ctypes.c_int, ctypes.c_void_p, DWORD]
    a32.GetLengthSid.argtypes = [ctypes.c_void_p]
    return k32, nt, a32


def _hata() -> int:
    return int(getattr(ctypes, "get_last_error")())  # noqa: B009


def _is_nesnesi(s: Sinirlar) -> int:
    """Sınırlı Job Object kulpu; kurulamazsa `YhHata`."""
    k32, _, _ = _win()
    is_ = k32.CreateJobObjectW(None, None)
    if not is_:
        raise YhHata(f"yalıtım: Job Object açılamadı (hata {_hata()})")
    g = _Genis()
    g.Basic.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
    if s.surec:
        g.Basic.LimitFlags |= 0x8  # ACTIVE_PROCESS
        g.Basic.ActiveProcessLimit = s.surec
    if s.bellek_mb:
        g.Basic.LimitFlags |= 0x200  # JOB_MEMORY
        g.JobMemoryLimit = s.bellek_mb * 1024 * 1024
    if not k32.SetInformationJobObject(is_, 9, ctypes.byref(g), ctypes.sizeof(g)):
        hata = _hata()
        k32.CloseHandle(is_)
        raise YhHata(f"yalıtım: Job Object sınırı konamadı (hata {hata})")
    return int(is_)


def dusuk_etiketle(klasor: Path) -> None:
    """Klasörü (ve altını) Düşük bütünlük düzeyiyle etiketler: Düşük düzeyli işçi yalnız buraya yazabilir."""
    r = subprocess.run(["icacls", str(klasor), "/setintegritylevel", ETIKET], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", check=False)
    if r.returncode != 0:
        raise YhHata(f"yalıtım: {klasor} Düşük etiketlenemedi: {(r.stderr or r.stdout).strip()[:200]}")


def kendini_dusur() -> None:
    """Bu sürecin bütünlük düzeyini Düşük'e indirir (geri alınamaz; çocuklar da Düşük başlar)."""
    k32, _, a32 = _win()
    jeton, sid = HANDLE(), ctypes.c_void_p()
    if not a32.OpenProcessToken(k32.GetCurrentProcess(), 0x0080 | 0x0008, ctypes.byref(jeton)):
        raise OSError(_hata(), "OpenProcessToken")
    if not a32.ConvertStringSidToSidW(DUSUK_SID, ctypes.byref(sid)):
        raise OSError(_hata(), "ConvertStringSidToSid")
    etiket = _Sa(sid, 0x20)  # SE_GROUP_INTEGRITY
    if not a32.SetTokenInformation(jeton, 25, ctypes.byref(etiket), ctypes.sizeof(etiket) + a32.GetLengthSid(sid)):
        raise OSError(_hata(), "SetTokenInformation(TokenIntegrityLevel)")
    k32.CloseHandle(jeton)


class WindowsArka:
    ad = "windows"

    def baslat(self, komut: list[str], s: Sinirlar, ortam: dict[str, str], **popen: Any) -> Isci:
        k32, nt, _ = _win()
        for d in s.yazilabilir:
            d.mkdir(parents=True, exist_ok=True)
            dusuk_etiketle(d)
        motor = str(Path(__file__).resolve().parents[1])
        ortam = {**ortam, "PYTHONPATH": os.pathsep.join(filter(None, [motor, ortam.get("PYTHONPATH", "")])),
                 "PYTHONDONTWRITEBYTECODE": "1", "YH_YALITIM": "1"}
        if len(s.yazilabilir) > 1:
            ortam["TEMP"] = ortam["TMP"] = str(s.yazilabilir[1])
        is_ = _is_nesnesi(s)
        ara = [sys.executable, "-m", "yolharitasi.yalitim", "dusuk", "--", *komut]
        bayrak = int(popen.pop("creationflags", 0)) | CREATE_SUSPENDED
        try:
            p: subprocess.Popen[str] = subprocess.Popen(ara, env=ortam, creationflags=bayrak, **popen)  # noqa: S603
        except OSError:
            k32.CloseHandle(is_)
            raise
        tutamac = int(p._handle)  # type: ignore[attr-defined]  # Windows Popen süreç kulpu
        if not k32.AssignProcessToJobObject(is_, tutamac):
            p.kill()
            k32.CloseHandle(is_)
            raise YhHata("yalıtım: işçi Job Object'e bağlanamadı")
        nt.NtResumeProcess(tutamac)
        return Isci(p, lambda: k32.TerminateJobObject(is_, CIKIS_YALITIM), lambda: k32.CloseHandle(is_))


# --- yedek: bekçi (her sistemde; gerçek yalıtım değil) -------------------------------------------------------------------------


def _altinda(yol: Path, koklar: Iterable[Path]) -> bool:
    return any(yol == k or k in yol.parents for k in koklar)


def anlik(korunan: Iterable[Path], haric: Iterable[Path], sinir: int = 20000) -> dict[str, tuple[int, int]]:
    """Korunan köklerin dosya → (boyut, mtime_ns) görüntüsü; yazılabilir yollar ve `YOKSAY` adları dışarıda."""
    haric_c = [h.resolve() for h in haric]
    sonuc: dict[str, tuple[int, int]] = {}
    for kok in korunan:
        for d, dizinler, dosyalar in os.walk(kok):
            dp = Path(d).resolve()
            dizinler[:] = [x for x in dizinler if x not in YOKSAY and not _altinda((dp / x).resolve(), haric_c)]
            for f in dosyalar:
                with contextlib.suppress(OSError):
                    st = (dp / f).stat()
                    sonuc[str(dp / f)] = (st.st_size, st.st_mtime_ns)
                if len(sonuc) >= sinir:
                    return sonuc
    return sonuc


def fark(once: dict[str, tuple[int, int]], sonra: dict[str, tuple[int, int]]) -> list[str]:
    return sorted(k for k in once.keys() | sonra.keys() if once.get(k) != sonra.get(k))


class BekciArka:
    """Süre sınırı ve korunan yerlerde değişiklik görünce işi durduran bekçi. `denetle` verilirse (test / sahte bekçi) o
    kullanılır: dönen boş değilse iş durur. Yalnız işçinin tek yazarı olduğu yerde güvenilir (yazmayı önlemez)."""

    ad = "bekci"

    def __init__(self, aralik: float = 1.0, denetle: Callable[[], list[str]] | None = None) -> None:
        self.aralik = aralik
        self.denetle = denetle

    def baslat(self, komut: list[str], s: Sinirlar, ortam: dict[str, str], **popen: Any) -> Isci:
        for d in s.yazilabilir:
            d.mkdir(parents=True, exist_ok=True)
        if len(s.yazilabilir) > 1:
            ortam = {**ortam, "TEMP": str(s.yazilabilir[1]), "TMP": str(s.yazilabilir[1]), "TMPDIR": str(s.yazilabilir[1])}
        if os.name == "nt":
            popen["creationflags"] = int(popen.get("creationflags", 0)) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)
        else:
            popen["start_new_session"] = True
        denetle = self.denetle
        if denetle is None:
            once = anlik(s.korunan, s.yazilabilir)

            def denetle() -> list[str]:
                return fark(once, anlik(s.korunan, s.yazilabilir))

        p: subprocess.Popen[str] = subprocess.Popen(komut, env=ortam, **popen)  # noqa: S603

        def oldur() -> None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, check=False)
            else:
                import signal

                with contextlib.suppress(ProcessLookupError):  # Windows'ta yok: getattr (mypy her sistemde)
                    getattr(os, "killpg")(p.pid, getattr(signal, "SIGKILL", 9))  # noqa: B009
            with contextlib.suppress(OSError):
                p.kill()

        isci = Isci(p, oldur)
        dur = threading.Event()

        def nobet() -> None:
            while not dur.wait(self.aralik) and p.poll() is None:
                if degisen := denetle():
                    ek = f" (+{len(degisen) - 1})" if len(degisen) > 1 else ""
                    isci.sonlandir(f"iş ağacı dışına yazdı: {degisen[0]}{ek}")
                    return

        threading.Thread(target=nobet, daemon=True).start()
        isci._kapat = dur.set
        return isci


# --- seçim, durum, başlatma ------------------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=1)
def _windows_sinamasi() -> tuple[bool, str]:
    """Bu makinede Windows düzeneği gerçekten çalışıyor mu: Job Object içinde Düşük düzeyli ara süreç etiketli klasöre
    yazabiliyor, etiketsiz klasöre yazamıyor."""
    if os.name != "nt":
        return False, "Windows değil"
    with tempfile.TemporaryDirectory(prefix="yh-yalitim-sina-") as g:
        acik_d, kapali_d = Path(g) / "acik", Path(g) / "kapali"
        kapali_d.mkdir()
        kod = ("import sys,pathlib\n"
               "pathlib.Path(sys.argv[1],'a.txt').write_text('x')\n"
               "try:\n pathlib.Path(sys.argv[2],'b.txt').write_text('x')\n print('SIZDI')\n"
               "except OSError:\n print('ENGEL')\n")
        try:
            isci = WindowsArka().baslat([sys.executable, "-c", kod, str(acik_d), str(kapali_d)],
                                        Sinirlar(60, yazilabilir=(acik_d,)), dict(os.environ),
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            cikti, _ = isci.surec.communicate(timeout=60)
            isci.kapat()
        except (OSError, YhHata, subprocess.SubprocessError) as e:
            return False, f"düzenek kurulamadı: {type(e).__name__}: {e}"[:200]
        if (acik_d / "a.txt").is_file() and not (kapali_d / "b.txt").exists() and "ENGEL" in cikti:
            return True, "Job Object + Düşük bütünlük düzeyi çalışıyor"
        return False, f"sınama tutmadı: {cikti.strip()[:160]}"


def arka(zorla_bekci: bool = False) -> WindowsArka | BekciArka:
    if not zorla_bekci and _windows_sinamasi()[0]:
        return WindowsArka()
    return BekciArka()


def yalitim_durumu(ayar: Any = None) -> dict[str, Any]:
    ok, neden = _windows_sinamasi()
    return {
        "acik": acik(ayar) if ayar is not None else None,
        "dosya": ok, "sinir": ok, "ag": False,
        "neden": neden,
        "ag_neden": "ağ sınırı uygulanmıyor: Windows Güvenlik Duvarı kuralı ya da WFP gerekir (yönetici)",
        "arka": "windows" if ok else "bekci",
    }


def yalitim_var(ayar: Any = None) -> bool:
    """P04 için: yalıtım gerçekten kurulu mu. Bu makinede Windows düzeneği (Job Object + Düşük bütünlük düzeyi; dosya yazma
    ve süre / bellek / süreç sınırı) sınamadan geçmeli; `ayar` verilirse `[kos.yalitim] acik = true` da şart. Bekçi yedeği
    ve uygulanmayan ağ sınırı True yaptırmaz."""
    if ayar is not None and not acik(ayar):
        return False
    return _windows_sinamasi()[0]


def baslat(
    ayar: Any, komut: list[str], sure_sn: float, ortam: dict[str, str], arka_: WindowsArka | BekciArka | None = None,
    **popen: Any,
) -> tuple[Isci, Path]:
    """İşçiyi yalıtılmış başlatır; (kulp, geçici klasör) döner. İş ağacı yoksa `YhHata` (depo kökü yazılabilir olurdu)."""
    if getattr(ayar, "is_agaci", None) is None:
        raise YhHata("yalıtım açık ama iş ağacı yok: işçi depo kökünde yazılabilir olurdu ([kos] paralel ile iş ağacında koş)")
    gecici = Path(tempfile.mkdtemp(prefix="yh-isci-"))
    s = sinirlar(ayar, Path(ayar.kod_kok), gecici, sure_sn)
    try:
        isci = (arka_ or arka()).baslat(komut, s, ortam, **popen)
    except BaseException:
        shutil.rmtree(gecici, ignore_errors=True)
        raise
    return isci, gecici


def main(argv: list[str] | None = None) -> int:
    """Ara süreç: `python -m yolharitasi.yalitim dusuk -- <komut …>`: kendini Düşük'e indirir, komutu girdi / çıktıyı devrederek
    koşar, çıkış kodunu döner. Düşürülemezse komut ÇALIŞMAZ (yalıtımsız işçi başlamasın)."""
    for akis in (sys.stdout, sys.stderr):  # cp1252 konsolda Türkçe ileti düşmesin (öbür girişlerle aynı)
        reconfigure = getattr(akis, "reconfigure", None)
        if reconfigure is not None:
            with contextlib.suppress(ValueError, OSError):
                reconfigure(encoding="utf-8")
    arg = list(sys.argv[1:] if argv is None else argv)
    if len(arg) < 3 or arg[0] != "dusuk" or arg[1] != "--":
        print("kullanım: python -m yolharitasi.yalitim dusuk -- <komut …>", file=sys.stderr)
        return 2
    try:
        kendini_dusur()
    except OSError as e:
        print(f"yalıtım: bütünlük düzeyi düşürülemedi ({e}); işçi başlatılmadı", file=sys.stderr)
        return CIKIS_YALITIM
    try:
        return subprocess.call(arg[2:])  # noqa: S603  girdi / çıktı devralınır
    except OSError as e:
        print(f"yalıtım: işçi başlatılamadı: {e}", file=sys.stderr)
        return 127


if __name__ == "__main__":
    raise SystemExit(main())

