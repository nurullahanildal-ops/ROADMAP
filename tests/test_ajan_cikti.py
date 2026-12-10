"""Ajan çıktısı: gizli değer maskesi ve özette son N dolu satır (EKO-KPT-17a)."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from yolharitasi import kos, operasyon, yuva
from yolharitasi.ayar import Ayar
from yolharitasi.gizlilik import GIZLI, gizli_maskele


class MaskeTesti(unittest.TestCase):
    def test_desenler_gizlenir(self) -> None:
        for ham in (
            "Authorization: Bearer abcdef1234567890",
            "ghp_" + "a" * 30,
            "sk-" + "b" * 24,
            "AKIA" + "A" * 16,
            "https://kisi:parola123@ornek.org/x",
            "API_TOKEN=degerdeger",
            "password: 'gizli sey'",
            "-----BEGIN RSA PRIVATE KEY-----\nMIIabc\n-----END RSA PRIVATE KEY-----",
        ):
            with self.subTest(ham=ham):
                sonuc = gizli_maskele(ham)
                self.assertIn(GIZLI, sonuc)
                for parca in ("abcdef1234567890", "parola123", "degerdeger", "MIIabc", "gizli sey"):
                    self.assertNotIn(parca, sonuc)

    def test_siradan_metin_degismez(self) -> None:
        for m in ("test geçti: 12 test, 0 başarısız", "commit ede048e1 atıldı", "token sayısı arttı", "https://ornek.org/a"):
            self.assertEqual(gizli_maskele(m), m)


class CiktiTesti(unittest.TestCase):
    def test_son_n_dolu_satir_maskeli(self) -> None:
        ham = ["bir", "", "  ", "iki", "TOKEN=abc123xyz", "dört"]
        self.assertEqual(operasyon.cikti_satirlari(ham, 3), [f"TOKEN={GIZLI}", "dört"][:0] + ["iki", f"TOKEN={GIZLI}", "dört"])

    def test_kayit_yoksa_bos_liste(self) -> None:
        for ham in (None, 5, {}, []):
            self.assertEqual(operasyon.cikti_satirlari(ham), [])

    def test_metin_satirlara_bolunur(self) -> None:
        self.assertEqual(operasyon.cikti_satirlari("a\n\nb\n"), ["a", "b"])

    def test_ajan_ozeti_cikti_tasir(self) -> None:
        y = {"kod": "X-1", "yuva": 1, "cikti": ["ok", "Bearer abcdefgh12345"]}
        a = operasyon._ajan(y, None, 100.0, lambda p: True, set())
        self.assertEqual(a["cikti"], ["ok", f"Bearer {GIZLI}"])
        self.assertEqual(operasyon._ajan({"kod": "X-2"}, None, 100.0, lambda p: True, set())["cikti"], [])

    def test_es_cikti_yeniden_suzulur(self) -> None:
        e = {"makine": "m", "acik": True, "zaman": "", "op": {"ajanlar": [{"kod": "A-1", "cikti": ["password=hunter2x"]}]}}
        g = operasyon.es(e, 100.0, 100.0)
        self.assertEqual(g["ajanlar"][0]["cikti"], [f"password={GIZLI}"])


class NabizTesti(unittest.TestCase):
    def _ayar(self, ham: dict[str, Any]) -> Ayar:
        return cast(Ayar, SimpleNamespace(ham=ham))

    def _nabiz(self, ham: dict[str, Any]) -> tuple[list[str], list[str]]:
        y = {"kod": "X-1", "yuva": 1, "cikti": ["gizli olmayan satır", "password=hunter2x"]}
        yerel = dict.fromkeys((
            "durum", "bekliyor", "surucu", "asama", "dur_istegi", "duraklatilan", "tam_test", "testler", "vekil",
            "dal", "sha", "kosu", "son_cikis", "kontrol_son",
        )) | {"olaylar": [], "ajanlar": [operasyon._ajan(y, None, 100.0, lambda p: True, set())]}
        panel = list(yerel["ajanlar"][0]["cikti"])
        with mock.patch.object(operasyon, "yerel", return_value=yerel):
            return operasyon.nabiz_ozeti(self._ayar(ham))["ajanlar"][0]["cikti"], panel

    def test_ontanimli_nabizda_cikti_bos(self) -> None:
        for ham in ({}, {"ekip": {}}, {"ekip": {"nabiz_cikti": False}}, {"ekip": {"nabiz_cikti": "false"}}):
            with self.subTest(ham=ham):
                nabiz, panel = self._nabiz(ham)
                self.assertEqual(nabiz, [])
                self.assertEqual(panel, ["gizli olmayan satır", f"password={GIZLI}"])  # yerel panel gösterir

    def test_ayarla_dolu_ve_maskeli(self) -> None:
        nabiz, _ = self._nabiz({"ekip": {"nabiz_cikti": True}})
        self.assertEqual(nabiz, ["gizli olmayan satır", f"password={GIZLI}"])

    def test_listede_olmayan_ajan_alani_uzaga_gitmez(self) -> None:
        ajan = operasyon._ajan({"kod": "X-1"}, None, 100.0, lambda p: True, set()) | {"yeni_alan": "yerel veri"}
        yerel = dict.fromkeys((
            "durum", "bekliyor", "surucu", "asama", "dur_istegi", "duraklatilan", "tam_test", "testler", "vekil",
            "dal", "sha", "kosu", "son_cikis", "kontrol_son",
        )) | {"olaylar": [], "ajanlar": [ajan]}
        with mock.patch.object(operasyon, "yerel", return_value=yerel):
            giden = operasyon.nabiz_ozeti(self._ayar({}))["ajanlar"][0]
        self.assertEqual(set(giden), operasyon.NABIZ_AJAN_ALANLARI | {"cikti"})

    def test_her_ajan_alani_icin_karar_verilmis(self) -> None:
        # Yeni alan eklendiyse: uzağa gidecekse NABIZ_AJAN_ALANLARI'na, gitmeyecekse buradaki yerel kümeye yaz.
        alanlar = set(operasyon._ajan({"kod": "X-1"}, None, 100.0, lambda p: True, set()))
        self.assertEqual(alanlar, operasyon.NABIZ_AJAN_ALANLARI | {"cikti", "adimlar"})


def _akis(arac: str, govde: Any, kimlik: str = "t1") -> list[str]:
    cagri = {"type": "tool_use", "id": kimlik, "name": arac, "input": {}}
    sonuc = {"type": "tool_result", "tool_use_id": kimlik, "content": govde}
    return [
        json.dumps({"type": "assistant", "message": {"content": [cagri]}}) + "\n",
        json.dumps({"type": "user", "message": {"content": [sonuc]}}) + "\n",
    ]


class AkisTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.ayar = cast(Ayar, SimpleNamespace(durum_dizini=kok, kod_kok=kok, kok=kok, ham={}))

    def _kos(self, satirlar: list[str], k: int | None = None) -> None:
        p = mock.Mock(stdin=mock.Mock(), stdout=io.StringIO("".join(satirlar)), pid=1)
        p.wait.return_value = 0
        yamalar: dict[str, Any] = {
            "claude_komutu": ["claude"], "oturum_komutu": ["claude"], "hesap_sec": None, "oturum_ortami": {},
            "hedef_ortami": {}, "duraklat_bekcisi": None,
        }
        taklit = {ad: mock.Mock(return_value=d) for ad, d in yamalar.items()}
        with mock.patch.object(kos.subprocess, "Popen", return_value=p), mock.patch.multiple(kos, **taklit):
            kos.claude_calistir(self.ayar, "istem", "sonnet", "medium", k)

    def test_tek_surucu_akistan_halkaya(self) -> None:
        uzun = "\n".join(f"satır {i}" for i in range(30)) + "\n\nTOKEN=abc123xyz"
        self._kos(_akis("Bash", uzun))
        cikti = cast("dict[str, Any]", kos.canli_oku(self.ayar)["surucu"])["cikti"]
        self.assertEqual(len(cikti), operasyon.CIKTI_SATIR)
        self.assertEqual(cikti[-2:], ["satır 29", f"TOKEN={GIZLI}"])

    def test_tek_surucu_kaydi_ajan_ozetine_duser(self) -> None:
        kos._canli_kaydet(self.ayar, {"madde": {"id": "x-1", "kod": "X-1"}}, 1.0)
        self._kos(_akis("Bash", "bir\npassword=hunter2x"))
        v = kos.canli_oku(self.ayar)
        a = operasyon._ajan(v["madde"], cast("dict[str, Any]", v["surucu"]), 100.0, lambda p: True, set())
        self.assertEqual(a["cikti"], ["bir", f"password={GIZLI}"])

    def test_yuva_akistan_halkaya(self) -> None:
        kos._canli_kaydet(self.ayar, {"yuvalar": {"2": {"yuva": 2, "kod": "X-1"}}}, 1.0)
        govde = [{"type": "text", "text": "bir"}]
        self._kos(_akis("PowerShell", govde) + _akis("Bash", "iki", "t2"), 2)
        self.assertEqual(yuva.liste(self.ayar)[0]["cikti"], ["bir", "iki"])

    def test_metinsiz_ya_da_terminal_disi_sonuc_yazilmaz(self) -> None:
        self._kos(_akis("Read", "dosya içeriği") + _akis("Bash", None, "t2"))
        self.assertNotIn("cikti", cast("dict[str, Any]", kos.canli_oku(self.ayar).get("surucu") or {}))


KOKPIT = Path(__file__).resolve().parents[1] / "harita" / "kokpit.js"


@unittest.skipUnless(shutil.which("node"), "node yok")
class PanelTesti(unittest.TestCase):
    def _html(self, ajan: dict[str, Any], bu: bool) -> str:
        mk = {"makine": "m", "bu": bu, "ayrinti": True, "saat": 90}
        betik = (
            f"const k=require({json.dumps(KOKPIT.as_posix())});"
            f"process.stdout.write(k.opAjan({json.dumps(ajan)},{json.dumps(mk)},100,null,true))"
        )
        r = subprocess.run(["node", "-e", betik], capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout

    def test_cikti_ayrintida_kacisli_ve_kaydirilabilir(self) -> None:
        for bu in (True, False):
            with self.subTest(bu=bu):
                html = self._html({"kod": "A-1", "durum": "calisiyor", "cikti": ["<b>x</b>", "son satır"]}, bu)
                ayrinti = html[html.index('<details class="opayr"') : html.index("</details>")]
                self.assertIn("&lt;b&gt;x&lt;/b&gt;\nson satır</pre>", ayrinti)
                self.assertNotIn("<b>x</b>", html)
                self.assertIn("overflow:auto", ayrinti)
                self.assertNotIn("kayıt yok", ayrinti)

    def test_cikti_yoksa_kayit_yok(self) -> None:
        for ek in ({}, {"cikti": []}, {"cikti": None}):
            with self.subTest(ek=ek):
                html = self._html({"kod": "A-1", "durum": "calisiyor", **ek}, False)
                self.assertIn("Son terminal çıktısı: kayıt yok.", html)
                self.assertNotIn("<pre", html)


if __name__ == "__main__":
    unittest.main()
