"""MOT-KOS-71c: eşzamanlı döngü (F-0052). `[kos] paralel` N > 1 iken sürücü N yuvada aynı anda iş yürütür.

- Seçim ve kayıt ana iş parçacığında, sırayla; yalnız `claude` işçisi yuvasının kendi iş parçacığında koşar.
- Yuva K boşsa `sonraki` yuva-K oturumuyla çağrılır: sahiplik, çakışan (aynı dosya / `paralel:: hayir` / dosyasız) maddeyi
  canlı işlerle aynı anda başlatmaz; uygun iş yoksa biri bitene kadar beklenir.
- İş kendi iş ağacında (`.yh-is/<kod>`) yürür. Biten yuva: iş ağacı commit'lenir, açık dala birleştirilir (is_birlestir),
  madde kaydedilir (kaydet), yuva boşalır, sıradaki iş yuvaya yerleşir.
- Çakışma / kırılan doğrulama: madde yeniden açılır, deneme sayılır, dal korunur; yeniden denemede iş ağacı açılmaz, iş
  ana kökte seri (tek başına) yürür: `seri` kümesi.
- Limit: yeni iş başlamaz, yürüyenler biter, madde `[/]` kalır; bekleme açıksa sıfırlanınca sürer.
Sürücü dışı koşuda (`paralel` = 1) bu modül hiç çağrılmaz."""

from __future__ import annotations

import contextlib
import re
import subprocess
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path

from . import ayar as ayar_modulu
from . import is_agaci, is_birlestir, kos, yuva
from .ayar import Ayar
from .bicim import BITMIS, Madde
from .harita import Harita

Calistir = Callable[[Ayar, str, str, str, int], tuple[int, str]]


@dataclass
class Is:
    yuva: int
    madde: Madde
    model: str
    efor: str
    paket: str
    wt: Path | None
    ayar: Ayar
    hesap: str = ""  # MOT-KOS-72c: işçinin hesap etiketi (boş: tek hesap)


def _g(kok: Path, *argv: str) -> tuple[int, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.returncode, (r.stdout if r.returncode == 0 else r.stderr + r.stdout).strip()


def _dal_var(kok: Path, kod: str) -> bool:
    return _g(kok, "rev-parse", "-q", "--verify", f"refs/heads/{is_agaci.dal(kod)}")[0] == 0


def _agac_hazirla(ayar: Ayar, kod: str, seri: set[str]) -> tuple[Path | None, Ayar]:
    """İşin çalışma yeri: iş ağacı (varsa yeniden kullanılır) ya da seri işte ana kök. Dönüş (iş ağacı | None, ayar)."""
    kok = ayar.kok
    wt = is_agaci.yol(kok, kod)
    if wt.exists() and is_agaci.isaret_oku(wt) is not None:
        is_agaci.isaretle(kok, kod)
        return wt, ayar_modulu.yukle(wt)
    if kod in seri or _dal_var(kok, kod):  # dal önceki bir denemeden kaldı (çakışma): tek başına, ana kökte
        return None, ayar
    try:
        wt = is_agaci.ac(kok, kod)
    except is_agaci.IsAgaciHata:
        return None, ayar
    return wt, ayar_modulu.yukle(wt)


def _agac_commit(wt: Path, kod: str) -> bool:
    """İş ağacındaki işi dala commit'ler. Commit'lenecek bir şey yoksa False."""
    _g(wt, "add", "-A", "--", ".", f":!{is_agaci.ISARET}")
    if _g(wt, "diff", "--cached", "--quiet")[0] == 0:
        return False
    rc, c = _g(wt, "commit", "-q", "-m", f"yh kos iş: {kod}")
    return rc == 0


class Dongu:
    def __init__(
        self,
        ayar: Ayar,
        calistir: Calistir,
        azami: int,
        uyku: Callable[[float], None],
        saat: Callable[[], float],
        bekle: bool,
        oto: bool,
        gece: bool,
        dur_var: Callable[[], bool],
        bildir: Callable[[str, str], object] | None,
    ) -> None:
        self.ayar = ayar
        self.calistir = calistir
        self.azami = azami
        self.uyku = uyku
        self.saat = saat
        self.bekle = bekle
        self.oto = oto
        self.gece = gece
        self.dur_var = dur_var
        self.bildir = bildir
        self.n = yuva.genislik(ayar)
        self.tekrar: dict[str, tuple[str, str]] = {}
        self.seri: set[str] = set()
        self.calisan: dict[Future[tuple[int, str]], Is] = {}
        self.tur = 0
        self.durdur: str | None = None  # dolu ise yeni iş başlamaz; yürüyenler biter
        self.limit: tuple[str, float | None] | None = None

    # -- seçim -------------------------------------------------------------------------------------------------------
    def _yeni(self, k: int) -> str | None:
        """Yuva k için sıradaki iş. Dönüş: iş başladıysa None; yoksa neden (`DUR …`)."""
        from . import islem

        with kos._ortam_gecici("CLAUDE_CODE_SESSION_ID", yuva.oturum_adi(k)):
            p = kos.sonraki(self.ayar, gozetimsiz=True, saat=self.saat, baglam_denetle=False)
        if not p.startswith("PAKET "):
            return p
        kod = p.split(None, 2)[1]
        mm = re.search(r"model: (\w+) · efor: (\w+)", p)
        model, efor = (mm.group(1), mm.group(2)) if mm else ("sonnet", "medium")
        h = Harita.yukle(self.ayar)
        m = next((x for x in h.maddeler.values() if x.kod == kod), None)
        if m is None:
            return f"DUR paket maddesi bulunamadı: {kod}"
        with yuva._KILIT:  # `sonraki` tek-madde bölümünü yazdı: paralelde madde yuvada durur
            v = kos.canli_oku(self.ayar)
            if v.pop("madde", None) is not None:
                kos._canli_kaydet(self.ayar, v, self.saat())
        if m.kod in self.seri and self.calisan:  # seri iş yalnız tek başına: başlamamış say, biri bitene kadar bekle
            islem._kutu(self.ayar, m.id, " ")
            return "BEKLE seri iş tek başına yürür"
        model, efor = self.tekrar.get(m.id, (model, efor))
        wt, ayar_is = _agac_hazirla(self.ayar, m.kod, self.seri)
        yuva.ac(self.ayar, k, m, model, efor, "sürücü" if wt is None else "iş ağacı", self.saat)
        hd = yuva.hesap_ata(self.ayar, k, self.saat())
        is_ = Is(k, m, model, efor, p, wt, ayar_is, kos._etiket(hd.name) if hd else "")
        f = self.havuz.submit(self._isci, is_)
        self.calisan[f] = is_
        self.tur += 1
        return None

    def _isci(self, is_: Is) -> tuple[int, str]:
        try:
            return self.calistir(is_.ayar, f"[ctx:atla]\n{is_.paket}\n\n{kos.SOZLESME}", is_.model, is_.efor, is_.yuva)
        except Exception as e:  # noqa: BLE001 - işçi çökmesi koşuyu düşürmemeli
            return 1, f"işçi hatası: {e}"

    # -- kayıt -------------------------------------------------------------------------------------------------------
    def _bitir(self, f: Future[tuple[int, str]]) -> None:
        """Biten yuva: limit / duraklat denetimi, iş ağacı commit + birleştirme, kayıt, yuva boşalır."""
        from . import duraklat, olay

        is_ = self.calisan.pop(f)
        ayar, m = self.ayar, is_.madde
        rc, cikti = f.result()
        kos.limit_yaz(ayar, kos.limit_ayikla(cikti), self.saat(), is_.hesap)
        dolu = kos.limit_doldu(ayar, self.saat(), is_.hesap)
        if rc != 0 and (dolu or kos.LIMIT_DESENI.search(cikti)):
            olay.yaz(
                ayar.durum_dizini, "kos_limit", id=m.id, limit=dolu[0] if dolu else None,
                sifirlanma=dolu[1] if dolu else None, ozet=kos._ozet(cikti)[:300] or None,
            )
            yuva.kapat(ayar, is_.yuva, self.saat)  # madde `[/]`, iş ağacı yerinde kalır
            kime = yuva.baska_hesap_var(ayar, is_.hesap, self.saat()) if dolu and is_.hesap else None
            if kime:  # MOT-KOS-72c: öbür hesap boşta: bekleme yok, madde `[/]` kalır, yuva yeniden dolarken o hesaba geçer
                olay.yaz(ayar.durum_dizini, "kos_hesap_gecis", kimden=is_.hesap, kime=kime, limit=dolu[0] if dolu else None,
                         yuva=is_.yuva)
                kos._devir_karti(ayar)
            elif dolu and dolu[1] and self.bekle:
                self.limit = dolu
            else:
                self.durdur = kos.limit_dur_metni(ayar, dolu) + f" · {m.kod} madde [/] kalır" if dolu else (
                    kos._dur(f"limit: {m.kod} oturumu limite takıldı, madde [/] kalır (sonra yh kos sur)")
                )
            return
        if duraklat.duraklatildi_mi(ayar, m.id):
            yuva.kapat(ayar, is_.yuva, self.saat)
            olay.yaz(ayar.durum_dizini, "kos_duraklat", id=m.id, madde=m.kod)
            self.durdur = kos._dur(f"duraklatıldı: {m.kod} (madde [/] kalır; yh devam {m.kod})")
            return
        k = self._kaydet(is_, rc, cikti)
        yuva.kapat(ayar, is_.yuva, self.saat)
        olay.yaz(ayar.durum_dizini, "kos_sur_tur", id=m.id, sonuc=k.split(None, 1)[0], yuva=is_.yuva)
        kos.gorunum_yenile(ayar)
        kos._kuyruk_uygula(ayar)
        kos._istek_uygula(ayar)
        kos._cozulen_sorunlari_kapat(ayar)
        if tm := re.search(r"model: (\w+) · efor: (\w+)", k):
            self.tekrar[m.id] = (tm.group(1), tm.group(2))
        if k.startswith("DUR"):
            if Harita.yukle(ayar).madde(m.id).kutu == "?":
                kos._bildir(ayar, self.bildir, "yh: soru açıldı", f"{m.kod}: {k[:150]}")
                return
            self.durdur = k

    def _kaydet(self, is_: Is, rc: int, cikti: str) -> str:
        from . import islem, koruma, olay

        ayar, m = self.ayar, is_.madde
        kapandi = Harita.yukle(ayar).etkin(Harita.yukle(ayar).madde(m.id)) in BITMIS
        if is_.wt is not None and kapandi:
            _agac_commit(is_.wt, m.kod)
            r = is_birlestir.birlestir(ayar, m.kod)
            olay.yaz(ayar.durum_dizini, "kos_birlestir", id=m.id, durum=r["durum"], yuva=is_.yuva)
            if r["durum"] in ("cakisma", "kirildi", "hata"):
                self.seri.add(m.kod)
                islem._kutu(ayar, m.id, " ")  # iş ana dala girmedi: madde bitmiş sayılmaz; deneme olarak kaydedilir
                kapandi = False
        elif is_.wt is not None:
            _agac_commit(is_.wt, m.kod)  # yarım iş dalda saklanır; iş ağacı sonraki denemede yeniden kullanılır
        elif kapandi and m.kod in self.seri:
            self.seri.discard(m.kod)  # tek başına yürüdü ve kapandı
            if _dal_var(ayar.kok, m.kod):
                is_agaci.kapat(ayar.kok, m.kod)
        degisen = (
            kos.commit_yollari(ayar, m.id, kos.madde_degisenleri(ayar, m.id), sil=True) if self.oto else []
        )
        ozet = kos._ozet(cikti) if rc == 0 else f"claude çıkış {rc}: {kos._ozet(cikti)}"
        k = kos.kaydet(ayar, m.id, ozet, kos.kullanim_ayikla(cikti, ayrinti=True))
        if self.oto and k.startswith("TAMAM"):
            yollar = sorted(set(degisen) | set(koruma.kasa_yollari(ayar, koruma.degisenler(ayar))))
            kos.madde_commit(ayar, Harita.yukle(ayar).madde(m.id), yollar, "yh gece" if self.gece else "yh kos")
        return k

    # -- döngü -------------------------------------------------------------------------------------------------------
    def calis(self) -> str:
        sonuc = kos._dur("azami tur doldu")
        with ThreadPoolExecutor(max_workers=self.n, thread_name_prefix="yuva") as havuz:
            self.havuz = havuz
            while True:
                son: str | None = None
                if self.durdur is None and self.limit is None and self.dur_var():
                    self.durdur = kos._dur("dur isteği (kişi döndü)")
                bos = [k for k in range(1, self.n + 1) if k not in {i.yuva for i in self.calisan.values()}]
                for k in bos:
                    if self.durdur or self.limit or self.tur >= self.azami:
                        break
                    son = self._yeni(k)
                    if son is not None:
                        break
                if self.calisan:
                    bitenler, _ = wait(list(self.calisan), return_when=FIRST_COMPLETED)
                    for f in bitenler:
                        self._bitir(f)
                    continue
                # yürüyen yok
                if self.limit is not None:
                    kos._limit_bekle(self.ayar, self.limit, self.uyku, self.saat)
                    self.limit = None
                    continue
                if self.durdur:
                    return self.durdur
                if self.tur >= self.azami:
                    return sonuc
                if son is not None and son.startswith("BEKLE"):
                    continue
                if son is not None and son.startswith("DUR limit") and self.bekle:
                    d = kos.limit_doldu(self.ayar, self.saat())
                    if d and d[1]:
                        kos._limit_bekle(self.ayar, d, self.uyku, self.saat)
                        continue
                return son or sonuc


def surdur(
    ayar: Ayar,
    calistir: Calistir,
    azami: int,
    uyku: Callable[[float], None],
    saat: Callable[[], float],
    bekle: bool,
    oto: bool,
    gece: bool,
    dur_var: Callable[[], bool],
    bildir: Callable[[str, str], object] | None = None,
) -> str:
    """Eşzamanlı döngü; dönüş `DUR <neden>` (sürücüyle aynı sözleşme)."""
    d = Dongu(ayar, calistir, azami, uyku, saat, bekle, oto, gece, dur_var, bildir)
    with kos._ortam_gecici("YH_KOS_SURUCU", "1"), contextlib.suppress(KeyboardInterrupt):
        return d.calis()
    return kos._dur("kesildi")

