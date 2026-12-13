from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))

from yolharitasi import cli
from yolharitasi.eko import ajan_test, model_degerlendirme, yurutme


class AjanTestHarnessTesti(unittest.TestCase):
    def worker(self, makine_id: str) -> yurutme.WorkerProfili:
        return yurutme.WorkerProfili(
            makine_id=makine_id, isletim_sistemi="Windows 11", yh_surumu="0.1-test",
            cpu="test-cpu", cpu_cekirdek=8, ram_toplam_b=32_000_000_000,
            gpu="test-gpu", vram_toplam_b=16_000_000_000,
            ajan_motorlari={"claude-code-cli": "installed"},
            yerel_model_servisleri=("lm-studio",), mcp_servisleri=("yh-test-mcp",),
            ram_kullanilabilir_b=2_500_000_000, vram_kullanilabilir_b=8_000_000_000,
        )

    def test_worker_profili_yurutme_kombinasyonundan_ayri_kimliklidir(self):
        a, b = self.worker("desktop-opaque"), self.worker("laptop-opaque")
        self.assertNotEqual(a.kimlik, b.kimlik)
        self.assertEqual(a.sozluk()["gpu"], "test-gpu")
        self.assertEqual(a.sozluk()["ram_kullanilabilir_b"], 2_500_000_000)

    def test_worker_snapshot_salt_okunur_donanimi_toplar(self):
        worker = ajan_test.worker_profili_topla("test-machine", yh_surumu="test")
        self.assertGreater(worker.cpu_cekirdek, 0)
        self.assertGreater(worker.ram_toplam_b, 0)
        self.assertIn(worker.ajan_motorlari["opencode"], {"installed", "missing"})

    def test_gecici_kok_ana_depo_olursa_yazmadan_reddeder(self):
        ana = Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError), ajan_test.TestDeposu(repo_koku=ana, gecici_kok=ana):
            self.fail("main repo was used as temp root")

    def test_test_deposu_ana_reponun_disinda_ve_secretsizdir(self):
        with ajan_test.TestDeposu(repo_koku=Path(__file__).resolve().parents[1]) as depo:
            self.assertFalse(depo.kok.is_relative_to(Path(__file__).resolve().parents[1]))
            self.assertTrue((depo.kok / "AGENT_TASK.md").is_file())
            self.assertTrue((depo.kok / "skills" / "test-skill" / "SKILL.md").is_file())
            self.assertTrue((depo.kok / "tests" / "test_project.py").is_file())
            self.assertEqual(depo.git_durum(), "")

    def test_mcp_sunucusu_gercek_stdio_tool_cagrisi_kaydi_uretir(self):
        with ajan_test.TestDeposu(repo_koku=Path(__file__).resolve().parents[1]) as depo:
            kanit = depo.mcp_probe()
            self.assertTrue(kanit["tool_call_valid"])
            self.assertEqual(kanit["server_calls"], 1)
            self.assertEqual(len(kanit["evidence_ref"]), 24)

    def test_dry_run_harnessi_dogrular_ama_motor_yetenegi_gecmez(self):
        rapor = ajan_test.dry_run(Path(__file__).resolve().parents[1])
        self.assertTrue(rapor["harness_ok"])
        self.assertEqual(rapor["agent_status"], "blocked")
        self.assertEqual(len(rapor["senaryolar"]), 10)
        self.assertTrue(all(s["durum"] == "blocked" for s in rapor["senaryolar"]))

    def test_canli_komut_guvenli_izolasyon_yoksa_motoru_baslatmadan_engeller(self):
        p = yurutme.YurutmeProfili(
            model="test/model", rol="yazilim", motor="opencode", motor_surumu="unknown",
            saglayici_rotasi="omniroute/local", arac_protokolu="openai-compatible",
            adapter_surumu="1", izin_profili="yh-harness-v1",
        )
        sonuc = ajan_test.canli_on_kosul(p, self.worker("desktop-opaque"), izolasyon_hazir=False)
        self.assertEqual(sonuc["durum"], "blocked")
        self.assertEqual(sonuc["model_cagrisi_alt_sinir"], 2)
        self.assertIsNone(sonuc["model_cagrisi_ust_sinir"])
        self.assertEqual(sonuc["ucretli_cagri_tahmini"], 0)
        self.assertFalse(sonuc["motor_baslatildi"])

    def test_yurutme_ve_worker_kayitlari_ayni_jsonlde_kaydedilir(self):
        with tempfile.TemporaryDirectory() as tmp:
            ayar = type("Ayar", (), {"durum_dizini": Path(tmp)})()
            yurutme.kaydet_kayit(ayar, {"kayit_tipi": "worker_profil", "profil": self.worker("desktop-opaque").sozluk()})
            satir = (Path(tmp) / "eko" / "model-degerlendirme.jsonl").read_text(encoding="utf-8")
            self.assertIn("worker_profil", satir)
            self.assertIn("desktop-opaque", satir)

    def test_worker_kayit_serbest_ve_hassas_alanlari_yazmaz(self):
        with tempfile.TemporaryDirectory() as tmp:
            ayar = type("Ayar", (), {"durum_dizini": Path(tmp)})()
            worker = self.worker("desktop-opaque").sozluk()
            worker["credential"] = "VERY_SECRET"
            yurutme.kaydet_kayit(ayar, {"kayit_tipi": "worker_profil", "profil": worker})
            satir = (Path(tmp) / "eko" / "model-degerlendirme.jsonl").read_text(encoding="utf-8")
            self.assertNotIn("VERY_SECRET", satir)

    def test_provider_route_rejects_url_credentials_and_query_tokens(self):
        with self.assertRaises(ValueError):
            yurutme.YurutmeProfili(
                model="test/model", rol="test", motor="opencode", motor_surumu="1",
                saglayici_rotasi="https://user:pass@example.invalid?token=x", arac_protokolu="native",
                adapter_surumu="1", izin_profili="closed",
            )

    def test_canli_test_izolasyon_engeli_jsonlde_blocked_olarak_kalir(self):
        with tempfile.TemporaryDirectory() as tmp:
            ayar = type("Ayar", (), {"durum_dizini": Path(tmp)})()
            profil = yurutme.YurutmeProfili(
                model="test/model", rol="yazilim", motor="claude-code-cli", motor_surumu="unknown",
                saglayici_rotasi="claude-managed", arac_protokolu="claude-cli-jsonl",
                adapter_surumu="1", izin_profili="closed-v1",
            )
            sonuc = ajan_test.kaydet_canli_engeli(ayar, profil, self.worker("desktop-opaque"))
            self.assertEqual(sonuc["durum"], "blocked")
            kayit = (Path(tmp) / "eko" / "model-degerlendirme.jsonl").read_text(encoding="utf-8")
            self.assertIn('"durum": "blocked"', kayit)
            self.assertIn('"hata_sinifi": "IsolationUnavailable"', kayit)
            self.assertIn('"model_cagrisi_alt_sinir": 2', kayit)

    def test_model_ozeti_worker_ve_ajan_kayitlarini_model_sanmaz(self):
        with tempfile.TemporaryDirectory() as tmp:
            kok = Path(tmp)
            ayar = type("Ayar", (), {"durum_dizini": kok, "kok": kok})()
            yurutme.kaydet_kayit(ayar, {"kayit_tipi": "worker_profil", "profil": self.worker("desktop-opaque").sozluk()})
            yurutme.kaydet_kayit(ayar, {
                "kayit_tipi": "yurutme_yetenek", "profil": yurutme.YurutmeProfili(
                    model="test/model", rol="test", motor="opencode", motor_surumu="1",
                    saglayici_rotasi="local", arac_protokolu="native", adapter_surumu="1", izin_profili="closed",
                ).sozluk(), "kategori": "mcp", "durum": "blocked", "kanit_referanslari": [],
            })
            self.assertEqual(model_degerlendirme.ozet(ayar)["modeller"], {})

    def test_cli_dry_run_komutu_canli_bayragindan_ayridir(self):
        dry = cli._ayristirici().parse_args(["eko", "ajan-test", "--json"])
        live = cli._ayristirici().parse_args([
            "eko", "ajan-test", "--canli", "--motor", "opencode", "--model", "test/model",
            "--rota", "omniroute/local", "--worker-id", "a" * 32,
        ])
        self.assertFalse(dry.canli)
        self.assertTrue(live.canli)


if __name__ == "__main__":
    unittest.main()
