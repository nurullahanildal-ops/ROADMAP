"""MOT-BAS-39d: `yh guvenlik al`: findings.json eşlenir, yeni açık sorun olur, denetim maddesi ölçüm kanıtıyla kapanır."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from tests.test_son_skill import skill_yaz
from yolharitasi import cli, guvenlik, guvenlik_al, guvenlik_paket, hat, islem, olay, sonmadde, suzgec
from yolharitasi.hata import YhHata


def ornek(s_acik: str, s_kapali: str, s_curuk: str) -> dict[str, Any]:
    """Örnek findings.json (security-audit skill çıktısı biçiminde, alan adları hoşgörüyle)."""
    return {
        "schema_version": "1",
        "findings": [
            {"id": "F-1", "title": "SQL birleştirme", "severity": "high", "status": "confirmed",
             "prior_id": s_acik, "file": "app/db.py", "line": 12},
            {"id": "F-2", "title": "Gizli dosya git dışı değil", "severity": "medium",
             "validation": {"status": "fixed"}, "references": [s_kapali], "location": {"path": "config/.env"}},
            {"id": "F-3", "title": "Yol geçişi", "severity": "low", "verdict": "false positive",
             "description": f"{s_curuk} kaydı: girdi normalleştiriliyor"},
            {"id": "F-4", "title": "Oturum çerezi HttpOnly değil", "severity": "high", "status": "confirmed",
             "locations": [{"file": "web/oturum.py", "start_line": 40}, "web/ayar.py:3"],
             "description": "password=hunter2 örnek"},
            {"id": "F-5", "title": "Başlık eksik", "severity": "info", "status": "needs_review"},
        ],
    }  # fmt: skip


class GuvenlikAlTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = self.kok.parent / "ev"
        self.ev.mkdir(exist_ok=True)
        yama = mock.patch("pathlib.Path.home", return_value=self.ev)
        yama.start()
        self.addCleanup(yama.stop)
        self.kapi = mock.patch("yolharitasi.islem.plan_kapisi", return_value="")  # son evre: proje planı bitmiş sayılır
        self.kapi.start()
        self.addCleanup(mock.patch.stopall)
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        m = sonmadde.bul(self.harita(), sonmadde.DENETIM)
        assert m is not None
        self.m = m
        self.hedef = self.harita().madde("BE-HAT-1")
        self.cikti = self.kok.parent / "denetim-cikti"
        self.cikti.mkdir(exist_ok=True)

    def kapsam_cevapla(self, cevap: str = "yalnız kayıtlılar") -> None:
        islem.basla(self.ayar, self.m.kod, zorla=True)
        suzgec.cevap(self.ayar, self.m.kod, cevap)

    def acik_yaz(self, baslik: str, ciddiyet: str, belirti: str = "") -> str:
        return str(islem.sorun(self.ayar, self.hedef.id, baslik, "guvenlik", ciddiyet=ciddiyet, belirti=belirti)["sorun"])

    def yaz(self, veri: Any) -> Path:
        p = self.cikti / "findings.json"
        p.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
        return p

    def sorun(self, sid: str) -> Any:
        return self.harita().sorunlar[sid]

    def yeni_sorunlar(self, once: set[str]) -> list[Any]:
        return [s for sid, s in self.harita().sorunlar.items() if sid not in once]

    def test_esleme_yeni_acik_ve_olcum_kaniti_ile_kapanis(self) -> None:
        s1 = self.acik_yaz("SQL birleştirme", "yuksek", "app/db.py:12")
        s2 = self.acik_yaz("Gizli dosya git dışı değil", "orta")
        s3 = self.acik_yaz("Yol geçişi", "dusuk")
        islem.kapat(self.ayar, s2, "düzeltildi")
        self.kapsam_cevapla()
        once = set(self.harita().sorunlar)
        sonuc = guvenlik_al.al(self.ayar, str(self.yaz(ornek(s1, s2, s3))))
        self.assertIn("5 bulgu · eşlenen kayıt 3/3 · doğrulandı 2 · çürütüldü 1 · yeni 1 · gerileme 0 · belirsiz 1", sonuc)
        self.assertEqual((self.sorun(s1).dogrulama, self.sorun(s1).durum), ("dogrulandi", "acik"))
        self.assertEqual(guvenlik.durum(self.sorun(s2)), "dogrulandi")
        self.assertEqual((guvenlik.durum(self.sorun(s3)), self.sorun(s3).dogrulama), ("acik", "curutuldu"))
        yeni = self.yeni_sorunlar(once)
        self.assertEqual(len(yeni), 1)
        y = yeni[0]
        beklenen = ("guvenlik", "yuksek", self.m.id, "Oturum çerezi HttpOnly değil")
        self.assertEqual((y.tur, y.ciddiyet, y.madde, y.baslik), beklenen)
        metin = y.yol.read_text(encoding="utf-8")
        self.assertIn("web/oturum.py:40, web/ayar.py:3", metin)
        self.assertNotIn("hunter2", metin)
        self.assertIn("F-5 [dusuk] Başlık eksik · karar yok/belirsiz: işlenmedi", sonuc)
        self.assertIn(f"{self.m.kod} kapandı · kanıt: ölçüm: findings.json 5 bulgu", sonuc)
        self.assertEqual(self.harita().etkin(self.harita().madde(self.m.id)), "x")
        olaylar = (self.ayar.durum_dizini / "olaylar.jsonl").read_text(encoding="utf-8").splitlines()
        son = [json.loads(s) for s in olaylar if '"guvenlik_al"' in s][-1]
        self.assertEqual((son["yeni"], son["dogrulandi"], son["curutuldu"], son["eksik"]), (1, 2, 1, 0))
        with self.assertRaises(YhHata) as h:
            guvenlik_al.al(self.ayar, str(self.cikti))
        self.assertIn("kapandı", str(h.exception))

    def test_kritik_yeni_acik_maddeyi_durdurur(self) -> None:
        self.kapsam_cevapla("kayıtlı 0 açık + tam denetim")
        veri = [{"title": "Kodda AWS anahtarı", "severity": "critical", "status": "confirmed", "file": "a.py", "line": 1}]
        sonuc = guvenlik_al.al(self.ayar, str(self.yaz(veri)))
        kayit = [s for s in self.harita().sorunlar.values() if s.ciddiyet == "kritik"]
        self.assertEqual(len(kayit), 1)
        self.assertIn(f"{self.m.kod} açık kalır: kritik açık 1 ({kayit[0].id})", sonuc)
        self.assertNotEqual(self.harita().etkin(self.harita().madde(self.m.id)), "x")

    def test_eslenmeyen_kayit_kapatmaz(self) -> None:
        s1 = self.acik_yaz("SQL birleştirme", "yuksek")
        s2 = self.acik_yaz("Zayıf özet", "dusuk")
        self.kapsam_cevapla()
        sonuc = guvenlik_al.al(self.ayar, str(self.yaz([{"title": "x", "status": "confirmed", "prior_id": s1}])))
        self.assertIn(f"eşlenmeyen kayıt 1: {s2}", sonuc)
        self.assertIn(f"{self.m.kod} açık kalır: eşlenmeyen kayıt 1", sonuc)
        self.assertNotEqual(self.harita().etkin(self.harita().madde(self.m.id)), "x")

    def test_gerileme_ve_ayni_baslik_yinelenmez(self) -> None:
        s1 = self.acik_yaz("SQL birleştirme", "yuksek")
        s2 = self.acik_yaz("CSRF belirteci yok", "orta")
        islem.kapat(self.ayar, s1, "düzeltildi")
        self.kapsam_cevapla()
        once = set(self.harita().sorunlar)
        veri = [
            {"title": "SQL birleştirme", "severity": "high", "status": "confirmed", "prior_id": s1},
            {"title": "CSRF belirteci yok", "severity": "medium", "status": "confirmed"},  # kimliksiz, aynı başlık
        ]
        sonuc = guvenlik_al.al(self.ayar, str(self.yaz(veri)))
        self.assertIn(f"{s1} kapanmıştı, açık hâlâ var · yeni", sonuc)
        self.assertEqual(self.sorun(s2).dogrulama, "dogrulandi")
        yeni = self.yeni_sorunlar(once)
        self.assertEqual([y.baslik for y in yeni], ["SQL birleştirme"])
        self.assertIn(f"gerileme: {s1} kapanmıştı", yeni[0].yol.read_text(encoding="utf-8"))

    def test_kayitsiz_curuk_kayit_acmaz_ciddiyetsiz_orta(self) -> None:
        self.kapsam_cevapla("kayıtlı 0 açık + tam denetim")
        once = set(self.harita().sorunlar)
        veri = {"results": [
            {"title": "Yanlış alarm", "status": "false_positive", "prior_id": "S-9999"},
            {"name": "Açık yönlendirme", "status": "confirmed", "path": "web/yon.py"},
            "öğe değil",
        ]}  # fmt: skip
        sonuc = guvenlik_al.al(self.ayar, str(self.yaz(veri)))
        self.assertIn("çürütüldü, kayıtlı değil (kayıt yok: S-9999): kayıt açılmadı", sonuc)
        yeni = self.yeni_sorunlar(once)
        self.assertEqual([(y.baslik, y.ciddiyet) for y in yeni], [("Açık yönlendirme", "orta")])
        self.assertIn("(ciddiyet yoktu: orta)", sonuc)

    def test_varsayilan_yol_paket_ciktisi_ve_cli(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")  # MOT-KOS-60d: istem yalnız kapı açıkken
        skill_yaz(self.ev / ".claude" / "skills")
        s1 = self.acik_yaz("SQL birleştirme", "yuksek")
        self.kapsam_cevapla()
        guvenlik_paket.paket(self.ayar, str(self.cikti))
        self.yaz([{"title": "SQL birleştirme", "status": "refuted", "prior_id": s1}])
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "guvenlik", "al"])
        self.assertEqual(kod, 0)
        self.assertIn("eşlenen kayıt 1/1 · doğrulandı 0 · çürütüldü 1", cikti.getvalue())
        self.assertEqual(self.sorun(s1).dogrulama, "curutuldu")
        self.assertEqual(self.harita().etkin(self.harita().madde(self.m.id)), "x")

    def test_atla_cevapsiz_bozuk_dosya_ve_yanlis_alt(self) -> None:
        with self.assertRaises(YhHata) as h:
            guvenlik_al.al(self.ayar, str(self.cikti))
        self.assertIn("kapsam cevapsız", str(h.exception))
        self.kapsam_cevapla("atla")
        with self.assertRaises(YhHata) as h:
            guvenlik_al.al(self.ayar, str(self.cikti))
        self.assertIn("atladı", str(h.exception))
        (self.cikti / "findings.json").write_text("{bozuk", encoding="utf-8")
        with self.assertRaises(YhHata) as h:
            guvenlik_al.al(self.ayar, str(self.cikti), dugum=self.hedef.id)
        self.assertIn("okunamadı", str(h.exception))
        with self.assertRaises(YhHata):
            guvenlik_al.coz({"findings": "liste değil"})
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata), contextlib.redirect_stdout(io.StringIO()):
            kod = cli.main(["--kok", str(self.kok), "guvenlik", "liste", "fazla"])
        self.assertNotEqual(kod, 0)

    def test_kapi_kapanisi_bekletir_esleme_kalir(self) -> None:
        self.kapi.stop()
        s1 = self.acik_yaz("SQL birleştirme", "yuksek")
        self.kapsam_cevapla()
        sonuc = guvenlik_al.al(self.ayar, str(self.yaz([{"title": "x", "status": "confirmed", "prior_id": s1}])))
        self.assertIn(f"{self.m.kod} kapatılmadı:", sonuc)
        self.assertIn(f'sonra: yh bitti {self.m.kod} --kanit "ölçüm: findings.json 1 bulgu', sonuc)
        self.assertEqual(self.sorun(s1).dogrulama, "dogrulandi")
