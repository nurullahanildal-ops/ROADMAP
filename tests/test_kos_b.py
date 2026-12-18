from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from unittest import mock

from tests.kos_taban import KosTabani
from yolharitasi import islem, kos
from yolharitasi.ayar import Ayar


class KosTestiB(KosTabani):
    def test_esik_sonrasi_ilk_madde_bitince_devret(self) -> None:
        """Kişinin istediği uçtan uca: eşik altında madde yürür; madde sırasında eşik geçilir; madde biter (kaydet),
        sonraki çağrı DEVRET; devret sürücüyü başlatır; sürücü ana oturumun bağlamına bakmadan kalan maddeyi bitirir."""
        t = self.kok / ".yolharitasi.toml"  # R-05: pencere sessiz varsayılmaz, ayardan
        t.write_text(t.read_text(encoding="utf-8") + "\n[kos]\nbaglam_token = 200000\n", encoding="utf-8", newline="\n")
        ortam = {"CLAUDE_CONFIG_DIR": str(self.ev), "CLAUDE_CODE_SESSION_ID": "orkestra"}
        with mock.patch.dict(os.environ, ortam):
            self._transcript("orkestra", [60_000])
            p = kos.sonraki(self.ayar)
            self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
            self._transcript("orkestra", [150_000])  # madde sırasında %75
            islem.bitti(self.ayar, self.bir, "test 1/1")
            self.assertTrue(kos.kaydet(self.ayar, self.bir, "durum: bitti").startswith("TAMAM"))
            d = kos.sonraki(self.ayar)
            self.assertTrue(d.startswith("DEVRET bağlam %75"), d)
            self.assertEqual(self.harita().madde(self.iki).kutu, " ", "DEVRET maddeyi başlatmaz")
            komutlar: list[list[str]] = []
            s = kos.devret(self.ayar, baslat=lambda k, g: komutlar.append(k) or 77)
            self.assertTrue(s.startswith("DEVREDİLDİ pid 77"), s)

            def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
                islem.bitti(ayar, self.iki, "test 1/1")
                return 0, "durum: bitti"

            son = kos.sur(self.ayar, calistir=sahte)
        self.assertNotIn("bağlam", son)
        self.assertEqual(self.harita().madde(self.iki).kutu, "x")

    def test_gozetimsiz_kapili_maddeyi_sorar_digerine_gecer(self) -> None:
        normal = kos.sonraki(self.ayar, baslat=False)
        self.assertTrue(normal.startswith(f"PAKET {self.kod(self.bir)}"), "kapılı madde zaten atlanır")
        self.assertEqual(self.harita().madde(self.kisi).kutu, "?", "sohbet koşusu da kişi kapısını askıya alır")
        p = kos.sonraki(self.ayar, gozetimsiz=True)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.bir)}"), p)
        self.assertEqual(self.harita().madde(self.kisi).kutu, "?")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        kos.kaydet(self.ayar, self.bir, "durum: bitti")
        iki = kos.sonraki(self.ayar, gozetimsiz=True)
        self.assertTrue(iki.startswith(f"PAKET {self.kod(self.iki)}"), iki)
        islem.bitti(self.ayar, self.iki, "test 1/1")
        dur = kos.sonraki(self.ayar, gozetimsiz=True)
        self.assertTrue(dur.startswith("DUR") and "1 soru bekliyor" in dur, dur)
        self.assertEqual(kos.askiya_al(self.ayar), [], "ikinci kez sorulmaz")

    def test_aciklama_isci_satirindan(self) -> None:
        """MOT-KOS-38: `durum: bitti · …` satırından düz açıklama; yalnız `durum: bitti` boş."""
        self.assertEqual(kos.aciklama("durum: bitti · Testler artık takılmıyor"), "Testler artık takılmıyor")
        self.assertEqual(kos.aciklama("durum: bitti — kurulum Linux'ta da çalışır"), "kurulum Linux'ta da çalışır")
        self.assertEqual(kos.aciklama("durum: bitti"), "")

    def test_biten_maddeler_aciklamayla_durumda_ve_raporda(self) -> None:
        """MOT-KOS-38: biten her madde `yh kos durum`da ve gece raporunda `KOD: açıklama` satırıyla görünür."""

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti · Birinci iş bitti, çıktı artık doğru" if kimlik == self.bir else "durum: bitti"

        self.assertIn("Bitince açıklama", kos.SOZLESME)
        kos.sur(self.ayar, calistir=sahte)
        r = kos.rapor_yolu(self.ayar).read_text(encoding="utf-8")
        self.assertIn(f"  - {self.kod(self.bir)}: Birinci iş bitti, çıktı artık doğru", r)
        self.assertIn(f"  - {self.kod(self.iki)}: İkinci iş", r, "açıklama yoksa başlık")
        d = kos.durum_metni(self.ayar)
        self.assertIn(f"biten {self.kod(self.bir)}: Birinci iş bitti, çıktı artık doğru", d)

    def test_yalniz_bakis_canli_kayit_yazmaz(self) -> None:
        """MOT-HRT-38: bekçi ve --baslatma sonraki(baslat=False) çağırır; panel sahte "çalışıyor" göstermesin."""
        self.assertTrue(kos.sonraki(self.ayar, baslat=False).startswith("PAKET"))
        self.assertEqual(kos.canli_oku(self.ayar), {})

    def test_bitti_canli_kaydi_kapandi_isaretler(self) -> None:
        """MOT-KOS-38: `kos kaydet` denmeden `yh bitti` ile kapanan madde başka sohbeti engellemez; ölçüm başlangıcı kalır."""
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "aaaa1111-oturum"}):
            kos.sonraki(self.ayar)
        bas = kos.canli_oku(self.ayar)["madde"]["baslangic"]
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bbbb2222-oturum"}):
            self.assertIn("başka sohbette sürüyor", kos.baska_zincir(self.ayar) or "")
            islem.bitti(self.ayar, self.bir, "test 1/1")
            self.assertIsNone(kos.baska_zincir(self.ayar), "kapanan madde engellemez")
        m = kos.canli_oku(self.ayar)["madde"]
        self.assertTrue(m["kapandi"])
        self.assertEqual(m["baslangic"], bas)
        self.assertTrue(kos.kaydet(self.ayar, self.bir, "durum: bitti").startswith("TAMAM"))
        self.assertEqual(kos.canli_oku(self.ayar), {}, "kaydet kaydı temizler")

    def test_aciklama_kurali_belgelerde(self) -> None:
        kok = Path(kos.__file__).resolve().parents[2]
        for yol in ("skills/yh/reference/kos.md", ".claude/agents/yh-isci.md"):
            metin = re.sub(r"\s+", " ", (kok / yol).read_text(encoding="utf-8"))
            self.assertIn("Bitince açıklama: `durum: bitti · <ne yapıldı, ne kazandırdı>`", metin, yol)

    def test_yuklenmeyen_ajan_tipi_yedegi_belgede(self) -> None:
        # Önlem: oturum içinde yazılan .claude/agents tipi o oturumda yüklenmez; yedek yol belgede kalmalı.
        kok = Path(kos.__file__).resolve().parents[2]
        metin = re.sub(r"\s+", " ", (kok / "skills/yh/reference/kos.md").read_text(encoding="utf-8"))
        self.assertIn("Tip yüklü değilse", metin)
        self.assertIn("general-purpose + paket", metin)

    def test_sur_gece_raporu(self) -> None:
        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertIn("soru bekliyor", son)
        r = kos.rapor_yolu(self.ayar).read_text(encoding="utf-8")
        self.assertIn(f"Biten (2): {self.kod(self.bir)}, {self.kod(self.iki)}", r)
        self.assertIn(f"askıya alınan: {self.kod(self.kisi)}", r)
        self.assertIn("Sabah: kişiye sorular", r)
        self.assertIn(self.kod(self.kisi), r.split("Sabah")[1])
        ilk = r.splitlines()[0]
        self.assertTrue(ilk.startswith("Bekleyen soru: 1 · ilk: "), ilk)
        self.assertIn(self.kod(self.kisi), ilk)

    def test_sur_kapanmayan_madde_tekrar_sonra_durur(self) -> None:
        modeller: list[str] = []

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            modeller.append(model)
            return 0, "durum: kapanmadı"

        son = kos.sur(self.ayar, calistir=sahte)
        self.assertEqual(modeller, ["sonnet", "opus", "opus"], "2 deneme + teşhis turu")
        self.assertIn("deneme kapanmadı", son)
        self.assertIn("teşhis satırı tanınmadı", son)

    def test_sur_limit_durur_madde_acik_kalir(self) -> None:
        son = kos.sur(self.ayar, calistir=lambda *a: (1, "Claude usage limit reached"))
        self.assertIn("DUR limit", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, "/")

    def olay_satiri(self, tur: str, u: float, sifirla: int) -> str:
        return json.dumps(
            {"type": "rate_limit_event", "rate_limit_info": {"rateLimitType": tur, "utilization": u, "resetsAt": sifirla}}
        )

    def test_limit_ayikla_toleransli(self) -> None:
        cikti = "\n".join(
            [
                "{bozuk",
                json.dumps({"type": "rate_limit_event"}),
                self.olay_satiri("five_hour", 0.5, 2000),
                self.olay_satiri("seven_day", 99.5, 3000),
                json.dumps({"type": "result", "result": "durum: bitti"}),
            ]
        )
        r = kos.limit_ayikla(cikti)
        self.assertEqual(r["five_hour"], {"utilization": 50.0, "resetsAt": 2000.0})
        self.assertEqual(r["seven_day"]["utilization"], 99.5)
        self.assertEqual(kos.limit_ayikla("düz metin"), {})
        self.assertEqual(kos._sonuc_metni(cikti), "{bozuk\ndurum: bitti")

    def test_sonraki_limit_esiginde_durur(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[kos]\nmotor = "claude"\n', encoding="utf-8", newline="\n")
        kos.limit_yaz(self.ayar, {"seven_day": {"utilization": 99.0, "resetsAt": 5000.0}}, 1.0)
        self.assertTrue((self.ayar.durum_dizini / "limit.json").exists())
        son = kos.sonraki(self.ayar, saat=lambda: 1000.0)
        self.assertIn("DUR limit: hafta limiti", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, " ")
        self.assertTrue(kos.sonraki(self.ayar, saat=lambda: 6000.0).startswith("PAKET"))

    def test_limit_hesap_basina_ve_eski_bicim(self) -> None:
        yol = self.ayar.durum_dizini / "limit.json"
        yol.parent.mkdir(parents=True, exist_ok=True)
        eski = {"seven_day": {"utilization": 99.0, "resetsAt": 5000.0}}
        yol.write_text(json.dumps({"okundu": 1.0, "limitler": eski}), encoding="utf-8")
        ana, ikinci = self.ev / ".claude", self.ev / ".claude-ikinci"
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ana)}):
            self.assertEqual(kos.limit_doldu(self.ayar, 1000.0), ("seven_day", 5000.0))  # eski → varsayılan hesap
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ikinci)}):
            self.assertIsNone(kos.limit_doldu(self.ayar, 1000.0), "eski kayıt öbür hesaba sızmaz")
            kos.limit_yaz(self.ayar, {"five_hour": {"utilization": 10.0, "resetsAt": 9000.0}}, 2.0)
            self.assertIsNone(kos.limit_doldu(self.ayar, 1000.0))
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ana)}):
            self.assertEqual(kos.limit_doldu(self.ayar, 1000.0), ("seven_day", 5000.0), "üstüne yazılmadı")
        veri = json.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual(set(veri["hesaplar"]), {".claude", ".claude-ikinci"})
        self.assertNotIn("@", yol.read_text(encoding="utf-8"))

    def test_limit_satirlari_iki_hesap_iki_satir_bayat(self) -> None:
        ana, ikinci = self.ev / ".claude", self.ev / ".claude-ikinci"
        simdi = 100000.0
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ana)}):
            kos.limit_yaz(self.ayar, {"five_hour": {"utilization": 40.0, "resetsAt": simdi + 3600}}, simdi - 600)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ikinci)}):
            kos.limit_yaz(self.ayar, {"seven_day": {"utilization": 12.0, "resetsAt": simdi + 9000}}, simdi - 6 * 3600)
        sat = kos.limit_satirlari(self.ayar, simdi)
        self.assertEqual(len(sat), 2)
        self.assertTrue(sat[0].startswith(".claude · 5 saat %40 (sıfırlanma "))
        self.assertNotIn("bayat", sat[0])
        self.assertTrue(sat[1].startswith(".claude-ikinci · hafta %12"))
        self.assertIn("bayat (okundu", sat[1])
        d = kos.durum_metni(self.ayar, saat=lambda: simdi)
        self.assertIn("\nlimit .claude · 5 saat %40", d)
        self.assertIn("\nlimit .claude-ikinci · hafta %12", d)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ana)}):
            kos.limit_yaz(self.ayar, {"five_hour": {"utilization": 41.0, "resetsAt": time.time() + 3600}}, time.time())
        self.assertIn("- Limit .claude · 5 saat %41", kos.rapor_yaz(self.ayar, 0, "x"))

    def test_limit_tazele_her_hesabi_ayri_yazar(self) -> None:
        ayar = self.ayar
        pencere = {
            "unifiedWindows": {
                "five_hour": {"utilization": 0.5, "resetsAt": 9000},
                "seven_day": {"utilization": 0.1, "resetsAt": 9500},
            }
        }
        cikti = json.dumps({"type": "rate_limit_event", "rate_limit_info": pencere})
        ana, ikinci = self.ev / ".claude", self.ev / ".claude-ikinci"
        for d in (ana, ikinci):
            d.mkdir()
            (d / ".credentials.json").write_text("{}", encoding="utf-8")
        ayar.ham.setdefault("kos", {})["hesaplar"] = [str(ana), str(ikinci)]
        gelen: list[Path | None] = []

        def sahte(d: Path | None) -> str:
            gelen.append(d)
            return cikti

        r = kos.limit_tazele(ayar, 5.0, sahte)
        self.assertEqual(gelen, [ana, ikinci])
        self.assertEqual(set(r), {".claude", ".claude-ikinci"})
        self.assertEqual(r[".claude"]["five_hour"], {"utilization": 50.0, "resetsAt": 9000.0})
        veri = json.loads((ayar.durum_dizini / "limit.json").read_text(encoding="utf-8"))
        self.assertEqual(set(veri["hesaplar"]), set(r))
        self.assertEqual(kos.limit_tazele(ayar, 6.0, lambda d: "çıktı yok"), {}, "okunamayan hesap eski kaydı bozmaz")

    def test_uyku_engeli_sur_boyunca_acik_sonra_birakilir(self) -> None:
        bayraklar: list[int] = []

        def sahte(b: int) -> int:
            bayraklar.append(b)
            return 1

        with self.assertRaises(RuntimeError), kos.uyku_engeli(sahte):
            self.assertEqual(bayraklar, [0x80000001])
            raise RuntimeError("tur patladı")
        self.assertEqual(bayraklar, [0x80000001, 0x80000000], "hatada da bırakılır")

    def test_bildirim_konu_yoksa_sessiz_varsa_durunca_gider(self) -> None:
        ayar = self.ayar
        gelen: list[tuple[str, str]] = []
        kos.sur(ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1, bildir=lambda b, m: gelen.append((b, m)))
        self.assertEqual(gelen, [], "ntfy_konu yok: sessiz")
        self.assertFalse(kos.ntfy_gonder(ayar, "b", "m"), "konu yok: ağa çıkılmaz")
        ayar.ham.setdefault("kos", {})["ntfy_konu"] = "yh-deneme"
        kos.sur(ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1, bildir=lambda b, m: gelen.append((b, m)))
        self.assertEqual(len(gelen), 1, gelen)
        self.assertIn("durdu", gelen[0][0])
        self.assertTrue(gelen[0][1].startswith("DUR"), gelen)

    def test_bildirim_gonderici_hatasi_surucuyu_bozmaz(self) -> None:
        ayar = self.ayar
        ayar.ham.setdefault("kos", {})["ntfy_konu"] = "yh-deneme"

        def patlak(b: str, m: str) -> None:
            raise OSError("ağ yok")

        d = kos.sur(ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1, bildir=patlak)
        self.assertTrue(d.startswith("DUR"), d)

    def test_bildirim_soru_acilinca_gider(self) -> None:
        from yolharitasi.suzgec import suz

        ayar = self.ayar
        ayar.ham.setdefault("kos", {})["ntfy_konu"] = "yh-deneme"
        gelen: list[tuple[str, str]] = []

        def soran(_a: object, istem: str, model: str, efor: str) -> tuple[int, str]:
            suz(self.ayar, "Çıktı biçimi ne olsun?", self.kod(self.bir), ["json", "metin"], "json", geri_donussuz=True)
            return 0, "durum: soru"

        kos.sur(ayar, calistir=soran, azami=1, dal_ac=False, bildir=lambda b, m: gelen.append((b, m)))
        self.assertTrue(any("soru" in b for b, _ in gelen), gelen)

    def test_sur_uyku_engelini_sarar(self) -> None:
        bayraklar: list[int] = []
        def sahte(b: int) -> int:
            bayraklar.append(b)
            return 1

        kos.sur(self.ayar, calistir=lambda *a: (0, "durum: kapanmadı"), azami=1, uyku_engeli_cagri=sahte)
        self.assertEqual(bayraklar[0], 0x80000001)
        self.assertEqual(bayraklar[-1], 0x80000000)

    def test_sur_limitte_bekler_ve_ayni_maddeden_surer(self) -> None:
        simdi = [1000.0]
        uykular: list[float] = []
        cagri = [0]

        def uyu(sn: float) -> None:
            uykular.append(sn)
            simdi[0] += sn

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            cagri[0] += 1
            if cagri[0] == 1:
                return 1, self.olay_satiri("five_hour", 1.0, 4000)  # 1.0 = %100
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[kos]\nmotor = "claude"\n', encoding="utf-8", newline="\n")
        son = kos.sur(self.ayar, calistir=sahte, uyku=uyu, saat=lambda: simdi[0])
        self.assertEqual(len(uykular), 1)
        self.assertGreaterEqual(uykular[0], 3000)
        self.assertEqual(self.harita().madde(self.bir).kutu, "x")
        self.assertEqual(self.harita().madde(self.iki).kutu, "x")
        self.assertNotIn("limit", son)
        adlar = [k.get("olay") for k in __import__("yolharitasi.olay", fromlist=["x"]).oku(self.ayar.durum_dizini)]
        self.assertIn("kos_limit_bekle", adlar)
        self.assertIn("devir", adlar)

    def _iki_hesap(self, ayar: Ayar) -> tuple[Path, Path]:
        a, b = self.ev / "hesapA", self.ev / "hesapB"
        for d in (a, b):
            d.mkdir()
            (d / ".credentials.json").write_text("{}", encoding="utf-8")
        ayar.ham.setdefault("kos", {})["hesaplar"] = [str(a), str(b)]
        ayar.ham["kos"]["motor"] = "claude"
        return a, b

    def _gecis_kos(self, ayar: Ayar, b: Path, simdi: list[float], uykular: list[float], b_dolu: float | None) -> list[str]:
        import time

        if b_dolu is not None:
            kos.limit_yaz(ayar, {"five_hour": {"utilization": 100.0, "resetsAt": b_dolu}}, simdi[0], "hesapB")
        envler: list[str] = []

        def uyu(sn: float) -> None:
            uykular.append(sn)
            simdi[0] += sn

        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            envler.append(os.environ.get("CLAUDE_CONFIG_DIR", ""))
            if len(envler) == 1:
                return 1, self.olay_satiri("five_hour", 1.0, int(time.time()) + 3000)
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            return 0, "durum: bitti"

        kos.sur(ayar, calistir=sahte, uyku=uyu, saat=lambda: simdi[0])
        return envler

    def test_sur_limitte_dolmamis_hesaba_gecer(self) -> None:
        import time

        ayar = self.ayar
        a, b = self._iki_hesap(ayar)
        uykular: list[float] = []
        envler = self._gecis_kos(ayar, b, [time.time()], uykular, None)
        self.assertEqual(envler[:2], [str(a), str(b)])  # ilk çağrı A, limit dolunca B
        self.assertEqual(uykular, [], "öbür hesap boşken bekleme yok")
        self.assertEqual(self.harita().madde(self.bir).kutu, "x", "yarıda kalan madde yeni hesapla sürdü")
        olaylar = __import__("yolharitasi.olay", fromlist=["x"]).oku(self.ayar.durum_dizini)
        g = [k for k in olaylar if k.get("olay") == "kos_hesap_gecis"]
        self.assertEqual([(k["kimden"], k["kime"]) for k in g], [("hesapA", "hesapB")])
        self.assertNotIn("kos_limit_bekle", [k.get("olay") for k in olaylar])
        self.assertIn("Hesap   hesapA → hesapB", (self.ayar.durum_dizini / "devir.md").read_text(encoding="utf-8"))

    def test_sur_hepsi_doluysa_en_erken_sifirlanani_bekler(self) -> None:
        import time

        ayar = self.ayar
        a, b = self._iki_hesap(ayar)
        simdi = [time.time()]
        uykular: list[float] = []
        envler = self._gecis_kos(ayar, b, simdi, uykular, simdi[0] + 500)
        self.assertEqual(envler[:2], [str(a), str(b)])
        self.assertEqual(len(uykular), 1)
        self.assertTrue(500 <= uykular[0] < 600, uykular)  # A'nın 3000 sn'sini değil B'nin 500 sn'sini bekler
        olaylar = __import__("yolharitasi.olay", fromlist=["x"]).oku(self.ayar.durum_dizini)
        self.assertEqual([k["hesap"] for k in olaylar if k.get("olay") == "kos_limit_bekle"], ["hesapB"])
        self.assertEqual(self.harita().madde(self.bir).kutu, "x")

    def test_sur_limit_bekleme_kapali_durur(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[kos]\nmotor = "claude"\n', encoding="utf-8", newline="\n")
        sahte = lambda *a: (1, self.olay_satiri("seven_day", 100.0, 4000))  # noqa: E731
        son = kos.sur(self.ayar, calistir=sahte, saat=lambda: 1000.0, bekle=False)
        self.assertIn("DUR limit: hafta limiti", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, "/")
