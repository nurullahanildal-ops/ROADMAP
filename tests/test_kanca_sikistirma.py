"""MOT-VRM-4b (R-06): PreCompact kancası model çağırmadan yürüyen işin ara kaydını yazar; sıkıştırmayı engellemez."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ara, islem, kanca, kos, olay

KOK = Path(__file__).resolve().parent.parent


class SikistirmaKancasiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        islem.alan_ac(self.ayar, "BE-SKS", "Sıkıştırma", "BE")
        self.m = islem.ekle(self.ayar, "BE-SKS", "Yürüyen iş")
        self.kod = self.harita().madde(self.m).kod

    def _iz(self, metin: str) -> Path:
        yol = self.kok.parent / "iz.jsonl"
        satir = {"type": "user", "message": {"content": [{"type": "tool_result", "content": metin}]}}
        yol.write_text(json.dumps(satir) + "\n", encoding="utf-8")
        return yol

    def _olaylar(self) -> list[dict[str, object]]:
        return [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "sikistirma"]

    def test_yuruyen_isin_ara_kaydi_yazilir_tekrari_yazilmaz(self) -> None:
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "s1"}):
            islem.basla(self.ayar, self.m)
        kos.yazi_kaydet(self.ayar, self.m, "motor/a.py")
        iz = str(self._iz("Ran 3 tests in 0.1s\nOK"))
        girdi = {"cwd": str(self.kok), "session_id": "s1", "trigger": "auto", "transcript_path": iz}
        with mock.patch("subprocess.run") as alt, mock.patch("subprocess.Popen") as popen:
            s = kanca.sikistirma(girdi)
        alt.assert_not_called()  # model / dış süreç yok
        popen.assert_not_called()
        self.assertIsNotNone(s)
        self.assertIn(self.kod, s["systemMessage"])
        kayit = ara.oku(self.ayar, self.m)
        self.assertTrue(any("değişen: motor/a.py" in x and "OK" in x for x in kayit), kayit)
        self.assertEqual(self._olaylar()[-1]["tetik"], "auto")
        self.assertIsNone(kanca.sikistirma(girdi))  # aynı içerik ikinci kez yazılmaz
        self.assertEqual(len(ara.oku(self.ayar, self.m)), len(kayit))

    def test_is_yoksa_yalniz_olay_bilinmeyen_tetik_yazilmaz(self) -> None:
        self.assertIsNone(kanca.sikistirma({"cwd": str(self.kok), "session_id": "s2", "trigger": "uydurma"}))
        k = self._olaylar()[-1]
        self.assertIsNone(k.get("id"))
        self.assertIsNone(k.get("tetik"))

    def test_baska_oturumun_isine_dokunmaz(self) -> None:
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "baska"}):
            islem.basla(self.ayar, self.m)
        kos.yazi_kaydet(self.ayar, self.m, "motor/a.py")
        self.assertIsNone(kanca.sikistirma({"cwd": str(self.kok), "session_id": "s3"}))
        self.assertEqual(ara.oku(self.ayar, self.m), [])

    def test_proje_disi_ve_bozuk_girdi_sessiz(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(kanca.sikistirma({"cwd": d}))
        with mock.patch.object(sys, "stdin", io.StringIO("{bozuk")):
            self.assertEqual(kanca.main(["sikistirma"]), 0)

    def test_eklenti_kancasi_kayitli_ve_baslatici_calisir(self) -> None:
        kancalar = json.loads((KOK / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        komut = kancalar["PreCompact"][0]["hooks"][0]["command"]
        self.assertIn("yh_kanca.py\" sikistirma", komut)
        r = subprocess.run(
            [sys.executable, str(KOK / "hooks" / "yh_kanca.py"), "sikistirma"],
            input=json.dumps({"cwd": str(self.kok), "session_id": "s4", "trigger": "manual"}),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self._olaylar()[-1]["tetik"], "manual")


class KurtarmaOlayiTesti(SikistirmaKancasiTesti):
    """MOT-BEY-9a (F-0049): sıkıştırmadan sonraki ilk açılış günlüğe `kurtarma` yazar; imleç ve sıra değişmez."""

    def _kurtarmalar(self) -> list[dict[str, object]]:
        return [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kurtarma"]

    def _ac(self, source: str, sid: str = "s1") -> None:
        with mock.patch.object(kanca, "_limit_tazele_baslat"), mock.patch.dict(os.environ, {"YH_KOS_SURUCU": ""}):
            kanca.baslangic({"cwd": str(self.kok), "session_id": sid, "source": source})

    def test_compact_acilisi_madde_ve_ara_yolunu_yazar_imlec_degismez(self) -> None:
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "s1"}):
            islem.basla(self.ayar, self.m)
        ara.ekle(self.ayar, self.m, self.kod, "yarım iş", "sıradaki")
        once = [(m.id, m.kutu) for m in self.harita().maddeler.values()]
        self._ac("compact")
        k = self._kurtarmalar()
        self.assertEqual(len(k), 1, k)
        self.assertEqual(k[0]["id"], self.m)
        self.assertEqual(k[0]["kod"], self.kod)
        self.assertEqual(k[0]["oturum"], "s1")
        self.assertTrue(str(k[0]["ara"]).endswith(ara.ara_yolu(self.ayar, self.m).name), k)
        self.assertEqual([(m.id, m.kutu) for m in self.harita().maddeler.values()], once)

    def test_startup_ve_resume_kurtarma_yazmaz(self) -> None:
        self._ac("startup")
        self._ac("resume")
        self.assertEqual(self._kurtarmalar(), [])

    def test_is_yoksa_olay_bos_madde_ile_dusur_imlec_almaz(self) -> None:
        self._ac("compact", "s9")
        k = self._kurtarmalar()
        self.assertEqual(len(k), 1)
        self.assertIsNone(k[0].get("id"))
        self.assertIsNone(k[0].get("ara"))
        self.assertEqual(self.harita().madde(self.m).kutu, " ")

    def test_kos_surucusunde_calismaz(self) -> None:
        with mock.patch.object(kanca, "_limit_tazele_baslat"), mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
            kanca.baslangic({"cwd": str(self.kok), "session_id": "s1", "source": "compact"})
        self.assertEqual(self._kurtarmalar(), [])
