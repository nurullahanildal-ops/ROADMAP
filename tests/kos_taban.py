from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem


class KosTabani(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.iki = islem.ekle(self.ayar, "BE-KOS", "İkinci iş", bagimli=[self.bir])
        self.kisi = islem.ekle(self.ayar, "BE-KOS", "Kişinin eli", alanlar={"kisi": "el"})
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        self.ev = Path(ev.name)  # sahte ~/.claude: gerçek oturum kaydı testlere karışmaz
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

    def _transcript(self, oturum: str, tokenler: list[int]) -> Path:
        """Sahte Claude Code oturum kaydı: her token sayısı bir asistan iletisi (usage)."""
        klasor = self.ev / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.ayar.kok))
        klasor.mkdir(parents=True, exist_ok=True)
        yol = klasor / f"{oturum}.jsonl"
        with yol.open("a", encoding="utf-8") as f:
            for t in tokenler:
                f.write(json.dumps({"type": "user", "message": {"content": "x"}}) + "\n")
                u = {"input_tokens": 2, "cache_read_input_tokens": t - 102, "cache_creation_input_tokens": 50}
                u["output_tokens"] = 50
                f.write(json.dumps({"type": "assistant", "isSidechain": False, "message": {"usage": u}}) + "\n")
                yan = {"type": "assistant", "isSidechain": True, "message": {"usage": {"input_tokens": 190_000}}}
                f.write(json.dumps(yan) + "\n")
        return yol

    def _git(self, *a: str) -> str:
        import subprocess

        r = subprocess.run(["git", *a], cwd=self.ayar.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()
