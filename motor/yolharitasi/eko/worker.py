"""Controller/Worker message contracts plus an in-memory test double.

This module does not open a network listener or database connection. Production
workers must communicate with the Controller API; SQLite stays Controller-only.

Task lifecycle (explicit transition table, `GOREV_GECISLERI`):

    leased -> accepted | running | cancelling | failed
    accepted -> running | cancelling | failed
    running -> paused | cancelling | completed | failed
    paused -> running | cancelling | failed
    cancelling -> cancelled | failed
    completed / failed / cancelled: terminal, mutually exclusive, no further transition

Every state change verifies the lease (owner, lease id, fencing token, expiry,
registration) and applies the transition under one lock, so a stale or
superseded lease can never write a result.
"""

from __future__ import annotations

import re
import secrets
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from .sandbox import RISK_CLASSES, artifact_yolu_dogrula
from .yurutme import WorkerProfili

TERMINAL_DURUMLAR = frozenset({"completed", "failed", "cancelled"})
GOREV_GECISLERI: dict[str, frozenset[str]] = {
    "leased": frozenset({"accepted", "running", "cancelling", "failed"}),
    "accepted": frozenset({"running", "cancelling", "failed"}),
    "running": frozenset({"paused", "cancelling", "completed", "failed"}),
    "paused": frozenset({"running", "cancelling", "failed"}),
    "cancelling": frozenset({"cancelled", "failed"}),
    "completed": frozenset(),
    "failed": frozenset(),
    "cancelled": frozenset(),
}
_ILERLEME = {"accepted": "accepted", "running": "running", "paused": "paused", "resumed": "running",
             "cancelling": "cancelling"}
_ISLEMLER = frozenset({"read", "write", "edit", "delete", "bash", "git", "mcp"})


def _opaque(value: str, label: str) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value):
        raise ValueError(f"{label} must be an opaque identifier")


@dataclass(frozen=True)
class WorkerRegistration:
    worker_id: str
    profile_ref: str
    registered_at: str
    credential_ref: str


@dataclass(frozen=True)
class WorkerHealth:
    worker_id: str
    status: str
    observed_at: str
    profile_ref: str


@dataclass(frozen=True)
class TaskRequest:
    task_id: str
    risk: str
    allowed_operations: tuple[str, ...]
    timeout_seconds: int
    idempotency_key: str
    execution_profile_ref: str = "unknown"
    artifact_allowlist: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _opaque(self.task_id, "task_id")
        _opaque(self.idempotency_key, "idempotency_key")
        if self.risk not in RISK_CLASSES:
            raise ValueError("invalid task risk")
        if type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 86400:
            raise ValueError("timeout out of range")
        if any(op not in _ISLEMLER for op in self.allowed_operations):
            raise ValueError("unknown allowed operation")
        object.__setattr__(self, "allowed_operations", tuple(self.allowed_operations))
        object.__setattr__(self, "artifact_allowlist", tuple(artifact_yolu_dogrula(p) for p in self.artifact_allowlist))


@dataclass(frozen=True)
class TaskLease:
    task_id: str
    worker_id: str
    lease_id: str
    expires_at: str
    fencing_token: int
    idempotency_key: str
    allowed_operations: tuple[str, ...]
    timeout_seconds: int
    execution_profile_ref: str


@dataclass(frozen=True)
class TaskProgress:
    lease: TaskLease
    state: str
    at: str
    opaque_evidence_ref: str | None = None


@dataclass(frozen=True)
class TaskCheckpoint:
    lease: TaskLease
    checkpoint_ref: str
    at: str


@dataclass(frozen=True)
class TaskControl:
    lease: TaskLease
    action: str
    at: str


@dataclass(frozen=True)
class TaskResult:
    lease: TaskLease
    status: str
    artifact_refs: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    error_class: str | None = None
    exit_code: int | None = None
    at: str = field(default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds"))

    def __post_init__(self) -> None:
        if self.status not in TERMINAL_DURUMLAR:
            raise ValueError("invalid terminal task status")
        if self.error_class is not None and not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", self.error_class):
            raise ValueError("error class must not contain free text")
        for ref in (*self.artifact_refs, *self.evidence_refs):
            _opaque(ref, "artifact/evidence reference")
        if self.status == "completed" and not self.evidence_refs:
            raise ValueError("completed result needs at least one evidence reference")


class StaleLeaseError(RuntimeError):
    """Lease owner, fencing token, registration or expiry no longer grants authority."""


class TaskStateError(RuntimeError):
    """Requested transition is not in the task transition table."""


def _refs(deger: Any, ad: str) -> tuple[str, ...]:
    if not isinstance(deger, (list, tuple)):
        raise ValueError(f"{ad} must be a list of opaque references")
    for ref in deger:
        _opaque(ref, ad)
    return tuple(deger)


class InMemoryController:
    """Deterministic mock of Controller-owned state for unit tests only."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._workers: dict[str, WorkerRegistration] = {}
        self._active: dict[str, TaskLease] = {}
        self._state: dict[str, str] = {}
        self._idempotency: dict[str, tuple[TaskLease, TaskRequest]] = {}
        self._terminal: dict[str, TaskResult] = {}
        self._fence = 0
        self.progress_events: list[TaskProgress] = []
        self.checkpoints: list[TaskCheckpoint] = []
        self.controls: list[TaskControl] = []
        self.results: list[TaskResult] = []

    def register(self, profile: WorkerProfili) -> WorkerRegistration:
        with self._lock:
            worker_id = profile.worker_id
            reg = WorkerRegistration(worker_id, profile.kimlik, datetime.now(UTC).isoformat(timespec="seconds"),
                                     secrets.token_hex(16))
            self._workers[worker_id] = reg
            return reg

    def revoke(self, worker_id: str) -> None:
        """Revokes registration and every lease it held; the idempotency binding is released so the task can be re-leased
        with a new fencing token, and the old lease can never become valid again (even after re-registration)."""
        with self._lock:
            self._workers.pop(worker_id, None)
            for task_id, lease in tuple(self._active.items()):
                if lease.worker_id == worker_id:
                    del self._active[task_id]
                    self._state.pop(task_id, None)
                    bagli = self._idempotency.get(lease.idempotency_key)
                    if bagli is not None and bagli[0] == lease:
                        del self._idempotency[lease.idempotency_key]

    def heartbeat(self, worker_id: str, profile: WorkerProfili, now: datetime | None = None) -> WorkerHealth:
        with self._lock:
            reg = self._workers.get(worker_id)
            status = "healthy" if reg and profile.worker_id == worker_id and reg.profile_ref == profile.kimlik else "revoked"
            return WorkerHealth(worker_id, status, (now or datetime.now(UTC)).isoformat(timespec="seconds"), profile.kimlik)

    def task_state(self, task_id: str) -> str | None:
        with self._lock:
            if task_id in self._terminal:
                return self._terminal[task_id].status
            return self._state.get(task_id)

    def claim(self, worker_id: str, task: TaskRequest, now: datetime | None = None) -> TaskLease | None:
        with self._lock:
            instant = _utc(now)
            if worker_id not in self._workers or task.task_id in self._terminal:
                return None
            bagli = self._idempotency.get(task.idempotency_key)
            if bagli is not None:
                onceki, onceki_istek = bagli
                if onceki.task_id != task.task_id or onceki_istek != task:
                    raise ValueError("idempotency key already belongs to a different task request")
                if self._active.get(task.task_id) == onceki and _utc(_zaman(onceki.expires_at)) > instant:
                    return onceki if onceki.worker_id == worker_id else None
            previous = self._active.get(task.task_id)
            if previous and _utc(_zaman(previous.expires_at)) > instant:
                return None
            self._fence += 1
            lease = TaskLease(task.task_id, worker_id, secrets.token_hex(16),
                              (instant + timedelta(seconds=task.timeout_seconds)).isoformat(timespec="seconds"),
                              self._fence, task.idempotency_key, task.allowed_operations, task.timeout_seconds,
                              task.execution_profile_ref)
            self._active[task.task_id] = lease
            self._state[task.task_id] = "leased"
            self._idempotency[task.idempotency_key] = (lease, task)
            return lease

    def progress(self, lease: TaskLease, state: str, now: datetime | None = None) -> TaskProgress:
        hedef = _ILERLEME.get(state)
        if hedef is None:
            raise ValueError("invalid progress state")
        with self._lock:
            self._gec(lease, hedef, now)
            event = TaskProgress(lease, state, _utc(now).isoformat(timespec="seconds"))
            self.progress_events.append(event)
            return event

    def checkpoint(self, lease: TaskLease, checkpoint_ref: str, now: datetime | None = None) -> TaskCheckpoint:
        _opaque(checkpoint_ref, "checkpoint_ref")
        with self._lock:
            self._check(lease, now)
            event = TaskCheckpoint(lease, checkpoint_ref, _utc(now).isoformat(timespec="seconds"))
            self.checkpoints.append(event)
            return event

    def pause(self, lease: TaskLease, now: datetime | None = None) -> TaskControl:
        return self._control(lease, "pause", "paused", now)

    def resume(self, lease: TaskLease, now: datetime | None = None) -> TaskControl:
        return self._control(lease, "resume", "running", now)

    def cancel(self, lease: TaskLease, now: datetime | None = None) -> TaskControl:
        return self._control(lease, "cancel", "cancelling", now)

    def complete(self, lease: TaskLease, result: Mapping[str, Any], now: datetime | None = None) -> TaskResult:
        """Accepts only opaque references (`evidence_refs` required, `artifact_refs` optional); content is never stored."""
        if not isinstance(result, Mapping) or set(result) - {"evidence_refs", "artifact_refs"}:
            raise ValueError("result may only carry evidence_refs and artifact_refs")
        evidence = _refs(result.get("evidence_refs", []), "evidence_refs")
        artifacts = _refs(result.get("artifact_refs", []), "artifact_refs")
        if not evidence:
            raise ValueError("completed result needs at least one evidence reference")
        with self._lock:
            sonuc = TaskResult(lease, "completed", artifacts, evidence, at=_utc(now).isoformat(timespec="seconds"))
            return self._bitir(lease, sonuc, now)

    def fail(self, lease: TaskLease, error_class: str, now: datetime | None = None) -> TaskResult:
        with self._lock:
            sonuc = TaskResult(lease, "failed", error_class=error_class, at=_utc(now).isoformat(timespec="seconds"))
            return self._bitir(lease, sonuc, now)

    def finish_cancel(self, lease: TaskLease, now: datetime | None = None) -> TaskResult:
        with self._lock:
            return self._bitir(lease, TaskResult(lease, "cancelled", at=_utc(now).isoformat(timespec="seconds")), now)

    def _control(self, lease: TaskLease, action: str, hedef: str, now: datetime | None) -> TaskControl:
        with self._lock:
            self._gec(lease, hedef, now)
            event = TaskControl(lease, action, _utc(now).isoformat(timespec="seconds"))
            self.controls.append(event)
            return event

    def _bitir(self, lease: TaskLease, sonuc: TaskResult, now: datetime | None) -> TaskResult:
        self._gec(lease, sonuc.status, now)
        del self._active[lease.task_id]
        self._state.pop(lease.task_id, None)
        self._terminal[lease.task_id] = sonuc
        self.results.append(sonuc)
        return sonuc

    def _gec(self, lease: TaskLease, hedef: str, now: datetime | None) -> None:
        self._check(lease, now)
        mevcut = self._state[lease.task_id]
        if hedef not in GOREV_GECISLERI[mevcut]:
            raise TaskStateError(f"transition {mevcut} -> {hedef} not allowed")
        self._state[lease.task_id] = hedef

    def _check(self, lease: TaskLease, now: datetime | None) -> None:
        current = self._active.get(lease.task_id)
        if (lease.task_id in self._terminal or current is None or current != lease
                or current.fencing_token != lease.fencing_token or lease.worker_id not in self._workers
                or _utc(_zaman(lease.expires_at)) <= _utc(now)):
            raise StaleLeaseError("lease expired, revoked, terminal, or fencing token superseded")


def _zaman(deger: str) -> datetime:
    return datetime.fromisoformat(deger)


def _utc(value: datetime | None) -> datetime:
    result = value or datetime.now(UTC)
    if result.tzinfo is None:
        return result.replace(tzinfo=UTC)
    return result.astimezone(UTC)
