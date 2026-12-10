"""MOT-KOS-50b/d/e: yıkıcı git koruması, koruma noktası, önceki test, önceki iz, oto commit (K-0139–K-0141)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kanca, koruma, kos, olay, yarim


def git(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", *a], cwd=kok, capture_output=True, check=True)
    return r.stdout.decode("utf-8", errors="replace").strip()


def depo_kur(kok: Path) -> None:
    git(kok, "init", "-q", "-b", "main")
    git(kok, "config", "user.name", "yh test")
    git(kok, "config", "user.email", "test@example.com")
    git(kok, "config", "commit.gpgsign", "false")
    git(kok, "add", "-A")
    git(kok, "commit", "-q", "-m", "ilk")


class YikiciGitTesti(unittest.TestCase):
    def test_kaybi_yapan_komutlar_reddedilir(self) -> None:
        for k in (
            'export PYTHONPATH=motor && py -m unittest -q; git stash -q && py -m unittest; git stash pop',
            "git stash pop",
            "git checkout stash@{0} -- . && git reset -q",
            "git checkout -- motor/kos.py",
            "git checkout HEAD motor/kos.py",
            "git restore motor/kos.py",
            "git reset --hard HEAD",
            "git clean -fd",
            "git -C /c/Projeler/x stash",
            "cd /c/x; git stash; py -3 a.py",
            "git switch --discard-changes main",
            "git rebase --autostash main",
            "git pull --autostash",
            "git -c rebase.autoStash=true rebase main",
            "git checkout-index -f -a",
            "git read-tree --reset -u HEAD",
        ):
            self.assertIsNotNone(koruma.yikici_git(k), k)

    def test_zararsiz_komutlar_gecer(self) -> None:
        for k in (
            "git stash list | head -3",
            "git stash show -p stash@{0}",
            "git status --short && git diff --stat",
            "git log --oneline -5",
            "git checkout -b yeni-dal",
            "git restore --staged motor/kos.py",
            'git commit -m "git stash ve git checkout -- . yasak"',
            "git commit -q -F - <<'EOF'\nişçi `git checkout stash@{0} -- .` ile yazdı\nEOF\ngit log -1",
            "git reset -q",
            'grep -n "git stash" motor/kos.py',
            "echo 'git reset --hard'",
            "git clean -n",
            "git rebase main",
            "git pull --ff-only",
        ):
            self.assertIsNone(koruma.yikici_git(k), k)

    def test_red_nedeni_guvenli_yolu_soyler(self) -> None:
        neden = koruma.red_nedeni("git stash -q")
        self.assertIsNotNone(neden)
        self.assertIn("yh kos onceki-test", str(neden))


class DalDegistirenTesti(unittest.TestCase):
    def test_duz_dal_degistirme_ve_clean_yakalanir(self) -> None:
        for k in (
            "git checkout main",
            "git checkout -",
            "git checkout -q eski-dal 2>&1 | tail -3",
            "git checkout motor/kos.py",
            "git checkout --detach",
            "git checkout -t origin/x",
            "git checkout -b yeni main",
            "git -C /c/x switch main",
            "git switch -",
            "git switch -c yeni main",
            "git switch --orphan bos",
            "cd x && git clean -d",
            "git clean -i",
        ):
            self.assertIsNotNone(koruma.dal_degistiren(k), k)

    def test_agaci_degistirmeyen_gecer(self) -> None:
        for k in (
            "git checkout -b yeni-dal",
            "git checkout -b yeni-dal 2>&1",
            "git checkout -b yeni-dal > cikti.txt",
            "git switch -c yeni-dal",
            "git switch --help",
            "git checkout",
            "git clean -n",
            "git clean -nd",
            "git clean --dry-run",
            "git branch -a",
            "git show main:motor/kos.py",
            'git commit -m "git checkout main"',
        ):
            self.assertIsNone(koruma.dal_degistiren(k), k)


class YarimHatKancaTesti(KasaTesti):
    def _karar(self, komut: str, surucu: bool = False) -> str | None:
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1" if surucu else ""}):
            c = kanca.git({"tool_name": "Bash", "tool_input": {"command": komut}, "cwd": str(self.kok)})
        return None if c is None else c["hookSpecificOutput"]["permissionDecision"]

    def test_yarim_hat_yokken_dal_degistirme_serbest(self) -> None:
        self.assertIsNone(self._karar("git checkout main"))
        self.assertIsNone(self._karar("git switch main", surucu=True))

    def test_yarim_hatta_kisiye_onay_isciye_red(self) -> None:
        yarim.kurulum_dugumu(self.ayar)
        self.assertEqual(self._karar("git checkout main"), "ask")
        self.assertEqual(self._karar("git switch main", surucu=True), "deny")
        self.assertEqual(self._karar("git clean -d"), "ask")
        self.assertEqual(self._karar("git checkout main && git stash"), "deny")
        self.assertIsNone(self._karar("git status"))
        olaylar = {k.get("olay") for k in olay.oku(self.ayar.durum_dizini)}
        self.assertLessEqual({"git_onay", "git_red"}, olaylar)

    def test_harita_okunamazsa_kapi_acilmaz(self) -> None:
        with mock.patch.object(koruma, "yarim_hatta", side_effect=OSError("bozuk")):
            self.assertEqual(self._karar("git switch main"), "ask")


class VeriRiskiTesti(unittest.TestCase):
    def test_veri_silen_ve_uretim_komutu_yakalanir(self) -> None:
        for k in (
            'psql -c "DROP TABLE kisi"',
            "mysql db -e 'truncate table log'",
            'echo "drop database x;" | psql',
            "psql <<EOF\nDROP SCHEMA public CASCADE;\nEOF",
            'docker exec db psql -U a -c "TRUNCATE kisi"',
            'bash -c "npx prisma migrate reset"',
            'mongosh --eval "db.dropDatabase()"',
            "redis-cli FLUSHALL",
            "php artisan migrate:fresh",
            "rails db:drop",
            "dropdb uygulama",
            "py -3.12 manage.py flush",
            "vercel deploy --prod",
            "NODE_ENV=production node tohum.js",
            "$env:RAILS_ENV='production'; rake gorev",
            "kubectl --context=acme-prod delete pod x",
            "terraform apply -var-file=prod.tfvars",
        ):
            self.assertTrue(any(koruma.veri_riskleri(k)), k)

    def test_okuma_ve_yerel_is_gecer(self) -> None:
        for k in (
            'grep -rn "DROP TABLE" src',
            "grep db:drop Rakefile",
            "rg psql docs",
            'git commit -m "DROP TABLE göçü"',
            'yh ara K "migrate reset koşulmadı"',
            'psql -c "select * from kisi"',
            "npx prisma migrate dev",
            "npm run build -- --prod",
            "NODE_ENV=production npm run build",
            "npm install --production",
            "node x.js --env=product",
            "truncate -s 0 gunluk.txt",
        ):
            self.assertFalse(any(koruma.veri_riskleri(k)), k)


class VeriKancaTesti(KasaTesti):
    def _karar(self, komut: str, surucu: bool = False) -> str | None:
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1" if surucu else ""}):
            c = kanca.git({"tool_name": "Bash", "tool_input": {"command": komut}, "cwd": str(self.kok)})
        return None if c is None else c["hookSpecificOutput"]["permissionDecision"]

    def test_sohbette_yalniz_yarim_hatta_onay_isciye_red(self) -> None:
        self.assertIsNone(self._karar("npx prisma migrate reset"))
        self.assertEqual(self._karar("npx prisma migrate reset", surucu=True), "deny")
        yarim.kurulum_dugumu(self.ayar)
        self.assertEqual(self._karar("npx prisma migrate reset"), "ask")
        self.assertEqual(self._karar("npx prisma migrate reset && git stash"), "deny")
        self.assertIn("veri_onay", {k.get("olay") for k in olay.oku(self.ayar.durum_dizini)})

    def test_onayli_dis_eylem_tek_veri_komutuna_yeter(self) -> None:
        m = mock.Mock(id="x")
        with (
            mock.patch.object(kanca, "_dis_eylem_maddesi", return_value=m),
            mock.patch("yolharitasi.onaytur.dis_onay_kullan", return_value=True) as kullan,
        ):
            self.assertEqual(self._karar("rails db:drop && rails db:reset", surucu=True), "deny")
            kullan.assert_not_called()
            self.assertIsNone(self._karar("npm publish --env=production", surucu=True))
            self.assertIsNone(self._karar('psql -c "drop table a"', surucu=True))
            self.assertEqual(kullan.call_count, 2)


class HataMetniTesti(unittest.TestCase):
    UYARI = "warning: in the working copy of 'a%d.py', LF will be replaced by CRLF the next time Git touches it"

    def test_satir_sonu_uyarilari_nedeni_gizlemez(self) -> None:
        stderr = "\n".join([*(self.UYARI % i for i in range(20)), "hint: ipucu", "fatal: Unable to create 'index.lock'"])
        self.assertEqual(koruma.hata_metni(stderr), "fatal: Unable to create 'index.lock'")

    def test_neden_satiri_basa_alinir(self) -> None:
        metin = koruma.hata_metni(self.UYARI % 1, "On branch main\n" + "\tmodified: x\n" * 40 + "no changes added to commit")
        self.assertTrue(metin.startswith("no changes added to commit"))

    def test_yalniz_uyari_varsa_bos_donmez(self) -> None:
        self.assertEqual(koruma.hata_metni(self.UYARI % 1), self.UYARI % 1)


class KorumaKancaTesti(KasaTesti):
    def test_projede_bash_stash_reddedilir(self) -> None:
        c = kanca.git({"tool_name": "Bash", "tool_input": {"command": "git stash -q"}, "cwd": str(self.kok)})
        self.assertIsNotNone(c)
        assert c is not None
        self.assertEqual(c["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertTrue(any(k.get("olay") == "git_red" for k in olay.oku(self.ayar.durum_dizini)))

    def test_okuma_ve_proje_disi_gecer(self) -> None:
        self.assertIsNone(kanca.git({"tool_name": "Bash", "tool_input": {"command": "git status"}, "cwd": str(self.kok)}))
        dis = self._gecici / "dis"
        dis.mkdir()
        self.assertIsNone(kanca.git({"tool_name": "Bash", "tool_input": {"command": "git stash"}, "cwd": str(dis)}))
        self.assertIsNone(kanca.git({"tool_name": "Edit", "tool_input": {"command": "git stash"}, "cwd": str(self.kok)}))


class GitDepoTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        depo_kur(self.kok)


class NoktaVeIzTesti(GitDepoTesti):
    def izli(self) -> Path:
        a = self.kok / "a.txt"
        a.write_text("ilk\n", encoding="utf-8")
        git(self.kok, "add", "a.txt")
        git(self.kok, "commit", "-q", "-m", "a")
        return a

    def test_nokta_agaca_dokunmaz_ve_ad_verir(self) -> None:
        a = self.izli()
        a.write_text("yarım iş\n", encoding="utf-8")
        ref = koruma.nokta(self.ayar, "deneme", 1_700_000_000)
        self.assertIsNotNone(ref)
        self.assertEqual(a.read_text(encoding="utf-8"), "yarım iş\n", "çalışma ağacı aynı")
        self.assertEqual(git(self.kok, "stash", "list"), "", "stash listesine girmez")
        self.assertIn("a.txt", git(self.kok, "show", "--name-only", "--format=", str(ref)))

    def test_temiz_agacta_nokta_yok(self) -> None:
        self.assertIsNone(koruma.nokta(self.ayar, "temiz"))

    def test_nokta_siniri(self) -> None:
        a = self.izli()
        for i in range(koruma.NOKTA_SINIRI + 3):
            a.write_text(f"{i}\n", encoding="utf-8")
            koruma.nokta(self.ayar, f"n{i}", 1_700_000_000 + i)
        self.assertEqual(len(git(self.kok, "for-each-ref", koruma.KORUMA_REF).splitlines()), koruma.NOKTA_SINIRI)

    def test_stash_izi_yakalanir(self) -> None:
        once = koruma.git_durumu(self.ayar)
        self.izli().write_text("x\n", encoding="utf-8")
        git(self.kok, "stash", "-u", "-q")
        self.assertIn("stash", str(koruma.ihlal_izi(self.ayar, once)))

    def test_ekip_kapanis_commiti_ihlal_degil(self) -> None:
        a = self.izli()  # izli() kendi commit'ini atar: `once`dan önce
        once = koruma.git_durumu(self.ayar)
        a.write_text("ekip\n", encoding="utf-8")
        git(self.kok, "commit", "-q", "-am", "yh ekip: MOT-EKP-5a Kod ve testler")
        self.assertIsNone(koruma.ihlal_izi(self.ayar, once))  # MOT-EKP-3b kapanışı (üye madde dalı)
        a.write_text("baska\n", encoding="utf-8")
        git(self.kok, "commit", "-q", "-am", "işçi kendi commit'i")
        self.assertIsNone(koruma.ihlal_izi(self.ayar, once))  # 2026-12-10: düz ileri commit iş silmez, koşu sürer
        git(self.kok, "reset", "-q", "--hard", "HEAD~1")
        self.assertIn("HEAD hareket etti", str(koruma.ihlal_izi(self.ayar, once)))

    def test_yan_oturumun_ilgisiz_commiti_ihlal_degil(self) -> None:
        a = self.izli()
        once = koruma.git_durumu(self.ayar)
        a.write_text("işçi yazıyor\n", encoding="utf-8")  # işçinin commit'lenmemiş işi
        (self.kok / "ders.md").write_text("ders\n", encoding="utf-8")
        git(self.kok, "add", "ders.md")
        git(self.kok, "commit", "-q", "-m", "yh: 1 ders")  # kişinin sohbeti araya commit attı
        self.assertIsNone(koruma.ihlal_izi(self.ayar, once, {"a.txt"}))
        self.assertTrue(any(k.get("olay") == "kos_yan_commit" for k in olay.oku(self.ayar.durum_dizini)))
        self.assertIsNone(koruma.ihlal_izi(self.ayar, once), "işçi dosyası bilinmese de düz ileri commit ihlal değil")
        self.assertTrue(any(k.get("olay") == "kos_ileri_commit" for k in olay.oku(self.ayar.durum_dizini)))

    def test_isci_dosyasina_dokunan_ileri_commit_kosuyu_durdurmaz(self) -> None:
        # 2026-12-10 (laptop MOT-KOS-144): başka oturum maddeyi kapatıp commit'ledi; iş silinmedi, koşu durmamalı
        a = self.izli()
        once = koruma.git_durumu(self.ayar)
        a.write_text("işçi commit'i\n", encoding="utf-8")
        git(self.kok, "commit", "-q", "-am", "işçi kendi commit'i")
        self.assertIsNone(koruma.ihlal_izi(self.ayar, once, {"a.txt"}))
        self.assertTrue(any(k.get("olay") == "kos_ileri_commit" for k in olay.oku(self.ayar.durum_dizini)))

    def test_amend_ileri_sayilmaz(self) -> None:
        a = self.izli()
        once = koruma.git_durumu(self.ayar)
        a.write_text("değişti\n", encoding="utf-8")
        git(self.kok, "commit", "-q", "--amend", "-am", "üstüne yazıldı")
        self.assertIn("HEAD hareket etti", str(koruma.ihlal_izi(self.ayar, once, {"a.txt"})))

    def test_geri_reset_yan_commit_sayilmaz(self) -> None:
        self.izli()
        (self.kok / "b.txt").write_text("b\n", encoding="utf-8")
        git(self.kok, "add", "b.txt")
        git(self.kok, "commit", "-q", "-m", "b")
        once = koruma.git_durumu(self.ayar)
        git(self.kok, "reset", "-q", "--hard", "HEAD~1")
        self.assertIn("HEAD hareket etti", str(koruma.ihlal_izi(self.ayar, once, {"a.txt"})))

    def test_onceki_test_headi_dener_agaca_dokunmaz(self) -> None:
        (self.kok / "a.txt").write_text("iyi\n", encoding="utf-8")
        git(self.kok, "add", "a.txt")
        git(self.kok, "commit", "-q", "-m", "iyi")
        (self.kok / "a.txt").write_text("bozuk\n", encoding="utf-8")
        komut = f'"{sys.executable}" -c "import sys; sys.exit(open(\'a.txt\').read() != \'iyi\\n\')"'
        rc, _ = koruma.onceki_test(self.ayar, komut)
        self.assertEqual(rc, 0, "HEAD'de geçer")
        self.assertEqual((self.kok / "a.txt").read_text(encoding="utf-8"), "bozuk\n")
        self.assertEqual(git(self.kok, "stash", "list"), "")
        self.assertEqual(len(git(self.kok, "worktree", "list").splitlines()), 1, "geçici worktree kaldırıldı")


class OncekiIzTesti(GitDepoTesti):
    def test_izsiz_maddede_satir_yok(self) -> None:
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Yepyeni iş")
        m = self.harita().madde(kimlik)
        self.assertEqual(koruma.onceki_iz(self.ayar, m), [])

    def test_eski_bitti_commit_ve_kod_izi(self) -> None:
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Kaybolan iş")
        m = self.harita().madde(kimlik)
        olay.yaz(self.ayar.durum_dizini, "bitti", id=kimlik, kanit="test 3/3")
        (self.kok / "src").mkdir(exist_ok=True)
        (self.kok / "src" / "is.py").write_text(f"# {m.kod}: yapıldı\n", encoding="utf-8")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "-q", "-m", f"yh gece: {m.kod} kaybolan iş")
        iz = koruma.onceki_iz(self.ayar, m)
        metin = "\n".join(iz)
        self.assertIn("bitti kaydı var", metin)
        self.assertIn("önceki iz: commit", metin)
        self.assertIn("src/is.py:1", metin)
        self.assertIn("önce doğrula", metin)
        self.assertIn("önceki iz", kos.paket(self.ayar, self.harita(), m))

    def test_kod_on_eki_baska_maddeyi_tutmaz(self) -> None:
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Kısa kodlu iş")
        m = self.harita().madde(kimlik)
        (self.kok / "b.py").write_text(f"# {m.kod}0 başka iş\n", encoding="utf-8")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "-q", "-m", f"yh: {m.kod}0 başka")
        self.assertEqual(koruma.onceki_iz(self.ayar, m), [])


class OtoCommitTesti(GitDepoTesti):
    def test_elle_bitti_yalniz_maddenin_dosyalarini_commitler(self) -> None:
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Kodlu iş", alanlar={"dosyalar": "src/"})
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "-q", "-m", "madde")
        (self.kok / "src").mkdir(exist_ok=True)
        (self.kok / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
        (self.kok / "src" / ".env").write_text("GIZLI=1\n", encoding="utf-8")
        (self.kok / "baska.py").write_text("y = 2\n", encoding="utf-8")
        r = islem.bitti(self.ayar, kimlik, "test 1/1")
        c = r["commit"]
        self.assertTrue(c and c["sha"])
        giren = git(self.kok, "-c", "core.quotePath=false", "show", "--name-only", "--format=", "HEAD").splitlines()
        self.assertIn("src/a.py", giren)
        self.assertNotIn("src/.env", giren, "gizli dosya girmez")
        self.assertNotIn("baska.py", giren, "sahipsiz dosya girmez")
        self.assertTrue(any(y.endswith(".md") for y in giren), "harita kasası da girer")
        self.assertFalse(any(y.endswith(".kilit") for y in giren), "kilit dosyası girmez")
        self.assertIn("yh elle:", git(self.kok, "log", "-1", "--format=%s"))
        self.assertGreaterEqual(c["kalan"], 2)

    def test_commit_edilen_kodun_iceri_aktardigi_yeni_dosya_da_girer(self) -> None:
        """MOT-BAS-92: içe aktarılan izlenmeyen kardeş dosya atlanırsa temiz klonda ImportError olur."""
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Kodlu iş", alanlar={"dosyalar": "src/"})
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "-q", "-m", "madde")
        (self.kok / "src").mkdir(exist_ok=True)
        (self.kok / "src" / "ana.py").write_text("from . import yeni_kardes\n", encoding="utf-8")
        (self.kok / "yeni_kardes.py").write_text("z = 3\n", encoding="utf-8")
        (self.kok / "ilgisiz.py").write_text("w = 4\n", encoding="utf-8")
        islem.bitti(self.ayar, kimlik, "test 1/1")
        giren = git(self.kok, "show", "--name-only", "--format=", "HEAD").splitlines()
        self.assertIn("src/ana.py", giren)
        self.assertIn("yeni_kardes.py", giren, "içe aktarılan yeni dosya girer")
        self.assertNotIn("ilgisiz.py", giren, "içe aktarılmayan girmez")

    def test_ayar_kapaliyken_commit_yok(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[commit]\noto = false\n", encoding="utf-8", newline="\n")
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Kapalı iş")
        once = git(self.kok, "rev-parse", "HEAD")
        r = islem.bitti(self.ayar, kimlik, "test 1/1")
        self.assertIsNone(r["commit"])
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), once)


class SurucuKorumaTesti(GitDepoTesti):
    def test_gunduz_kosusu_biten_maddeyi_commitler(self) -> None:
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Koşu işi", alanlar={"dosyalar": "src/kos.py"})
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "-q", "-m", "madde")

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            (self.kok / "src").mkdir(exist_ok=True)
            (self.kok / "src" / "kos.py").write_text("z = 3\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):  # işçi ortamı: commit'i sürücü atar
                islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(self.ayar, calistir=sahte, azami=1, kip="kos")
        self.assertIn("yh kos:", git(self.kok, "log", "-1", "--format=%s"))
        self.assertIn("src/kos.py", git(self.kok, "show", "--name-only", "--format=", "HEAD"))
        self.assertTrue(git(self.kok, "for-each-ref", koruma.KORUMA_REF), "işçiden önce koruma noktası")

    def test_isci_stash_yaparsa_surucu_durur(self) -> None:
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Stashçı iş")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "-q", "-m", "madde")

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            git(self.kok, "stash", "-q")
            return 0, "durum: kapanmadı"

        son = kos.sur(self.ayar, calistir=sahte, azami=1, kip="kos")
        self.assertIn("git ihlali", son)
        self.assertIn("refs/yh-koruma/", son)
        self.assertTrue(any(k.get("olay") == "kos_git_ihlal" for k in olay.oku(self.ayar.durum_dizini)))
        self.assertNotEqual(self.harita().madde(kimlik).kutu, "x")


class KurulumKancaTesti(unittest.TestCase):
    def test_eklenti_kancalari_git_korumasini_tasir(self) -> None:
        d = json.loads((Path(__file__).resolve().parents[1] / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        komutlar = [h["command"] for g in d["hooks"].get("PreToolUse", []) for h in g["hooks"] if "Bash" in g.get("matcher", "")]
        self.assertTrue(any(k.endswith(" git") for k in komutlar))


if __name__ == "__main__":
    unittest.main()
