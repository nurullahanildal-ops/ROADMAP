"""MOT-DVR-17a: salt okuma denetçi ajanı kullanıcı düzeyine kurulur ve kaldırılır."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import kur_kullanici

from yolharitasi import ortam

DEPO = Path(__file__).resolve().parents[1]
AJAN = DEPO / ".claude" / "agents" / "yh-denetci.md"


class DenetciKurulumTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.depo = Path(gecici.name) / "depo"
        self.cl = Path(gecici.name) / "claude"
        surum = self.depo / "motor" / "yolharitasi" / "__init__.py"
        surum.parent.mkdir(parents=True)
        surum.write_bytes((DEPO / "motor" / "yolharitasi" / "__init__.py").read_bytes())

    def _ajan_yaz(self) -> str:
        metin = "---\nname: yh-denetci\ntools: Read, Grep, Glob\n---\n\ngövde <komut>\n"
        hedef = self.depo / ".claude" / "agents" / "yh-denetci.md"
        hedef.parent.mkdir(parents=True)
        hedef.write_text(metin, encoding="utf-8", newline="\n")
        return metin

    def test_ajan_yoksa_beklenmez(self) -> None:
        self.assertNotIn("agents/yh-denetci.md", kur_kullanici.beklenen(self.depo))

    def test_kurulur_ve_kaldirilir(self) -> None:
        metin = self._ajan_yaz()
        baska = self.cl / "agents" / "benim.md"
        baska.parent.mkdir(parents=True)
        baska.write_text("kişinin ajanı", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.kur(self.depo, self.cl, kancalar=False)
            hedef = self.cl / "agents" / "yh-denetci.md"
            self.assertEqual(hedef.read_text(encoding="utf-8"), metin)
            self.assertEqual(kur_kullanici.durum(self.depo, self.cl), ([], [], []))
            kur_kullanici.kaldir(self.depo, self.cl)
        self.assertFalse(hedef.exists())
        self.assertTrue(baska.is_file(), "başka ajana dokunulmaz")


def _ssh_mi(komut: list[str]) -> bool:
    """ortam ssh'i uzak_ssh.ssh_komutu() ile başlatır: Windows'ta sistem OpenSSH'nin tam yolu."""
    return Path(komut[0]).stem.lower() == "ssh"


def sahte_calistir(ayarlar: dict[str, str], ssh_kodu: int = 0, kayit: list[list[str]] | None = None) -> ortam.Calistir:
    def calistir(komut: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
        if kayit is not None:
            kayit.append(komut)
        if _ssh_mi(komut):
            return ssh_kodu, "" if ssh_kodu == 0 else "Permission denied (publickey)."
        if "--get" in komut:
            deger = ayarlar.get(komut[-1], "")
            return (0, deger) if deger else (1, "")
        return 0, ""

    return calistir


class KatilimDenetimiTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.ev = Path(gecici.name)
        self.depo = self.ev / "depo"
        self.depo.mkdir()
        (self.depo / ".yolharitasi.toml").write_text(
            '[eko]\nssh_port = 2222\nkatilim_makine = "laptop"\n', encoding="utf-8"
        )
        self.ssh = self.ev / ".ssh"
        self.ssh.mkdir()

    def _ssh_hazirla(self, port: str = "2222") -> None:
        (self.ssh / "id_gitea_laptop").write_text("x", encoding="utf-8")
        (self.ssh / "id_gitea_laptop.pub").write_text("x", encoding="utf-8")
        (self.ssh / "config").write_text(
            f"Host baska\n  Port 22\nHost gitea\n  HostName 10.0.0.1\n  Port {port}\n  User git\n"
            "  IdentityFile ~/.ssh/id_gitea_laptop\nHost son\n  Port 1\n",
            encoding="utf-8",
        )

    def test_bos_makine_hepsi_eksik_ve_salt_okur(self) -> None:
        kayit: list[list[str]] = []
        b = ortam.katilim_denetle(self.depo, sahte_calistir({}, kayit=kayit), self.ev)
        self.assertEqual([x.tamam for x in b], [False] * 5)
        self.assertTrue(all("--get" in k for k in kayit), kayit)
        self.assertEqual(list(self.ssh.iterdir()), [])
        m = ortam.metin(b)
        self.assertIn("ssh-keygen -t ed25519", m)
        self.assertIn("config yh.makine laptop", m)
        self.assertIn("ekip kip uye", m)

    def test_hazir_makine_tamam(self) -> None:
        self._ssh_hazirla()
        kayit: list[list[str]] = []
        calistir = sahte_calistir({"yh.makine": "laptop", "yh.ekip": "uye"}, kayit=kayit)
        b = ortam.katilim_denetle(self.depo, calistir, self.ev)
        self.assertTrue(all(x.tamam for x in b), ortam.metin(b))
        ssh = next(k for k in kayit if _ssh_mi(k))
        self.assertIn("StrictHostKeyChecking=yes", ssh)

    def test_yanlis_port_ve_ssh_reddi(self) -> None:
        self._ssh_hazirla(port="22")
        b = {x.ad: x for x in ortam.katilim_denetle(self.depo, sahte_calistir({}, ssh_kodu=255), self.ev)}
        self.assertEqual(b["SSH ayarı (Host gitea)"].ayrinti, "eksik: Port 2222")
        self.assertFalse(b["Gitea erişimi"].tamam)
        self.assertIn("Permission denied", b["Gitea erişimi"].ayrinti)

    def test_eko_ayari_yoksa_uygulanmaz(self) -> None:
        (self.depo / ".yolharitasi.toml").unlink()
        b = ortam.katilim_denetle(self.depo, sahte_calistir({}), self.ev)
        self.assertEqual([(x.tamam, x.komut) for x in b], [(True, None)])
        self.assertIn("ekosistem ayarı yok", b[0].ayrinti)

    def test_ana_makineye_dokunmaz(self) -> None:
        b = ortam.katilim_denetle(self.depo, sahte_calistir({"yh.ekip": "ana"}), self.ev)
        self.assertEqual(len(b), 1)
        self.assertTrue(b[0].tamam)
        self.assertIsNone(b[0].komut)

    def test_kur_onaysiz_yazmaz_onayla_yalniz_git_ayarlari(self) -> None:
        b = ortam.katilim_denetle(self.depo, sahte_calistir({}), self.ev)
        kayit: list[list[str]] = []
        ortam.kur(b, lambda s: False, calistir=sahte_calistir({}, kayit=kayit))
        self.assertEqual(kayit, [])
        sonuc = ortam.kur(b, lambda s: True, calistir=sahte_calistir({}, kayit=kayit))
        self.assertEqual([k[-3:] for k in kayit], [["config", "yh.makine", "laptop"], ["ekip", "kip", "uye"]])
        self.assertTrue(any(s.startswith("Gitea SSH anahtarı: elle yap:") for s in sonuc))


class KatilimKapisiTesti(unittest.TestCase):
    def _kos(self, rol: str, cevap: bool = False, **kw: bool) -> tuple[bool, list[str]]:
        sorular: list[str] = []
        with (
            mock.patch.object(ortam, "ekip_rolu", return_value=rol),
            mock.patch.object(ortam, "katilim_denetle", return_value=[]) as denetim,
            mock.patch.object(ortam, "kur", return_value=[]),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            kur_kullanici.katilim_denetle(sor=lambda s: sorular.append(s) or cevap, **kw)
        return denetim.called, sorular

    def test_ayarsiz_klon(self) -> None:
        self.assertEqual(self._kos(""), (False, []))
        calisti, sorular = self._kos("", kur=True)
        self.assertFalse(calisti)
        self.assertEqual(len(sorular), 1)
        self.assertTrue(self._kos("", cevap=True, kur=True)[0])
        self.assertEqual(self._kos("", istendi=True), (True, []))

    def test_uye_denetlenir_ana_sorulmaz(self) -> None:
        self.assertEqual(self._kos("uye"), (True, []))
        self.assertEqual(self._kos("ana", cevap=True, kur=True), (False, []))


@unittest.skipUnless(AJAN.is_file(), "ajan dosyası korunan yolda; kişi onayıyla eklenir")
class DenetciAraclariTesti(unittest.TestCase):
    def test_yalniz_okuma_araclari(self) -> None:
        on = AJAN.read_text(encoding="utf-8").split("---")[1]
        satir = next(s for s in on.splitlines() if s.startswith("tools:"))
        self.assertEqual({a.strip() for a in satir[6:].split(",")}, {"Read", "Grep", "Glob"})


if __name__ == "__main__":
    unittest.main()
