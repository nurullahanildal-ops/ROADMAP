"""EKO-DOG-8: eko ayarı olmayan temiz projede kurulum ve ilk adımlar (K-0403 / K-0649)."""

from __future__ import annotations

import os
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MOTOR = Path(__file__).resolve().parents[1] / "motor"
ADIMLAR = (
    ("kur", "--kesif", "."),
    ("kur", "--kesif", "--yarim", "."),
    ("init",),
    ("hat", "kur"),
    ("hat", "durum"),
)


class GenelKullaniciYolu(unittest.TestCase):
    def test_eko_kapali_temiz_kurulum(self) -> None:
        with tempfile.TemporaryDirectory() as gecici:
            ev, proje = Path(gecici, "ev"), Path(gecici, "proje")
            ev.mkdir()
            proje.mkdir()
            (proje / "README.md").write_text("# deneme\n", encoding="utf-8")
            ortam = {
                **os.environ,
                "HOME": str(ev),
                "USERPROFILE": str(ev),
                "PYTHONPATH": str(MOTOR),
                "PYTHONIOENCODING": "utf-8",
            }
            subprocess.run(["git", "init", "-q"], cwd=proje, env=ortam, check=True)

            def yh(*arg: str) -> str:
                r = subprocess.run(
                    [sys.executable, "-m", "yolharitasi", *arg],
                    cwd=proje, env=ortam, capture_output=True, text=True, encoding="utf-8", timeout=120,
                )
                self.assertEqual(r.returncode, 0, f"yh {' '.join(arg)}: {r.stdout}{r.stderr}")
                return r.stdout + r.stderr

            ciktilar = [yh(*adim) for adim in ADIMLAR]
            asamalar = re.findall(r"YON-PLN-1[a-z] ", ciktilar[-1])
            self.assertTrue(asamalar)
            for ad in re.findall(r"\] (\w+)\s+YON-PLN-1[a-z] ", ciktilar[-1]):
                ciktilar.append(yh("hat", "bolum", ad))

            self.assertNotIn("[eko", (proje / ".yolharitasi.toml").read_text(encoding="utf-8"))
            dosyalar = [d for d in proje.rglob("*") if d.is_file() and ".git" not in d.relative_to(proje).parts]
            metin = "\n".join(ciktilar + [d.read_text(encoding="utf-8", errors="replace") for d in dosyalar])
            # geçici kök kullanıcı adını taşır; motorun yazdığı sabit değil
            for kok in (str(Path(gecici).resolve()), gecici):
                metin = metin.replace(kok, "<gecici>")
            yasak = ["varez", re.escape(str(Path.home())), re.escape(str(MOTOR.parent)), r"localhost:3000"]
            makine = socket.gethostname()
            if len(makine) > 3:
                yasak.append(re.escape(makine))
            for desen in yasak:
                bulunan = re.search(rf".{{0,80}}(?:{desen}).{{0,80}}", metin, re.IGNORECASE)
                self.assertIsNone(bulunan, f"{desen}: {bulunan and bulunan.group(0)}")


if __name__ == "__main__":
    unittest.main()
