"""MOT-BAS-152 önlemi: Windows'ta Python'dan ssh çağrısı Git ssh'ine gider.

Ders: PATH'te Git'in `usr/bin/ssh.exe`si önde; Windows anahtar ajanını görmüyor, uzak komut
`Permission denied (publickey)` veriyor. Çözüm `uzak_ssh.ssh_komutu()`: Windows'ta sistem OpenSSH açıkça çağrılır.
Sahte ssh testleri bunu yakalamaz; bu test motor kaynağını tarar: ssh / scp / sftp süreci yalnız `ssh_komutu()` ile
başlar, çıplak `"ssh"` ile argv kurulmaz, `shutil.which("ssh")` kullanılmaz, git'e giden ssh komutu sistem OpenSSH'dir.
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import makine, uzak_ssh

MOTOR = Path(__file__).resolve().parent.parent / "motor" / "yolharitasi"
SSH_ADLARI = {"ssh", "scp", "sftp", "ssh.exe", "scp.exe", "sftp.exe"}


def _ssh_adi(dugum: ast.AST) -> bool:
    if not isinstance(dugum, ast.Constant) or not isinstance(dugum.value, str):
        return False
    return dugum.value.strip().lower() in SSH_ADLARI


def _argv_gibi(d: ast.List | ast.Tuple) -> bool:
    """Ad listesi (`("ssh", "git", …)`) değil komut: seçenek (`-o`) ya da değişken öğe taşır."""
    if not d.elts or not _ssh_adi(d.elts[0]):
        return False
    return any(
        not isinstance(e, ast.Constant) or (isinstance(e.value, str) and e.value.startswith("-")) for e in d.elts[1:]
    )


def ihlaller(kaynak: str, dosya: str = "<kod>") -> list[str]:
    """Kaynakta Git ssh'ine düşebilecek çağrılar: argv başında çıplak ssh adı, `which("ssh")`,
    `"ssh -o …"` gibi komut dizgesi."""
    bulgu: list[str] = []
    for d in ast.walk(ast.parse(kaynak)):
        if isinstance(d, (ast.List, ast.Tuple)) and _argv_gibi(d):
            bulgu.append(f"{dosya}:{d.lineno}: argv çıplak ssh adıyla başlıyor")
        elif isinstance(d, ast.Call):
            ad = d.func.attr if isinstance(d.func, ast.Attribute) else getattr(d.func, "id", "")
            if ad == "which" and d.args and _ssh_adi(d.args[0]):
                bulgu.append(f"{dosya}:{d.lineno}: which(ssh) Git ssh'ini verir")
        elif isinstance(d, ast.Constant) and isinstance(d.value, str):
            ilk = d.value.lstrip().split(" ", 1)
            if len(ilk) == 2 and ilk[0].lower() in SSH_ADLARI and ilk[1].lstrip().startswith("-"):
                bulgu.append(f"{dosya}:{d.lineno}: ssh komut dizgesi çıplak adla")
    return bulgu


class TaramaTesti(unittest.TestCase):
    def test_motor_ciplak_ssh_cagirmaz(self) -> None:
        bulgu: list[str] = []
        for yol in sorted(MOTOR.glob("*.py")):
            bulgu += ihlaller(yol.read_text(encoding="utf-8"), yol.name)
        self.assertEqual(bulgu, [], "ssh süreci uzak_ssh.ssh_komutu() ile başlamalı")

    def test_tarayici_ihlali_yakalar(self) -> None:
        for kod in (
            'subprocess.run(["ssh", "-o", "BatchMode=yes", h])',
            "argv = ('scp', a, b)",
            'shutil.which("ssh")',
            'env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"',
        ):
            with self.subTest(kod=kod):
                self.assertTrue(ihlaller(kod), kod)

    def test_tarayici_temiz_kodu_gecer(self) -> None:
        for kod in (
            "argv = [uzak_ssh.ssh_komutu(), '--', h]",
            'n = f"ssh çıkış kodu {k}"',
            'x = "ssh"',  # ssh_komutu'nun Windows dışı dönüşü: argv değil
            'KONTROLLER = ("ssh", "git", "python")',  # ad listesi: argv değil
        ):
            with self.subTest(kod=kod):
                self.assertEqual(ihlaller(kod), [], kod)


class SecimTesti(unittest.TestCase):
    def test_windows_sistem_openssh(self) -> None:
        with mock.patch.object(uzak_ssh.os, "name", "nt"), mock.patch.object(uzak_ssh.os.path, "isfile", return_value=True):
            self.assertEqual(uzak_ssh.ssh_komutu(), "C:/Windows/System32/OpenSSH/ssh.exe")
            self.assertNotIn("Git", uzak_ssh.ssh_komutu())

    def test_git_ssh_komutu_sistem_openssh(self) -> None:
        self.assertEqual(makine.SISTEM_SSH, uzak_ssh.SISTEM_SSH)
        self.assertTrue(makine.SSH_KOMUTU.startswith(uzak_ssh.SISTEM_SSH + " "))

    def test_argv_ssh_komutu_ile_baslar(self) -> None:
        m = mock.Mock(ssh="kisi@makine", kok="D:/proje", cikti="D:/cikti")
        with mock.patch.object(uzak_ssh, "ssh_komutu", return_value="SISTEM"):
            self.assertEqual(uzak_ssh.argv(m, "x")[0], "SISTEM")


if __name__ == "__main__":
    unittest.main()
