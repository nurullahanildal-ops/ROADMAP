"""Yarım projede mimari denetim, 2. soru: backend denetimi (MOT-BAS-10b)."""

from __future__ import annotations

import contextlib
import io
import shutil
import subprocess
import unittest

from tests.ornek import KasaTesti
from yolharitasi import backend, katman
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata

# Sahte gizli değerler parça parça kurulur: bu test dosyası taranınca kendisi bulgu vermesin.
AWS = "AKIA" + "Q7ZP" * 4
PAROLA = "h7Kq" + "Zp2Lw9xR"


class BackendTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def git(self, *a: str) -> str:
        r = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
            cwd=self.kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return r.stdout

    def setUp(self) -> None:
        super().setUp()
        self.yaz("requirements.txt", "flask>=3\nsqlalchemy\n")
        self.yaz("app/__init__.py", "")
        self.yaz("app/routes/__init__.py", "")
        self.yaz(
            "app/routes/users.py",
            "from app.models.user import User\n"
            "from flask import Flask\n"
            "app = Flask(__name__)\n\n"
            "@app.get('/users/<int:uid>')\n"
            "def al(uid):\n"
            '    q = f"SELECT * FROM users WHERE id = {uid}"\n'
            "    return q\n\n"
            "@app.post('/users')\n"
            "def ekle():\n"
            "    try:\n"
            "        return User()\n"
            "    except Exception:\n"
            "        pass\n",
        )
        self.yaz("app/services/__init__.py", "")
        self.yaz("app/services/kayit.py", "from app.models.user import User\n")
        self.yaz("app/models/__init__.py", "")
        self.yaz("app/models/user.py", "from app.routes.users import app\n\nclass User:\n    pass\n")
        self.yaz("app/ayar.py", f'AWS_ID = "{AWS}"\nDB_PASSWORD = "{PAROLA}"\nORNEK_PASSWORD = "your-password-here"\n')
        self.yaz("tests/test_users.py", "def test_liste(c):\n    c.get('/users/5')\n")
        self.yaz(".env", f"SECRET_KEY={PAROLA}\n")
        self.yaz(".env.example", "SECRET_KEY=\n")

    def bul(self, d: backend.Denetim, parca: str) -> backend.Bulgu:
        x = [b for b in d.bulgular if parca in b.baslik]
        self.assertEqual(len(x), 1, f"{parca}: {[b.baslik for b in d.bulgular]}")
        return x[0]

    def test_bulgular_alti_konu(self) -> None:
        d = backend.denetle(self.ayar)
        self.assertTrue(d.backend)
        self.assertEqual((d.cati, d.orm), (["Flask"], ["SQLAlchemy"]))
        self.assertEqual([(r[2], r[3]) for r in d.rotalar], [("get", "/users/<int:uid>"), ("post", "/users")])
        self.assertEqual(sorted(d.katmanlar), ["giris", "is", "veri"])
        # katmanlar
        ters = self.bul(d, "Veri katmanı giriş katmanını")
        self.assertEqual(ters.kanit, ["app/models/user.py → app/routes/users.py"])
        self.bul(d, "Giriş katmanı iş katmanını atlayıp")
        # veri
        sql = self.bul(d, "SQL sorgusu dize birleştirmeyle")
        self.assertEqual((sql.tur, sql.kanit), ("sorun", ["app/routes/users.py:7"]))
        self.bul(d, "Giriş katmanında ham SQL")
        self.assertEqual(self.bul(d, "Veri şeması göçü").tur, "madde")
        # API: Flask, doğrulayıcı yok, OpenAPI yok; /users/<…> testte /users/5 ile geçer, /users de onun öneki
        self.bul(d, "API sözleşmesi yok")
        self.assertEqual(self.bul(d, "Girdi doğrulama").kanit, ["app/routes/users.py:10"])
        self.assertFalse(any("Testsiz uç nokta" in b.baslik for b in d.bulgular))
        # hata ve test
        self.assertEqual(self.bul(d, "Hata yutuluyor").kanit, ["app/routes/users.py:14"])
        self.assertEqual(backend.cevap(d, "test"), "temiz", "tests/ + Python: profil test komutunu bulur")
        # gizli bilgi (git yok): .env .gitignore'da değil; .env.example sayılmaz; kodda AWS + parola, yer tutucu sayılmaz
        acik = self.bul(d, "Gizli dosya .gitignore'da değil")
        self.assertEqual(acik.kanit, [".env"])
        self.assertEqual(self.bul(d, "AWS erişim anahtarı").kanit, ["app/ayar.py:1"])
        self.assertEqual(self.bul(d, "parola / anahtar ataması").kanit, ["app/ayar.py:2"])
        self.assertEqual({b.tur for b in d.bulgular if b.konu == "gizli" and "Kodda" in b.baslik}, {"sorun"})
        cikti = backend.metin(d)
        self.assertNotIn(AWS, cikti, "gizli değer çıktıya yazılmaz")
        self.assertNotIn(PAROLA, cikti)
        for ad in ("Katmanlar", "Veri", "API", "Hata", "Test", "Gizli bilgi"):
            self.assertIn(f"**{ad}:**", cikti)
        self.assertIn("**Backend:** var · çatı Flask", cikti)
        self.assertLessEqual(len(cikti), 3072)

    def test_testsiz_uc_nokta(self) -> None:
        self.yaz("tests/test_users.py", "def test_bos():\n    pass\n")
        d = backend.denetle(self.ayar)
        b = self.bul(d, "Testsiz uç nokta: 2/2")
        self.assertEqual(b.konu, "test")

    def test_backend_yoksa_uygulanmaz(self) -> None:
        for g in ("requirements.txt", "app/routes/users.py", ".env"):
            (self.kok / g).unlink()
        d = backend.denetle(self.ayar)
        self.assertFalse(d.backend)
        for k in ("katman", "veri", "api"):
            self.assertEqual(backend.cevap(d, k), "uygulanmaz (backend yok)")
        self.assertEqual((backend.cevap(d, "hata"), backend.cevap(d, "gizli")), ("temiz", "2 bulgu, 2 sorun"))
        self.assertIn("hata, test, gizli bilgi, SQL yine tarandı", backend.metin(d))

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_git_izlenen_gizli_dosya_ve_veritabani(self) -> None:
        self.yaz(".gitignore", "credentials.json\n")
        self.yaz("credentials.json", "{}\n")
        self.yaz("veri/canli.sqlite", "x")
        self.git("init", "-q")
        self.git("add", "-A")
        self.yaz("secrets.yaml", "a: 1\n")  # izlenmiyor, yok sayılmıyor
        d = backend.denetle(self.ayar)
        gitte = self.bul(d, "Gizli dosya git'te")
        self.assertEqual((gitte.tur, gitte.kanit), ("sorun", [".env"]))
        acik = self.bul(d, "Gizli dosya .gitignore'da değil")
        self.assertEqual((acik.tur, acik.kanit), ("madde", ["secrets.yaml"]), "credentials.json yok sayılıyor")
        self.assertEqual(self.bul(d, "Veritabanı dosyası git'te").kanit, ["veri/canli.sqlite"])

    def test_uygula_sorun_madde_bulundu_tekrar_yazmaz(self) -> None:
        # MOT-BAS-2d dal notu: app/ altındaki bulgu bu alana düşer
        self.yaz(
            "yol-haritasi/alanlar/Backend-Çekirdek/app.md",
            '---\ntur: alan\nkategori: "[[Backend-Çekirdek]]"\nkod: BE-APP\nkaynak_tur: yarim\nyol: app\n---\n# app\n',
        )
        with self.assertRaises(YhHata):
            backend.calistir(self.ayar, True, None, None)
        d = backend.denetle(self.ayar)
        r = backend.uygula(self.ayar, d, "be-ses-2")
        sorun = [b for b in d.bulgular if b.tur == "sorun"]
        self.assertEqual((r["sorun"], r["madde"], r["var"]), (len(sorun), len(d.bulgular) - len(sorun), 0))
        h = self.harita()
        self.assertEqual(h.madde("be-ses-2").kutu, "!", "sorun düğümü engeller (önce kırığı onar)")
        yeni = [m for m in h.maddeler.values() if (m.deger("ice") or "").startswith(backend.ANAHTAR_ON)]
        self.assertEqual(len(yeni), len(d.bulgular))
        self.assertTrue(all(m.deger("bulundu") == "be-ses-2" for m in yeni))
        cozum = [m for m in yeni if m.deger("oncelik") == "P0"]
        self.assertEqual(len(cozum), len(sorun), "her sorunun P0 çözüm maddesi")
        sql = next(m for m in yeni if "SQL sorgusu" in m.baslik)
        self.assertEqual(sql.alan.kod, "BE-APP", "dal notuna düştü")
        self.assertEqual(sql.deger("dosyalar"), "app/routes/users.py")
        env = next(m for m in yeni if ".gitignore'da değil" in m.baslik)
        self.assertEqual(env.alan.kod, "BE-SES", "kök dosyası: düğümün alanı")
        tum = "".join(p.read_text(encoding="utf-8") for p in (self.kok / "yol-haritasi").rglob("*.md"))
        self.assertNotIn(AWS, tum, "gizli değer haritaya yazılmaz")
        self.assertNotIn(PAROLA, tum)
        self.assertEqual([s for s in dogrula(self.ayar) if s.seviye == "hata"], [])
        r2 = backend.uygula(self.ayar, backend.denetle(self.ayar), "be-ses-2")
        self.assertEqual((r2["sorun"], r2["madde"], r2["var"]), (0, 0, len(d.bulgular)), "yeniden çalışınca eklemez")

    def test_cli(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = main(["--kok", str(self.kok), "yarim", "backend", "--uygula", "--dugum", "be-ses-2", "--alan", "BE-SES"])
        self.assertEqual(kod, 0)
        self.assertIn("Mimari denetim 2/3: backend", cikti.getvalue())
        self.assertIn("Yazıldı:", cikti.getvalue())

    def test_js_rota_bos_catch_sablon_sql_test_komutu(self) -> None:
        shutil.rmtree(self.kok / "app")
        shutil.rmtree(self.kok / "tests")
        (self.kok / "requirements.txt").unlink()
        self.yaz("package.json", '{"name": "x", "dependencies": {"express": "4"}}\n')
        self.yaz(
            "server.js",
            "const app = require('express')()\n"
            "app.post('/giris', (req, res) => {\n"
            "  const q = `SELECT * FROM kisi WHERE ad = '${req.body.ad}'`\n"
            "  try { res.send(q) } catch (e) {}\n"
            "})\n",
        )
        self.yaz("__tests__/sunucu.test.js", "test('x', () => {})\n")
        d = backend.denetle(self.ayar)
        self.assertEqual((d.cati, [(r[2], r[3]) for r in d.rotalar]), (["Express"], [("post", "/giris")]))
        self.assertEqual(self.bul(d, "SQL sorgusu dize birleştirmeyle").kanit, ["server.js:3"])
        self.assertEqual(self.bul(d, "Hata yutuluyor").kanit, ["server.js:4"])
        self.assertEqual(self.bul(d, "Testsiz uç nokta: 1/1").kanit, ["server.js:2 /giris"])
        self.assertEqual(self.bul(d, "Test komutu tanımsız").kanit, ["__tests__/sunucu.test.js"])
        self.assertFalse(any(b.konu == "katman" for b in d.bulgular), "tek uç nokta: katman şartı yok")

    def test_envanter_giris_surum_kilit_env(self) -> None:
        deger = "gizli" + "Deger9981"
        self.yaz(
            "web/package.json",
            '{"main": "server.js", "scripts": {"start": "node server.js"},'
            ' "dependencies": {"express": "^4.18.0"}, "engines": {"node": ">=20"}}',
        )
        self.yaz("web/package-lock.json", '{"packages": {"node_modules/express": {"version": "4.19.2"}}}')
        self.yaz("web/server.js", "const a = process.env.API_URL\nconst b = process.env['PORT']\n")
        self.yaz("pyproject.toml", '[project]\nrequires-python = ">=3.11"\n[project.scripts]\narac = "app.cli:main"\n')
        self.yaz("manage.py", "import os\nos.getenv('DB_URL')\n")
        self.yaz(".env", f'DB_URL={deger}\nOZEL="ilk\n{deger}=\nson"\n')
        self.yaz(".env.example", "DB_URL=\nPORT=3000\n")
        d = backend.denetle(self.ayar)
        e = d.envanter
        self.assertIn("web/package.json main: server.js", e["giris"])
        self.assertIn('pyproject.toml scripts arac: app.cli:main', e["giris"])
        self.assertIn("manage.py", e["giris"])
        self.assertIn("express ^4.18.0 → kilitte 4.19.2 (web/package.json)", e["surumler"])
        self.assertIn("flask >=3 (requirements.txt)", e["surumler"])
        self.assertIn("python >=3.11 (pyproject.toml)", e["surumler"])
        self.assertIn("node >=20 (web/package.json)", e["surumler"])
        self.assertEqual(e["kilit"], ["web/package-lock.json"])
        self.assertEqual(e["kilitsiz"], [])  # pyproject bağımlılıksız, requirements.txt kilit ailesi dışı
        self.assertEqual(e["env_adlari"], ["API_URL", "DB_URL", "OZEL", "PORT"])
        self.assertEqual(e["env_ornekte_yok"], ["API_URL"])
        rapor = backend.metin(d)
        for baslik in ("**Giriş noktaları:**", "**Sürümler:**", "**Lockfile:**", "**Env adları"):
            self.assertIn(baslik, rapor)
        self.assertNotIn(deger, rapor + repr(e))

    def test_env_adlari_yalniz_ad(self) -> None:
        metin = "export A_B=1\n# C=2\n-----BEGIN KEY-----\nabc=\n-----END KEY-----\nMIIEvQIBAD=\nabc==\nz=3\n"
        self.assertEqual(katman.env_adlari(metin), ["A_B", "z"])

    def test_isletim_riski_tek_bulgu(self) -> None:
        d = backend.denetle(self.ayar)
        bs = [b for b in d.bulgular if b.konu == "isletim"]
        self.assertEqual(len(bs), 1, "eksikler tek bulgu")
        for ad in ("log", "hata izleme", "CI", "deploy", "rollback", "yedek"):
            self.assertIn(ad, bs[0].baslik)
        self.assertIn("**İşletim riski:** 1 bulgu", backend.metin(d))

    def test_isletim_izleri_varsa_temiz(self) -> None:
        self.yaz("requirements.txt", "flask>=3\nsqlalchemy\nsentry-sdk[flask]\n")
        self.yaz("app/gunluk.py", "import logging\n")
        self.yaz(".github/workflows/ci.yml", "on: push\n")
        self.yaz("Dockerfile", "FROM python:3.12\n")
        self.yaz("docs/isletim.md", "# İşletim\n\n## Rollback\n")
        self.yaz("scripts/yedek_al.sh", "pg_dump x\n")
        if not (self.kok / ".git").exists():
            self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "ilk")
        d = backend.denetle(self.ayar)
        bs = [b for b in d.bulgular if b.konu == "isletim"]
        self.assertEqual([b.baslik for b in bs], ["İşletim riski: iz yok: sürüm etiketi"])
        self.git("tag", "v0.1.0")
        self.assertEqual(backend.cevap(backend.denetle(self.ayar), "isletim"), "temiz")

    def test_isletim_backend_yoksa_uygulanmaz(self) -> None:
        shutil.rmtree(self.kok / "app")
        shutil.rmtree(self.kok / "tests")
        (self.kok / "requirements.txt").unlink()
        self.assertEqual(backend.cevap(backend.denetle(self.ayar), "isletim"), "uygulanmaz (backend yok)")

    def test_veritabani_eksikleri_tek_bulgu(self) -> None:
        d = backend.denetle(self.ayar)
        bs = [b for b in d.bulgular if b.anahtar == "denetim:backend:veri:eksik"]
        self.assertEqual(len(bs), 1)
        self.assertIn("geri yükleme betiği", bs[0].baslik)
        self.assertNotIn("yedek", bs[0].baslik, "backend'de yedek İşletim riski bulgusunda")
        self.assertIn("**Veritabanı:** şema", backend.metin(d))

    def test_veritabani_izleri_varsa_temiz(self) -> None:
        self.yaz("db/schema.sql", "CREATE TABLE u (id int);\n")
        self.yaz("migrations/001_ilk.sql", "CREATE TABLE u (id int);\n")
        self.yaz("scripts/db_backup.sh", "pg_dump x\n")
        self.yaz("scripts/db_restore.sh", "pg_restore x\n")
        d = backend.denetle(self.ayar)
        self.assertEqual([b.baslik for b in d.bulgular if b.baslik.startswith(("Veritabanı: iz", "Migration"))], [])
        self.assertEqual(d.vt["sema"], "db/schema.sql")
        self.assertEqual(d.vt["gocler"], ["migrations/001_ilk.sql"])
        self.assertEqual(d.vt["geri"], "scripts/db_restore.sh")

    def test_veritabani_backend_olmadan_yedek_de_aranir(self) -> None:
        shutil.rmtree(self.kok / "app")
        shutil.rmtree(self.kok / "tests")
        (self.kok / "requirements.txt").unlink()
        self.yaz("arac.py", 'import sqlite3\nc = sqlite3.connect("a")\n')
        d = backend.denetle(self.ayar)
        self.assertFalse(d.backend)
        self.assertEqual(
            [b.baslik for b in d.bulgular if b.konu == "veri"],
            ["Veritabanı: iz yok: şema dosyası, migration zinciri, yedek betiği, geri yükleme betiği"],
        )

    def test_veritabani_yoksa_aranmaz(self) -> None:
        shutil.rmtree(self.kok / "app")
        shutil.rmtree(self.kok / "tests")
        (self.kok / "requirements.txt").unlink()
        d = backend.denetle(self.ayar)
        self.assertEqual(d.vt, {})
        self.assertNotIn("**Veritabanı:**", backend.metin(d))

    def test_migration_zinciri_kopuk(self) -> None:
        def rev(ad: str, onceki: str) -> None:
            self.yaz(f"alembic/versions/{ad}.py", f'revision: str = "{ad}"\ndown_revision = {onceki}\n')

        rev("a1", "None")
        rev("b2", '"a1"')
        self.assertEqual(backend.denetle(self.ayar).vt["kopuk"], [])
        rev("c3", '"a1"')
        rev("d4", '"yok9"')
        d = backend.denetle(self.ayar)
        kopuk = " | ".join(d.vt["kopuk"])
        self.assertIn("önceki revizyon yok (yok9)", kopuk)
        self.assertIn("3 uç (head)", kopuk)
        self.assertEqual(len([b for b in d.bulgular if b.anahtar == "denetim:backend:veri:zincir"]), 1)
