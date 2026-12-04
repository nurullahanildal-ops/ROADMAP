from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kanca, kos


class DisEylemKancaTesti(KasaTesti):
    """MOT-KOS-100b (F-0057): işçinin dış eylem kalıbına uyan komutu onaysız reddedilir."""

    def setUp(self) -> None:
        super().setUp()
        ortam = mock.patch.dict("os.environ", {"YH_KOS_SURUCU": "1"})
        ortam.start()
        self.addCleanup(ortam.stop)

    def sonuc(self, komut: str, arac: str = "Bash") -> dict[str, object] | None:
        return kanca.git({"cwd": str(self.kok), "tool_name": arac, "tool_input": {"command": komut}})

    def reddedilir(self, komut: str, arac: str = "Bash") -> str:
        c = self.sonuc(komut, arac)
        assert c is not None, komut
        cikti = c["hookSpecificOutput"]
        assert isinstance(cikti, dict)
        self.assertEqual(cikti["permissionDecision"], "deny")
        return str(cikti["permissionDecisionReason"])

    def ayara_ekle(self, satir: str) -> None:
        yol = self.kok / ".yolharitasi.toml"
        metin = yol.read_text(encoding="utf-8").replace("[kurallar]\n", f"[kurallar]\n{satir}\n")
        yol.write_text(metin, encoding="utf-8", newline="\n")

    def test_dis_komutlar_reddedilir(self) -> None:
        for k in (
            "git push",
            "git -C x push origin main",
            "cd x && git push",
            'bash -c "git push origin main"',
            "gh pr create --fill",
            "npm publish",
            "twine upload dist/*",
            "curl -X POST https://ornek.invalid/a",
            'curl -s "-XPOST" https://ornek.invalid/a',
            "curl https://ornek.invalid/a -d x=1",
            "curl \\\n  --data-binary @f https://ornek.invalid/a",
        ):
            self.assertIn("dış eylem", self.reddedilir(k), k)
        self.reddedilir("Invoke-RestMethod https://ornek.invalid -Method Post", "PowerShell")

    def test_ic_komutlar_gecer(self) -> None:
        for k in (
            "git status",
            "git log --grep push",
            'yh ara K "git push yapılmadı"',
            'git commit -m "npm publish notu"',
            "curl -sf https://ornek.invalid/a -o x",
            "py -3.12 -m unittest tests.test_kanca",
        ):
            self.assertIsNone(self.sonuc(k), k)

    def test_isci_disinda_karismaz(self) -> None:
        with mock.patch.dict("os.environ", {"YH_KOS_SURUCU": ""}):
            self.assertIsNone(self.sonuc("git push"))

    def test_ayardaki_kalip_eklenir(self) -> None:
        self.assertIsNone(self.sonuc("paylas gonder"))
        self.ayara_ekle("dis_eylem_kaliplari = ['^paylas\\b']")
        self.reddedilir("paylas gonder")
        self.reddedilir("git push")  # ayar hazır kalıpları kaldırmaz

    def test_bozuk_kalip_kapali_kalir(self) -> None:
        self.ayara_ekle("dis_eylem_kaliplari = ['(']")
        self.assertIn("denetlenemedi", self.reddedilir("ls"))

    def test_onayli_dis_eylem_maddesi_gecer(self) -> None:
        m = next(iter(self.harita().maddeler.values()))
        canli = mock.patch.object(kos, "canli_oku", return_value={"madde": {"id": m.id}})
        canli.start()
        self.addCleanup(canli.stop)
        with mock.patch("yolharitasi.sira.dis_eylem", return_value=True):
            with mock.patch("yolharitasi.sira.onayli", return_value=False):
                self.reddedilir("git push")
            with mock.patch("yolharitasi.sira.onayli", return_value=True):
                self.assertIsNone(self.sonuc("git push"))

    def test_onayli_ic_madde_dis_komutu_acmaz(self) -> None:
        m = next(iter(self.harita().maddeler.values()))
        with (
            mock.patch.object(kos, "canli_oku", return_value={"madde": {"id": m.id}}),
            mock.patch("yolharitasi.sira.onayli", return_value=True),
        ):
            self.reddedilir("git push")
