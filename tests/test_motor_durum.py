"""P05: `yh motor durum [--json]`. Sahte OmniRoute (`http.server`, 127.0.0.1) açıkken "ayakta: evet", kapalıyken "hayır";
`OMNIROUTE_API_KEY` yalnız istek başlığına gider, çıktıya ve `_durum` dosyalarına yazılmaz. Gerçek ağ ve claude yok."""

from __future__ import annotations

import contextlib
import io
import json
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, kos, motor_durum

ANAHTAR = "gizli-deneme-anahtari-7f3a"


class _Sahte(BaseHTTPRequestHandler):
    basliklar: list[str | None] = []
    yollar: list[str] = []
    kod = 200

    def do_GET(self) -> None:  # noqa: N802 - http.server adı
        type(self).yollar.append(self.path)
        type(self).basliklar.append(self.headers.get("Authorization"))
        govde = json.dumps({"object": "list", "data": [{"id": "a"}, {"id": "b"}, {"id": "c"}]}).encode()
        self.send_response(type(self).kod)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def log_message(self, *a: Any) -> None:
        pass


def _bos_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class MotorDurumTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        _Sahte.basliklar, _Sahte.yollar, _Sahte.kod = [], [], 200
        self.sunucu = ThreadingHTTPServer(("127.0.0.1", 0), _Sahte)
        threading.Thread(target=self.sunucu.serve_forever, daemon=True).start()
        self.addCleanup(self.sunucu.server_close)
        self.addCleanup(self.sunucu.shutdown)
        self.port = self.sunucu.server_address[1]
        ortam = mock.patch.dict(os.environ, {"OMNIROUTE_API_KEY": ANAHTAR})
        ortam.start()
        self.addCleanup(ortam.stop)
        os.environ.pop("YH_OPENCODE", None)

    def ayarla(self, **kos_ayari: object) -> None:
        """`.yolharitasi.toml` `[kos]` bölümüne yazar (CLI dosyadan okur)."""
        yol = self.kok / ".yolharitasi.toml"
        satirlar = "".join(f"{k} = {json.dumps(v)}\n" for k, v in kos_ayari.items())
        metin = yol.read_text(encoding="utf-8")
        if "\n[kos]\n" in f"\n{metin}":
            metin = metin.replace("[kos]\n", f"[kos]\n{satirlar}", 1)
        else:
            metin += f"\n[kos]\n{satirlar}"
        yol.write_text(metin, encoding="utf-8")

    def cli(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.calistir(["--kok", str(self.kok), "motor", "durum", *arg])
        return kod, cikti.getvalue()

    def test_acikken_ayakta_evet_anahtar_ciktida_yok(self) -> None:
        self.ayarla(omniroute_url=f"http://127.0.0.1:{self.port}/v1")
        kod, cikti = self.cli()
        self.assertEqual(kod, 0)
        self.assertIn("ayakta: evet", cikti)
        self.assertIn("3 model", cikti)
        self.assertIn("anahtar (OMNIROUTE_API_KEY): var", cikti)
        self.assertNotIn(ANAHTAR, cikti)
        self.assertEqual(_Sahte.yollar, ["/v1/models"])
        self.assertEqual(_Sahte.basliklar, [f"Bearer {ANAHTAR}"])  # anahtar yalnız başlıkta
        for yol in self.ayar.durum_dizini.rglob("*"):  # günlüğe / olaya yazılmadı
            if yol.is_file():
                self.assertNotIn(ANAHTAR, yol.read_text(encoding="utf-8", errors="replace"), yol)

    def test_kapaliyken_ayakta_hayir(self) -> None:
        self.ayarla(omniroute_url=f"http://127.0.0.1:{_bos_port()}/v1")
        kod, cikti = self.cli()
        self.assertEqual(kod, 0)
        self.assertIn("ayakta: hayır", cikti)
        self.assertNotIn(ANAHTAR, cikti)

    def test_yanit_vermeyen_sunucu_zaman_asimiyla_hayir(self) -> None:
        dinleyen = socket.socket()  # bağlantıyı kabul eder (backlog), hiç yanıt yazmaz
        dinleyen.bind(("127.0.0.1", 0))
        dinleyen.listen(1)
        self.addCleanup(dinleyen.close)
        a = self.ayar
        a.ham.setdefault("kos", {})["omniroute_url"] = f"http://127.0.0.1:{dinleyen.getsockname()[1]}/v1"
        d = motor_durum.omniroute_durumu(a, zaman_asimi=0.3)
        self.assertFalse(d["ayakta"])
        self.assertIn("timed out", d["hata"])
        self.assertNotIn(ANAHTAR, json.dumps(d))

    def test_json_cikti(self) -> None:
        self.ayarla(omniroute_url=f"http://127.0.0.1:{self.port}/v1", opencode=sys.executable)
        kod, cikti = self.cli("--json")
        self.assertEqual(kod, 0)
        veri = json.loads(cikti)
        self.assertEqual(veri["motor"], "claude")
        self.assertEqual((veri["omniroute"]["ayakta"], veri["omniroute"]["model_sayisi"]), (True, 3))
        self.assertTrue(veri["opencode"]["pathte"])
        self.assertNotIn(ANAHTAR, cikti)

    def test_yetkisiz_yanit_ayakta_ama_hata_yazilir(self) -> None:
        _Sahte.kod = 401
        self.ayarla(omniroute_url=f"http://127.0.0.1:{self.port}/v1")
        _, cikti = self.cli()
        self.assertIn("ayakta: evet", cikti)
        self.assertIn("HTTP 401", cikti)

    def test_varsayilan_url_ve_anahtarsiz(self) -> None:
        a = self.ayar
        self.assertEqual(motor_durum.omniroute_url(a), "http://localhost:20128/v1")
        os.environ.pop("OMNIROUTE_API_KEY")
        a.ham.setdefault("kos", {})["omniroute_url"] = f"http://127.0.0.1:{self.port}/v1/"
        d = motor_durum.omniroute_durumu(a)
        self.assertEqual((d["ayakta"], d["anahtar"], d["url"]), (True, "yok", f"http://127.0.0.1:{self.port}/v1"))
        self.assertEqual(_Sahte.basliklar, [None])

    def test_opencode_pathte_degil(self) -> None:
        self.ayarla(omniroute_url=f"http://127.0.0.1:{self.port}/v1", opencode="yh-olmayan-opencode-xyz")
        _, cikti = self.cli()
        self.assertIn("OpenCode · PATH'te: hayır", cikti)

    def test_claude_limit_var_olan_kayittan(self) -> None:
        a = self.ayar
        simdi = time.time()
        kos.limit_yaz(a, {"five_hour": {"utilization": 100.0, "resetsAt": simdi + 3600}}, simdi)
        self.ayarla(omniroute_url=f"http://127.0.0.1:{self.port}/v1")
        _, cikti = self.cli()
        self.assertIn("Claude · limit dolu: five_hour", cikti)
        self.assertIn("%100", cikti)
