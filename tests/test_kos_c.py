from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from unittest import mock

from tests.kos_taban import KosTabani
from yolharitasi import islem, kos


class KosTestiC(KosTabani):
    def test_canli_sonraki_yazar_kaydet_temizler(self) -> None:
        self.assertEqual(kos.canli_oku(self.ayar), {})
        kos.sonraki(self.ayar, saat=lambda: 1000.0)
        v = kos.canli_oku(self.ayar)
        m = v["madde"]
        self.assertEqual(m["kod"], self.kod(self.bir))
        self.assertEqual((m["model"], m["efor"], m["yer"], m["baslangic"]), ("sonnet", "medium", "alt ajan", 1000.0))
        kos.sonraki(self.ayar, saat=lambda: 1500.0)
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["baslangic"], 1000.0, "aynı madde sürerse başlangıç korunur")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        kos.kaydet(self.ayar, self.bir, "durum: bitti")
        self.assertFalse(kos.canli_yolu(self.ayar).exists(), "kaydet temizler (sürücü yoksa dosya kalmaz)")
        kos.sonraki(self.ayar, oturum="sonnet")
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["yer"], "bu sohbet")

    def test_canli_surucu_pid_arac_madde_temizlenince_kalir(self) -> None:
        kos.canli_surucu(self.ayar, 4242, lambda: 10.0)
        with mock.patch.object(kos.os, "getpid", return_value=4242):  # sürücü süreci kendi kaydını engel saymaz
            kos.sonraki(self.ayar, saat=lambda: 11.0)
        kos.canli_yer(self.ayar, "sürücü", lambda: 12.0)
        kos.canli_arac(self.ayar, "Bash", lambda: 13.0)
        v = kos.canli_oku(self.ayar)
        self.assertEqual(v["madde"]["yer"], "sürücü")
        self.assertEqual((v["surucu"]["pid"], v["surucu"]["arac"], v["surucu"]["arac_zaman"]), (4242, "Bash", 13.0))
        kos.kaydet(self.ayar, self.bir, "durum: kapanmadı")
        v = kos.canli_oku(self.ayar)
        self.assertNotIn("madde", v)
        self.assertEqual(v["surucu"]["pid"], 4242, "sürücü bölümü kaydetten sonra da kalır")
        kos.canli_bitir(self.ayar)
        self.assertEqual(kos.canli_oku(self.ayar), {})

    def test_tek_zincir_kilidi(self) -> None:
        """MOT-KOS-30: yaşayan başka sürücü ya da başka hesabın taze maddesi varken sonraki DUR; bayat kayıt engellemez."""
        kos.canli_surucu(self.ayar, 999999, lambda: 100.0)
        with mock.patch.object(kos, "yasiyor", return_value=True):
            p = kos.sonraki(self.ayar, saat=lambda: 101.0)
        self.assertTrue(p.startswith("DUR zincir gece sürücüsünde (pid 999999"), p)
        self.assertEqual(self.harita().madde(self.bir).kutu, " ", "madde başlatılmadı")
        with mock.patch.object(kos, "yasiyor", return_value=False):
            self.assertIn("PAKET", kos.sonraki(self.ayar, saat=lambda: 102.0), "ölü sürücü engellemez")
        kos.canli_bitir(self.ayar)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(Path.home() / ".claude-hesap-ikinci")}):
            kos.sonraki(self.ayar, saat=lambda: 200.0)
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["hesap"], ".claude-ikinci")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
            p = kos.sonraki(self.ayar, saat=lambda: 201.0)
            self.assertIn("başka hesabın sohbetinde sürüyor (.claude-ikinci)", p)
            sn = int(self.ayar.ham.get("kos", {}).get("oturum_sn", 3600))
            self.assertIn("PAKET", kos.sonraki(self.ayar, saat=lambda: 200.0 + sn + 1), "bayat kayıt engellemez")

    def test_ayni_hesapta_ikinci_sohbet_kilitli(self) -> None:
        """MOT-KOS-31: aynı hesapta başka oturumun taze maddesi varken sonraki DUR; --zorla devralır."""
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "aaaa1111-oturum"}):
            kos.sonraki(self.ayar, saat=lambda: 100.0)
            self.assertIn("PAKET", kos.sonraki(self.ayar, saat=lambda: 101.0), "aynı oturum sürer")
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["oturum"], "aaaa1111-oturum")
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bbbb2222-oturum"}):
            p = kos.sonraki(self.ayar, saat=lambda: 102.0)
            self.assertIn("başka sohbette sürüyor (oturum aaaa1111)", p)
            self.assertIn("--zorla", p)
            self.assertIn("PAKET", kos.sonraki(self.ayar, saat=lambda: 103.0, zorla=True))
        self.assertEqual(kos.canli_oku(self.ayar)["madde"]["oturum"], "bbbb2222-oturum", "zorla devralır")

    def test_yazma_kancasi(self) -> None:
        """MOT-KOS-31: PreToolUse yazma kancası; yaşayan sürücü ya da başka oturumun maddesi varken reddeder."""
        from yolharitasi import kanca

        girdi = {"cwd": str(self.kok), "session_id": "bbbb2222-oturum", "tool_name": "Edit"}
        self.assertIsNone(kanca.yazma(girdi), "kayıt yok: geçer")
        kos.canli_surucu(self.ayar, 999999)
        with mock.patch.object(kos, "yasiyor", return_value=True):
            r = kanca.yazma(girdi)
            assert r is not None
            self.assertEqual(r["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertIn("gece sürücüsü çalışıyor (pid 999999", r["hookSpecificOutput"]["permissionDecisionReason"])
            with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
                self.assertIsNone(kanca.yazma(girdi), "sürücünün alt oturumu geçer")
        with mock.patch.object(kos, "yasiyor", return_value=False):
            self.assertIsNone(kanca.yazma(girdi), "ölü sürücü engellemez")
        kos.canli_bitir(self.ayar)
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "aaaa1111-oturum"}):
            kos.sonraki(self.ayar)
        r = kanca.yazma(girdi)
        assert r is not None
        self.assertIn("başka sohbette sürüyor", r["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(kanca.yazma({**girdi, "session_id": "aaaa1111-oturum"}), "zinciri yürüten sohbet geçer")
        self.assertIsNone(kanca.yazma({"cwd": str(self.ev)}), "yh projesi değil: geçer")

    def test_yazma_kancasi_kok_disi_gecer(self) -> None:
        """MOT-KOS-33: yalnız proje kökü altındaki yol reddedilir; kök dışı (geçici klasör) geçer."""
        from yolharitasi import kanca

        kos.canli_surucu(self.ayar, 999999)
        with mock.patch.object(kos, "yasiyor", return_value=True):
            temel = {"cwd": str(self.kok), "session_id": "bbbb2222-oturum", "tool_name": "Write"}
            ic = {**temel, "tool_input": {"file_path": str(self.kok / "a" / "x.md")}}
            r = kanca.yazma(ic)
            assert r is not None
            self.assertEqual(r["hookSpecificOutput"]["permissionDecision"], "deny", "kök içi ret")
            goreli = {**temel, "tool_input": {"file_path": "a/x.md"}}
            self.assertIsNotNone(kanca.yazma(goreli), "göreli yol kök içi: ret")
            dis = {**temel, "tool_input": {"file_path": str(self.ev / "gecici.txt")}}
            self.assertIsNone(kanca.yazma(dis), "kök dışı geçer")

    def test_canli_bayatlik(self) -> None:
        self.assertIsNone(kos.canli_bayat(self.ayar), "dosya yok: bayat değil")
        kos.sonraki(self.ayar, saat=lambda: 1000.0)
        sn = int(self.ayar.ham.get("kos", {}).get("oturum_sn", 3600))
        self.assertIsNone(kos.canli_bayat(self.ayar, saat=lambda: 1000.0 + sn))
        self.assertIn("güncellenmedi", kos.canli_bayat(self.ayar, saat=lambda: 1000.0 + sn + 1) or "")
        kos.canli_surucu(self.ayar, 777, lambda: 2000.0)
        self.assertIsNone(kos.canli_bayat(self.ayar, saat=lambda: 2001.0, canli=lambda p: True))
        ol = kos.canli_bayat(self.ayar, saat=lambda: 2001.0, canli=lambda p: False)
        self.assertIn("yaşamıyor", ol or "")
        self.assertIn("777", ol or "")
        kos.canli_yolu(self.ayar).write_text("{bozuk", encoding="utf-8")
        self.assertIsNone(kos.canli_bayat(self.ayar), "bozuk dosya boş sayılır")

    def test_durum_satiri(self) -> None:
        bos = kos.durum_satiri(self.ayar, saat=lambda: 1000.0)
        self.assertIn("%", bos)
        self.assertNotIn(chr(10), bos)
        kos.sonraki(self.ayar, saat=lambda: 1000.0)
        kos.canli_surucu(self.ayar, 777, lambda: 1000.0)
        kos.canli_arac(self.ayar, "Bash", lambda: 1100.0)
        t = kos.durum_satiri(self.ayar, saat=lambda: 1120.0, canli=lambda p: True)
        self.assertTrue(t.startswith("kos ▶ "), t)
        self.assertIn("2 dk", t)
        self.assertTrue(t.endswith("Bash"), t)
        self.assertNotIn(chr(10), t)
        olu = kos.durum_satiri(self.ayar, saat=lambda: 1120.0, canli=lambda p: False)
        self.assertTrue(olu.startswith("kos ✖ durdu"), olu)
        self.assertIn("777", olu)

    def test_durum_metni_canli_dosyayi_kullanir(self) -> None:
        self.assertNotIn("sürücü", kos.durum_metni(self.ayar, saat=lambda: 1000.0))
        kos.sonraki(self.ayar, saat=lambda: 1000.0)
        kos.canli_surucu(self.ayar, 777, lambda: 1000.0)
        t = kos.durum_metni(self.ayar, saat=lambda: 1120.0, canli=lambda p: True)
        self.assertIn("sürücü canlı · madde ", t)
        self.assertIn("2 dk", t)
        olu = kos.durum_metni(self.ayar, saat=lambda: 1120.0, canli=lambda p: False)
        self.assertIn("sürücü durdu", olu)
        self.assertIn("777", olu)

    def test_adim_notu_madde_adimlarini_yazar_sinirli_kalir(self) -> None:
        kos.canli_surucu(self.ayar, 4242, lambda: 10.0)
        with mock.patch.object(kos.os, "getpid", return_value=4242):
            kos.sonraki(self.ayar, saat=lambda: 11.0)
        kos.canli_arac(self.ayar, "Read", lambda: 12.0, ayrinti="kos.py")
        kos.canli_arac(self.ayar, "Bash", lambda: 13.0, ayrinti="Testleri koş")
        v = kos.canli_oku(self.ayar)
        self.assertEqual((v["madde"]["adim"], v["surucu"]["ayrinti"]), (2, "Testleri koş"))
        not_ = kos.adim_notu_yolu(self.ayar).read_text(encoding="utf-8")
        self.assertIn("# Şimdi yürüyen: " + v["madde"]["kod"], not_)
        self.assertIn("**Read** · kos.py", not_)
        self.assertLess(not_.index("**Read**"), not_.index("**Bash**"))
        for i in range(kos.ADIM_SINIRI + 5):
            kos.canli_arac(self.ayar, "Grep", lambda: 14.0, ayrinti=f"d{i}")
        satir = [s for s in kos.adim_notu_yolu(self.ayar).read_text(encoding="utf-8").splitlines() if s.startswith("- ")]
        self.assertEqual(len(satir), kos.ADIM_SINIRI + 1, "son N adım + atıldı işareti")
        self.assertTrue(satir[0].startswith("- … "))
        self.assertIn(f"d{kos.ADIM_SINIRI + 4}", satir[-1])

    def test_arac_ayrintisi_kisa_parca(self) -> None:
        self.assertEqual(kos._arac_ayrintisi({"command": "ls -la", "description": "Dosyaları listele"}), "Dosyaları listele")
        self.assertEqual(kos._arac_ayrintisi({"file_path": r"C:\a\b\kos.py"}), "kos.py")
        self.assertEqual(kos._arac_ayrintisi({"pattern": "def x"}), "def x")
        self.assertEqual(len(kos._arac_ayrintisi({"command": "x" * 200})), 80)
        self.assertEqual(kos._arac_ayrintisi(None), "")
        cagri = {"type": "tool_use", "name": "Read", "input": {"file_path": "/a/b.md"}}
        sat = json.dumps({"type": "assistant", "message": {"content": [cagri]}})
        self.assertEqual(kos._satir_adimlari(sat), [("Read", "b.md")])

    def test_canli_arac_satirdan_ayiklanir(self) -> None:
        icerik = [{"type": "text", "text": "x"}, {"type": "tool_use", "name": "Read"}, {"type": "tool_use", "name": "Edit"}]
        sat = json.dumps({"type": "assistant", "message": {"content": icerik}})
        self.assertEqual(kos._satir_araci(sat), "Edit")
        self.assertIsNone(kos._satir_araci('{"type":"result","result":"tool_use"}'))
        self.assertIsNone(kos._satir_araci("düz satır"))

    def test_sur_canli_dosyayi_yazar_ve_bitince_siler(self) -> None:
        gorulen: list[dict] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            v = kos.canli_oku(ayar)
            gorulen.append(v)
            kos.canli_arac(ayar, "Bash")
            islem.bitti(ayar, self.harita().madde(v["madde"]["id"]).id, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(self.ayar, calistir=sahte, dal_ac=False)
        self.assertTrue(gorulen)
        self.assertEqual(gorulen[0]["madde"]["yer"], "sürücü")
        self.assertEqual(gorulen[0]["surucu"]["pid"], os.getpid())
        self.assertFalse(kos.canli_yolu(self.ayar).exists(), "sürücü çıkınca dosya kalkar")

    def test_claude_calistir_akista_son_araci_yazar(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            betik = Path(d) / "sahte.py"
            betik.write_text(
                "import json,sys\nsys.stdin.read()\n"
                "print(json.dumps({'type':'assistant','message':{'content':[{'type':'tool_use','name':'Grep'}]}}))\n"
                "print(json.dumps({'type':'result','result':'durum: bitti'}))\n",
                encoding="utf-8",
            )
            import sys

            with mock.patch.dict(os.environ, {"YH_CLAUDE": f'"{sys.executable}" "{betik}"'}):
                rc, cikti = kos.claude_calistir(self.ayar, "istem", "sonnet", "medium")
        self.assertEqual(rc, 0)
        self.assertIn("durum: bitti", kos._ozet(cikti))
        self.assertEqual(kos.canli_oku(self.ayar)["surucu"]["arac"], "Grep")

    def test_hafif_bayraklar_komutta(self) -> None:
        import sys

        ayar = self.ayar  # property: her çağrıda yeni nesne, tek örnek tut

        with tempfile.TemporaryDirectory() as d:
            betik = Path(d) / "sahte.py"
            betik.write_text("import sys\nsys.stdin.read()\nprint(' '.join(sys.argv[1:]))\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"YH_CLAUDE": f'"{sys.executable}" "{betik}"'}):
                rc, cikti = kos.claude_calistir(ayar, "i", "sonnet", "medium")
                self.assertEqual(rc, 0)
                self.assertIn("--strict-mcp-config", cikti)
                self.assertIn("--disable-slash-commands", cikti)
                self.assertIn("--tools Read,Edit,Write,Bash,Grep,Glob", cikti)
                self.assertNotIn("--bare", cikti)
                ayar.ham.setdefault("kos", {})["hafif"] = False
                rc, cikti = kos.claude_calistir(ayar, "i", "sonnet", "medium")
                self.assertNotIn("--strict-mcp-config", cikti)
                self.assertNotIn("--tools", cikti)

    def test_hesaplar_ayari_claude_o_dizinle_baslar(self) -> None:
        import contextlib
        import io
        import sys

        ayar = self.ayar
        ok, eksik_kimlik, yok = self.ev / "a", self.ev / "b", self.ev / "yok"
        ok.mkdir()
        (ok / ".credentials.json").write_text("{}", encoding="utf-8")
        eksik_kimlik.mkdir()
        ayar.ham.setdefault("kos", {})["hesaplar"] = [str(yok), str(eksik_kimlik), str(ok)]
        uygun, uyari = kos.hesap_dizinleri(ayar)
        self.assertEqual(uygun, [ok])
        self.assertEqual(len(uyari), 2)
        with tempfile.TemporaryDirectory() as d:
            betik = Path(d) / "sahte.py"
            betik.write_text(
                "import os,sys\nsys.stdin.read()\nprint(os.environ.get('CLAUDE_CONFIG_DIR'))\n",
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"YH_CLAUDE": f'"{sys.executable}" "{betik}"'}):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    rc, cikti = kos.claude_calistir(ayar, "i", "sonnet", "medium")
                self.assertEqual((rc, cikti.strip()), (0, str(ok)))
                self.assertIn("UYARI hesap atlandı", err.getvalue())
                del ayar.ham["kos"]["hesaplar"]  # ayar yok: bugünkü gibi, ortam olduğu gibi
                rc, cikti = kos.claude_calistir(ayar, "i", "sonnet", "medium")
                self.assertEqual(cikti.strip(), str(self.ev))
        ayar.ham["kos"]["hesaplar"] = [str(yok)]
        self.assertIsNone(kos.hesap_sec(ayar))

    def test_sur_gercek_surec_sahte_claude(self) -> None:
        import os
        import sys
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as d:
            gunluk = Path(d) / "args.txt"
            betik = Path(d) / "sahte.py"
            betik.write_text(
                "import sys\n"
                "g = sys.stdin.read()[:12].replace(chr(10), '~')\n"
                "open(sys.argv[1], 'a').write(' '.join(sys.argv[2:]) + '|' + g + chr(10))\n"
                "print('durum: kapanmadı')\n",
                encoding="utf-8",
            )
            eski = os.environ.get("YH_CLAUDE")
            os.environ["YH_CLAUDE"] = f'"{sys.executable}" "{betik}" "{gunluk}"'
            try:
                son = kos.sur(self.ayar)
            finally:
                if eski is None:
                    os.environ.pop("YH_CLAUDE")
                else:
                    os.environ["YH_CLAUDE"] = eski
            satir = gunluk.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(satir), 3, satir)  # 2 deneme + teşhis turu (MOT-KOS-43)
            self.assertTrue(
                satir[0].startswith(
                    "-p --output-format stream-json --verbose --model sonnet --effort medium --permission-mode auto "
                    "--strict-mcp-config --disable-slash-commands --tools Read,Edit,Write,Bash,Grep,Glob|[ctx:atla]~P"
                ),
                satir[0],
            )
            self.assertIn("deneme kapanmadı", son)

    def test_sur_gece_dali_madde_basi_commit(self) -> None:
        """MOT-KOS-13 (K-0036): kos sur yh/gece-TARİH dalı açar; her TAMAM madde tek commit (madde adı + kanıt), yalnız
        madde sırasında değişen dosyalar; önceden kirli dosya girmez; push yok; rapor dal + commit listesini verir."""
        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "ilk")
        (self.ayar.kok / "kirli.txt").write_text("önceden\n", encoding="utf-8")
        yazilan = {self.bir: "bir.txt", self.iki: "iki.txt"}

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            (ayar.kok / yazilan[kimlik]).write_text("iş\n", encoding="utf-8")
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(self.ayar, calistir=sahte, saat=lambda: 1_790_000_000.0)
        dal = self._git("rev-parse", "--abbrev-ref", "HEAD")
        self.assertTrue(dal.startswith("yh/gece-2026-"), dal)
        kayit = self._git("log", "--format=%s", "main..HEAD").splitlines()
        self.assertEqual(len(kayit), 2, kayit)
        self.assertIn(self.kod(self.bir), kayit[1])
        self.assertIn("kanıt: test 1/1", self._git("log", "-1", "--format=%B", "HEAD~1"))
        ilk = self._git("show", "--name-only", "--format=", "HEAD~1").splitlines()
        self.assertIn("bir.txt", ilk)
        self.assertNotIn("iki.txt", ilk)
        tum = self._git("diff", "--name-only", "main", "HEAD").splitlines()
        self.assertNotIn("kirli.txt", tum, "madde öncesi değişiklik commit'e girmez")
        self.assertIn("kirli.txt", self._git("status", "--porcelain"))
        self.assertEqual(self._git("remote"), "", "push yok")
        rapor = kos.rapor_yolu(self.ayar).read_text(encoding="utf-8")
        self.assertIn(f"Gece dalı: {dal}", rapor)
        self.assertEqual(rapor.count("- Commit: "), 2)
        kos.sur(self.ayar, calistir=sahte)
        self.assertEqual(self._git("rev-parse", "--abbrev-ref", "HEAD"), dal, "gece dalındaysa yeni dal açılmaz")

    def test_sur_commit_yalniz_isci_yazi_kaydi(self) -> None:
        """MOT-KOS-32a (F-0014): sürücü ortamında yazma kancası işçinin yolunu kaydeder; madde commit'i yalnız onu alır,
        aynı aralıkta dışarıdan yazılan dosya girmez. Kayıt yoksa fark yöntemi (commit_yollari)."""
        from yolharitasi import kanca

        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "ilk")

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            (ayar.kok / "isci.txt").write_text("iş\n", encoding="utf-8")
            (ayar.kok / "dis.txt").write_text("başka sohbet\n", encoding="utf-8")
            girdi = {"cwd": str(ayar.kok), "tool_input": {"file_path": str(ayar.kok / "isci.txt")}}
            with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
                self.assertIsNone(kanca.yazma(girdi))
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(self.ayar, calistir=sahte, azami=1, saat=lambda: 1_790_000_000.0)
        ilk = self._git("show", "--name-only", "--format=", "HEAD").splitlines()
        kod = [y for y in ilk if not y.lstrip('"').startswith("yol-haritasi/")]  # MOT-KOS-50e: harita kasası da girer
        self.assertEqual(kod, ["isci.txt"], ilk)
        self.assertIn("dis.txt", self._git("status", "--porcelain"))
        self.assertIsNone(kos.yazi_kaydi(self.ayar, self.bir), "commit sonrası kayıt silinir")
        self.assertEqual(kos.commit_yollari(self.ayar, self.bir, ["a", "b"]), ["a", "b"], "kayıt yok: fark yöntemi")
        kos.yazi_kaydet(self.ayar, self.bir, "a")
        self.assertEqual(kos.commit_yollari(self.ayar, self.bir, ["a", "b"]), ["a"])
