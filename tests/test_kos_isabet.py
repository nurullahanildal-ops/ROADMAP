"""MOT-VRM-2b (R-17): paketin önerdiği dosyalar ile oturumda gerçekten okunanlar karşılaştırılır."""

from __future__ import annotations

import os
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay


def _arac(kimlik: str, ad: str, girdi: dict[str, object]) -> dict[str, object]:
    return {
        "type": "assistant",
        "message": {
            "id": f"m-{kimlik}",
            "model": "claude-sonnet-5-5",
            "content": [{"type": "tool_use", "id": kimlik, "name": ad, "input": girdi}],
            "usage": {"input_tokens": 1, "output_tokens": 1},
        },
    }


class PaketIsabetiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        for y in ("motor/a.py", "motor/b.py", "tests/test_a.py", "docs/not.md"):
            (self.kok / y).parent.mkdir(parents=True, exist_ok=True)
            (self.kok / y).write_text("x\n", encoding="utf-8")
        islem.alan_ac(self.ayar, "BE-ISB", "İsabet", "BE")
        self.m = islem.ekle(self.ayar, "BE-ISB", "İsabetli iş", alanlar={"dosyalar": "motor/a.py, tests/"})

    def _okunan(self, olaylar: list[dict[str, object]]) -> list[str]:
        o = kos._kullanim_topla(iter(olaylar), ayrinti=True)
        assert o is not None
        return list(o["okunan"])

    def test_okuma_araclari_ve_komut_yollari_aday_olur(self) -> None:
        aday = self._okunan(
            [
                _arac("1", "Read", {"file_path": str(self.kok / "motor" / "a.py")}),
                _arac("2", "Bash", {"command": "grep -n def motor/b.py && sed -n '1,60p' docs/not.md | tail -20"}),
                _arac("3", "Grep", {"pattern": "x", "path": "tests"}),
                _arac("4", "Edit", {"file_path": "motor/b.py"}),  # yazma okuma sayılmaz
            ]
        )
        self.assertIn(str(self.kok / "motor" / "a.py"), aday)
        self.assertIn("motor/b.py", aday)
        self.assertIn("docs/not.md", aday)

    def test_isabet_sayilari(self) -> None:
        m = self.harita().madde(self.m)
        adaylar = [str(self.kok / "motor" / "a.py"), "motor/b.py", "tests/test_a.py", "yok.py", "../dışarı.py"]
        i = kos.paket_isabeti(self.ayar, m, adaylar)
        self.assertEqual(i["onerilen"], 2)  # motor/a.py + tests/ klasörü
        self.assertEqual(i["okunan"], 3)  # var olmayan ve kök dışı sayılmaz
        self.assertEqual((i["ortak"], i["eksik"], i["okunmayan"]), (2, 1, 0))
        self.assertEqual(i["eksik_ornek"], ["motor/b.py"])

    def test_git_bash_yolu_cozulur(self) -> None:
        kok = self.kok.resolve()
        bash = "/" + kok.drive[0].lower() + kok.as_posix()[2:] + "/motor/a.py" if kok.drive else str(kok / "motor/a.py")
        self.assertEqual(kos._depo_yolu(self.kok, bash), "motor/a.py")

    def test_kaydet_isabeti_olaya_yazar_ham_liste_yazmaz(self) -> None:
        islem.basla(self.ayar, self.m)
        islem.bitti(self.ayar, self.m, "test 1/1")
        kullanim = {"arac": 1, "token": 2, "girdi": 1, "cache_okuma": 1, "cache_yazma": 0, "cikti": 1, "okunan": ["motor/a.py"]}
        kos.kaydet(self.ayar, self.m, "bitti", kullanim)
        k = [x for x in olay.oku(self.ayar.durum_dizini) if x.get("olay") == "kos_kaydet"][-1]
        self.assertNotIn("okunan", k)
        self.assertEqual(k["isabet"], {"onerilen": 2, "okunan": 1, "ortak": 1, "eksik": 0, "okunmayan": 1, "eksik_ornek": []})
