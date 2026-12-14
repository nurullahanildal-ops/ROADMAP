"""MOT-EKP-3a / 3b: `yh kos` ekip kipinde — çıplak depo + iki klon (ana, laptop): seçim uzak sahipliği sayar, laptop
maddeyi kendi dalında yürütür, kapanışta dal itilir ve PR yolu yazılır, ana dalda kapanan maddenin sahipliği kalkar."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti, elle_yaz
from yolharitasi import bilgi, ekip, ekip_cevap, ekip_kos, ekip_uzak, haritaveri, islem, kos, suzgec
from yolharitasi.ayar import Ayar, yukle
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata


def git(kok: Path, *argv: str) -> str:
    r = subprocess.run(
        ["git", "-C", str(kok), "-c", "user.name=t", "-c", "user.email=t@t", *argv],
        capture_output=True, text=True, encoding="utf-8", check=True, stdin=subprocess.DEVNULL,
    )
    return r.stdout.strip()


def paket_kodu(p: str) -> str:
    assert p.startswith("PAKET "), p
    return p.split()[1]


class EkipKurulum(KasaTesti):
    """Çıplak `origin` + ana klon (kasa, rol `ana`) + laptop klonu (rol `uye`); gh çağrılmaz."""

    def setUp(self) -> None:
        super().setUp()
        ortam = mock.patch.dict(os.environ, {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                             "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
        ortam.start()
        self.addCleanup(ortam.stop)
        self.uzak = self._gecici / "uzak.git"
        git(self._gecici, "init", "--quiet", "--bare", "-b", "main", str(self.uzak))
        git(self.kok, "init", "--quiet", "-b", "main")
        git(self.kok, "remote", "add", "origin", str(self.uzak))
        git(self.kok, "config", "yh.makine", "ana")
        ekip_kos.rol_yaz(self.kok, "ana")  # `.gitignore` (`_durum/`) + `.gitattributes` yazılır
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "--quiet", "-m", "taban")
        git(self.kok, "push", "--quiet", "origin", "main")
        self.laptop = self._gecici / "laptop"
        git(self._gecici, "clone", "--quiet", str(self.uzak), str(self.laptop))
        git(self.laptop, "config", "yh.makine", "laptop")
        ekip_kos.rol_yaz(self.laptop, "uye")
        gh = mock.patch("yolharitasi.saglayici.shutil.which", return_value=None)  # gerçek gh çağrılmaz
        gh.start()
        self.addCleanup(gh.stop)

    @property
    def lap(self) -> Ayar:
        return yukle(self.laptop)

    def sahipler(self) -> dict[str, str]:
        return {s.id: s.makine for s in ekip.liste(self.kok)}

    def tearDown(self) -> None:
        shutil.rmtree(self.laptop, ignore_errors=True)
        super().tearDown()


class EkipKosTesti(EkipKurulum):

    def test_iki_makine_ayni_maddeyi_almaz(self) -> None:
        a = paket_kodu(kos.sonraki(self.ayar))
        b = paket_kodu(kos.sonraki(self.lap))
        self.assertNotEqual(a, b)
        self.assertEqual(self.sahipler(), {a.lower(): "ana", b.lower(): "laptop"})
        self.assertEqual(git(self.kok, "rev-parse", "--abbrev-ref", "HEAD"), "main")  # ana dal açmaz
        self.assertEqual(git(self.laptop, "rev-parse", "--abbrev-ref", "HEAD"), f"yh/laptop/{b.lower()}")

    def test_baskasi_once_davranirsa_sonrakine_gecer(self) -> None:
        ilk = paket_kodu(kos.sonraki(self.ayar, baslat=False))  # ana bakar, başlatmaz
        gercek = ekip_kos.hazirla
        cagri = iter([([], ""), None, None, None])

        def eski_liste(ayar: Ayar) -> tuple[list[ekip.Sahiplik], str]:
            v = next(cagri)
            return v if v is not None else gercek(ayar)

        ekip.al(self.laptop, ilk)  # laptop önce davrandı; ananın listesi eski (yarış)
        with mock.patch("yolharitasi.ekip_kos.hazirla", side_effect=eski_liste):
            ikinci = paket_kodu(kos.sonraki(self.ayar))
        self.assertNotEqual(ikinci, ilk)
        self.assertEqual(self.sahipler()[ikinci.lower()], "ana")

    def test_kapanis_dal_itilir_sahiplik_birlesince_kalkar(self) -> None:
        kod = paket_kodu(kos.sonraki(self.lap))
        k = kod.lower()
        dal = f"yh/laptop/{k}"
        (self.laptop / "is.txt").write_text("iş\n", encoding="utf-8")
        islem._kutu(self.lap, k, "x")
        satirlar = ekip_kos.kapat(self.lap, k, kod, "deneme", "x")
        self.assertIn(f"ekip: {dal} itildi", satirlar)
        self.assertTrue(any("gh yok: PR'ı elle aç" in s for s in satirlar), satirlar)
        self.assertIn(f"refs/heads/{dal}", git(self.uzak, "for-each-ref", "--format=%(refname)"))
        self.assertIn(k, self.sahipler())  # PR birleşene dek sahiplik kalır
        # ana makine PR'ı birleştirir ve iter; sonraki seçimde sahiplik kalkar
        git(self.kok, "fetch", "--quiet", "origin")
        git(self.kok, "merge", "--quiet", "--no-edit", f"origin/{dal}")
        git(self.kok, "push", "--quiet", "origin", "main")
        self.assertTrue(ekip_kos.kapali_mi(self.ayar, k))
        liste, _ = ekip_kos.hazirla(self.ayar)
        self.assertNotIn(k, [s.id for s in liste])
        self.assertNotIn(k, self.sahipler())

    def _yarim_birak(self) -> str:
        """Zaman aşımı: madde `[/]`, motor kodu commit'siz, yeni sürücü başlıyor (I-0021)."""
        k = paket_kodu(kos.sonraki(self.lap)).lower()
        (self.laptop / "motor").mkdir(exist_ok=True)
        (self.laptop / "motor" / "yarim.py").write_text("x = 1\n", encoding="utf-8")
        return k

    def test_yarim_is_ayni_dalda_surer(self) -> None:
        k = self._yarim_birak()
        self.assertEqual(ekip_kos.on_kosul(self.lap), "")
        self.assertEqual(paket_kodu(kos.sonraki(self.lap)).lower(), k)
        self.assertEqual(git(self.laptop, "rev-parse", "--abbrev-ref", "HEAD"), f"yh/laptop/{k}")
        self.assertTrue((self.laptop / "motor" / "yarim.py").exists())

    def test_yarim_is_baska_dala_tasinmaz_adli_stashte_kalir(self) -> None:
        k = self._yarim_birak()
        ekip_kos.dal_ac(self.lap, "baska")
        self.assertFalse((self.laptop / "motor" / "yarim.py").exists())
        self.assertIn(f"yh yarim {k}", git(self.laptop, "stash", "list"))
        self.assertEqual(Harita.yukle(self.lap).madde(k).kutu, "/")  # harita notu yeni dala taşındı

    def test_kapali_maddenin_dalinda_kirli_agac_durdurur(self) -> None:
        k = self._yarim_birak()
        islem._kutu(self.lap, k, " ")
        self.assertIn("temiz değil", ekip_kos.on_kosul(self.lap))

    def test_kod_izi_commitsiz_degisikligi_saymaz(self) -> None:
        motor = self.laptop / "motor"
        motor.mkdir(exist_ok=True)
        (motor / "a.py").write_text("x = 1\n", encoding="utf-8")
        git(self.laptop, "add", "motor")
        git(self.laptop, "commit", "--quiet", "-m", "motor")
        ilk = kos.kod_izi(motor)
        (motor / "a.py").write_text("x = 2\n", encoding="utf-8")
        (motor / "b.py").write_text("y = 1\n", encoding="utf-8")
        self.assertEqual(kos.kod_izi(motor), ilk)
        git(self.laptop, "add", "motor")
        git(self.laptop, "commit", "--quiet", "-m", "motor 2")
        self.assertNotEqual(kos.kod_izi(motor), ilk)

    def test_donen_madde_sahipligi_birakir(self) -> None:
        kod = paket_kodu(kos.sonraki(self.lap))
        self.assertEqual(ekip_kos.kapat(self.lap, kod.lower(), kod, "deneme", " "), [f"ekip: {kod} döndü, sahiplik bırakıldı"])
        self.assertNotIn(kod.lower(), self.sahipler())

    def test_dal_ac_cakismada_dosyayi_soyler(self) -> None:
        """Laptop 2026-12-06: önceki iş origin/main ile çakışınca ileti "(çakışma): ; elle çöz" boş kalıyordu."""
        git(self.laptop, "switch", "--quiet", "-c", "yh/laptop/eski")
        (self.laptop / "c.txt").write_text("laptop\n", encoding="utf-8")
        git(self.laptop, "add", "c.txt")
        git(self.laptop, "commit", "--quiet", "-m", "laptop işi")
        (self.kok / "c.txt").write_text("ana\n", encoding="utf-8")
        git(self.kok, "add", "c.txt")
        git(self.kok, "commit", "--quiet", "-m", "ana işi")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "fetch", "--quiet", "origin")
        with self.assertRaises(YhHata) as h:
            ekip_kos.dal_ac(self.lap, "yeni-1")
        self.assertIn("(çakışma): c.txt; elle çöz", str(h.exception))
        self.assertEqual(git(self.laptop, "status", "--porcelain"), "")  # birleştirme geri alındı

    def test_ana_it_cakismada_dosyayi_soyler(self) -> None:
        git(self.laptop, "config", "yh.makine", "laptop")
        (self.laptop / "c.txt").write_text("laptop\n", encoding="utf-8")
        git(self.laptop, "add", "c.txt")
        git(self.laptop, "commit", "--quiet", "-m", "laptop işi")
        git(self.laptop, "push", "--quiet", "origin", "main")
        (self.kok / "c.txt").write_text("ana\n", encoding="utf-8")
        git(self.kok, "add", "c.txt")
        git(self.kok, "commit", "--quiet", "-m", "ana işi")
        self.assertIn("itilmedi: c.txt", ekip_kos.ana_it(self.ayar))

    def test_uye_ana_dalda_kapanani_yeniden_secmez(self) -> None:
        """2026-12-07: üye seçimi yerel haritayla yapıyordu; ana maddeyi kapatıp itince sahiplik kalkıyor, laptop haritasında
        madde hâlâ `[ ]` göründüğü için bitmiş iş yeniden seçiliyordu. Önce origin/main yerel dala birleşir."""
        a = paket_kodu(kos.sonraki(self.ayar))
        islem._kutu(self.ayar, a.lower(), "x")
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "--quiet", "-m", f"ana: {a} kapandı")
        git(self.kok, "push", "--quiet", "origin", "main")
        b = paket_kodu(kos.sonraki(self.lap))
        self.assertNotEqual(b, a)
        self.assertEqual(Harita.yukle(self.lap).madde(a.lower()).kutu, "x")  # laptop haritası eşitlendi

    def test_uye_kirli_agacta_durur(self) -> None:
        (self.laptop / "yarim.txt").write_text("x\n", encoding="utf-8")
        p = kos.sonraki(self.lap)
        self.assertTrue(p.startswith("DUR ekip: çalışma ağacı temiz değil"), p)
        self.assertEqual(self.sahipler(), {})

    def test_uye_harita_notu_degisikligi_dala_tasinir(self) -> None:
        """Hazırlığın sıralaması harita notlarına yazar; koşu buna takılmaz, değişiklik işin dalına geçer."""
        yol = Path("yol-haritasi") / "alanlar" / "Güvenlik ve onay" / "Onay akışı.md"
        ana_not = self.kok / yol  # ana aynı notun başını değiştirip itti: düz `switch` "would be overwritten" verir
        ana_not.write_text(ana_not.read_text(encoding="utf-8").replace("# Onay akışı", "# Onay akışı (ana)"), encoding="utf-8")
        git(self.kok, "commit", "--quiet", "-am", "ana notu")
        git(self.kok, "push", "--quiet", "origin", "main")
        not_ = self.laptop / yol
        not_.write_text(not_.read_text(encoding="utf-8") + "\nkişinin notu\n", encoding="utf-8")
        (self.laptop / "yol-haritasi" / "yeni not.md").write_text("yeni\n", encoding="utf-8")
        p = kos.sonraki(self.lap)
        self.assertTrue(p.startswith("PAKET "), p)
        k = paket_kodu(p).lower()
        self.assertEqual(git(self.laptop, "rev-parse", "--abbrev-ref", "HEAD"), f"yh/laptop/{k}")
        metin = not_.read_text(encoding="utf-8")
        self.assertIn("kişinin notu", metin)
        self.assertIn("# Onay akışı (ana)", metin)
        self.assertTrue((self.laptop / "yol-haritasi" / "yeni not.md").is_file())
        self.assertEqual(git(self.laptop, "stash", "list"), "")

    def test_uyede_gece_dali_acilmaz(self) -> None:
        self.assertIsNone(kos.gece_dali(self.lap))
        self.assertEqual(git(self.laptop, "rev-parse", "--abbrev-ref", "HEAD"), "main")

    def test_uye_paralel_yuvada_durur(self) -> None:
        with mock.patch("yolharitasi.sahiplik.paralel_acik", return_value=True):
            p = kos.sonraki(self.lap)
        self.assertTrue(p.startswith("DUR ekip: üye kipinde paralel yuva desteklenmez"), p)
        self.assertEqual(self.sahipler(), {})

    def test_ikinci_is_oncekinin_ustune_ve_ana_dalla_birlesik(self) -> None:
        ilk = paket_kodu(kos.sonraki(self.lap)).lower()
        islem._kutu(self.lap, ilk, "x")
        ekip_kos.kapat(self.lap, ilk, ilk.upper(), "bir", "x")
        (self.kok / "ana.txt").write_text("ana\n", encoding="utf-8")  # bu arada ana dal ilerledi
        git(self.kok, "add", "ana.txt")
        git(self.kok, "commit", "--quiet", "-m", "ana ilerledi")
        git(self.kok, "push", "--quiet", "origin", "main")
        ikinci = paket_kodu(kos.sonraki(self.lap)).lower()
        self.assertNotEqual(ikinci, ilk)
        self.assertEqual(git(self.laptop, "rev-parse", "--abbrev-ref", "HEAD"), f"yh/laptop/{ikinci}")
        self.assertTrue((self.laptop / "ana.txt").is_file())  # origin/main içeride
        h = Harita.yukle(self.lap)
        self.assertEqual(h.madde(ilk).kutu, "x")  # önceki iş içeride: yeniden seçilmez

    def test_kip_kapaliyken_ag_yok(self) -> None:
        ekip_kos.rol_yaz(self.kok, "kapali")
        self.assertEqual(ekip_kos.rol(self.kok), "")
        with mock.patch("yolharitasi.ekip_kos.hazirla") as h:
            self.assertTrue(kos.sonraki(self.ayar).startswith("PAKET "))
        h.assert_not_called()
        self.assertEqual(self.sahipler(), {})

    def test_cli_kip_ve_liste(self) -> None:
        import io
        from contextlib import redirect_stdout

        from yolharitasi import cli

        ekip.al(self.laptop, "ui-ajn-2")
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "ekip", "kip"]), 0)
            self.assertEqual(cli.main(["--kok", str(self.kok), "ekip", "liste"]), 0)
        self.assertIn("ekip kipi: ana · makine ana", cikti.getvalue())
        self.assertIn("UI-AJN-2 · makine laptop", cikti.getvalue())

    def test_makine_siniri_uye_alamaz(self) -> None:
        """makine:: ana olan madde üye makinede engelleniyor; ust'taki makine:: çocuğa miras kalır."""
        from yolharitasi.sahiplik import _makine_siniri, engel

        yol = "alanlar/UI-UX/Ajanlar ekranı.md"
        metin = self.not_metni(yol)
        metin = metin.replace(
            "- [ ] **1** Tüm ajanlar kart olarak sıralanır [id:: ui-ajn-1] ^ui-ajn-1\n",
            "- [ ] **1** Tüm ajanlar kart olarak sıralanır [id:: ui-ajn-1] ^ui-ajn-1\n  - makine:: ana\n",
        )
        self.not_yaz(yol, metin)
        # laptop haritasına da yaz
        (self.laptop / "yol-haritasi" / yol).write_text(metin, encoding="utf-8", newline="\n")
        h_lap = Harita.yukle(self.lap)
        m_1b = h_lap.madde("ui-ajn-1b")
        # üstten miras: 1b'nin ust'u 1, makine:: ana orada
        self.assertEqual(_makine_siniri(m_1b), "ana")
        # laptop (uye) engelleniyor
        neden = engel(self.lap, h_lap, m_1b)
        self.assertIsNotNone(neden)
        self.assertIn("makine:: ana", neden or "")
        # ana makine (rol ana) engellenmez
        h_ana = Harita.yukle(self.ayar)
        m_1b_ana = h_ana.madde("ui-ajn-1b")
        self.assertIsNone(engel(self.ayar, h_ana, m_1b_ana))

    def test_alan_ayarla_makineye_bagli_isaretsiz_madde_uyede_alinmaz(self) -> None:
        """Kişi kuralı 2026-12-10: masaüstüne planlanmış alanı laptop hiç alamaz. `[kos] makine_alan` alan kodunu
        makineye bağlar; maddede `makine::` yazmasa da (sonradan eklenen, bölünen not) sınır geçerlidir."""
        from yolharitasi.sahiplik import _makine_siniri, engel

        lap, ana = self.lap, self.ayar  # `lap` her erişimde yeni Ayar: ayar tek nesnede tutulur
        for a in (lap, ana):
            a.ham.setdefault("kos", {})["makine_alan"] = {"ui-ajn": "ana"}
        h_lap = Harita.yukle(lap)
        m_lap = h_lap.madde("ui-ajn-1b")
        self.assertIsNone(m_lap.deger("makine"))
        self.assertEqual(_makine_siniri(m_lap, lap), "ana")
        self.assertIn("makine:: ana", engel(lap, h_lap, m_lap) or "")
        h_ana = Harita.yukle(ana)
        self.assertIsNone(engel(ana, h_ana, h_ana.madde("ui-ajn-1b")))
        # maddedeki açık makine:: alan ayarından önce gelir; ayarsız alan serbest
        self.assertIsNone(_makine_siniri(h_lap.madde("ui-ajn-1b"), None))


class SahteGitea(BaseHTTPRequestHandler):
    """Yerel sahte Gitea: PR listesi ve PR açma (REST v1 biçimi)."""

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _yanit(self, kod: int, govde: object, ek: dict[str, str] | None = None) -> None:
        ham = json.dumps(govde).encode("utf-8")
        self.send_response(kod)
        for ad, deger in {"Content-Type": "application/json", "Content-Length": str(len(ham)), **(ek or {})}.items():
            self.send_header(ad, deger)
        self.end_headers()
        self.wfile.write(ham)

    def do_GET(self) -> None:
        s: Any = self.server
        s.istekler.append(("GET", self.path, self.headers.get("Authorization")))
        if s.yonlendir:
            self._yanit(302, {}, {"Location": "/baska"})
            return
        self._yanit(200, s.prler if self.path.endswith("page=1") else [])

    def do_POST(self) -> None:
        s: Any = self.server
        veri = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        s.istekler.append(("POST", self.path, self.headers.get("Authorization")))
        pr = {"head": {"ref": veri["head"]}, "base": {"ref": veri["base"]}, "html_url": f"http://g/pulls/{len(s.prler) + 1}"}
        s.prler.append(pr)
        self._yanit(201, pr)


class GiteaEkipTesti(EkipKurulum):

    def setUp(self) -> None:
        super().setUp()
        self.sunucu: Any = ThreadingHTTPServer(("127.0.0.1", 0), SahteGitea)
        self.sunucu.prler, self.sunucu.istekler, self.sunucu.yonlendir = [], [], False
        threading.Thread(target=self.sunucu.serve_forever, daemon=True).start()
        self.addCleanup(self.sunucu.server_close)
        self.addCleanup(self.sunucu.shutdown)
        ortam = mock.patch.dict(os.environ, {"GITEA_TOKEN": "deneme-degeri",
                                             "GITEA_URL": f"http://127.0.0.1:{self.sunucu.server_port}"})
        ortam.start()
        self.addCleanup(ortam.stop)
        yama = mock.patch("yolharitasi.ekip_kos.saglayici_oku", return_value="gitea")
        yama.start()
        self.addCleanup(yama.stop)

    def _uye_kapatir(self) -> tuple[str, list[str]]:
        kod = paket_kodu(kos.sonraki(self.lap))
        k = kod.lower()
        (self.laptop / "is.txt").write_text("iş\n", encoding="utf-8")
        islem._kutu(self.lap, k, "x")
        return k, ekip_kos.kapat(self.lap, k, kod, "deneme", "x")

    def test_uye_pr_gitea_ile_acilir_ve_ekip_al_okur(self) -> None:
        k, satirlar = self._uye_kapatir()
        self.assertIn("ekip: PR açıldı: http://g/pulls/1", satirlar)
        yontem, yol, yetki = self.sunucu.istekler[-1]
        self.assertEqual((yontem, yetki), ("POST", "token deneme-degeri"))
        self.assertTrue(yol.endswith("/uzak/pulls") and yol.startswith("/api/v1/repos/"), yol)
        liste = ekip_kos.dallar(self.ayar)
        self.assertEqual([(d.dal, d.pr) for d in liste], [(f"yh/laptop/{k}", "http://g/pulls/1")])
        self.assertIn("· PR http://g/pulls/1", ekip_kos.dallar_metni(liste))
        # ikinci kez: açık PR varsa yenisi açılmaz
        self.assertEqual(ekip_kos._pr_ac(self.lap, f"yh/laptop/{k}", "b", "g"), "PR güncellendi: http://g/pulls/1")
        self.assertEqual(len(self.sunucu.prler), 1)

    def test_token_yoksa_elle_pr_yolu_ve_dallar_yine_listelenir(self) -> None:
        with mock.patch.dict(os.environ, {"GITEA_TOKEN": ""}):
            k, satirlar = self._uye_kapatir()
            self.assertIn(f"ekip: yh/laptop/{k} itildi", satirlar)
            self.assertTrue(any("PR açılamadı (GITEA_TOKEN" in s and "elle aç" in s for s in satirlar), satirlar)
            self.assertIn("PR okunamadı (GITEA_TOKEN", ekip_kos.dallar_metni(ekip_kos.dallar(self.ayar)))
        self.assertEqual(self.sunucu.istekler, [])

    def test_yonlendirme_izlenmez(self) -> None:
        self.sunucu.yonlendir = True
        metin = ekip_kos._pr_ac(self.lap, "yh/laptop/x", "b", "g")
        self.assertIn("Gitea HTTP 302", metin)
        self.assertNotIn("deneme-degeri", metin)
        self.assertEqual(len(self.sunucu.istekler), 1)


class RefYarisTesti(EkipKurulum):
    """`refs/yh/*` yarışı: iki klon aynı anda iter, yalnız biri kazanır. Uzak burada çıplak depodur, Gitea değil."""

    def _yarisi_kos(self, is_: Any) -> list[bool]:
        kapi = threading.Barrier(2)

        def tek(kok: Path) -> bool:
            kapi.wait(timeout=60)
            return bool(is_(kok))

        with ThreadPoolExecutor(2) as havuz:
            return list(havuz.map(tek, [self.kok, self.laptop]))

    def test_sahip_ref_yarisinda_tek_kazanan(self) -> None:
        def al(kok: Path) -> bool:
            try:
                ekip.al(kok, kimlik)
            except YhHata:  # SahipVar ya da uzakta ref kilidi
                return False
            return True

        for kimlik in ("yaris-1", "yaris-2", "yaris-3"):
            self.assertEqual(sorted(self._yarisi_kos(al)), [False, True], kimlik)
        self.assertEqual(set(self.sahipler()), {"yaris-1", "yaris-2", "yaris-3"})

    def test_istek_ref_yarisinda_tek_kazanan(self) -> None:
        sonuc = self._yarisi_kos(lambda kok: ekip_uzak.istek_gonder(kok, "hedef")[0])
        self.assertEqual(sorted(sonuc), [False, True])


class EkipCevapTesti(EkipKurulum):
    """MOT-EKP-16: cevap yalnız sorunun sahibi makinede karara dönüşür; öteki makineden verilen cevap ona iletilir."""

    def _soru_sor(self) -> None:
        """Ana makinede ui-ajn-2b maddesini [?] yap, soru_makine:: ana yaz."""
        suzgec.suz(self.ayar, "Test sorusu?", "ui-ajn-2b", ["evet", "hayır"], "evet")

    def _laptop_a_sync(self) -> None:
        """Ana makinenin haritasındaki değişen dosyayı laptop klonuna kopyala (git pull simülasyonu)."""
        m = Harita.yukle(self.ayar).madde("ui-ajn-2b")
        yol = m.alan.yol
        goreli = yol.relative_to(self.kok)
        hedef = self.laptop / goreli
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(yol.read_bytes())

    def test_soru_makine_yazilir(self) -> None:
        self._soru_sor()
        m = Harita.yukle(self.ayar).madde("ui-ajn-2b")
        self.assertEqual(m.kutu, "?")
        self.assertEqual(str(m.deger("soru_makine")), "ana")

    def _cevap_refi(self) -> bool:
        return "refs/yh/cevap/ana/ui-ajn-2b" in git(self.uzak, "for-each-ref", "--format=%(refname)")

    def _kisiden(self) -> tuple[list[str], list[str]]:
        v = haritaveri._kisiden(Harita.yukle(self.lap), True, self.lap)
        return [q["id"] for q in v["sorular"]], [q["cevap"] for q in v["cevaplanan"]]

    def test_laptop_cevabi_sahibine_iletilir(self) -> None:
        self._soru_sor()
        self._laptop_a_sync()
        karar_once = len(bilgi.kararlar(self.lap))
        self.assertIn("ui-ajn-2b", self._kisiden()[0])
        rc = suzgec.cevap(self.lap, "ui-ajn-2b", "evet, çünkü öyle")
        self.assertEqual((rc["iletildi"], rc["acildi"]), ("ana", False))
        self.assertTrue(self._cevap_refi())
        self.assertEqual(len(bilgi.kararlar(self.lap)), karar_once, "laptop karar yazmaz")
        sorular, cevaplar = self._kisiden()
        self.assertNotIn("ui-ajn-2b", sorular)
        self.assertEqual(cevaplar, ["evet, çünkü öyle · ana bilgisayara iletildi"])
        with self.assertRaisesRegex(YhHata, "işlenmesi bekleniyor"):
            suzgec.cevap(self.lap, "ui-ajn-2b", "hayır")
        satir = ekip_uzak.dinle(self.ayar, canli=lambda p: False, bekci=lambda a: "")
        self.assertIn("cevap ui-ajn-2b (laptop): K-", satir)
        self.assertFalse(self._cevap_refi())
        m = Harita.yukle(self.ayar).madde("ui-ajn-2b")
        self.assertEqual(m.kutu, " ")
        self.assertEqual(next(k.cevap for k in bilgi.kararlar(self.ayar) if k.id == m.deger("karar")), "evet, çünkü öyle")
        self._laptop_a_sync()  # karar eşitlemeyle geldi: gönderilen kaydı düşer
        self.assertEqual(ekip_cevap.al(self.lap), [])
        self.assertEqual(ekip_cevap.giden(self.lap), {})

    def test_iletilen_ret_bir_kez_uygulanir(self) -> None:
        self._soru_sor()
        self._laptop_a_sync()
        suzgec.cevap(self.lap, "ui-ajn-2b", "hayır")
        gercek = ekip._git
        silinmez = lambda kok, *a: (1, "", "ağ") if a[0] == "push" else gercek(kok, *a)  # noqa: E731
        once = len(bilgi.kararlar(self.ayar))
        with mock.patch("yolharitasi.ekip._git", side_effect=silinmez):
            self.assertEqual(len(ekip_cevap.al(self.ayar)), 1)
        self.assertTrue(self._cevap_refi())
        self.assertEqual(ekip_cevap.al(self.ayar), [])  # ref duruyordu: yalnız silinir
        self.assertFalse(self._cevap_refi())
        self.assertEqual(len(bilgi.kararlar(self.ayar)), once + 1)

    def test_soru_degistiyse_iletilen_cevap_uygulanmaz(self) -> None:
        self._soru_sor()
        self._laptop_a_sync()
        suzgec.cevap(self.lap, "ui-ajn-2b", "evet")
        suzgec.soru_alanlari_yaz(self.ayar, "ui-ajn-2b", "Bambaşka bir soru?", ["a", "b"], "a")
        self.assertIn("soru değişmiş", ekip_cevap.al(self.ayar)[0])
        self.assertEqual(Harita.yukle(self.ayar).madde("ui-ajn-2b").kutu, "?")
        self.assertFalse(self._cevap_refi())

    def test_iletilemeyen_cevap_hata_verir(self) -> None:
        self._soru_sor()
        self._laptop_a_sync()
        git(self.laptop, "remote", "set-url", "--push", "origin", str(self._gecici / "yok.git"))
        with self.assertRaisesRegex(YhHata, "iletilemedi"):
            suzgec.cevap(self.lap, "ui-ajn-2b", "evet")
        self.assertEqual(ekip_cevap.giden(self.lap), {})

    def test_vekil_baska_makinenin_sorusunu_cevaplamaz(self) -> None:
        self._soru_sor()
        self._laptop_a_sync()
        with self.assertRaisesRegex(YhHata, "sorusunun sahibi ana"):
            suzgec.cevap(self.lap, "ui-ajn-2b", "evet", kaynak=suzgec.VEKIL)
        self.assertFalse(self._cevap_refi())

    def test_ana_makine_cevap_verir(self) -> None:
        self._soru_sor()
        rc = suzgec.cevap(self.ayar, "ui-ajn-2b", "evet")
        self.assertIn("karar", rc)
        m = Harita.yukle(self.ayar).madde("ui-ajn-2b")
        self.assertEqual(m.kutu, " ")

    def test_soru_makine_yoksa_her_makine_cevaplayabilir(self) -> None:
        """Eski maddeler (soru_makine:: olmayan) her makinede cevaplanabilir; geriye dönük uyum."""
        from yolharitasi.bicim import kutu_degistir

        h = Harita.yukle(self.ayar)
        m = h.madde("ui-ajn-2b")
        satirlar = m.alan.satirlar
        kutu_degistir(satirlar, m, "?")
        elle_yaz(m.alan.yol, satirlar)
        self._laptop_a_sync()
        rc = suzgec.cevap(self.lap, "ui-ajn-2b", "evet")
        self.assertIn("karar", rc)


class SurekliOtoAlTest(EkipKurulum):
    """MOT-EKP-17 (2026-12-10 kişi kararıyla değişti): commit'ten sonra dal sınanmaz; dal boşta beklerken alınır."""

    def test_surekli_kosu_committen_sonra_laptop_dalini_alir(self) -> None:
        from yolharitasi import olay as olay_mod

        # laptop bir iş kapatıp dalı origin'e iter
        lap_kod = paket_kodu(kos.sonraki(self.lap))
        k = lap_kod.lower()
        (self.laptop / "is.txt").write_text("iş\n", encoding="utf-8")
        islem._kutu(self.lap, k, "x")
        ekip_kos.kapat(self.lap, k, lap_kod, "deneme", "x")

        # oto_al ayarını aç ve commit'le (commit'lenmemiş toml kirli_yollar'ı tetikler, oto_al erken döner)
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[ekip]\noto_al = true\n", encoding="utf-8", newline="\n")
        git(self.kok, "add", ".yolharitasi.toml")
        git(self.kok, "commit", "--quiet", "-m", "ekip oto_al ac")
        git(self.kok, "push", "--quiet", "origin", "main")
        a = self.ayar  # yeniden yükle

        # ana makinede laptop'ın almadığı bir madde seç
        h = Harita.yukle(a)
        ana_m = next(m for m in h.maddeler.values() if m.id != k)
        paket_str = f"PAKET {ana_m.kod} model: sonnet · efor: medium\n{ana_m.baslik}"
        kalan = [paket_str]

        def uyku(sn: float) -> None:  # surekli modda "DUR plan bitti" sonsuz döngü yapar; ilk uyku dur sinyali gönderir
            kos.dur_iste(a, kisi=True)

        with (
            mock.patch.object(kos, "sonraki", side_effect=lambda *_a, **_k: kalan.pop(0) if kalan else "DUR plan bitti"),
            mock.patch.object(kos, "kaydet", return_value="TAMAM model: sonnet · efor: medium"),
            mock.patch.object(kos, "madde_commit", return_value=None),
            mock.patch.object(kos, "gorunum_yenile"),
            mock.patch.object(kos, "_test_komutu", return_value="py -m unittest"),
            mock.patch.object(ekip_kos, "_komut_calistir", return_value=(0, "Ran 1 test in 0.1s\n\nOK\n")),
        ):
            kos._sur(a, calistir=lambda *_a: (0, ""), azami=3, uyku=uyku, dal_ac=False, kip="gece", surekli=True)

        olaylar = olay_mod.oku(a.durum_dizini)
        oto_al_ev = [o for o in olaylar if o.get("olay") == "kos_ekip_oto_al"]
        self.assertEqual(len(oto_al_ev), 1)
        self.assertTrue(any("birleşti" in s for s in oto_al_ev[0].get("satirlar", [])))


class KirikGunlukTesti(EkipKurulum):
    """MOT-KOS-134: `ekip al` KIRIK olunca düşen testlerin hata satırları hem olayda hem günlük dosyasında kalır."""

    AYRAC = "=" * 70
    CIZGI = "-" * 70

    def blok(self, tur: str, ad: str, satirlar: list[str]) -> list[str]:
        return [self.AYRAC, f"{tur}: {ad} (tests.t.T.{ad})", self.CIZGI, *satirlar, ""]

    def cikti(self) -> str:
        uzun = ["Traceback (most recent call last):", *(f"  ara satır {i}" for i in range(100)), "ValueError: asıl neden"]
        return "\n".join([
            "..FE.",
            *self.blok("FAIL", "test_a", ["Traceback (most recent call last):", "AssertionError: 1 != 2"]),
            *self.blok("ERROR", "test_b", uzun),
            self.CIZGI, "Ran 5 tests in 0.1s", "", "FAILED (failures=1, errors=1)", "sonraki modülün satırı",
        ])

    def test_hata_bloklari(self) -> None:
        a, b = ekip_kos.hata_bloklari(self.cikti())
        self.assertTrue(a.startswith("FAIL: test_a"), a)
        self.assertTrue(a.endswith("AssertionError: 1 != 2"), a)
        self.assertEqual(len(b.splitlines()), ekip_kos.BLOK_SATIR)
        self.assertTrue(b.startswith("ERROR: test_b"), b)
        self.assertTrue(b.endswith("ValueError: asıl neden"), b)
        self.assertEqual(ekip_kos.hata_bloklari("zaman aşımı (1800 sn)"), ["zaman aşımı (1800 sn)"])
        self.assertEqual(ekip_kos.hata_bloklari(""), [])

    def test_oto_al_kirik_olaya_ve_dosyaya_yazar(self) -> None:
        from yolharitasi import olay

        k = paket_kodu(kos.sonraki(self.lap)).lower()
        (self.laptop / "is.txt").write_text("iş\n", encoding="utf-8")
        islem._kutu(self.lap, k, "x")
        ekip_kos.kapat(self.lap, k, k.upper(), "deneme", "x")
        with (
            mock.patch.object(ekip_kos, "oto_al_acik", return_value=True),
            mock.patch.object(kos, "_test_komutu", return_value="py -m unittest"),
        ):
            satirlar = ekip_kos.oto_al(self.ayar, lambda _k, _d: (1, self.cikti()))
        self.assertTrue(any("KIRIK" in s for s in satirlar), satirlar)
        o = next(x for x in olay.oku(self.ayar.durum_dizini) if x["olay"] == "ekip_oto_al_red")
        self.assertEqual([h.split()[1] for h in o["hatalar"]], ["test_a", "test_b"])
        metin = (self.ayar.durum_dizini / o["gunluk"]).read_text(encoding="utf-8")
        for parca in (f"yh/laptop/{k}", "AssertionError: 1 != 2", "ValueError: asıl neden"):
            self.assertIn(parca, metin)


class OtoAlAsamaTesti(EkipKurulum):
    """MOT-KOS-135: ekip dalı sınanırken sürücü canlı kayda aşama yazar (panel takılma sanmaz), bitince kaldırır."""

    def test_sinama_surerken_asama_var_sonra_yok(self) -> None:
        k = paket_kodu(kos.sonraki(self.lap)).lower()
        (self.laptop / "is.txt").write_text("iş\n", encoding="utf-8")
        islem._kutu(self.lap, k, "x")
        ekip_kos.kapat(self.lap, k, k.upper(), "deneme", "x")
        kos._canli_kaydet(self.ayar, {"surucu": {"pid": os.getpid()}}, 1000.0)
        gorulen: dict[str, Any] = {}

        def calistir(_komut: str, _dizin: Path) -> tuple[int, str]:
            v = kos.canli_oku(self.ayar)
            gorulen["asama"] = v.get("asama")
            gorulen["metin"] = kos.canli_metni(self.ayar, saat=lambda: float(v["asama"]["baslangic"]) + 300)  # type: ignore[index]
            return 0, "Ran 1 test in 0.1s\n\nOK"

        with (
            mock.patch.object(ekip_kos, "oto_al_acik", return_value=True),
            mock.patch.object(kos, "_test_komutu", return_value="py -m unittest"),
        ):
            satirlar = ekip_kos.oto_al(self.ayar, calistir)
        dal = f"yh/laptop/{k}"
        a = gorulen["asama"]
        self.assertIsInstance(a, dict)
        self.assertEqual(a["metin"], f"ekip dalı sınanıyor: {dal}")
        self.assertIsInstance(a["baslangic"], float)
        self.assertIn(f"ekip dalı sınanıyor: {dal} 5 dk", gorulen["metin"])
        self.assertTrue(any("birleşti" in s for s in satirlar), satirlar)
        self.assertNotIn("asama", kos.canli_oku(self.ayar))
