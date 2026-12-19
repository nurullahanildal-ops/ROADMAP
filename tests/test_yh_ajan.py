"""Ortak `yh_ajan` çekirdek testleri (Claude, Codex, Gemini/agy, OpenCode, DirectHTTP + yönlendirici + kota)."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yh_ajan.adaptorler import (
    ClaudeAdaptoru,
    CodexAdaptoru,
    GeminiAdaptoru,
    OpenCodeAdaptoru,
    claude_stream_json_cevir,
)
from yh_ajan.kota import KotaDefteri
from yh_ajan.tipler import AjanIstegi, AjanOlay, SaglayiciDurumu
from yh_ajan.yonlendirici import YonlendirmePolitikasi, calistir, rotala


class _SahteSurec:
    def __init__(self, satirlar: list[str], rc: int = 0) -> None:
        self.pid = 424242
        self.stdin = io.StringIO()
        self.stdout = io.StringIO("".join(s + "\n" for s in satirlar))
        self._rc = rc
        self._bitti = False

    def poll(self) -> int | None:
        return self._rc if self._bitti else None

    def wait(self) -> int:
        self._bitti = True
        return self._rc

    def kill(self) -> None:
        self._bitti = True


class AdaptorTesti(unittest.TestCase):
    def test_codex_canli_olay_ve_sonuc(self) -> None:
        ad = CodexAdaptoru()
        durum: dict = {}
        olaylar: list[AjanOlay] = []
        satirlar = [
            json.dumps({"type": "item.started", "item": {"type": "command_execution", "command": "pytest -q"}}),
            json.dumps({"type": "item.completed", "item": {"type": "command_execution", "aggregated_output": "3 passed"}}),
            json.dumps({"type": "item.started", "item": {"type": "file_change", "changes": [{"path": "app.py"}]}}),
            json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Tamamlandı: 3/3 test yeşil."}}),
            json.dumps(
                {"type": "turn.completed", "usage": {"input_tokens": 1200, "cached_input_tokens": 300, "output_tokens": 250}}
            ),
        ]
        for s in satirlar:
            olaylar.extend(ad.satir_coz(s, durum))
        sonuc = ad.sonuc_topla("\n".join(satirlar), durum, 0)
        self.assertTrue(sonuc.ok)
        self.assertEqual(sonuc.motor, "codex")
        self.assertEqual(sonuc.ozet, "Tamamlandı: 3/3 test yeşil.")
        self.assertEqual(sonuc.araclar, ("Bash", "Edit"))
        self.assertEqual(sonuc.kullanim["token"], 1500)
        self.assertEqual(sonuc.kullanim["cikti"], 250)
        self.assertTrue(any(o.tur == "tool_start" and o.arac == "Bash" for o in olaylar))

        # Claude stream-json uyumluluk çevirimi
        csj = claude_stream_json_cevir(sonuc)
        self.assertIn('"tool_use"', csj)
        self.assertIn("Tamamlandı: 3/3 test yeşil.", csj)

    def test_gemini_agy_komut_ve_stream(self) -> None:
        ad = GeminiAdaptoru()
        with tempfile.TemporaryDirectory() as t:
            istek = AjanIstegi(istem="test et", calisma_dizini=Path(t), motor="gemini", efor="high", izin_kipi="auto")
            cmd = ad.komut_kur(istek, "gemini-4-neon", ozel_komut="C:/bin/agy.exe")
            self.assertIn("-p", cmd)
            self.assertIn("stream-json", cmd)
            self.assertIn("gemini-4-neon", cmd)
            self.assertIn("--mode", cmd)
            self.assertIn("auto", cmd)

        durum: dict = {}
        olaylar = []
        satirlar = [
            json.dumps({"type": "tool_use", "tool_name": "Read", "parameters": {"file_path": "a/b.py"}}),
            json.dumps({"type": "tool_result", "output": "ok"}),
            json.dumps({"type": "message", "role": "assistant", "content": "Bitti: b.py güncellendi."}),
            json.dumps(
                {"type": "result", "model": "gemini-4-neon", "stats": {"input_tokens": 800, "output_tokens": 120, "cached": 100}}
            ),
        ]
        for s in satirlar:
            olaylar.extend(ad.satir_coz(s, durum))
        sonuc = ad.sonuc_topla("\n".join(satirlar), durum, 0)
        self.assertTrue(sonuc.ok)
        self.assertEqual(sonuc.araclar, ("Read",))
        self.assertEqual(sonuc.model, "gemini-4-neon")
        self.assertEqual(sonuc.kullanim["token"], 900)

    def test_gemini_agy_yerel_event_semasi_ve_p_argumani(self) -> None:
        ad = GeminiAdaptoru()
        self.assertFalse(ad.istem_stdin)
        with tempfile.TemporaryDirectory() as t:
            istek = AjanIstegi(istem="test et", calisma_dizini=Path(t), motor="gemini", efor="medium", izin_kipi="auto")
            cmd = ad.komut_kur(istek, "gemini-4-hydrogen", ozel_komut="C:/bin/agy.exe")
            p_idx = cmd.index("-p")
            self.assertEqual(cmd[p_idx + 1], "test et")
            self.assertLess(cmd.index("--output-format"), p_idx)
            self.assertIn("--dangerously-skip-permissions", cmd)

        durum: dict = {}
        satirlar = [
            json.dumps({"event": "init", "init": {"model": "gemini-4-hydrogen"}}),
            json.dumps({"event": "step_update", "step_update": {
                "step_type": "tool", "state": "ACTIVE", "tool_name": "read_file",
                "tool_info": {"name": "read_file", "parameters": {"Path": "C:/repo/pyproject.toml"}},
            }}),
            json.dumps({"event": "step_update", "step_update": {
                "step_type": "tool", "state": "DONE", "tool_name": "read_file",
                "tool_info": {"name": "read_file", "output": "41 lines"},
            }}),
            json.dumps({"event": "step_update", "step_update": {
                "step_type": "agent_response", "state": "ACTIVE", "text_delta": "Tamamlandı",
            }}),
            json.dumps({"event": "result", "result": {
                "status": "SUCCESS", "response": "Tamamlandı\n",
                "usage": {"input_tokens": 1000, "output_tokens": 50, "cache_read_tokens": 200},
            }}),
        ]
        olaylar = [e for s in satirlar for e in ad.satir_coz(s, durum)]
        sonuc = ad.sonuc_topla("\n".join(satirlar), durum, 0)
        self.assertTrue(sonuc.ok)
        self.assertEqual(sonuc.model, "gemini-4-hydrogen")
        self.assertEqual(sonuc.ozet, "Tamamlandı")
        self.assertEqual(sonuc.araclar, ("read_file",))
        self.assertEqual(sonuc.kullanim["token"], 1200)
        self.assertTrue(any(o.tur == "tool_start" and o.arac == "read_file" and o.ayrinti == "pyproject.toml" for o in olaylar))
        self.assertTrue(any(o.tur == "tool_end" and o.arac == "read_file" for o in olaylar))

    def test_opencode_uzun_istem_dosya_ile_ve_canli_olay(self) -> None:
        ad = OpenCodeAdaptoru()
        with tempfile.TemporaryDirectory() as t:
            gecici = Path(t) / "tmp"
            gecici.mkdir()
            uzun = "x" * 9500
            istek = AjanIstegi(istem=uzun, calisma_dizini=Path(t), motor="opencode")
            cmd = ad.komut_kur(istek, "omniroute/cfp/openai/gpt-oss-120b", ozel_komut="opencode", gecici_dizin=gecici)
            self.assertIn("--file", cmd)
            self.assertTrue((gecici / "yh_istem.md").is_file())
            self.assertIn("--auto", cmd)

        durum: dict = {}
        satirlar = [
            json.dumps({
                "type": "tool_use",
                "part": {"tool": "read", "state": {"input": {"path": "x.py"}, "status": "completed", "output": "ok"}},
            }),
            json.dumps({
                "type": "step_finish",
                "part": {
                    "modelID": "cfp/openai/gpt-oss-120b",
                    "tokens": {"input": 500, "output": 90, "cache": {"read": 20, "write": 0}},
                },
            }),
            json.dumps({"type": "text", "part": {"text": "Özet tamam."}}),
        ]
        olaylar = [e for s in satirlar for e in ad.satir_coz(s, durum)]
        sonuc = ad.sonuc_topla("\n".join(satirlar), durum, 0)
        self.assertTrue(sonuc.ok)
        self.assertEqual(sonuc.araclar, ("read",))
        self.assertEqual(sonuc.ozet, "Özet tamam.")
        self.assertTrue(any(o.tur == "tool_start" and o.arac == "read" for o in olaylar))

    def test_claude_rate_limit_olayi(self) -> None:
        ad = ClaudeAdaptoru()
        durum: dict = {}
        s = json.dumps({"type": "rate_limit_event", "rateLimitType": "five_hour", "utilization": 0.98, "resetsAt": 1900000000})
        olaylar = ad.satir_coz(s, durum)
        self.assertEqual(len(olaylar), 1)
        self.assertEqual(olaylar[0].tur, "rate_limit")
        self.assertAlmostEqual(durum["limitler"]["five_hour"]["utilization"], 98.0)


class YonlendiriciVeKotaTesti(unittest.TestCase):
    def test_local_only_buluta_ve_omniroute_cikmaz(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kd = KotaDefteri(Path(t) / "kota.json")
            pol = YonlendirmePolitikasi.ayardan({"merkez": {"arac_guvenilir": ["Qwen4-35B-A3B-UD-IQ2_XS"]}}, {})
            istek = AjanIstegi(istem="gizli not", calisma_dizini=Path(t), gizlilik="LOCAL_ONLY", arac_gerekli=True)
            karar = rotala(istek, pol, kd)
            self.assertIsNotNone(karar.secilen)
            assert karar.secilen is not None
            self.assertEqual(karar.secilen.katman, "k0a_yerel")
            self.assertFalse(karar.secilen.dis)
            self.assertEqual(karar.yedekler, ())

            # Araç doğrulanmamışsa yazma işi reddedilir, buluta kaçmaz
            pol_guvensiz = YonlendirmePolitikasi.ayardan({}, {})
            karar2 = rotala(istek, pol_guvensiz, kd)
            self.assertIsNone(karar2.secilen)
            self.assertEqual(karar2.red_kodu, "local_only_yerel_yok")

    def test_kota_dolunca_siradaki_saglayiciya_gecer_ve_failover_calisir(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kd = KotaDefteri(Path(t) / "kota.json")
            pol = YonlendirmePolitikasi.ayardan(
                {"kos": {"motor": "oto", "motor_sirasi": ["claude", "gemini", "codex", "opencode"]}},
                {"araclar": {"claude": "claude", "gemini": "agy", "codex": "codex", "opencode": "opencode"}},
            )
            yoklama = {
                m: SaglayiciDurumu(m, True, m, "1.0", True)
                for m in ("claude", "gemini", "codex", "opencode")
            }
            cagrilar: list[list[str]] = []

            def sahte_popen(cmd: list[str], **_kw: object) -> _SahteSurec:
                cagrilar.append(cmd)
                if "claude" in cmd[0]:
                    hata_satir = json.dumps({"type": "result", "is_error": True, "result": "429 rate limit reached"})
                    return _SahteSurec([hata_satir], rc=1)
                if "codex" in cmd[0]:
                    return _SahteSurec([
                        json.dumps({"type": "item.started", "item": {"type": "file_change", "changes": [{"path": "x.py"}]}}),
                        json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Codex tamamladı."}}),
                        json.dumps({"type": "turn.completed", "usage": {"input_tokens": 500, "output_tokens": 80}}),
                    ], rc=0)
                return _SahteSurec([
                    json.dumps({"type": "tool_use", "tool_name": "Edit", "parameters": {"file_path": "x.py"}}),
                    json.dumps({"type": "result", "model": "gemini-4-neon", "response": "Gemini tamamladı."}),
                ], rc=0)

            # Kod/hata ayıklama işinde Claude limiti dolunca sabit Gemini yerine Codex seçilir
            istek = AjanIstegi(istem="kodu düzelt", calisma_dizini=Path(t), motor="oto", boyut="L", yerel_siniflandirici=False)
            olaylar: list[AjanOlay] = []
            with mock.patch.dict(os.environ, {"YH_EV": t}):
                sonuc = calistir(
                    istek,
                    politika=pol,
                    kota=kd,
                    olay_cb=olaylar.append,
                    yoklama=yoklama,
                    surec_baslatici=sahte_popen,
                )
            self.assertTrue(sonuc.ok)
            self.assertEqual(sonuc.motor, "codex")
            self.assertEqual(sonuc.ozet, "Codex tamamladı.")
            self.assertTrue(len(sonuc.denemeler) >= 1)
            # Görsel / araştırma işinde ise Gemini Neon seçilir
            karar_gorsel = rotala(
                AjanIstegi(
                    istem="ekran görüntüsünü incele ve UI layout hatasını bul",
                    calisma_dizini=Path(t),
                    motor="oto",
                    boyut="L",
                    yerel_siniflandirici=False,
                ),
                pol,
                kd,
                yoklama=yoklama,
            )
            self.assertIsNotNone(karar_gorsel.secilen)
            assert karar_gorsel.secilen is not None
            self.assertEqual(karar_gorsel.secilen.motor, "gemini")
            self.assertEqual(karar_gorsel.secilen.katman, "k2_neon")

    def test_butce_freni_ucretli_katmanlari_atlar(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kd = KotaDefteri(Path(t) / "kota.json")
            kd.basari_kaydet("claude", maliyet_usd=18.5)
            pol = YonlendirmePolitikasi.ayardan(
                {"merkez": {"arac_guvenilir": ["cfp/openai/gpt-oss-120b"]}},
                {},
            )
            istek = AjanIstegi(istem="düzelt", calisma_dizini=Path(t), motor="oto", arac_gerekli=True)
            karar = rotala(istek, pol, kd)
            self.assertIsNotNone(karar.secilen)
            assert karar.secilen is not None
            self.assertEqual(karar.secilen.katman, "k0b_omniroute")
            self.assertEqual(karar.secilen.motor, "opencode")

    def test_gizli_deger_dis_saglayiciya_gitmez(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kd = KotaDefteri(Path(t) / "kota.json")
            pol = YonlendirmePolitikasi.ayardan({}, {"araclar": {"claude": "claude"}})
            istek = AjanIstegi(istem="Anahtar: sk-proj-ABCDEFGHIJKLMNOPQRSTUVWXYZ12345", calisma_dizini=Path(t), motor="claude")
            sonuc = calistir(istek, politika=pol, kota=kd)
            self.assertFalse(sonuc.ok)
            self.assertEqual(sonuc.hata_sinifi, "gizlilik")

    def test_ikinci_gorus_birincil_motoru_dislar(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kd = KotaDefteri(Path(t) / "kota.json")
            pol = YonlendirmePolitikasi.ayardan({}, {})
            istek = AjanIstegi(
                istem="incele",
                calisma_dizini=Path(t),
                motor="oto",
                dislanacak_motorlar=("claude",),
                yerel_siniflandirici=False,
            )
            karar = rotala(istek, pol, kd)
            self.assertIsNotNone(karar.secilen)
            assert karar.secilen is not None
            self.assertNotEqual(karar.secilen.motor, "claude")

    def test_hibrit_secici_gorev_turu_kota_ve_ogrenme(self) -> None:
        from yh_ajan.secici import YetenekDefteri

        with tempfile.TemporaryDirectory() as t:
            kd = KotaDefteri(Path(t) / "kota.json")
            yd = YetenekDefteri(Path(t) / "yetenek.json")
            pol = YonlendirmePolitikasi.ayardan(
                {"kos": {"motor": "oto", "motor_sirasi": ["claude", "gemini", "codex", "opencode"]}},
                {},
            )
            yoklama = {m: SaglayiciDurumu(m, True, m, "1.0", True) for m in ("claude", "gemini", "codex", "opencode")}

            # 1) Claude kotası %88'e çıkınca sert limite (95%) varmadan hata ayıklama işi Codex'e kayar
            kd.limit_kaydet("claude", {"five_hour": {"utilization": 88.0, "resetsAt": 9_999_999_999.0}})
            k_hata = rotala(
                AjanIstegi(
                    istem="traceback kök nedenini bul ve testi onar",
                    calisma_dizini=Path(t),
                    boyut="L",
                    yerel_siniflandirici=False,
                ),
                pol, kd, yoklama=yoklama, yetenek=yd,
            )
            self.assertIsNotNone(k_hata.secilen)
            assert k_hata.secilen is not None
            self.assertEqual(k_hata.secilen.motor, "codex")
            self.assertIsNotNone(k_hata.profil)
            assert k_hata.profil is not None
            self.assertEqual(k_hata.profil.is_turu, "hata_ayiklama")

            # 2) Sıcak yerel LLM belirsiz istemi sınıflandırır
            k_llm = rotala(
                AjanIstegi(istem="buna bir göz at", calisma_dizini=Path(t), boyut="M", yerel_siniflandirici=True),
                pol, kd, yoklama=yoklama, yetenek=yd,
                yerel_bulucu=lambda _p: ("http://127.0.0.1:8091/v1", "Qwen4-35B-A3B"),
                yerel_siniflayici=lambda _i, _a, _m: ("gorsel_ui", "L", "ekran analizi"),
            )
            self.assertIsNotNone(k_llm.secilen)
            assert k_llm.secilen is not None
            self.assertEqual(k_llm.secilen.motor, "gemini")
            self.assertEqual(k_llm.secilen.katman, "k2_neon")
            assert k_llm.profil is not None
            self.assertEqual(k_llm.profil.kaynak, "yerel_llm")

            # 3) EMA öğrenme: Codex tekrar tekrar başarısız olursa bir sonraki kod işinde Gemini öne geçer
            for _ in range(8):
                yd.sonuc_kaydet("codex", "", "kod_yazma", False, sure_sn=180.0)
                yd.sonuc_kaydet("gemini", "gemini-4-neon", "kod_yazma", True, sure_sn=12.0)
            kd.limit_kaydet("claude", {"seven_day": {"utilization": 100.0, "resetsAt": 9_999_999_999.0}})
            k_ogr = rotala(
                AjanIstegi(istem="Python modülü ve testini yaz", calisma_dizini=Path(t), boyut="L", yerel_siniflandirici=False),
                pol, kd, yoklama=yoklama, yetenek=yd,
            )
            self.assertIsNotNone(k_ogr.secilen)
            assert k_ogr.secilen is not None
            self.assertEqual(k_ogr.secilen.motor, "gemini")

            # 4) onceki_motor farklı sağlayıcıya yönlendirir (çapraz inceleme)
            k_capraz = rotala(
                AjanIstegi(
                    istem="diff incele ve regresyon denetimi yap",
                    calisma_dizini=Path(t),
                    kod_inceleme=True,
                    onceki_motor="gemini",
                    yerel_siniflandirici=False,
                ),
                pol, kd, yoklama=yoklama, yetenek=YetenekDefteri(Path(t) / "yetenek2.json"),
            )
            self.assertIsNotNone(k_capraz.secilen)
            assert k_capraz.secilen is not None
            self.assertEqual(k_capraz.secilen.motor, "codex")

    def test_saglayici_esitligi_oturum_yasak_yol_ve_devir(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            gizli = kok / ".env"
            gizli.write_text("SAFE=1\n", encoding="utf-8")
            img = kok / "ekran.png"
            img.write_bytes(b"\x89PNG\r\n\x1a\n")

            # 1) Codex resume + image + subagents + thread_id
            codex = CodexAdaptoru()
            cmd_cx = codex.komut_kur(
                AjanIstegi(
                    istem="incele", calisma_dizini=kok, motor="codex", oturum_kimligi="thr-1",
                    gorseller=(str(img),), kademe="T3_derin",
                ),
                "",
                ozel_komut="codex",
            )
            self.assertEqual(cmd_cx[1:4], ["exec", "resume", "thr-1"])
            self.assertIn("--subagents", cmd_cx)
            self.assertIn("-i", cmd_cx)
            dur_cx: dict = {}
            codex.satir_coz(json.dumps({"type": "thread.started", "thread_id": "thr-99"}), dur_cx)
            self.assertEqual(codex.sonuc_topla("", dur_cx, 0).oturum_kimligi, "thr-99")

            # 2) Gemini agy conversation + sandbox + conversation_id
            gem = GeminiAdaptoru()
            cmd_gm = gem.komut_kur(
                AjanIstegi(
                    istem="düzelt", calisma_dizini=kok, motor="gemini", oturum_kimligi="conv-7",
                    yasak_yollar=(".env",),
                ),
                "gemini-4-neon",
                ozel_komut="C:/bin/agy.exe",
            )
            self.assertIn("--conversation", cmd_gm)
            self.assertIn("conv-7", cmd_gm)
            self.assertIn("--sandbox", cmd_gm)
            dur_gm: dict = {}
            gem.satir_coz(json.dumps({"event": "init", "init": {"model": "gemini-4-neon", "conversation_id": "conv-7"}}), dur_gm)
            self.assertEqual(gem.sonuc_topla("", dur_gm, 0).oturum_kimligi, "conv-7")

            # 3) OpenCode session + sessionID
            oc = OpenCodeAdaptoru()
            cmd_oc = oc.komut_kur(
                AjanIstegi(istem="test", calisma_dizini=kok, motor="opencode", oturum_kimligi="ses-5"),
                "omniroute/cfp/openai/gpt-oss-120b",
                ozel_komut="opencode",
            )
            self.assertIn("--session", cmd_oc)
            self.assertIn("ses-5", cmd_oc)

            # 4) YasakYolBekcisi: Codex/Gemini yasak dosyaya yazarsa otomatik geri alınır ve guvenlik hatası döner
            kd = KotaDefteri(kok / "kota.json")
            pol = YonlendirmePolitikasi.ayardan({}, {"araclar": {"codex": "codex", "claude": "claude", "gemini": "agy"}})
            yoklama = {m: SaglayiciDurumu(m, True, m, "1.0", True) for m in ("claude", "gemini", "codex")}

            def bozan_popen(_cmd: list[str], **_kw: object) -> _SahteSurec:
                gizli.write_text("BOZULDU=1\n", encoding="utf-8")
                ok_satir = json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "tamam"}})
                return _SahteSurec([ok_satir], rc=0)

            with mock.patch.dict(os.environ, {"YH_EV": t}):
                sonuc_g = calistir(
                    AjanIstegi(
                        istem="kod yaz", calisma_dizini=kok, motor="codex", yasak_yollar=(".env",),
                        gecis_izinli=False, yerel_siniflandirici=False,
                    ),
                    politika=pol, kota=kd, yoklama=yoklama, surec_baslatici=bozan_popen,
                )
            self.assertFalse(sonuc_g.ok)
            self.assertEqual(sonuc_g.hata_sinifi, "guvenlik")
            self.assertIn(".env", sonuc_g.ihlal_yollari)
            self.assertEqual(gizli.read_text(encoding="utf-8"), "SAFE=1\n")

            # 5) Çapraz sağlayıcı devri: Claude 429 verince Codex isteminde devir notu taşınır
            giden_stdin: list[str] = []

            class _KayitSurec(_SahteSurec):
                def __init__(self, satirlar: list[str], rc: int = 0) -> None:
                    super().__init__(satirlar, rc=rc)

                    class _IzliIO(io.StringIO):
                        def close(self_io) -> None:
                            giden_stdin.append(self_io.getvalue())
                            super().close()

                    self.stdin = _IzliIO()

            def devir_popen(cmd: list[str], **_kw: object) -> _SahteSurec:
                if "claude" in cmd[0]:
                    return _KayitSurec([json.dumps({"type": "result", "is_error": True, "result": "429 rate limit"})], rc=1)
                ok_s = json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Codex bitirdi"}})
                return _KayitSurec([ok_s], rc=0)

            with mock.patch.dict(os.environ, {"YH_EV": t}):
                sonuc_d = calistir(
                    AjanIstegi(
                        istem="Python testini düzelt",
                        calisma_dizini=kok,
                        motor="claude",
                        boyut="L",
                        yerel_siniflandirici=False,
                    ),
                    politika=pol, kota=KotaDefteri(kok / "kota2.json"), yoklama=yoklama, surec_baslatici=devir_popen,
                )
            self.assertTrue(sonuc_d.ok)
            self.assertEqual(sonuc_d.motor, "codex")
            self.assertTrue(any("[SAGLAYICI DEVRI: önceki motor=claude (limit)]" in s for s in giden_stdin))


class AltiIyilestirmeVeStrataTesti(unittest.TestCase):
    def test_codex_jsonl_model_ayiklama_ve_kademe_esleme(self) -> None:
        ad = CodexAdaptoru()
        durum: dict[str, object] = {}
        ad.satir_coz(json.dumps({"type": "session.configured", "model": "gpt-5.4-codex"}), durum)
        ad.satir_coz(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "bitti"}}), durum)
        sonuc = ad.sonuc_topla("", durum, 0)
        self.assertEqual(sonuc.model, "gpt-5.4-codex")

        pol = YonlendirmePolitikasi.ayardan(
            {"kos": {"codex_model_haiku": "gpt-5.4-mini", "codex_model_opus": "gpt-5.4-pro"}},
            kisi_toml={},
        )
        self.assertEqual(pol.model_esleme["codex"]["haiku"], "gpt-5.4-mini")
        self.assertEqual(pol.model_esleme["codex"]["opus"], "gpt-5.4-pro")

        # Regresyon: --approve-for-me ile --sandbox birlikte gonderilmemeli (Codex CLI exit 2)
        cmd_yaz = ad.komut_kur(AjanIstegi(istem="duzelt", calisma_dizini=Path("."), izin_kipi="auto"), "", ozel_komut="codex")
        self.assertIn("--approve-for-me", cmd_yaz)
        self.assertNotIn("--sandbox", cmd_yaz)
        cmd_oku = ad.komut_kur(AjanIstegi(istem="oku", calisma_dizini=Path("."), salt_okuma=True), "", ozel_komut="codex")
        self.assertIn("--sandbox", cmd_oku)
        self.assertNotIn("--approve-for-me", cmd_oku)

    def test_strata_adres_politikasi_ve_canli_uc_kesfi(self) -> None:
        from yh_ajan.secici import canli_yerel_uc_bul

        pol = YonlendirmePolitikasi.ayardan(
            {},
            kisi_toml={"yerel_servis": {"strata_adres": "http://127.0.0.1:8080"}},
        )
        self.assertEqual(pol.strata_adres, "http://127.0.0.1:8080/v1")

        istenen_url: list[str] = []

        class _SahteYanit:
            def __init__(self, veri: dict[str, object]) -> None:
                self._b = json.dumps(veri).encode("utf-8")

            def read(self) -> bytes:
                return self._b

            def __enter__(self) -> _SahteYanit:
                return self

            def __exit__(self, *_a: object) -> None:
                return None

        def sahte_urlopen(req: object, timeout: float = 0.4) -> _SahteYanit:
            url = getattr(req, "full_url", str(req))
            istenen_url.append(url)
            if ":8080/" in url:
                return _SahteYanit({"data": [{"id": "qwen4-35b-a3b-compact"}]})
            raise OSError("kapali")

        with mock.patch("urllib.request.urlopen", side_effect=sahte_urlopen):
            bulunan = canli_yerel_uc_bul(pol)
        self.assertEqual(bulunan, ("http://127.0.0.1:8080/v1", "qwen4-35b-a3b-compact"))
        self.assertTrue(any(":8080/v1/models" in u for u in istenen_url))

    def test_kod_izi_kardes_yh_ajan_degisikligini_yakalar(self) -> None:
        import subprocess

        from yolharitasi import kos

        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            subprocess.run(["git", "init", "-q"], cwd=kok, check=True)
            subprocess.run(["git", "config", "user.email", "t@t.local"], cwd=kok, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=kok, check=True)
            yh_d = kok / "motor" / "yolharitasi"
            aj_d = kok / "motor" / "yh_ajan"
            yh_d.mkdir(parents=True)
            aj_d.mkdir(parents=True)
            (yh_d / "a.py").write_text("x = 1\n", encoding="utf-8")
            (aj_d / "s.py").write_text("y = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=kok, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "ilk"], cwd=kok, check=True)

            iz1 = kos.kod_izi(yh_d)
            # Commit'siz değişiklik izi değiştirmez
            (aj_d / "s.py").write_text("y = 2\n", encoding="utf-8")
            self.assertEqual(kos.kod_izi(yh_d), iz1)
            # yh_ajan commit'lenince iz değişir (sürücü kendini yeniler)
            subprocess.run(["git", "add", "."], cwd=kok, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "yh_ajan guncelle"], cwd=kok, check=True)
            iz2 = kos.kod_izi(yh_d)
            self.assertNotEqual(iz2, iz1)
            self.assertIn(":", iz2)

    def test_eval_cli_coklu_motor_ve_kalibre_yaz(self) -> None:
        from yolharitasi import cli, degerlendirme

        p = cli._ayristirici()
        a = p.parse_args(["eval", "--motor", "codex", "--gorev", "a01", "--kalibre"])
        self.assertEqual(a.motor, "codex")
        self.assertTrue(a.kalibre)
        b = p.parse_args(["eval", "--motor", "gemini", "--model", "gemini-4-hydrogen"])
        self.assertEqual(b.motor, "gemini")

        from yh_ajan import YetenekDefteri

        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"YH_EV": t}):
            sonuc = {
                "motor": "codex",
                "model": "sonnet",
                "gercek_model": "gpt-5.4-codex",
                "ozet": {
                    "arac": {"gecti": 1, "toplam": 1, "oran": 1.0},
                    "kod": {"gecti": 1, "toplam": 1, "oran": 1.0},
                },
            }
            mesaj = degerlendirme.kalibre_yaz(sonuc)
            self.assertIn("codex/gpt-5.4-codex", mesaj)
            veri = YetenekDefteri().durum_oku()
            self.assertIn("codex|gpt-5.4-codex", veri["eval"])

    def test_canli_metni_ve_yetenek_kaydi(self) -> None:
        from types import SimpleNamespace

        from yh_ajan import YetenekDefteri
        from yolharitasi import kos

        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"YH_EV": t}):
            kok = Path(t)
            dur = kok / "_durum"
            dur.mkdir(parents=True)
            ayar = SimpleNamespace(
                kok=kok,
                kod_kok=kok,
                harita_dizini=kok,
                durum_dizini=dur,
                ham={"proje": {"ad": "t", "kod": "T"}, "kos": {"motor": "oto"}},
            )
            canli_madde = {
                "id": "m1",
                "kod": "T-1",
                "baslangic": 40.0,
                "motor": "codex",
                "model": "gpt-5.4-codex",
                "secim_neden": "hata_ayiklama, skor=0.89",
            }
            (dur / "kos_canli.json").write_text(
                json.dumps({"guncelleme": 100.0, "madde": canli_madde}, ensure_ascii=False),
                encoding="utf-8",
            )
            metin = kos.canli_metni(ayar, saat=lambda: 100.0)  # type: ignore[arg-type]
            self.assertIn("motor codex", metin)
            self.assertIn("hata_ayiklama, skor=0.89", metin)

            sahte_madde = SimpleNamespace(id="m1", kod="T-1", baslik="Traceback hatasını düzelt", deger=lambda k: "M")
            kos._yetenek_kaydet(ayar, sahte_madde, canli_madde, {"sure": 42}, basarili=True)  # type: ignore[arg-type]
            yd = YetenekDefteri()
            veri = yd.durum_oku()
            self.assertIn("codex|gpt-5.4-codex|hata_ayiklama", veri["kayitlar"])
            self.assertEqual(veri["kayitlar"]["codex|gpt-5.4-codex|hata_ayiklama"]["sayi"], 1)

    def test_varez_yerel_profil_ve_direct_tool_loop(self) -> None:
        from yh_ajan import DirectToolLoop

        pol = YonlendirmePolitikasi(
            motor="oto",
            motor_sirasi=("claude", "gemini", "codex", "opencode"),
            yerel_http_adres="http://127.0.0.1:8091/v1",
            yerel_http_model="Qwen4-35B-A3B-UD-IQ2_XS",
            profil="varez_yerel",
        )
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            kd = KotaDefteri(kok / "kota.json")
            # S/M basit kodlama işinde VAREZ yerel-önce profili OpenCode'suz direct_http seçer
            k_sm = rotala(
                AjanIstegi(istem="hesap.py hatasını düzelt", calisma_dizini=kok, boyut="S", gorev_turu="hata_ayiklama"),
                pol,
                kd,
            )
            self.assertIsNotNone(k_sm.secilen)
            assert k_sm.secilen is not None
            self.assertEqual(k_sm.secilen.motor, "direct_http")
            self.assertEqual(k_sm.secilen.katman, "k0a_yerel")
            self.assertTrue(k_sm.secilen.araclar_izinli)

            # L mimari işinde bulut (Claude) önde kalır
            k_l = rotala(
                AjanIstegi(istem="Tüm mimariyi tasarla", calisma_dizini=kok, boyut="L", gorev_turu="mimari"),
                pol,
                kd,
            )
            self.assertIsNotNone(k_l.secilen)
            assert k_l.secilen is not None
            self.assertEqual(k_l.secilen.motor, "claude")

            # DirectToolLoop: dosya_oku -> dosya_duzenle -> final yanıt (sahte HTTP ile)
            (kok / "a.py").write_text("x = 1\n", encoding="utf-8")
            yanitlar = iter([
                {
                    "model": "Qwen4-35B-A3B-UD-IQ2_XS",
                    "usage": {"prompt_tokens": 50, "completion_tokens": 20},
                    "choices": [{
                        "message": {
                            "content": "",
                            "reasoning_content": "Once dosyayi okuyayim.",
                            "tool_calls": [{
                                "id": "c1",
                                "type": "function",
                                "function": {
                                    "name": "dosya_duzenle",
                                    "arguments": json.dumps({"yol": "a.py", "eski": "x = 1", "yeni": "x = 2"}),
                                },
                            }],
                        }
                    }],
                },
                {
                    "model": "Qwen4-35B-A3B-UD-IQ2_XS",
                    "usage": {"prompt_tokens": 80, "completion_tokens": 15},
                    "choices": [{"message": {"content": "a.py güncellendi."}}],
                },
            ])
            giden_govdeler: list[dict[str, object]] = []

            def sahte_istek(govde: dict[str, object], _z: float) -> dict[str, object]:
                giden_govdeler.append(govde)
                return next(yanitlar)

            loop = DirectToolLoop("http://127.0.0.1:8091/v1")
            with mock.patch.object(loop, "_istek_at", side_effect=sahte_istek):
                sonuc = loop.calistir(
                    AjanIstegi(istem="a.py'yi 2 yap", calisma_dizini=kok, gorev_turu="kod", efor="medium"),
                    "Qwen4-35B-A3B-UD-IQ2_XS",
                )
            self.assertTrue(sonuc.ok)
            self.assertEqual((kok / "a.py").read_text(encoding="utf-8").strip(), "x = 2")
            self.assertEqual(sonuc.araclar, ("dosya_duzenle",))
            # 2. turda reasoning_content geçmişte korunmalı
            ikinci_mesajlar = giden_govdeler[1]["messages"]
            assert isinstance(ikinci_mesajlar, list)
            self.assertTrue(any(m.get("reasoning_content") == "Once dosyayi okuyayim." for m in ikinci_mesajlar))

    def test_direct_http_motoru_sse_akis_ve_ses_onceligi(self) -> None:
        import time
        from types import SimpleNamespace

        from yh_ajan import DirectToolLoop
        from yh_ajan.yerel_dongu import _arac_uygula, _ses_aktif_mi
        from yolharitasi.ajan_motoru import DirectHttpMotoru, motor_adla

        # 1) yh kos DirectHttpMotoru tanınır ve doğru komut üretir
        m = motor_adla("direct_http")
        self.assertIsInstance(m, DirectHttpMotoru)
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            (kok / "ornek_modul.py").write_text("def merhaba(): pass\n", encoding="utf-8")
            ayar = SimpleNamespace(
                kod_kok=kok,
                ham={"kos": {"motor": "direct_http"}, "merkez": {"yerel_model": "Qwen4-35B-A3B-UD-IQ2_XS"}},
            )
            cmd = m.komut(ayar, "görev: test yaz", "haiku", "low")  # type: ignore[arg-type]
            self.assertIn("yh_ajan.yerel_dongu", cmd)
            self.assertIn("Qwen4-35B-A3B-UD-IQ2_XS", cmd)

            # 2) kod_haritasi_ara yedek dosya taraması çalışır
            bul = _arac_uygula("kod_haritasi_ara", {"sorgu": "ornek_modul"}, kok, salt_okuma=True, yasak_yollar=())
            self.assertIn("ornek_modul.py", bul)

            # 3) Canlı ses önceliği (live.json preemption)
            live_dir = kok / "res"
            live_dir.mkdir()
            (live_dir / "live.json").write_text(json.dumps({"beat": time.time()}), encoding="utf-8")
            with mock.patch.dict(os.environ, {"VAREZ_RESOURCES": str(live_dir)}):
                self.assertTrue(_ses_aktif_mi(esik_sn=5.0))
            (live_dir / "live.json").write_text(json.dumps({"beat": time.time() - 30.0}), encoding="utf-8")
            with mock.patch.dict(os.environ, {"VAREZ_RESOURCES": str(live_dir)}):
                self.assertFalse(_ses_aktif_mi(esik_sn=3.0))

            # 4) Mod A SSE kelime kelime akış olayı üretir
            sse_satirlar = [
                b'data: {"model":"Qwen4-35B-A3B-UD-IQ2_XS","choices":[{"delta":{"content":"Merhaba "}}]}\n',
                b'data: {"model":"Qwen4-35B-A3B-UD-IQ2_XS","choices":[{"delta":{"content":"efendim."}}]}\n',
                b'data: {"usage":{"prompt_tokens":12,"completion_tokens":3},"choices":[]}\n',
                b"data: [DONE]\n",
            ]

            class _SahteSSE:
                def __iter__(self) -> object:
                    return iter(sse_satirlar)

                def __enter__(self) -> _SahteSSE:
                    return self

                def __exit__(self, *_a: object) -> None:
                    return None

            olaylar: list[AjanOlay] = []
            loop = DirectToolLoop("http://127.0.0.1:8091/v1")
            with mock.patch("urllib.request.urlopen", return_value=_SahteSSE()):
                sonuc = loop.calistir(
                    AjanIstegi(
                        istem="Selam",
                        calisma_dizini=kok,
                        gorev_turu="hizli_sohbet",
                        arac_gerekli=False,
                    ),
                    "Qwen4-35B-A3B-UD-IQ2_XS",
                    olay_cb=olaylar.append,
                )
            self.assertTrue(sonuc.ok)
            self.assertEqual(sonuc.ozet, "Merhaba efendim.")
            metin_olaylari = [e.metin for e in olaylar if e.tur == "text"]
            self.assertEqual(metin_olaylari, ["Merhaba ", "efendim."])


if __name__ == "__main__":
    unittest.main()
