"""EKO-IDX-1a: okuma günlüğü ve gerçek token sayımı."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

from yolharitasi import olcum
from yolharitasi.eko import okuma


class OkumaTest(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name).resolve()
        self._ayar("[eko]\n")

    def _ayar(self, ek: str) -> None:
        (self.kok / ".yolharitasi.toml").write_text('[proje]\nad = "x"\nkod = "X"\n' + ek, encoding="utf-8")

    def _girdi(self, arac: str = "Read", **istek: Any) -> dict[str, Any]:
        return {
            "cwd": str(self.kok),
            "session_id": "o1",
            "tool_name": arac,
            "tool_input": istek or {"file_path": str(self.kok / "a.py")},
            "tool_response": {"type": "text", "file": {"content": "ş" * 35}},
        }

    def _gunluk(self) -> Path:
        return self.kok / "yol-haritasi" / "_durum" / "eko" / "okuma.jsonl"

    def test_read_goreli_dosya_bayt_token(self) -> None:
        self.assertTrue(okuma.yaz(self._girdi()))
        (k,) = okuma.oku(self._gunluk())
        self.assertEqual((k["dosya"], k["bayt"], k["token"]), ("a.py", 70, 20))

    def test_komut_metni_saklanmaz(self) -> None:
        g = self._girdi("Bash", command="curl -H gizli-deger")
        g["tool_response"] = {"stdout": "ab", "stderr": "c"}
        okuma.yaz(g)
        self.assertNotIn("gizli-deger", self._gunluk().read_text(encoding="utf-8"))
        self.assertEqual(okuma.oku(self._gunluk())[0]["bayt"], 3)

    def test_eko_yoksa_ve_olculmeyen_arac_yazmaz(self) -> None:
        self.assertFalse(okuma.yaz(self._girdi("Edit", file_path="a")))
        self._ayar("")
        self.assertFalse(okuma.yaz(self._girdi()))
        self.assertFalse(self._gunluk().exists())

    def test_oturumdan_tool_result_icerigini_sayar_tooluseresult_degil(self) -> None:
        def sonuc(kimlik: str, icerik: Any) -> dict[str, Any]:
            return {
                "type": "user",
                "sessionId": "o1",
                "timestamp": "2026-12-11T06:00:00.000Z",
                "toolUseResult": {"stdout": "x" * 500},
                "message": {"content": [{"type": "tool_result", "tool_use_id": kimlik, "content": icerik}]},
            }

        kullanim = [
            {"type": "tool_use", "id": kimlik, "name": arac, "input": {"command": kimlik}}
            for kimlik, arac in (("1", "Bash"), ("2", "Bash"), ("3", "Edit"))
        ]
        satirlar = [
            {"type": "assistant", "message": {"content": kullanim}},
            sonuc("1", "abcd"),
            sonuc("2", [{"type": "text", "text": "ab"}, {"type": "image"}, {"type": "text", "text": "ş"}]),
            sonuc("3", "sayılmaz"),
            {"type": "assistant", "message": {"content": kullanim}},  # sürdürülen oturum satırı yineler
            sonuc("1", "abcd"),
        ]
        yol = self.kok / "oturum.jsonl"
        yol.write_text("bozuk\n" + "".join(json.dumps(s) + "\n" for s in satirlar), encoding="utf-8")
        kayitlar = okuma.oturumdan(yol, self.kok)
        self.assertEqual([(k["arac"], k["bayt"], k["oturum"]) for k in kayitlar], [("Bash", 4, "o1")] * 2)
        self.assertFalse(self._gunluk().exists())

    def test_tekrar_ayni_oturum_ayni_istek(self) -> None:
        g = self._girdi()
        for girdi in (g, g, {**g, "session_id": "o2"}, {**g, "agent_id": "alt"}):
            okuma.yaz(girdi)
        with self._gunluk().open("a", encoding="utf-8") as f:
            f.write("bozuk\n")
        r = okuma.ozet(okuma.oku(self._gunluk()))
        self.assertEqual((r["cagri"], r["tekrar"], r["tekrar_bayt"], r["bayt"]), (4, 1, 70, 280))
        self.assertIn("fark 80 bayt", okuma.metin(r, ctx_bayt=200))

    def test_kanca_bozuk_girdide_sessiz(self) -> None:
        cikti = io.StringIO()
        with mock.patch("yolharitasi.saglayici.kanca_girdisi_oku", side_effect=ValueError), redirect_stdout(cikti):
            self.assertEqual(okuma.main([]), 0)
        self.assertEqual(cikti.getvalue(), "")

    def test_kanca_baslaticisi_gunluge_yazar(self) -> None:
        depo = Path(__file__).resolve().parent.parent
        kancalar = json.loads((depo / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PostToolUse"]
        grup = [g for g in kancalar if g["hooks"][0]["command"].endswith(" okuma")]
        self.assertEqual([g["matcher"] for g in grup], ["|".join(okuma.ARACLAR)])
        r = subprocess.run(
            [sys.executable, str(depo / "hooks" / "yh_kanca.py"), "okuma"],
            input=json.dumps(self._girdi()).encode("utf-8"),
            capture_output=True,
            timeout=60,
            check=False,
        )
        self.assertEqual((r.returncode, r.stdout), (0, b""))
        self.assertEqual(okuma.oku(self._gunluk())[0]["dosya"], "a.py")

    def test_gercek_token_tek_aracli_temiz_cagri(self) -> None:
        def cagri(no: str, girdi: int, *araclar: str) -> dict[str, Any]:
            return {
                "type": "assistant",
                "message": {
                    "id": no,
                    "usage": {"input_tokens": 1, "cache_read_input_tokens": girdi - 1, "output_tokens": 50},
                    "content": [{"type": "tool_use", "id": f"{no}{a}", "name": a} for a in araclar],
                },
            }

        def sonuc(metin: str) -> dict[str, Any]:
            return {"type": "user", "message": {"content": [{"type": "tool_result", "content": metin}]}}

        satirlar = [
            cagri("1", 1000, "Read"),
            sonuc("abcd"),
            cagri("2", 1163, "Grep", "Bash"),  # iki araç: sayılmaz
            sonuc("x"),
            cagri("3", 2000, "Bash"),
            sonuc("y"),
            {"type": "user", "message": {"content": "araya giren istek"}},  # kirli: sayılmaz
            cagri("4", 3000),
        ]
        yol = self.kok / "oturum.jsonl"
        yol.write_text("".join(json.dumps(s) + "\n" for s in satirlar), encoding="utf-8")
        self.assertEqual(olcum.gercek_token(yol), [{"arac": "Read", "bayt": 4, "token": 100}])


if __name__ == "__main__":
    unittest.main()
