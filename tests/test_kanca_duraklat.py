from __future__ import annotations

import io
import json
import shutil
import sys
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import duraklat, islem, kanca


class DuraklatKancaTesti(KasaTesti):
    """MOT-HRT-37b: duraklatılmış madde varken yh ara dışı her araç reddedilir; ara kayıttan sonra oturum durur."""

    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-DUR", "Dur", "BE")
        kimlik = islem.ekle(self.ayar, "BE-DUR", "Birinci iş")
        self.kod = self.harita().madde(kimlik).kod
        self.kimlik = kimlik
        ortam = mock.patch.dict("os.environ", {"YH_KOS_SURUCU": "1"})  # varsayılan: sürücünün işçisi
        ortam.start()
        self.addCleanup(ortam.stop)

    def girdi(self, arac: str, komut: str = "") -> dict[str, object]:
        g: dict[str, object] = {"cwd": str(self.kok), "tool_name": arac}
        g["tool_input"] = {"command": komut} if komut else {"file_path": "x.py"}
        return g

    def test_isaret_yokken_gecer(self) -> None:
        self.assertIsNone(kanca.duraklat(self.girdi("Edit")))
        self.assertIsNone(kanca.duraklat_sonra(self.girdi("Bash", f'yh ara {self.kod} "x"')))

    def test_isaretliyken_her_arac_reddedilir(self) -> None:
        duraklat.duraklat(self.ayar, self.kod)
        for g in (self.girdi("Edit"), self.girdi("Read"), self.girdi("Task"), self.girdi("Bash", "ls")):
            c = kanca.duraklat(g)
            assert c is not None
            self.assertEqual(c["hookSpecificOutput"]["permissionDecision"], "deny")  # type: ignore[index]

    def test_ara_devam_gecer(self) -> None:
        duraklat.duraklat(self.ayar, self.kod)
        for k in (
            f'yh ara {self.kod} "yapılan; bitti" --sirada "sonra"',
            f"yh devam {self.kod}",
            f'py -3 -m yolharitasi --kok C:/x ara {self.kod} "y"',
        ):
            self.assertIsNone(kanca.duraklat(self.girdi("Bash", k)), k)

    def test_zincirleme_ara_reddedilir(self) -> None:
        duraklat.duraklat(self.ayar, self.kod)
        for k in (f'yh ara {self.kod} "x" && rm -rf .', f'yh ara {self.kod} "x"; ls', "yh ara K | sh", "yh ara $(ls)"):
            self.assertIsNotNone(kanca.duraklat(self.girdi("Bash", k)), k)

    def test_ara_sonrasi_continue_false(self) -> None:
        duraklat.duraklat(self.ayar, self.kod)
        c = kanca.duraklat_sonra(self.girdi("Bash", f'yh ara {self.kod} "x"'))
        assert c is not None
        self.assertIs(c["continue"], False)
        self.assertIsNone(kanca.duraklat_sonra(self.girdi("Bash", f"yh devam {self.kod}")))
        self.assertIsNone(kanca.duraklat_sonra(self.girdi("Bash", "ls")))

    def test_baska_sohbet_kilitlenmez_maddeyi_yuruten_sohbet_kilitlenir(self) -> None:
        """Duraklatma yalnız o maddeyi yürüten oturumu durdurur; kişinin ayrı sohbeti araç çalıştırabilir."""
        with mock.patch.dict("os.environ", {"YH_KOS_SURUCU": "", "CLAUDE_CODE_SESSION_ID": ""}):
            islem.basla(self.ayar, self.kimlik, oturum="oturum-isci")
            duraklat.duraklat(self.ayar, self.kod)
            baska = {**self.girdi("Read"), "session_id": "oturum-kisi"}
            self.assertIsNone(kanca.duraklat(baska))
            self.assertIsNone(kanca.duraklat(self.girdi("Bash", "ls")), "oturum bilinmiyor: kilit yok")
            isci = {**self.girdi("Read"), "session_id": "oturum-isci"}
            self.assertIsNotNone(kanca.duraklat(isci))

    def test_devamdan_sonra_gecer(self) -> None:
        duraklat.duraklat(self.ayar, self.kod)
        duraklat.devam(self.ayar, self.kod)
        self.assertIsNone(kanca.duraklat(self.girdi("Edit")))

    def test_main_cikti(self) -> None:
        duraklat.duraklat(self.ayar, self.kod)
        girdi = io.TextIOWrapper(io.BytesIO(json.dumps(self.girdi("Edit")).encode()))
        cikti = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "stdout", cikti):
            self.assertEqual(kanca.main(["duraklat"]), 0)
            cikti.flush()
            self.assertIn("deny", cikti.buffer.getvalue().decode())  # type: ignore[attr-defined]
