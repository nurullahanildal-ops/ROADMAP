import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import saglayici


class SaglayiciTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ev = Path(self.tmp.name)

    def _env(self, **kw: str):
        e = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        e.update(kw)
        return mock.patch.dict(os.environ, e, clear=True), mock.patch.object(Path, "home", return_value=self.ev)

    def test_ayar_dizini_varsayilan_ve_env(self) -> None:
        a, b = self._env()
        with a, b:
            self.assertEqual(saglayici.ayar_dizini(), self.ev / ".claude")
        a, b = self._env(CLAUDE_CONFIG_DIR=str(self.ev / ".claude-x-ikinci"))
        with a, b:
            self.assertEqual(saglayici.ayar_dizini(), self.ev / ".claude-x-ikinci")

    def test_proje_adi(self) -> None:
        self.assertEqual(saglayici.proje_adi("D:/a/b-c"), "D--a-b-c")

    def test_oturum_kaydi_etkin_ve_ote_hesap(self) -> None:
        for h in (".claude", ".claude-x-ikinci"):
            (self.ev / h / "projects" / "baska").mkdir(parents=True)
        (self.ev / ".claude-x-ikinci" / "projects" / "baska" / "o1.jsonl").write_text("{}")
        ana = self.ev / ".claude" / "projects" / saglayici.proje_adi("/kok")
        ana.mkdir(parents=True)
        (ana / "o2.jsonl").write_text("{}")
        a, b = self._env()
        with a, b:
            self.assertEqual(saglayici.oturum_kaydi_yolu("/kok", "o2"), ana / "o2.jsonl")
            self.assertEqual(
                saglayici.oturum_kaydi_yolu("/kok", "o1"), self.ev / ".claude-x-ikinci" / "projects" / "baska" / "o1.jsonl"
            )
            self.assertIsNone(saglayici.oturum_kaydi_yolu("/kok", "yok"))

    def test_hesap_etiketi(self) -> None:
        a, b = self._env()
        with a, b:
            self.assertEqual(saglayici.hesap_etiketi(), ".claude")
        a, b = self._env(CLAUDE_CONFIG_DIR=str(self.ev / ".claude-kisi-ikinci"))
        with a, b:
            self.assertEqual(saglayici.hesap_etiketi(), ".claude-ikinci")

    def test_tum_ayar_dizinleri_tekrarsiz(self) -> None:
        for h in (".claude", ".claude-x-ikinci"):
            (self.ev / h).mkdir()
        a, b = self._env()
        with a, b:
            self.assertEqual(saglayici.tum_ayar_dizinleri(), [self.ev / ".claude", self.ev / ".claude-x-ikinci"])


if __name__ == "__main__":
    unittest.main()

    def test_kanca_girdisi_ve_oturum(self) -> None:
        import io

        class _G:
            def __init__(self, b: bytes) -> None:
                self.buffer = io.BytesIO(b)

        for ham, beklenen in ((b'{"session_id": "s1"}', {"session_id": "s1"}), (b"", {}), (b"[1]", {}), (b"{bozuk", {})):
            with mock.patch("sys.stdin", _G(ham)):
                self.assertEqual(saglayici.kanca_girdisi_oku(), beklenen)
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "env1"}):
            self.assertEqual(saglayici.oturum_kimligi({}), "env1")
            self.assertEqual(saglayici.oturum_kimligi({"session_id": "s"}), "s")
            self.assertEqual(saglayici.oturum_kimligi({}, False), "")

    def test_alt_oturum_ve_karsilandi_yolu(self) -> None:
        a, b = self._env()
        with a, b:
            self.assertFalse(saglayici.alt_oturum_mu())
            self.assertEqual(saglayici.karsilandi_yolu(), self.ev / ".claude" / "yh-karsilandi.json")
        a, b = self._env(YH_KOS_SURUCU="1")
        with a, b:
            self.assertTrue(saglayici.alt_oturum_mu())
