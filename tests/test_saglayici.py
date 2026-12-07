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
        e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "YH_KOS_SURUCU")}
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


class OturumBaslatmaTest(unittest.TestCase):
    def test_claude_komutu_oncelik(self) -> None:
        with mock.patch.dict(os.environ, {"YH_CLAUDE": "x-yok --a"}), mock.patch("shutil.which", return_value=None):
            self.assertEqual(saglayici.claude_komutu(None, "ayarcl"), ["x-yok", "--a"])
        with mock.patch.dict(os.environ, {}, clear=False), mock.patch("shutil.which", return_value=None):
            os.environ.pop("YH_CLAUDE", None)
            self.assertEqual(saglayici.claude_komutu(None, "ayarcl"), ["ayarcl"])
            self.assertEqual(saglayici.claude_komutu(None, ""), ["claude"])

    def test_claude_komutu_tek_parca_yola_cozulur(self) -> None:
        with mock.patch("shutil.which", return_value="/bin/claude"):
            self.assertEqual(saglayici.claude_komutu("claude"), ["/bin/claude"])

    def test_oturum_komutu_bayraklar(self) -> None:
        k = saglayici.oturum_komutu(["claude"], "sonnet", "medium", "auto", True)
        self.assertEqual(k[:4], ["claude", "-p", "--output-format", "stream-json"])
        self.assertIn("--verbose", k)
        self.assertEqual(k[k.index("--model") + 1], "sonnet")
        self.assertEqual(k[k.index("--effort") + 1], "medium")
        self.assertEqual(k[k.index("--permission-mode") + 1], "auto")
        self.assertIn("--strict-mcp-config", k)
        self.assertEqual(k[k.index("--tools") + 1], saglayici.HAFIF_ARACLAR)

    def test_hafif_kapali(self) -> None:
        k = saglayici.oturum_komutu(["claude"], "m", "e", "auto", False)
        self.assertNotIn("--tools", k)
        self.assertEqual(saglayici.hafif_bayraklari(False), [])

    def test_oturum_ortami_hesap(self) -> None:
        o = saglayici.oturum_ortami(Path("/h/.claude-b"), {"A": "1"})
        self.assertEqual(o["CLAUDE_CONFIG_DIR"], str(Path("/h/.claude-b")))
        self.assertNotIn("CLAUDE_CONFIG_DIR", saglayici.oturum_ortami(None, {}))


class AyiklamaTest(unittest.TestCase):
    """MOT-VRM-6b-3: stream-json ölçümü ve limit okuma sağlayıcıda; kos aynı işlevleri çağırır."""

    def _cikti(self) -> str:
        import json

        limit = {"rateLimitType": "five_hour", "utilization": 0.4, "resetsAt": 1_800_000_000}
        usage = {"input_tokens": 3, "cache_read_input_tokens": 10, "cache_creation_input_tokens": 2, "output_tokens": 5}
        arac = {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "a.py"}}
        olaylar = (
            {"type": "rate_limit_event", "rate_limit_info": limit},
            {"type": "assistant", "message": {"id": "a", "model": "claude-x", "content": [arac], "usage": usage}},
        )
        return "\n".join(json.dumps(o) for o in olaylar) + "\nduz metin\n"

    def test_kullanim_ayikla(self) -> None:
        self.assertEqual(saglayici.kullanim_ayikla(self._cikti()), {"arac": 1, "token": 15})
        d = saglayici.kullanim_ayikla(self._cikti(), ayrinti=True)
        assert d is not None
        self.assertEqual((d["girdi"], d["cikti"], d["model"], d["okunan"]), (3, 5, "claude-x", ["a.py"]))
        self.assertIsNone(saglayici.kullanim_ayikla("düz metin"))

    def test_limit_ayikla(self) -> None:
        r = saglayici.limit_ayikla(self._cikti())
        self.assertEqual(r["five_hour"], {"utilization": 40.0, "resetsAt": 1_800_000_000.0})
        self.assertEqual(saglayici.limit_ayikla("düz metin"), {})

    def test_kos_ayni_islevleri_kullanir(self) -> None:
        from yolharitasi import kos

        self.assertIs(kos.kullanim_ayikla, saglayici.kullanim_ayikla)
        self.assertIs(kos.limit_ayikla, saglayici.limit_ayikla)
        self.assertIs(kos.hesap_etiketi, saglayici.hesap_etiketi)

    def test_alt_ajan_kullanim_saglayicidan(self) -> None:
        """MOT-VRM-6b-3b: alt ajan toplama sağlayıcı ayıklayıcısıyla; ölçüm alanı ve metni eski biçimde."""
        from yolharitasi import devir, kos

        self.assertIs(kos._kullanim_topla, saglayici._kullanim_topla)
        self.assertIs(kos._json_satirlari, saglayici.json_satirlari)
        with tempfile.TemporaryDirectory() as t:
            kayit = Path(t) / "oturum.jsonl"
            kayit.write_text("", encoding="utf-8")
            alt = Path(t) / "oturum" / "subagents"
            alt.mkdir(parents=True)
            (alt / "a.jsonl").write_text(self._cikti(), encoding="utf-8")
            with mock.patch.object(devir, "transcript_yolu", return_value=kayit):
                eski = kos.alt_ajan_kullanim(mock.Mock(), None, oturum="oturum")
                yeni = kos.alt_ajan_kullanim(mock.Mock(), None, oturum="oturum", ayrinti=True)
                self.assertIsNone(kos.alt_ajan_kullanim(mock.Mock(), 4e9, oturum="oturum"))
        self.assertEqual(eski, {"arac": 1, "token": 15})
        assert eski is not None and yeni is not None
        self.assertEqual(kos.olcum_metni(kos._olcum_alani(eski)), "1 araç çağrısı · 15 girdi token'ı")
        alan = kos._olcum_alani(yeni)
        # skill: MOT-KOS-64a, denemede çağrılan skill adları (boş liste = skill'siz)
        self.assertEqual(set(alan), {"arac", "token", "girdi", "cache_okuma", "cache_yazma", "cikti", "model", "skill"})
        self.assertEqual(
            kos.olcum_metni(alan),
            "1 araç çağrısı · 15 girdi token'ı (yeni 3 · önbellek okuma 10 · önbellek yazma 2 · çıktı 5 · claude-x)",
        )
        self.assertEqual(kos.olcum_metni(kos._olcum_alani(None)), kos.OLCULEMEDI)


class LimitSorguTest(unittest.TestCase):
    def test_komut_stream_json_haiku_aracsiz(self) -> None:
        k = saglayici.limit_sorgu_komutu(["claude", "--x"])
        self.assertEqual(k[:2], ["claude", "--x"])
        self.assertEqual(k[2:], ["-p", "--output-format", "stream-json", "--verbose", "--model", "haiku", "--tools", ""])

    def test_ortam_surucu_ve_hesap(self) -> None:
        o = saglayici.limit_sorgu_ortami(Path("/h/.claude-b"), {"A": "1", "YH_KOS_SURUCU": "0"})
        self.assertEqual(o["YH_KOS_SURUCU"], "1")
        self.assertEqual(o["CLAUDE_CONFIG_DIR"], str(Path("/h/.claude-b")))
        self.assertEqual(o["A"], "1")
        self.assertNotIn("CLAUDE_CONFIG_DIR", saglayici.limit_sorgu_ortami(None, {}))


class GitSaglayiciTest(unittest.TestCase):
    """EKO-GIT-2a: Git sağlayıcı arayüzü."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.kok = Path(self.tmp.name)

    def _toml_yaz(self, icerik: str) -> None:
        (self.kok / ".yolharitasi.toml").write_text(icerik, encoding="utf-8")

    def test_saglayici_olustur_turler(self) -> None:
        self.assertIsInstance(saglayici.saglayici_olustur("gitea"), saglayici.GiteaSaglayici)
        self.assertIsInstance(saglayici.saglayici_olustur("github"), saglayici.GithubSaglayici)
        self.assertIsInstance(saglayici.saglayici_olustur(""), saglayici.GithubSaglayici)
        self.assertIsInstance(saglayici.saglayici_olustur("bilinmeyen"), saglayici.GithubSaglayici)

    def test_saglayici_oku_toml(self) -> None:
        self.assertEqual(saglayici.saglayici_oku(self.kok), "")
        self._toml_yaz('[git]\nsaglayici = "gitea"\n')
        self.assertEqual(saglayici.saglayici_oku(self.kok), "gitea")
        self._toml_yaz('[git]\nsaglayici = "github"\n')
        self.assertEqual(saglayici.saglayici_oku(self.kok), "github")
        self._toml_yaz('[proje]\nad = "x"\n')
        self.assertEqual(saglayici.saglayici_oku(self.kok), "")

    def test_saglayici_oku_bozuk_toml(self) -> None:
        self._toml_yaz("bozuk [toml")
        self.assertEqual(saglayici.saglayici_oku(self.kok), "")

    def test_git_calistir_subprocess(self) -> None:
        with mock.patch("subprocess.run") as mr:
            mr.return_value = mock.Mock(returncode=0, stdout="cikti\n", stderr="")
            kod, cikti, hata = saglayici.git_calistir(self.kok, "status")
        self.assertEqual(kod, 0)
        self.assertEqual(cikti, "cikti")
        self.assertEqual(hata, "")
        args = mr.call_args[0][0]
        self.assertEqual(args[0], "git")
        self.assertIn("-C", args)
        self.assertIn("status", args)

    def test_git_calistir_hata_kodu(self) -> None:
        with mock.patch("subprocess.run") as mr:
            mr.return_value = mock.Mock(returncode=1, stdout="", stderr="hata mesajı")
            kod, _, hata = saglayici.git_calistir(self.kok, "push")
        self.assertEqual(kod, 1)
        self.assertEqual(hata, "hata mesajı")

    def test_git_calistir_timeout(self) -> None:
        import subprocess as _sp
        with mock.patch("subprocess.run", side_effect=_sp.TimeoutExpired(["git"], 1)):
            kod, _, hata = saglayici.git_calistir(self.kok, "fetch")
        self.assertEqual(kod, 1)
        self.assertIn("zaman", hata)

    def test_git_calistir_ayarsiz_github_gibi(self) -> None:
        """Ayar yoksa GithubSaglayici (mevcut davranış) devreye girer."""
        with mock.patch("subprocess.run") as mr:
            mr.return_value = mock.Mock(returncode=0, stdout="", stderr="")
            saglayici.git_calistir(self.kok, "log", "--oneline")
        self.assertTrue(mr.called)
        env = mr.call_args[1]["env"]
        self.assertEqual(env.get("GIT_TERMINAL_PROMPT"), "0")

    def test_git_calistir_toml_gitea(self) -> None:
        self._toml_yaz('[git]\nsaglayici = "gitea"\n')
        with mock.patch("subprocess.run") as mr:
            mr.return_value = mock.Mock(returncode=0, stdout="ok", stderr="")
            kod, cikti, _ = saglayici.git_calistir(self.kok, "remote", "-v")
        self.assertEqual(kod, 0)
        self.assertEqual(cikti, "ok")

    def test_git_calistir_ek_ortam(self) -> None:
        with mock.patch("subprocess.run") as mr:
            mr.return_value = mock.Mock(returncode=0, stdout="", stderr="")
            saglayici.git_calistir(self.kok, "commit", ek_ortam={"GIT_AUTHOR_NAME": "yh", "GIT_AUTHOR_EMAIL": "yh@localhost"})
        env = mr.call_args[1]["env"]
        self.assertEqual(env.get("GIT_AUTHOR_NAME"), "yh")
        self.assertEqual(env.get("GIT_AUTHOR_EMAIL"), "yh@localhost")
        self.assertEqual(env.get("GIT_TERMINAL_PROMPT"), "0")


class PrSaglayiciTest(unittest.TestCase):
    """EKO-GIT-12: PR işlemleri sağlayıcıda. Gerçek `gh` / ağ çağrılmaz."""

    def _ac(self, tur: str) -> str:
        return saglayici.saglayici_olustur(tur).pr_ac(Path("."), "origin", "main", "yh/m/x", "b", "g")

    def test_github_gh_yoksa_elle_yol(self) -> None:
        with mock.patch("shutil.which", return_value=None), mock.patch("subprocess.run") as mr:
            self.assertEqual(self._ac(""), "gh yok: PR'ı elle aç (yh/m/x → main)")
        mr.assert_not_called()

    def test_github_acik_pr_varsa_yenisi_acilmaz(self) -> None:
        with mock.patch("shutil.which", return_value="gh"), mock.patch("subprocess.run") as mr:
            mr.return_value = mock.Mock(returncode=0, stdout="http://h/pull/1\n", stderr="")
            self.assertEqual(self._ac("github"), "PR güncellendi: http://h/pull/1")
        self.assertEqual(mr.call_count, 1)

    def test_github_pr_acar_ve_hatayi_bildirir(self) -> None:
        yok = mock.Mock(returncode=0, stdout="", stderr="")
        with mock.patch("shutil.which", return_value="gh"), mock.patch("subprocess.run") as mr:
            mr.side_effect = [yok, mock.Mock(returncode=0, stdout="http://h/pull/2\n", stderr="")]
            self.assertEqual(self._ac("github"), "PR açıldı: http://h/pull/2")
            self.assertEqual(mr.call_args[0][0][:5], ["gh", "pr", "create", "--base", "main"])
            mr.side_effect = [yok, mock.Mock(returncode=1, stdout="", stderr="olmadı")]
            self.assertEqual(self._ac("github"), "PR açılamadı (olmadı); elle aç: yh/m/x → main")

    def test_github_pr_listesi_okumaz(self) -> None:
        self.assertIsNone(saglayici.saglayici_olustur("github").acik_prler(Path("."), "origin", "main"))

    def test_gitea_adres_yoksa_elle_yol_ve_istek_yok(self) -> None:
        git_yok = mock.patch.object(saglayici.GiteaSaglayici, "git_calistir", return_value=(1, "", ""))
        with mock.patch.dict(os.environ, {"GITEA_URL": ""}), git_yok, mock.patch("urllib.request.build_opener") as ac:
            metin = self._ac("gitea")
        self.assertIn("PR açılamadı (Gitea adresi yok", metin)
        self.assertIn("elle aç: yh/m/x → main", metin)
        ac.assert_not_called()


if __name__ == "__main__":
    unittest.main()
