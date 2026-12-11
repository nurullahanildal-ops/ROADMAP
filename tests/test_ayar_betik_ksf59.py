"""EKO-KSF-59: kancanın okuduğu ayar dosyası betikle yazılmaz; bozulmuşsa red iletisi çıkış yolunu söyler."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import kanca
from yolharitasi.ayar import AYAR_ADI


class AyarBetikTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        (self.kok / AYAR_ADI).write_text('[proje]\nad = "d"\n', encoding="utf-8")

    def karar(self, komut: str, surucu: str = "") -> str | None:
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": surucu}):
            cikti = kanca.git({"cwd": str(self.kok), "tool_name": "Bash", "tool_input": {"command": komut}})
        return None if cikti is None else cikti["hookSpecificOutput"]["permissionDecisionReason"]

    def test_betik_yazimi_reddedilir(self) -> None:
        for komut in (
            "cat > .yolharitasi.toml <<'EOF'\n[proje]\nEOF",
            'echo "a = 1" >> ./.yolharitasi.toml',
            "echo x | tee -a .yolharitasi.toml",
            "Set-Content -Path .\\.yolharitasi.toml -Value $x",
            "py - <<'EOF'\nfrom pathlib import Path\nPath('.yolharitasi.toml').write_text(m)\nEOF",
            'py - <<\'EOF\'\np = pathlib.Path(".yolharitasi.toml")\ns = p.read_text()\np.write_text(s)\nEOF',
            "py -c \"open('.yolharitasi.toml', 'a').write(s)\"",
        ):
            with self.subTest(komut=komut):
                self.assertIn("Edit / Write", self.karar(komut) or "")

    def test_okuma_ve_baska_dosya_serbest(self) -> None:
        for komut in (
            "cat .yolharitasi.toml",
            "grep -n kos .yolharitasi.toml > /tmp/a.txt",
            'cat > "$gecici/.yolharitasi.toml" <<EOF\nEOF',
            "py -c \"print(open('.yolharitasi.toml').read())\"",
            "py -c \"p = Path('.yolharitasi.toml'); q.write_text(p.read_text())\"",
            "cp .yolharitasi.toml .yolharitasi.toml.yedek",
        ):
            with self.subTest(komut=komut):
                self.assertIsNone(self.karar(komut))

    def test_bozuk_ayarda_cikis_yolu_soylenir(self) -> None:
        (self.kok / AYAR_ADI).write_text('[proje]\nad = "C:\\Users"\n', encoding="utf-8")
        neden = self.karar("echo merhaba", surucu="1") or ""
        self.assertIn("TOMLDecodeError", neden)
        self.assertIn("Edit / Write", neden)


if __name__ == "__main__":
    unittest.main()
