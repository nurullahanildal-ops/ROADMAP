"""MOT-BAS-38a: başlangıç hattında `guvenlik` aşaması (testten sonra) + `yh guvenlik tara`."""

from __future__ import annotations

import contextlib
import io
import subprocess
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bosluk, cli, guvenlik, hat, islem, kanit
from yolharitasi.hata import YhHata

# Sahte gizli değerler parça parça kurulur: bu test dosyası taranınca kendisi bulgu vermesin.
AWS = "AKIA" + "Q7ZP" * 4
PAROLA = "h7Kq" + "Zp2Lw9xR"


class GuvenlikTaraTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        p = mock.patch.object(guvenlik, "_bul", return_value="")  # makinede kurulu dış araç sonucu değiştirmesin (38b)
        p.start()
        self.addCleanup(p.stop)

    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def git(self, *a: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=self.kok, capture_output=True, check=True)

    def hat_kur(self) -> str:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        m = hat._asama(self.harita(), "guvenlik")
        self.assertIsNotNone(m)
        return str(m.id)

    def acikli_proje(self) -> None:
        self.yaz("app/ayar.py", f'AWS_ID = "{AWS}"\nDB_PASSWORD = "{PAROLA}"\n')
        self.yaz("app/vt.py", 'def al(uid):\n    return f"SELECT * FROM users WHERE id = {uid}"\n')
        self.yaz(".env", f"SECRET_KEY={PAROLA}\n")

    def test_sablonda_guvenlik_testten_hemen_sonra(self) -> None:
        kodlar = [k for k, _ in hat.asamalar(self.ayar)]
        self.assertEqual(kodlar[kodlar.index("test") + 1], "guvenlik")
        self.assertNotIn("guvenlik", [k for k, _ in hat.asamalar(self.ayar, sonradan=True)], "kısa hatta yok")

    def test_tara_aciklari_ciddiyetle_kaydeder_kritik_asamayi_durdurur(self) -> None:
        aid = self.hat_kur()
        self.acikli_proje()
        cikti = guvenlik.tara(self.ayar)
        h = self.harita()
        ciddiyet = {s.baslik: s.ciddiyet for s in h.sorunlar.values() if s.tur == "guvenlik"}
        self.assertEqual(ciddiyet["Kodda gizli bilgi: AWS erişim anahtarı (1 yer)"], "kritik", ciddiyet)
        self.assertEqual(ciddiyet["Kodda gizli bilgi: parola / anahtar ataması (1 yer)"], "yuksek", "atama sezgisel")
        self.assertEqual(ciddiyet["SQL sorgusu dize birleştirmeyle kuruluyor (1 yer): enjeksiyon riski"], "yuksek")
        self.assertEqual(ciddiyet["Gizli dosya .gitignore'da değil (1)"], "orta")
        self.assertEqual(len(ciddiyet), 4, ciddiyet)
        self.assertTrue(all(s.madde == aid for s in h.sorunlar.values()), "açıklar aşamaya bağlı")
        self.assertEqual(h.etkin(h.madde(aid)), "!", "kritik açık aşamayı durdurur")
        self.assertIn("kritik açık", cikti)
        self.assertIn("aşama kapanmaz", cikti)
        metin = "\n".join(s.yol.read_text(encoding="utf-8") for s in h.sorunlar.values())
        self.assertNotIn(AWS, metin, "gizli değer kayda yazılmaz")
        self.assertNotIn(PAROLA, metin)
        self.assertNotIn(PAROLA, cikti)
        self.assertIn("app/ayar.py:1", metin, "yer: dosya:satır")

    def test_yeniden_tarama_kayit_cogaltmaz_kapanan_geri_gelirse_yeni_kayit(self) -> None:
        self.hat_kur()
        self.yaz("app/vt.py", 'def al(uid):\n    return f"SELECT * FROM users WHERE id = {uid}"\n')
        guvenlik.tara(self.ayar)
        self.assertEqual(len(self.harita().sorunlar), 1)
        ikinci = guvenlik.tara(self.ayar)
        self.assertEqual(len(self.harita().sorunlar), 1, "açık kayıt yeniden yazılmaz")
        self.assertIn("zaten kayıtlı", ikinci)
        islem.kapat(self.ayar, "S-0001", "düzeldi")
        guvenlik.tara(self.ayar)
        self.assertEqual(len(self.harita().sorunlar), 2, "kapanmış açık geri geldi: gerileme, yeni kayıt")

    def test_temiz_projede_asama_kapanis_kaniti_onerir(self) -> None:
        aid = self.hat_kur()
        self.yaz("app/main.py", "print('merhaba')\n")
        self.assertIn("taranmadı", guvenlik.asama_durumu(self.ayar))
        cikti = guvenlik.tara(self.ayar)
        self.assertEqual(self.harita().sorunlar, {})
        kod = self.harita().madde(aid).kod
        self.assertIn(f'aşama kapanabilir: yh bitti {kod} --kanit "ölçüm: guvenlik tara 0 açık, kritik açık 0"', cikti)
        self.assertIn("aşama kapanabilir", guvenlik.asama_durumu(self.ayar))
        self.assertIn("ölçüm", kanit.denetle("ölçüm: guvenlik tara 0 açık, kritik açık 0", self.kok), "kanıt tanınır")

    def test_git_te_gizli_dosya_kritik(self) -> None:
        self.git("init", "-q")
        self.yaz(".env", f"SECRET_KEY={PAROLA}\n")
        self.git("add", ".env")
        self.git("commit", "-q", "-m", "ilk")
        dm = sorted(self.harita().maddeler)[0]
        guvenlik.tara(self.ayar, dugum=dm)
        s = [s for s in self.harita().sorunlar.values() if s.baslik.startswith("Gizli dosya git'te")]
        self.assertEqual([x.ciddiyet for x in s], ["kritik"])

    def test_sinama_verisindeki_bicimli_anahtar_dusuk_hatti_durdurmaz(self) -> None:
        # MOT-BAS-127: temizleyici / sızıntı testinin sahte anahtarı kritik değil; gerçek koddaki kritik kalır
        aid = self.hat_kur()
        self.yaz("tests/test_temizle.py", f'ORNEK = "{AWS}"\n')
        self.yaz("tests/fixtures/ornek.py", f'X = "{AWS}"\n')
        self.yaz("pkg/evaluation/suites/guvenlik.py", f'Y = "{AWS}"\n')
        self.yaz("pkg/kimlik.py", 'ID = "claude-task-' + "a1B2" * 8 + '"\n')  # sözcük içi 'sk-' anahtar değil
        cikti = guvenlik.tara(self.ayar)
        h = self.harita()
        ciddiyet = {s.baslik: s.ciddiyet for s in h.sorunlar.values() if s.tur == "guvenlik"}
        self.assertEqual(ciddiyet, {"Sınama verisinde biçimli anahtar: AWS erişim anahtarı (3 yer)": "dusuk"}, ciddiyet)
        self.assertNotEqual(h.etkin(h.madde(aid)), "!", "sınama verisi aşamayı durdurmaz")
        self.assertIn("kritik açık 0", cikti)
        self.yaz("app/ayar.py", f'AWS_ID = "{AWS}"\n')
        guvenlik.tara(self.ayar)
        kritik = [s.baslik for s in self.harita().sorunlar.values() if s.ciddiyet == "kritik"]
        self.assertEqual(kritik, ["Kodda gizli bilgi: AWS erişim anahtarı (1 yer)"], "gerçek kod kritik kalır")

    def test_tokens_json_icerikte_belirtec_yoksa_gizli_dosya_degil(self) -> None:
        # MOT-BAS-127: tasarım jetonu dosyası (tokens.json) gizli sayılmaz; belirteçli olanı sayılır
        self.git("init", "-q")
        self.yaz("brand/dist/tokens.json", '{"color": {"accent": "#ff6600"}, "space": {"s": 4}}\n')
        self.yaz("cfg/tokens.json", '{"access_token": "' + PAROLA + '"}\n')
        self.git("add", ".")
        self.git("commit", "-q", "-m", "ilk")
        dm = sorted(self.harita().maddeler)[0]
        guvenlik.tara(self.ayar, dugum=dm)
        s = [s for s in self.harita().sorunlar.values() if s.baslik.startswith("Gizli dosya git'te")]
        self.assertEqual([x.baslik for x in s], ["Gizli dosya git'te (1): geçmişte kalır"])
        self.assertIn("cfg/tokens.json", s[0].yol.read_text(encoding="utf-8"))
        self.assertNotIn("brand/dist/tokens.json", s[0].yol.read_text(encoding="utf-8"))

    def test_kuru_kaydetmez_dugumsuz_kayit_reddi(self) -> None:
        self.acikli_proje()
        with self.assertRaises(YhHata):
            guvenlik.tara(self.ayar)  # açık hat yok, düğüm yok
        cikti = guvenlik.tara(self.ayar, kuru=True)
        self.assertIn("kuru: kayıt yok", cikti)
        self.assertIn("[kritik]", cikti)
        self.assertEqual(self.harita().sorunlar, {})

    def test_cli_ve_bosluk(self) -> None:
        self.hat_kur()
        self.yaz("app/vt.py", 'def al(uid):\n    return f"SELECT * FROM users WHERE id = {uid}"\n')
        a = next(x for x in bosluk.analiz(self.ayar).asamalar if x.kod == "guvenlik")
        self.assertEqual((a.durum, a.soru), ("eksik", ""), "motor işi: kişiye sorulmaz")
        self.assertIn("yh guvenlik tara", a.ajan)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["--kok", str(self.kok), "guvenlik", "tara"])
            cli.main(["--kok", str(self.kok), "hat", "guvenlik"])
        self.assertIn("Güvenlik taraması: 1 açık (yuksek 1)", out.getvalue())
        self.assertIn("aşama kapanabilir", out.getvalue())
        a = next(x for x in bosluk.analiz(self.ayar).asamalar if x.kod == "guvenlik")
        self.assertEqual(a.durum, "kısmen")

    def test_env_ve_sha256_atamalari_dislanir_gercek_gizli_kalir(self) -> None:
        # MOT-BAS-167: *_env (ortam adı) ve *_sha256 (özet) atamaları yanlış alarm sayılmaz
        self.hat_kur()
        self.yaz(
            "app/ayar.py",
            'api_key_env = "OPENAI_API_KEY"\n'
            'SECRET_ENV = "VAREZ_APP_SECRET"\n'
            'password_sha256 = "e3b0c44298fc1c149afbf4c8996fb924"\n'
            'CFG = {"auth_token_sha256": "9f86d081884c7d659a2feaa0c55ad015", "api_key_env": "ANTHROPIC_API_KEY"}\n',
        )
        guvenlik.tara(self.ayar)
        self.assertEqual(self.harita().sorunlar, {}, "env adı ve sha256 özeti gizli değer değil")
        # Gerçek parola ataması ve biçimli anahtar hâlâ yakalanır
        self.yaz("app/gercek.py", f'DB_PASSWORD = "{PAROLA}"\napi_key_env = "{AWS}"\n')
        guvenlik.tara(self.ayar)
        ciddiyet = {s.baslik: s.ciddiyet for s in self.harita().sorunlar.values() if s.tur == "guvenlik"}
        self.assertEqual(ciddiyet["Kodda gizli bilgi: parola / anahtar ataması (1 yer)"], "yuksek")
        self.assertEqual(ciddiyet["Kodda gizli bilgi: AWS erişim anahtarı (1 yer)"], "kritik")

    def test_noqa_s608_ve_sabit_kolonlu_soru_isaretli_sql_dislanir(self) -> None:
        # MOT-BAS-167: # noqa: S608 ve değerleri ? ile bağlanan sabit kolonlu SQL yanlış alarm sayılmaz
        self.hat_kur()
        self.yaz(
            "app/depo.py",
            "COLS = 'id, ad'\n"
            "def guvenli(db, col, cols, set_sql, ids, uid, where_sql):\n"
            '    db.execute(f"SELECT {COLS} FROM users WHERE id = ?", (uid,))\n'
            '    db.execute(f"SELECT * FROM users WHERE {col} = ?", (uid,))\n'
            '    db.execute(f"UPDATE users SET {set_sql} WHERE id = ?", (uid,))\n'
            "    db.execute(f\"UPDATE users SET {', '.join(f'{c} = ?' for c in cols)} WHERE id = ?\", (uid,))\n"
            "    db.execute(f\"SELECT * FROM users WHERE id IN ({','.join('?' for _ in ids)})\", ids)\n"
            "    db.execute(f\"INSERT INTO users ({COLS}) VALUES ({','.join('?' for _ in ids)})\", ids)\n"
            '    db.execute(f"SELECT * FROM users WHERE {where_sql}")  # noqa: S608\n'
            '    db.execute(f"DELETE FROM users WHERE {where_sql}")  # noqa: E501, s608\n',
        )
        guvenlik.tara(self.ayar)
        self.assertEqual(self.harita().sorunlar, {}, "noqa: S608 ve sabit kolonlu ? sorguları temiz")
        # Değer ekleyen güvensiz sorgular (? içerse bile) hâlâ yakalanır
        self.yaz(
            "app/acik.py",
            "def acik(db, uid, ad, q):\n"
            '    db.execute(f"SELECT * FROM users WHERE id = {uid} AND active = ?", (1,))\n'
            '    db.execute(f"SELECT * FROM users WHERE name = \'{ad}\' AND active = ?", (1,))\n'
            '    db.execute(f"SELECT * FROM users WHERE name LIKE \'%{q}%\' AND active = ?", (1,))\n'
            '    db.execute(f"INSERT INTO users (a, b) VALUES ({ad}, ?)", (1,))\n',
        )
        guvenlik.tara(self.ayar)
        sql = [s for s in self.harita().sorunlar.values() if "SQL sorgusu" in s.baslik]
        self.assertEqual(len(sql), 1)
        self.assertIn("(4 yer)", sql[0].baslik)
        self.assertEqual(sql[0].ciddiyet, "yuksek")


if __name__ == "__main__":
    import unittest

    unittest.main()
