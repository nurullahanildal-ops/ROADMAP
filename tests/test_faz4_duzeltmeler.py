"""Faz 4 denetim bulguları D1–D13 için regresyon testleri (her biri önce hatayı yeniden üretti)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))

from yolharitasi import ayar as ayar_mod
from yolharitasi.eko import ajan_test, model_degerlendirme, omniroute, sandbox, worker, yurutme
from yolharitasi.hata import YhHata

T0 = datetime(2026, 12, 13, tzinfo=UTC)
WID_A = "a" * 32
WID_B = "b" * 32
REPO = Path(__file__).resolve().parents[1]


def _wp(makine: str = "opak-worker", worker_id: str = WID_A) -> yurutme.WorkerProfili:
    return yurutme.WorkerProfili(
        makine_id=makine, isletim_sistemi="Windows 11", yh_surumu="test", cpu="cpu", cpu_cekirdek=4,
        ram_toplam_b=16_000_000_000, worker_id=worker_id,
    )


def _profil(**ek: object) -> yurutme.YurutmeProfili:
    deger: dict[str, object] = {
        "model": "test/model", "rol": "yazilim", "motor": "opencode", "motor_surumu": "1",
        "saglayici_rotasi": "omniroute/local", "arac_protokolu": "native", "adapter_surumu": "1",
        "izin_profili": "closed-v1",
    }
    deger.update(ek)
    return yurutme.YurutmeProfili(**deger)  # type: ignore[arg-type]


def _ayar(kok: Path) -> object:
    return type("Ayar", (), {"durum_dizini": kok, "kok": kok})()


def _gunluk(kok: Path) -> Path:
    return kok / "eko" / "model-degerlendirme.jsonl"


class D1GorevYasamDongusu(unittest.TestCase):
    def setUp(self) -> None:
        self.c = worker.InMemoryController()
        self.p = _wp()
        self.c.register(self.p)

    def _lease(self, gorev: str = "t1", sure: int = 60) -> worker.TaskLease:
        lease = self.c.claim(self.p.worker_id, worker.TaskRequest(gorev, "low_risk", (), sure, f"i-{gorev}"), now=T0)
        assert lease is not None
        return lease

    def test_tamamlanan_gorev_ikinci_terminal_sonuc_almaz(self) -> None:
        lease = self._lease()
        self.c.progress(lease, "running", now=T0)
        self.c.complete(lease, {"evidence_refs": ["ev-1"]}, now=T0)
        with self.assertRaises(worker.StaleLeaseError):
            self.c.fail(lease, "Late", now=T0)
        with self.assertRaises(worker.StaleLeaseError):
            self.c.cancel(lease, now=T0)
        self.assertEqual([r.status for r in self.c.results], ["completed"])

    def test_bos_sonuc_completed_yazmaz(self) -> None:
        lease = self._lease()
        self.c.progress(lease, "running", now=T0)
        with self.assertRaises(ValueError):
            self.c.complete(lease, {}, now=T0)
        self.assertEqual(self.c.results, [])
        self.assertEqual(self.c.task_state("t1"), "running")
        self.c.fail(lease, "NoEvidence", now=T0)
        self.assertEqual(self.c.task_state("t1"), "failed")

    def test_gecis_tablosu_disindaki_gecis_reddedilir(self) -> None:
        lease = self._lease()
        with self.assertRaises(worker.TaskStateError):
            self.c.complete(lease, {"evidence_refs": ["ev-1"]}, now=T0)  # leased -> completed yok
        self.c.progress(lease, "running", now=T0)
        self.c.pause(lease, now=T0)
        with self.assertRaises(worker.TaskStateError):
            self.c.complete(lease, {"evidence_refs": ["ev-1"]}, now=T0)  # paused -> completed yok
        self.assertIn("completed", worker.GOREV_GECISLERI["running"])
        self.assertEqual(worker.GOREV_GECISLERI["completed"], frozenset())

    def test_iptal_yalniz_cancelled_terminaline_gider(self) -> None:
        lease = self._lease()
        self.c.progress(lease, "running", now=T0)
        self.c.cancel(lease, now=T0)
        with self.assertRaises(worker.TaskStateError):
            self.c.complete(lease, {"evidence_refs": ["ev-1"]}, now=T0)
        sonuc = self.c.finish_cancel(lease, now=T0)
        self.assertEqual(sonuc.status, "cancelled")
        self.assertIsNone(self.c.claim(self.p.worker_id, worker.TaskRequest("t1", "low_risk", (), 60, "i-t1"), now=T0))

    def test_suresi_dolmus_lease_sonuc_gonderemez(self) -> None:
        lease = self._lease(sure=5)
        self.c.progress(lease, "running", now=T0)
        with self.assertRaises(worker.StaleLeaseError):
            self.c.complete(lease, {"evidence_refs": ["ev-1"]}, now=T0 + timedelta(seconds=6))

    def test_idempotency_anahtari_farkli_istek_govdesine_baglanamaz(self) -> None:
        self._lease()
        with self.assertRaises(ValueError):
            self.c.claim(self.p.worker_id, worker.TaskRequest("t1", "high_risk", (), 60, "i-t1"), now=T0)


class D2ArtifactYolu(unittest.TestCase):
    def test_tehlikeli_yollar_reddedilir(self) -> None:
        kotu = [
            "C:/Windows/win.ini", "C:\\Windows\\win.ini", "C:secret", "c:", "//server/share/x", "\\\\server\\share\\x",
            "/etc/passwd", "\\kok", "../x", "a/../../x", "a/..", "src\\a.py", "", ".", "a/./..", "file.txt:akış",
            "CON", "src/nul.txt", "a/b.", "a/b ", "a\x00b", "a\nb",
        ]
        for yol in kotu:
            with self.subTest(yol=yol), self.assertRaises(ValueError):
                sandbox.artifact_yolu_dogrula(yol)
            with self.subTest(yol=yol), self.assertRaises(ValueError):
                worker.TaskRequest("t", "low_risk", (), 5, "i", artifact_allowlist=(yol,))

    def test_normallestirme(self) -> None:
        self.assertEqual(sandbox.artifact_yolu_dogrula("./src//a.py"), "src/a.py")
        istek = worker.TaskRequest("t", "low_risk", (), 5, "i", artifact_allowlist=("./src/a.py",))
        self.assertEqual(istek.artifact_allowlist, ("src/a.py",))

    def test_fake_provider_yalniz_normal_allowlist_yolunu_toplar(self) -> None:
        p = sandbox.FakeProvider()
        h = p.create(p.prepare_workspace("t", ("src/a.py",)))
        p.add_artifact(h, "./src/a.py", b"ok")
        with self.assertRaises(ValueError):
            p.add_artifact(h, "../out", b"no")
        self.assertEqual([a.path for a in p.collect_artifacts(h)], ["src/a.py"])

    def test_workspace_disina_baglanti_ile_kacis_reddedilir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp) / "ws"
            dis = Path(tmp) / "dis"
            kok.mkdir()
            dis.mkdir()
            (dis / "gizli.txt").write_text("x", encoding="utf-8")
            (kok / "src").mkdir()
            (kok / "src" / "a.py").write_text("ok", encoding="utf-8")
            self.assertEqual(sandbox.workspace_artifact_coz(kok, "src/a.py"), (kok / "src" / "a.py").resolve())
            with self.assertRaises(ValueError):
                sandbox.workspace_artifact_coz(kok, "src/yok.py")
            baglanti = kok / "kacis"
            try:
                if os.name == "nt":
                    import _winapi

                    _winapi.CreateJunction(str(dis), str(baglanti))
                else:
                    baglanti.symlink_to(dis, target_is_directory=True)
            except (OSError, AttributeError) as e:
                self.skipTest(f"bağlantı oluşturulamadı: {type(e).__name__}")
            with self.assertRaises(ValueError):
                sandbox.workspace_artifact_coz(kok, "kacis/gizli.txt")


def _kanit(**ek: object) -> sandbox.SinirKaniti:
    deger: dict[str, object] = {
        "test_id": "sinir-1", "provider_id": "hyperv-disposable-vm", "provider_version": "1.0",
        "worker_id": WID_A, "isolation_class": "hypervisor_vm", "security_profile": "hyperv-deny-v1",
        "senaryolar": tuple((s, "passed") for s in sandbox.ZORUNLU_SINIR_SENARYOLARI),
        "evidence_refs": ("ev-sinir-1",), "tested_at": T0.isoformat(),
    }
    deger.update(ek)
    return sandbox.SinirKaniti(**deger)  # type: ignore[arg-type]


def _caps(provider_id: str = "hyperv-disposable-vm", isolation: str = "hypervisor_vm",
          version: str = "1.0", profil: str = "hyperv-deny-v1") -> sandbox.ProviderCapabilities:
    return sandbox.ProviderCapabilities(provider_id, version, isolation, profil, True, {}, "deny", "none", None)


class D3SandboxGuveni(unittest.TestCase):
    def test_cagiran_kendi_basina_passed_yazamaz(self) -> None:
        with self.assertRaises(ValueError):
            sandbox.ProviderCapabilities("x", "0", "hypervisor_vm", "p", True, {}, "deny", "none", None, test_status="passed")
        with self.assertRaises(ValueError):
            sandbox.ProviderCapabilities("x", "0", "hypervisor_vm", "p", True, {}, "deny", "none", None, boundary_verified=True)

    def test_dogrulayicisiz_yetki_yok(self) -> None:
        for risk in sandbox.RISK_CLASSES:
            self.assertFalse(sandbox.authorize_task(risk, _caps(), worker_id=WID_A, dogrulayici=None, now=T0))

    def test_fake_ve_host_process_kanit_olarak_kaydedilemez(self) -> None:
        d = sandbox.SinirDogrulayici()
        with self.assertRaises(ValueError):
            d.kaydet(_kanit(provider_id="fake-test-only"))
        with self.assertRaises(ValueError):
            d.kaydet(_kanit(isolation_class="host_process"))
        with self.assertRaises(ValueError):
            d.kaydet(_kanit(security_profile="mock-only"))
        caps = sandbox.FakeProvider().detect_capabilities(_wp())
        for risk in sandbox.RISK_CLASSES:
            self.assertFalse(sandbox.authorize_task(risk, caps, worker_id=WID_A, dogrulayici=d, now=T0))

    def test_eksik_negatif_senaryo_bos_kanit_basarisiz_senaryo_reddedilir(self) -> None:
        d = sandbox.SinirDogrulayici()
        eksik = tuple((s, "passed") for s in sandbox.ZORUNLU_SINIR_SENARYOLARI[1:])
        with self.assertRaises(ValueError):
            d.kaydet(_kanit(senaryolar=eksik))
        kotu = tuple((s, "failed" if i == 0 else "passed") for i, s in enumerate(sandbox.ZORUNLU_SINIR_SENARYOLARI))
        with self.assertRaises(ValueError):
            d.kaydet(_kanit(senaryolar=kotu))
        with self.assertRaises(ValueError):
            d.kaydet(_kanit(evidence_refs=()))
        with self.assertRaises(ValueError):
            d.kaydet(_kanit(tested_at="dün"))

    def test_hyperv_kaniti_risk_kurallari(self) -> None:
        d = sandbox.SinirDogrulayici()
        d.kaydet(_kanit())
        caps = _caps()
        self.assertTrue(sandbox.authorize_task("untrusted_code", caps, worker_id=WID_A, dogrulayici=d, now=T0))
        self.assertTrue(sandbox.authorize_task("high_risk", caps, worker_id=WID_A, dogrulayici=d, now=T0))
        self.assertFalse(sandbox.authorize_task("sensitive_data", caps, worker_id=WID_A, dogrulayici=d, now=T0))
        self.assertTrue(sandbox.authorize_task("sensitive_data", caps, worker_id=WID_A, dogrulayici=d,
                                               sensitive_cloud_approved=True, now=T0))
        self.assertFalse(sandbox.authorize_task("low_risk", caps, worker_id=WID_B, dogrulayici=d, now=T0))
        self.assertFalse(sandbox.authorize_task("low_risk", _caps(version="2.0"), worker_id=WID_A, dogrulayici=d, now=T0))
        self.assertFalse(sandbox.authorize_task("low_risk", caps, worker_id=WID_A, dogrulayici=d, now=T0 + timedelta(days=31)))

    def test_wsl_untrusted_ve_hassas_veriyi_reddeder(self) -> None:
        d = sandbox.SinirDogrulayici()
        d.kaydet(_kanit(provider_id="wsl2-restricted", isolation_class="restricted_wsl", security_profile="wsl-deny-v1"))
        caps = _caps("wsl2-restricted", "restricted_wsl", profil="wsl-deny-v1")
        self.assertTrue(sandbox.authorize_task("low_risk", caps, worker_id=WID_A, dogrulayici=d, now=T0))
        for risk in ("untrusted_code", "high_risk"):
            self.assertFalse(sandbox.authorize_task(risk, caps, worker_id=WID_A, dogrulayici=d, now=T0))
        self.assertFalse(sandbox.authorize_task("sensitive_data", caps, worker_id=WID_A, dogrulayici=d,
                                                sensitive_cloud_approved=True, now=T0))

    def test_kanit_sinifi_capability_ile_uyusmali(self) -> None:
        d = sandbox.SinirDogrulayici()
        d.kaydet(_kanit(provider_id="wsl2-restricted", isolation_class="restricted_wsl", security_profile="wsl-deny-v1"))
        sahte = _caps("wsl2-restricted", "hypervisor_vm", profil="wsl-deny-v1")
        self.assertFalse(sandbox.authorize_task("untrusted_code", sahte, worker_id=WID_A, dogrulayici=d, now=T0))


class D4D6Kayit(unittest.TestCase):
    def test_kanitsiz_passed_yazilmaz(self) -> None:
        with self.assertRaises(ValueError):
            yurutme.yetenek_kaydi(_profil(), "mcp", "passed")
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp)
            with self.assertRaises(ValueError):
                yurutme.kaydet_kayit(_ayar(kok), {"kayit_tipi": "yurutme_yetenek", "profil": _profil().sozluk(),
                                                  "kategori": "mcp", "durum": "passed", "kanit_referanslari": []})
            self.assertFalse(_gunluk(kok).exists())

    def test_serbest_zaman_ve_hassas_metin_yazilmaz(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp)
            for zaman in ("serbest metin api_key=x", "2026-12-13", "2026-12-13T00:00:00", 5):
                with self.subTest(zaman=zaman), self.assertRaises(ValueError):
                    yurutme.kaydet_kayit(_ayar(kok), {
                        "kayit_tipi": "yurutme_yetenek", "profil": _profil().sozluk(), "kategori": "mcp",
                        "durum": "blocked", "kanit_referanslari": [], "zaman": zaman})
            with self.assertRaises(ValueError):
                yurutme.kaydet_kayit(_ayar(kok), {
                    "kayit_tipi": "ajan_test", "profil": _profil().sozluk(), "worker_ref": "0" * 64,
                    "kategori": "acceptance_suite", "durum": "blocked", "baslangic": "token=abc"})
            self.assertFalse(_gunluk(kok).exists())
            yurutme.kaydet_kayit(_ayar(kok), {
                "kayit_tipi": "yurutme_yetenek", "profil": _profil().sozluk(), "kategori": "mcp",
                "durum": "blocked", "kanit_referanslari": [], "zaman": "2026-12-13T01:02:03+03:00"})
            satir = json.loads(_gunluk(kok).read_text(encoding="utf-8"))
            self.assertEqual(satir["zaman"], "2026-12-12T22:02:03+00:00")

    def test_hassas_kalip_genis(self) -> None:
        for metin in ("Bearer abc", "api-key: x", "ghp_" + "a" * 30, "-----BEGIN PRIVATE KEY", "password=1",
                      "Authorization: x", "sk-" + "a" * 20):
            with self.subTest(metin=metin):
                self.assertTrue(yurutme.hassas_mi(metin))
        self.assertFalse(yurutme.hassas_mi("lm-studio/gemma-4-12b-it-qat"))


class D5YetenekKaynagi(unittest.TestCase):
    def test_kurucu_passed_kabul_etmez(self) -> None:
        with self.assertRaises(ValueError):
            _profil(yetenekler={"filesystem_delete": "passed"}, izinler={"delete": True})

    def test_silme_varsayilan_kapali_ve_yalniz_dogrulanmis_kayittan_acilir(self) -> None:
        p = _profil(izinler={"delete": True})
        self.assertFalse(p.izinli("delete"))
        bos = yurutme.YetenekDefteri.kayitlardan([])
        self.assertFalse(p.izinli("delete", defter=bos))
        sahte = {"kayit_tipi": "yurutme_yetenek", "profil": p.sozluk(), "kategori": "filesystem_delete",
                 "durum": "passed", "kanit_referanslari": [], "zaman": T0.isoformat()}
        self.assertFalse(p.izinli("delete", defter=yurutme.YetenekDefteri.kayitlardan([sahte])))
        gercek = yurutme.yetenek_kaydi(p, "filesystem_delete", "passed", kanit_referanslari=("ev-del-1",))
        defter = yurutme.YetenekDefteri.kayitlardan([gercek])
        self.assertTrue(p.izinli("delete", defter=defter))
        self.assertFalse(_profil(izinler={"delete": True}, motor="continue-cli").izinli("delete", defter=defter))
        sonra = yurutme.yetenek_kaydi(p, "filesystem_delete", "failed")
        self.assertFalse(p.izinli("delete", defter=yurutme.YetenekDefteri.kayitlardan([gercek, sonra])))

    def test_defter_jsonlden_okur(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp)
            p = _profil(izinler={"read": True})
            yurutme.kaydet_yetenek(_ayar(kok), yurutme.yetenek_kaydi(p, "filesystem_read", "passed",
                                                                     kanit_referanslari=("ev-r-1",)))
            self.assertTrue(p.izinli("read", defter=yurutme.YetenekDefteri.oku(_ayar(kok))))


class D7WorkerKimligi(unittest.TestCase):
    def test_kalici_kimlik_yeniden_baslatmada_ayni(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dosya = Path(tmp) / "eko" / "worker-id"
            a = yurutme.kalici_worker_id(dosya)
            b = yurutme.kalici_worker_id(dosya)
            self.assertEqual(a, b)
            self.assertRegex(a, r"^[a-f0-9]{32}$")
            dosya.write_text("bozuk", encoding="utf-8")
            with self.assertRaises(ValueError):
                yurutme.kalici_worker_id(dosya)
            self.assertEqual(dosya.read_text(encoding="utf-8"), "bozuk")

    def test_kimlik_verilmeyen_profil_ve_eski_kayit_deterministik(self) -> None:
        a = yurutme.WorkerProfili(makine_id="ayni", isletim_sistemi="W", yh_surumu="t", cpu="c", cpu_cekirdek=1, ram_toplam_b=1)
        b = yurutme.WorkerProfili(makine_id="ayni", isletim_sistemi="W", yh_surumu="t", cpu="c", cpu_cekirdek=1, ram_toplam_b=1)
        self.assertEqual(a.kimlik, b.kimlik)
        eski = {k: v for k, v in a.sozluk().items() if k not in ("worker_id", "kimlik")}
        self.assertEqual(yurutme.WorkerProfili.sozlukten(eski).kimlik, yurutme.WorkerProfili.sozlukten(eski).kimlik)

    def test_cli_worker_id_profil_worker_id_alanidir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ayar = _ayar(Path(tmp))
            verilen = ajan_test.canli_worker_profili(ayar, worker_id=WID_B, makine_etiketi="masaustu")
            self.assertEqual(verilen.worker_id, WID_B)
            self.assertEqual(verilen.makine_id, "masaustu")
            k1 = ajan_test.canli_worker_profili(ayar, worker_id="", makine_etiketi="masaustu").worker_id
            k2 = ajan_test.canli_worker_profili(ayar, worker_id="", makine_etiketi="masaustu").worker_id
            self.assertEqual(k1, k2)
            with self.assertRaises(ValueError):
                ajan_test.canli_worker_profili(ayar, worker_id="desktop-opaque", makine_etiketi="masaustu")


class D8IptalVeYenidenKayit(unittest.TestCase):
    def test_revoke_sonrasi_bayat_lease_canlanmaz(self) -> None:
        c = worker.InMemoryController()
        p, q = _wp(), _wp("laptop", WID_B)
        c.register(p)
        c.register(q)
        istek = worker.TaskRequest("t6", "low_risk", (), 60, "i6")
        eski = c.claim(p.worker_id, istek, now=T0)
        assert eski is not None
        c.revoke(p.worker_id)
        c.register(p)
        with self.assertRaises(worker.StaleLeaseError):
            c.progress(eski, "running", now=T0 + timedelta(seconds=1))
        yeni_q = c.claim(q.worker_id, istek, now=T0 + timedelta(seconds=1))
        self.assertIsNotNone(yeni_q)
        assert yeni_q is not None
        self.assertGreater(yeni_q.fencing_token, eski.fencing_token)
        self.assertNotEqual(yeni_q.lease_id, eski.lease_id)
        self.assertIsNone(c.claim(p.worker_id, istek, now=T0 + timedelta(seconds=2)))
        c.progress(yeni_q, "running", now=T0 + timedelta(seconds=2))


class D9McpZamanAsimi(unittest.TestCase):
    def test_askida_kalan_sunucu_sinirli_surede_sonlanir(self) -> None:
        with ajan_test.TestDeposu(repo_koku=REPO) as depo:
            bas = time.monotonic()
            kanit = depo.mcp_probe(zaman_asimi=1.0, sunucu_komutu=[
                sys.executable, "-c", "import sys,time; sys.stdin.read(); time.sleep(30)"])
            # Sunucu 30 sn uyur; 1 sn zaman aşımı sonrası öldürülmesi sınanan davranıştır.
            self.assertLess(time.monotonic() - bas, 25)  # süre-sınırı: askıda süreç öldürülmeli, 30 sn beklenmemeli
            self.assertFalse(kanit["tool_call_valid"])
            self.assertEqual(kanit["hata_sinifi"], "TimeoutExpired")

    def test_buyuk_stderr_tikanma_yaratmaz(self) -> None:
        with ajan_test.TestDeposu(repo_koku=REPO) as depo:
            kanit = depo.mcp_probe(zaman_asimi=60.0, sunucu_komutu=[
                sys.executable, "-c", "import sys; sys.stdin.read(); sys.stderr.write('x'*3_000_000)"])
            # Pipe tıkansaydı süreç bitmez, sonuç TimeoutExpired olurdu; süreç kendiliğinden bitip geçersiz sayılmalı.
            self.assertNotEqual(kanit["hata_sinifi"], "TimeoutExpired")
            self.assertFalse(kanit["tool_call_valid"])


class D10GercekKanit(unittest.TestCase):
    def test_hook_kaniti_gercek_olay_kaydindan_dogrulanir(self) -> None:
        with ajan_test.TestDeposu(repo_koku=REPO) as depo:
            self.assertFalse(depo.hook_kaniti()["valid"])
            for olay in ajan_test.HOOK_OLAYLARI:
                depo.hook_tetikle(olay)
            self.assertTrue(depo.hook_kaniti()["valid"])
            assert depo.kok is not None
            log = depo.kok / ".yh-harness" / "hook-events.jsonl"
            with log.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"event": "Stop", "run_id": depo.run_id, "proof": "sahte"}) + "\n")
            self.assertFalse(depo.hook_kaniti()["valid"])

    def test_hook_betigi_bozuksa_kanit_gecmez(self) -> None:
        with ajan_test.TestDeposu(repo_koku=REPO) as depo:
            assert depo.kok is not None
            (depo.kok / ".yh-harness" / "hooks" / "record_event.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
            for olay in ajan_test.HOOK_OLAYLARI:
                depo.hook_tetikle(olay)
            self.assertFalse(depo.hook_kaniti()["valid"])

    def test_dry_run_test_kanitini_once_kirmizi_sonra_yesil_ister(self) -> None:
        rapor = ajan_test.dry_run(REPO)
        self.assertTrue(rapor["harness_ok"])
        self.assertTrue(rapor["test_baslangic_kirmizi"])
        self.assertEqual(rapor["test_sonuc"]["calisan"], 2)
        self.assertTrue(rapor["hooks"]["valid"])
        self.assertNotIn("hook_sink_entries", rapor)


class D11WorkerToplama(unittest.TestCase):
    def test_eksik_alanlar_doldurulur_olculmeyen_unknown_kalir(self) -> None:
        w = ajan_test.worker_profili_topla("test-machine", yh_surumu="test", worker_id=WID_A)
        self.assertNotEqual(w.python_surumu, "unknown")
        self.assertNotIn("\\", w.python_yorumlayici)
        self.assertNotIn("/", w.python_yorumlayici)
        for motor, durum in w.ajan_motorlari.items():
            if durum == "installed":
                self.assertEqual(w.ajan_motor_surumleri[motor], "unknown")
        self.assertEqual(w.sandbox_provider_id, "unknown")
        f = ajan_test.worker_profili_topla("test-machine", yh_surumu="test", worker_id=WID_A,
                                           saglayici=sandbox.FakeProvider())
        self.assertEqual((f.sandbox_provider_id, f.izolasyon_sinifi, f.guvenlik_profili),
                         ("fake-test-only", "host_process", "mock-only"))


class D12YerelServis(unittest.TestCase):
    def test_ortak_ayarda_makineye_ozel_omniroute_adresi_reddedilir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp)
            (kok / ".yolharitasi.toml").write_text('[eko]\nomniroute_adres = "http://127.0.0.1:20128"\n', encoding="utf-8")
            with self.assertRaises(YhHata):
                ayar_mod.eko_oku(kok)

    def test_kisi_ayari_yerel_servisleri_okur_ve_denetler(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"YH_EV": tmp}):
            self.assertEqual(ayar_mod.yerel_servis_oku(), ayar_mod.YerelServisAyar())
            (Path(tmp) / "kisi.toml").write_text(
                '[yerel_servis]\nomniroute_adres = "http://127.0.0.1:20128/"\nlm_studio_adres = "http://localhost:1234"\n'
                'degerlendirme_modelleri = ["lm-studio/gemma"]\n', encoding="utf-8")
            y = ayar_mod.yerel_servis_oku()
            self.assertEqual((y.omniroute_adres, y.lm_studio_adres), ("http://127.0.0.1:20128", "http://localhost:1234"))
            self.assertEqual(y.degerlendirme_modelleri, ("lm-studio/gemma",))
            (Path(tmp) / "kisi.toml").write_text('[yerel_servis]\nlm_studio_adres = "http://192.168.1.5:1234"\n',
                                                 encoding="utf-8")
            with self.assertRaises(YhHata):
                ayar_mod.yerel_servis_oku()

    def test_lm_studio_adresi_yapilandirilmadan_cagrilmaz(self) -> None:
        cagrilar: list[str] = []

        def sahte_get(url: str, anahtar: str | None = None, zaman_asimi: int = 8) -> object:
            cagrilar.append(url)
            return {"status": "ok"} if url.endswith("/api/health") else {"data": [{"id": "m"}]}

        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"YH_EV": tmp}), \
                mock.patch.object(omniroute, "_get", sahte_get), mock.patch.object(omniroute, "kasa_oku", return_value="k"):
            (Path(tmp) / "kisi.toml").write_text('[yerel_servis]\nomniroute_adres = "http://127.0.0.1:20128"\n',
                                                 encoding="utf-8")
            durum = omniroute.model_durumlari(_ayar(Path(tmp)))  # type: ignore[arg-type]
        self.assertFalse(any(":1234" in u for u in cagrilar))
        self.assertIsNone(durum["lm_studio"]["adres"])
        self.assertIn("yapılandırılmadı", omniroute.metin(durum))


class D13SaltOkunurGorevler(unittest.TestCase):
    def test_gorevler_dosya_yazmaz_ve_yeni_kayit_turlerini_atlar(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"YH_EV": tmp}):
            (Path(tmp) / "kisi.toml").write_text('[yerel_servis]\ndegerlendirme_modelleri = ["m1"]\n', encoding="utf-8")
            kok = Path(tmp) / "durum"
            gunluk = _gunluk(kok)
            gunluk.parent.mkdir(parents=True)
            gunluk.write_text(json.dumps({"kayit_tipi": "yurutme_yetenek", "model": "m1", "kategori": "kodlama",
                                          "durum": "passed"}) + "\n", encoding="utf-8")
            once = sorted(p.name for p in gunluk.parent.iterdir())
            with mock.patch.object(model_degerlendirme, "katalog_oku", return_value=[{"id": "m1"}, {"id": "m2"}]):
                g = model_degerlendirme.gorevler(_ayar(kok))  # type: ignore[arg-type]
            self.assertEqual(sorted(p.name for p in gunluk.parent.iterdir()), once)
            self.assertIn(("m1", "kodlama"), {(x["model"], x["kategori"]) for x in g})
            self.assertNotIn("m2", {x["model"] for x in g})


class VeriModeliTutarliligi(unittest.TestCase):
    def test_tek_kaynak(self) -> None:
        self.assertIs(sandbox.ISOLATION_CLASSES, yurutme.IZOLASYON_SINIFLARI)
        self.assertIs(sandbox.TEST_STATES, yurutme.DURUMLAR)
        self.assertEqual(model_degerlendirme.gunluk_yolu(_ayar(Path("x"))), Path("x") / "eko" / "model-degerlendirme.jsonl")
        self.assertEqual(model_degerlendirme.ANAHTAR_HEDEFI, omniroute.ANAHTAR_HEDEFI)


if __name__ == "__main__":
    unittest.main()
