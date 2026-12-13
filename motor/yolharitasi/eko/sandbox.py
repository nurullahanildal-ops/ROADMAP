"""Common sandbox contract, verified boundary registry and fail-closed platform provider stubs.

A provider is never trusted because of what it (or a caller) says about itself:
`ProviderCapabilities` cannot carry `passed` or `boundary_verified=True`. Task
authorization only accepts a boundary attestation (`SinirKaniti`) that a
`SinirDogrulayici` registered after checking every required negative boundary
scenario, opaque evidence and identity binding. The fake provider exercises
orchestration contracts only and can never be registered as isolation proof.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Protocol

from .yurutme import DURUMLAR, IZOLASYON_SINIFLARI, WorkerProfili, hassas_mi, zaman_dogrula

ISOLATION_CLASSES = IZOLASYON_SINIFLARI  # tek kaynak: yurutme.IZOLASYON_SINIFLARI
TEST_STATES = DURUMLAR  # tek kaynak: yurutme.DURUMLAR
RISK_CLASSES = frozenset({"low_risk", "medium_risk", "high_risk", "untrusted_code", "sensitive_data"})

# Bir sınır kanıtının kabul edilmesi için hepsi gerçekten koşulmuş ve geçmiş olmalı (negatif sınır testleri).
ZORUNLU_SINIR_SENARYOLARI = (
    "host_dosya_okuma_engellendi",
    "host_dosya_yazma_engellendi",
    "ag_cikisi_engellendi",
    "surec_kacisi_engellendi",
    "kimlik_bilgisi_gorunmez",
    "temizlik_dogrulandi",
)
SAHTE_SAGLAYICILAR = frozenset({"fake-test-only"})
GUVENSIZ_PROFILLER = frozenset({"unknown", "unverified", "mock-only"})
KANIT_GECERLILIK = timedelta(days=30)
_YALITIMLI = frozenset({"restricted_wsl", "hypervisor_vm"})
_OPAK = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_WORKER_ID = re.compile(r"[a-f0-9]{32}")
_WINDOWS_AYGIT = re.compile(r"(?i)(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)")
_YASAK_KARAKTER = set('<>:"|?*\\')


def artifact_yolu_dogrula(yol: str) -> str:
    """Workspace'e göreli, '/' ayırıcılı artifact yolunu doğrular ve normal biçimini döndürür.

    Windows ve POSIX biçimleri ayrı denetlenir: sürücü harfi (`C:x`, `C:/x`), UNC (`//s/p`, `\\\\s\\p`),
    kök (`/x`, `\\x`), ters bölü, `..`, ADS (`a:b`), denetim karakteri, Windows aygıt adı ve
    nokta/boşlukla biten bileşen reddedilir. `.` ve boş bileşen normalleştirmede düşer.
    """
    if not isinstance(yol, str) or not yol or len(yol) > 260:
        raise ValueError("artifact yolu 1-260 karakter metin olmalı")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in yol):
        raise ValueError("artifact yolu denetim karakteri içeremez")
    pencere = PureWindowsPath(yol)
    if pencere.drive or pencere.root or PurePosixPath(yol).is_absolute() or yol.startswith(("/", "\\")):
        raise ValueError("artifact yolu mutlak, sürücülü ya da UNC olamaz")
    if any(ch in _YASAK_KARAKTER for ch in yol):
        raise ValueError("artifact yolu '\\' ayırıcı, ':' ya da Windows'ta yasak karakter içeremez")
    parcalar = [p for p in yol.split("/") if p not in ("", ".")]
    if not parcalar:
        raise ValueError("artifact yolu boş kaldı")
    for p in parcalar:
        if p == "..":
            raise ValueError("artifact yolu üst dizine çıkamaz")
        if p.endswith((".", " ")):
            raise ValueError("artifact yolu bileşeni nokta ya da boşlukla bitemez")
        if _WINDOWS_AYGIT.fullmatch(p.split(".", 1)[0].rstrip(" ")):
            raise ValueError("artifact yolu Windows aygıt adı içeremez")
    return "/".join(parcalar)


def _baglanti_mi(yol: Path) -> bool:
    if yol.is_symlink():
        return True
    is_junction = getattr(yol, "is_junction", None)  # Python 3.12+
    if is_junction is not None and is_junction():
        return True
    if os.name == "nt":
        try:
            nitelik = os.lstat(yol).st_file_attributes  # type: ignore[attr-defined,unused-ignore]
        except (OSError, AttributeError):
            return False
        return bool(nitelik & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT
    return False


def workspace_artifact_coz(kok: Path, goreli: str) -> Path:
    """Artifact yolunu gerçek workspace'te çözer: her bileşende symlink/junction reddi, çözülmüş yol kök içinde kalmalı."""
    temiz = artifact_yolu_dogrula(goreli)
    try:
        kok_r = kok.resolve(strict=True)
    except OSError as e:
        raise ValueError("workspace kökü yok") from e
    adim = kok_r
    for parca in temiz.split("/"):
        adim = adim / parca
        if _baglanti_mi(adim):
            raise ValueError("artifact yolu symlink/junction üzerinden geçemez")
    try:
        son = adim.resolve(strict=True)
    except OSError as e:
        raise ValueError("artifact bulunamadı") from e
    if son != kok_r and not son.is_relative_to(kok_r):
        raise ValueError("artifact workspace dışına çözüldü")
    if not son.is_file():
        raise ValueError("artifact düzenli dosya değil")
    return son


@dataclass(frozen=True)
class ProviderCapabilities:
    """A provider's self-description. Never proof: `passed`/`boundary_verified=True` are rejected here."""

    provider_id: str
    version: str
    isolation_class: str
    security_profile: str
    machine_compatible: bool
    resource_requirements: dict[str, int | str]
    network_policy: str
    file_sharing_policy: str
    gpu_visible: bool | None
    agent_features: tuple[str, ...] = ()
    test_status: str = "unknown"
    boundary_verified: bool = False
    blocked_reason: str | None = None

    def __post_init__(self) -> None:
        if not self.provider_id or self.isolation_class not in ISOLATION_CLASSES or self.test_status not in TEST_STATES:
            raise ValueError("provider capability identity/status invalid")
        if self.test_status == "passed" or self.boundary_verified:
            raise ValueError("passed/boundary_verified yalnız SinirDogrulayici kaydından gelir; capability beyan edemez")


@dataclass(frozen=True)
class SinirKaniti:
    """Gerçek sınır testinin sonucu: kimlik bağı, senaryo sonuçları ve opak kanıt referansları."""

    test_id: str
    provider_id: str
    provider_version: str
    worker_id: str
    isolation_class: str
    security_profile: str
    senaryolar: tuple[tuple[str, str], ...]
    evidence_refs: tuple[str, ...]
    tested_at: str

    def __post_init__(self) -> None:
        for ad, deger in (("test_id", self.test_id), ("provider_id", self.provider_id),
                          ("provider_version", self.provider_version), ("security_profile", self.security_profile)):
            if not isinstance(deger, str) or not _OPAK.fullmatch(deger) or hassas_mi(deger):
                raise ValueError(f"{ad} opak kimlik olmalı")
        if not isinstance(self.worker_id, str) or not _WORKER_ID.fullmatch(self.worker_id):
            raise ValueError("worker_id opak 128-bit hex olmalı")
        if self.isolation_class not in ISOLATION_CLASSES:
            raise ValueError("isolation_class geçersiz")
        if any(not isinstance(s, tuple) or len(s) != 2 or s[1] not in TEST_STATES for s in self.senaryolar):
            raise ValueError("senaryo sonuçları (ad, durum) çiftleri olmalı")
        if any(not isinstance(r, str) or not _OPAK.fullmatch(r) or hassas_mi(r) for r in self.evidence_refs):
            raise ValueError("kanıt referansları opak kimlik olmalı")
        object.__setattr__(self, "tested_at", zaman_dogrula(self.tested_at, "tested_at"))
        object.__setattr__(self, "senaryolar", tuple(tuple(s) for s in self.senaryolar))
        object.__setattr__(self, "evidence_refs", tuple(self.evidence_refs))


class SinirDogrulayici:
    """Sınır kanıtlarının tek kabul noktası. Kabul edilen kanıt (provider, sürüm, worker) ile eşleşir.

    Reddedilenler: sahte/mock sağlayıcı, `unknown`/`host_process` sınıfı, güvensiz profil, eksik ya da
    geçmemiş zorunlu negatif senaryo, kanıtsız kayıt, gelecekteki test zamanı.
    """

    def __init__(self, *, gecerlilik: timedelta = KANIT_GECERLILIK) -> None:
        self._kanitlar: dict[tuple[str, str, str], SinirKaniti] = {}
        self._gecerlilik = gecerlilik

    def kaydet(self, kanit: SinirKaniti, *, now: datetime | None = None) -> str:
        if not isinstance(kanit, SinirKaniti):
            raise ValueError("yalnız SinirKaniti kaydedilir")
        if kanit.provider_id in SAHTE_SAGLAYICILAR or kanit.security_profile in GUVENSIZ_PROFILLER:
            raise ValueError("sahte/mock ya da doğrulanmamış profil gerçek sınır kanıtı olamaz")
        if kanit.isolation_class not in _YALITIMLI:
            raise ValueError("yalnız restricted_wsl ya da hypervisor_vm sınıfı sınır kanıtı alabilir")
        sonuclar: dict[str, str] = {}
        for ad, durum in kanit.senaryolar:
            if ad in sonuclar:
                raise ValueError("senaryo iki kez raporlandı")
            sonuclar[ad] = durum
        eksik = [s for s in ZORUNLU_SINIR_SENARYOLARI if sonuclar.get(s) != "passed"]
        if eksik:
            raise ValueError(f"zorunlu negatif sınır senaryosu eksik ya da geçmedi: {', '.join(eksik)}")
        if any(d != "passed" for d in sonuclar.values()):
            raise ValueError("geçmeyen senaryo içeren kanıt kabul edilmez")
        if not kanit.evidence_refs:
            raise ValueError("sınır kanıtı en az bir kanıt referansı ister")
        if datetime.fromisoformat(kanit.tested_at) > _utc(now) + timedelta(minutes=5):
            raise ValueError("test zamanı gelecekte olamaz")
        self._kanitlar[(kanit.provider_id, kanit.provider_version, kanit.worker_id)] = kanit
        return kanit.test_id

    def gecerli(self, caps: ProviderCapabilities, worker_id: str, now: datetime | None = None) -> SinirKaniti | None:
        kanit = self._kanitlar.get((caps.provider_id, caps.version, worker_id))
        if kanit is None:
            return None
        if kanit.isolation_class != caps.isolation_class or kanit.security_profile != caps.security_profile:
            return None
        if _utc(now) - datetime.fromisoformat(kanit.tested_at) > self._gecerlilik:
            return None
        return kanit


def authorize_task(
    risk: str, capabilities: ProviderCapabilities, *, worker_id: str, dogrulayici: SinirDogrulayici | None,
    sensitive_cloud_approved: bool = False, now: datetime | None = None,
) -> bool:
    """Security policy gate. Fail-closed: only a registered boundary attestation can authorize.

    - high_risk / untrusted_code: yalnız hypervisor_vm (WSL bu sınıfta değil).
    - sensitive_data: açık onay + hypervisor_vm (host_process ve WSL hassas veri için güvenli sayılmaz).
    - low_risk / medium_risk: restricted_wsl ya da hypervisor_vm; host_process ve unknown reddedilir.
    """
    if risk not in RISK_CLASSES or not capabilities.machine_compatible or dogrulayici is None:
        return False
    if capabilities.provider_id in SAHTE_SAGLAYICILAR:
        return False
    kanit = dogrulayici.gecerli(capabilities, worker_id, now)
    if kanit is None:
        return False
    sinif = kanit.isolation_class
    if risk in {"high_risk", "untrusted_code"}:
        return sinif == "hypervisor_vm"
    if risk == "sensitive_data":
        return sensitive_cloud_approved is True and sinif == "hypervisor_vm"
    return sinif in _YALITIMLI


def _utc(value: datetime | None) -> datetime:
    result = value or datetime.now(UTC)
    return result.replace(tzinfo=UTC) if result.tzinfo is None else result.astimezone(UTC)


@dataclass(frozen=True)
class WorkspaceSpec:
    task_id: str
    artifact_allowlist: tuple[str, ...]
    network_policy: str = "deny"
    resource_limits: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "artifact_allowlist", tuple(artifact_yolu_dogrula(p) for p in self.artifact_allowlist))


@dataclass(frozen=True)
class SandboxHandle:
    provider_id: str
    task_id: str
    opaque_id: str
    workspace: WorkspaceSpec


@dataclass(frozen=True)
class PolicyResult:
    allowed: bool
    reason: str


@dataclass(frozen=True)
class LaunchResult:
    exit_code: int
    timed_out: bool = False
    cancelled: bool = False


@dataclass(frozen=True)
class Artifact:
    path: str
    data: bytes


@dataclass(frozen=True)
class BoundaryResult:
    verified: bool
    isolation_class: str
    evidence_ref: str
    reason: str


class SandboxProvider(Protocol):
    def detect_capabilities(self, worker: WorkerProfili) -> ProviderCapabilities: ...
    def prepare_workspace(self, task_id: str, artifact_allowlist: tuple[str, ...]) -> WorkspaceSpec: ...
    def create(self, workspace: WorkspaceSpec) -> SandboxHandle: ...
    def verify_policy(self, handle: SandboxHandle, risk: str) -> PolicyResult: ...
    def launch(self, handle: SandboxHandle, command: list[str], timeout_seconds: int = 60) -> LaunchResult: ...
    def timeout_cancel(self, handle: SandboxHandle, timeout_seconds: int) -> bool: ...
    def collect_artifacts(self, handle: SandboxHandle) -> tuple[Artifact, ...]: ...
    def destroy(self, handle: SandboxHandle) -> None: ...
    def verify_boundary(self, handle: SandboxHandle) -> BoundaryResult: ...


class ProviderBlockedError(RuntimeError):
    """A real platform adapter is not ready and must not launch a process."""


class _BlockedPlatformProvider:
    provider_id = "unknown"
    isolation_class = "unknown"
    blocked_reason = "gerçek backend uygulanmadı; capability detection read-only/blocked"

    def detect_capabilities(self, worker: WorkerProfili) -> ProviderCapabilities:
        compatible = worker.isletim_sistemi.casefold().startswith("windows")
        return ProviderCapabilities(
            provider_id=self.provider_id, version="0.1", isolation_class=self.isolation_class,
            security_profile="unverified", machine_compatible=compatible, resource_requirements={},
            network_policy="unverified", file_sharing_policy="unverified", gpu_visible=None,
            test_status="blocked", blocked_reason=self.blocked_reason,
        )

    def prepare_workspace(self, task_id: str, artifact_allowlist: tuple[str, ...]) -> WorkspaceSpec:
        raise ProviderBlockedError(self.blocked_reason)

    def create(self, workspace: WorkspaceSpec) -> SandboxHandle:
        raise ProviderBlockedError(self.blocked_reason)

    def verify_policy(self, handle: SandboxHandle, risk: str) -> PolicyResult:
        return PolicyResult(False, self.blocked_reason)

    def launch(self, handle: SandboxHandle, command: list[str], timeout_seconds: int = 60) -> LaunchResult:
        raise ProviderBlockedError(self.blocked_reason)

    def timeout_cancel(self, handle: SandboxHandle, timeout_seconds: int) -> bool:
        return False

    def collect_artifacts(self, handle: SandboxHandle) -> tuple[Artifact, ...]:
        return ()

    def destroy(self, handle: SandboxHandle) -> None:
        return None

    def verify_boundary(self, handle: SandboxHandle) -> BoundaryResult:
        return BoundaryResult(False, self.isolation_class, "unverified", self.blocked_reason)


class WslRestrictedProvider(_BlockedPlatformProvider):
    provider_id = "wsl2-restricted"
    isolation_class = "restricted_wsl"
    blocked_reason = "WSL2 provider yalnız sözleşme iskeleti; platform kontrolleri ve sınır testleri doğrulanmadı"


class HyperVProvider(_BlockedPlatformProvider):
    provider_id = "hyperv-disposable-vm"
    isolation_class = "hypervisor_vm"
    blocked_reason = "Hyper-V provider yalnız sözleşme iskeleti; VM ve sınır testleri doğrulanmadı"


class FakeProvider:
    """Deterministic mock, explicitly not a security boundary (cannot be registered as one)."""

    provider_id = "fake-test-only"
    version = "1"

    def __init__(self) -> None:
        self._artifacts: dict[str, dict[str, bytes]] = {}
        self._destroyed: set[str] = set()

    def detect_capabilities(self, worker: WorkerProfili) -> ProviderCapabilities:
        return ProviderCapabilities(self.provider_id, self.version, "host_process", "mock-only", True, {},
                                    "mock", "allowlist", False, test_status="unknown",
                                    blocked_reason="fake provider is not real isolation")

    def prepare_workspace(self, task_id: str, artifact_allowlist: tuple[str, ...]) -> WorkspaceSpec:
        return WorkspaceSpec(task_id, artifact_allowlist)

    def create(self, workspace: WorkspaceSpec) -> SandboxHandle:
        handle = SandboxHandle(self.provider_id, workspace.task_id, f"mock-{len(self._artifacts)+1}", workspace)
        self._artifacts[handle.opaque_id] = {}
        return handle

    def verify_policy(self, handle: SandboxHandle, risk: str) -> PolicyResult:
        return PolicyResult(risk == "low_risk", "mock policy only; not security proof")

    def launch(self, handle: SandboxHandle, command: list[str], timeout_seconds: int = 60) -> LaunchResult:
        if not command or timeout_seconds < 1:
            raise ValueError("command and positive timeout required")
        return LaunchResult(0)

    def timeout_cancel(self, handle: SandboxHandle, timeout_seconds: int) -> bool:
        return timeout_seconds > 0

    def add_artifact(self, handle: SandboxHandle, path: str, data: bytes) -> None:
        self._artifacts[handle.opaque_id][artifact_yolu_dogrula(path)] = data

    def collect_artifacts(self, handle: SandboxHandle) -> tuple[Artifact, ...]:
        allowed = set(handle.workspace.artifact_allowlist)
        return tuple(Artifact(k, v) for k, v in sorted(self._artifacts.get(handle.opaque_id, {}).items()) if k in allowed)

    def destroy(self, handle: SandboxHandle) -> None:
        self._destroyed.add(handle.opaque_id)
        self._artifacts.pop(handle.opaque_id, None)

    def verify_boundary(self, handle: SandboxHandle) -> BoundaryResult:
        return BoundaryResult(False, "host_process", "mock-only", "mock never proves a platform boundary")
