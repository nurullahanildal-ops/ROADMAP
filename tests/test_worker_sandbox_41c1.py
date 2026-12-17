from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))

from yolharitasi.eko import sandbox, worker, yurutme


class SandboxContractTests(unittest.TestCase):
    def test_fake_provider_lifecycle_and_artifact_allowlist(self):
        provider = sandbox.FakeProvider()
        profile = _worker()
        caps = provider.detect_capabilities(profile)
        self.assertEqual(caps.isolation_class, "host_process")
        context = provider.prepare_workspace("task-1", ("src/a.py",))
        handle = provider.create(context)
        self.assertTrue(provider.verify_policy(handle, "low_risk").allowed)
        result = provider.launch(handle, ["echo", "mock"])
        self.assertEqual(result.exit_code, 0)
        self.assertTrue(provider.timeout_cancel(handle, 1))
        provider.add_artifact(handle, "src/a.py", b"ok")
        provider.add_artifact(handle, "secret.txt", b"no")
        self.assertEqual([x.path for x in provider.collect_artifacts(handle)], ["src/a.py"])
        provider.destroy(handle)
        self.assertTrue(provider.verify_boundary(handle).verified is False)

    def test_security_risk_gate_fails_closed(self):
        wsl = sandbox.WslRestrictedProvider()
        hyperv = sandbox.HyperVProvider()
        p = _worker()
        dogrulayici = sandbox.SinirDogrulayici()
        for caps in (wsl.detect_capabilities(p), hyperv.detect_capabilities(p), sandbox.FakeProvider().detect_capabilities(p)):
            for risk in sandbox.RISK_CLASSES:
                self.assertFalse(sandbox.authorize_task(risk, caps, worker_id=p.worker_id, dogrulayici=dogrulayici,
                                                        sensitive_cloud_approved=True))

    def test_worker_contract_lease_fencing_idempotency_and_expiry(self):
        c = worker.InMemoryController()
        p = _worker()
        p2 = _worker("laptop-opaque")
        registration = c.register(p)
        c.register(p2)
        self.assertEqual(c.heartbeat(registration.worker_id, p).status, "healthy")
        task = worker.TaskRequest("task-a", "low_risk", ("read",), 30, "idem-a")
        lease = c.claim(registration.worker_id, task, now=_now())
        self.assertIsNotNone(lease)
        self.assertEqual(c.claim(registration.worker_id, task, now=_now()), lease)
        diger = worker.TaskRequest("task-a", "low_risk", (), 30, "other-key")
        self.assertIsNone(c.claim(registration.worker_id, diger, now=_now()))
        c.progress(lease, "running", now=_now())
        c.checkpoint(lease, "opaque-checkpoint", now=_now())
        c.pause(lease, now=_now())
        c.resume(lease, now=_now())
        self.assertEqual(c.complete(lease, {"evidence_refs": ["opaque-diff"]}, now=_now()).status, "completed")
        self.assertIsNone(c.claim(registration.worker_id, task, now=_now()))
        task_b = worker.TaskRequest("task-b", "low_risk", (), 1, "idem-b")
        old = c.claim(registration.worker_id, task_b, now=_now())
        renewed = c.claim(p2.worker_id, task_b, now=_now() + timedelta(seconds=2))
        self.assertIsNotNone(old)
        self.assertIsNotNone(renewed)
        self.assertGreater(renewed.fencing_token, old.fencing_token)
        with self.assertRaises(worker.StaleLeaseError):
            c.progress(old, "running", now=_now() + timedelta(seconds=2))

    def test_revoked_worker_cannot_claim_or_heartbeat(self):
        c = worker.InMemoryController()
        p = _worker()
        reg = c.register(p)
        c.revoke(reg.worker_id)
        self.assertIsNone(c.claim(reg.worker_id, worker.TaskRequest("task-x", "low_risk", (), 5, "idem-x"), now=_now()))
        self.assertEqual(c.heartbeat(reg.worker_id, p, now=_now()).status, "revoked")

    def test_invalid_artifact_path_rejected(self):
        with self.assertRaises(ValueError):
            worker.TaskRequest("task-x", "low_risk", (), 5, "idem-x", artifact_allowlist=("../secret",))

    def test_worker_profile_additions_and_old_jsonl_compatibility(self):
        p = _worker()
        data = p.sozluk()
        self.assertTrue(data["worker_id"])
        self.assertEqual(data["python_surumu"], "3.12.0")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "eko" / "model-degerlendirme.jsonl"
            path.parent.mkdir()
            path.write_text(json.dumps({"model":"old", "kategori":"kodlama", "durum":"passed"})+"\n", encoding="utf-8")
            ayar = type("Ayar", (), {"durum_dizini":Path(tmp)})()
            yurutme.kaydet_kayit(ayar, {"kayit_tipi":"worker_profil", "profil":data})
            rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(rows[0]["model"], "old")
            self.assertEqual(rows[1]["kayit_tipi"], "worker_profil")
            self.assertNotIn("C:\\Users", path.read_text(encoding="utf-8"))


def _now():
    return datetime(2026, 12, 13, tzinfo=UTC)


def _worker(machine="opaque-worker"):
    return yurutme.WorkerProfili(
        makine_id=machine, isletim_sistemi="Windows 11", yh_surumu="test", cpu="cpu", cpu_cekirdek=4,
        ram_toplam_b=16_000_000_000, python_surumu="3.12.0", python_yorumlayici="python3.12",
    )


if __name__ == "__main__":
    unittest.main()
