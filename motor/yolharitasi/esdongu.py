"""MOT-KOS-71c: eşzamanlı döngü (F-0052). `[kos] paralel` N > 1 iken sürücü N yuvada aynı anda iş yürütür.

- Seçim ve kayıt ana iş parçacığında, sırayla; yalnız `claude` işçisi yuvasının kendi iş parçacığında koşar.
- Yuva K boşsa `sonraki` yuva-K oturumuyla çağrılır: sahiplik, çakışan (aynı dosya / `paralel:: hayir` / dosyasız) maddeyi
  canlı işlerle aynı anda başlatmaz; uygun iş yoksa biri bitene kadar beklenir.
- İş kendi iş ağacında (`.yh-is/<kod>`) yürür. Biten yuva: iş ağacı commit'lenir, açık dala birleştirilir (is_birlestir),
  madde kaydedilir (kaydet), yuva boşalır, sıradaki iş yuvaya yerleşir.
- Çakışma / kırılan doğrulama: madde yeniden açılır, deneme sayılır, dal korunur; yeniden denemede iş ağacı açılmaz, iş
  ana kökte seri (tek başına) yürür: `seri` kümesi.
- Canlı çakışma (MOT-KOS-93a, `denetci`): yuva commit'lediğinde dal farkı yürüyen öteki yuvaların gerçek dosyalarıyla
  kıyaslanır; kesişen öteki iş bitince birleştirilmez, seriye döner.
- Limit: yeni iş başlamaz, yürüyenler biter, madde `[/]` kalır; bekleme açıksa sıfırlanınca sürer.
- Sağlık turu (MOT-KOS-96, `denetci.saglik_turu`): koşu başında ve her `[kos] saglik_sn` (varsayılan 300; 0 kapalı)
  saniyede bir; ölü işçi / süresi aşan yuva / kilit artığı / bayat ağaç ve dal temizlenir. Yürüyen işler korunur.
Sürücü dışı koşuda (`paralel` = 1) bu modül hiç çağrılmaz."""

from __future__ import annotations

import contextlib
import re
import subprocess
import time
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import ayar as ayar_modulu
from . import is_agaci, is_birlestir, kos, paralel_sinama, yuva
from .ayar import Ayar
from .bicim import BITMIS, Madde
from .harita import Harita

Calistir = Callable[[Ayar, str, str, str, int], tuple[int, str]]
Saglik = Callable[[Ayar, set[str]], object]
SAGLIK_SN = 300.0
# bekleyişte motor kodu değişti: döngü çıkar, bekçi (`kos._BEKCI_YENIDEN`) sürücüyü yeni kodla diriltir
MOTOR_DEGISTI = "motor kodu değişti: sürücü yeni süreçte yeniden başlıyor"


def _saglik_araligi(ayar: Ayar) -> float:
    """MOT-KOS-96: sağlık turları arası saniye (`[kos] saglik_sn`); 0 ya da eksi: tur kapalı."""
    try:
        return float(ayar.ham.get("kos", {}).get("saglik_sn", SAGLIK_SN))
    except (AttributeError, TypeError, ValueError):
        return SAGLIK_SN


def _saglik(a: Ayar, canli: set[str]) -> object:
    from . import denetci

    return denetci.saglik_turu(a, canli)


def _bosalt(ayar: Ayar, kimlik: str) -> None:
    """Maddeyi başlamamış say (kutu ' '). Kilit altında (MOT-KOS-86): işçinin `yh bitti` yazısıyla yarışan kilitsiz
    oku-yaz eski notu geri yazar, öteki yuvanın kutusu [/] kalır ('başka oturumda sürüyor')."""
    from . import islem, olay

    with olay.Kilit(ayar.durum_dizini):
        islem._kutu(ayar, kimlik, " ")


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
    oturum: str = ""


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
        if not paralel_sinama.hazirla(ayar, wt, kod, yeni=False)[0]:  # MOT-KOS-78a: önceki hazırlık tutmadıysa yine dener
            seri.add(kod)
            return None, ayar
        is_agaci.isaretle(kok, kod)
        return wt, ayar_modulu.yukle(wt)
    if kod in seri or _dal_var(kok, kod):  # dal önceki bir denemeden kaldı (çakışma): tek başına, ana kökte
        return None, ayar
    try:
        wt = is_agaci.ac(kok, kod)
    except is_agaci.IsAgaciHata as e:
        # 2026-12-11: eskiden sessizdi ve iş seriye alınmadan ana kökte, öbür yuva sürerken yürüyordu
        from . import olay

        seri.add(kod)  # ağaç yok: iş ana kökte tek başına yürür (sürücü başkası çalışırken başlatmaz)
        olay.yaz(ayar.durum_dizini, "agac_ac_hata", id=kod, neden=str(e)[:300])
        return None, ayar
    ok, _ = paralel_sinama.hazirla(ayar, wt, kod)  # MOT-KOS-78a: git dışı bağımlılık iş ağacında yok
    if not ok:
        seri.add(kod)  # ağaç kullanılmaz: iş ana kökte tek başına yürür (sürücü başkası çalışırken başlatmaz)
        is_agaci.kapat(kok, kod)  # temizse kalkar; hazırlık git'e görünen dosya bıraktıysa yerinde kalır (bayat temizlik)
        return None, ayar
    return wt, ayar_modulu.yukle(wt)


def _eski_dal_sil(kok: Path, kod: str) -> None:
    """MOT-KOS-84: iş ana kökte seri yeniden yapılıp kapandı; çakışan eski denemenin dalı artık eskidir. Ağaç varsa
    kalkar (dal korunarak), dal zorla silinir: tabandan ileri commit'i olsa da işin geçerli hâli ana daldadır."""
    is_agaci.kapat(kok, kod, dal_koru=True)
    if _dal_var(kok, kod) and not is_agaci.yol(kok, kod).exists():
        _g(kok, "branch", "-q", "-D", is_agaci.dal(kod))


BIRLESIM_DENEME = 5
BIRLESIM_ARA = 0.2  # sn; bekleme her denemede bu kadar uzar


def _birlestir(ayar: Ayar, kod: str) -> dict[str, Any]:
    """MOT-KOS-134: `git merge` başlamadan önce kirli izlenen dosyaların kopyasını alır (`stash create`). Öbür yuvanın işçisi
    o an harita notunu yazıyorsa git yarım dosya okur (`short read while indexing … stash failed`) ve birleşim hiç başlamaz.
    `hata` durumunda ağaç ve dal yerindedir: kısa arayla yeniden denenir, biten iş boşa seriye dönmez."""
    for i in range(1, BIRLESIM_DENEME):
        r = is_birlestir.birlestir(ayar, kod)
        if r["durum"] != "hata":
            return r
        time.sleep(BIRLESIM_ARA * i)
    return is_birlestir.birlestir(ayar, kod)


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
        dosya_ajani: Callable[[Ayar], object] | None = None,
        saglik: Saglik | None = None,
        tazele: Callable[[Ayar], object] | None = None,
        surekli: bool = False,
    ) -> None:
        self.ayar = ayar
        self.tazele = tazele  # MOT-KOS-128b: seçimden sonra eski yh kurulumu tazelenir (yalnız CLI sürücüsü verir)
        self.surekli = surekli  # MOT-KOS-128a: gece kipi kişi durdurana kadar sürer (CLI sürücüsü açar)
        self.bosta_neden: str | None = None  # MOT-KOS-128a: boşta bekleyişin son nedeni
        self.saglik = saglik
        self.saglik_aralik = _saglik_araligi(ayar)
        self.saglik_son: float | None = None
        self.dosya_ajani = dosya_ajani
        self.calistir = calistir
        self.azami = azami
        self.uyku = uyku
        self.saat = saat
        self.bekle = bekle
        self.ekip_beklenen = 0.0  # öbür makineyi bekleme toplamı (kos.EKIP_BEKLE_AZAMI_SN tavanı)
        self.oto = oto
        self.gece = gece
        self.dur_var = dur_var
        self.bildir = bildir
        self.n = yuva.genislik(ayar)
        self.tekrar: dict[str, tuple[str, str]] = {}
        self.seri: set[str] = set()
        self.cakisan: dict[str, tuple[str, list[str]]] = {}  # MOT-KOS-93a: madde id → (önce commit'leyen kod, ortak yollar)
        self.calisan: dict[Future[tuple[int, str]], Is] = {}
        self.tur = 0
        self.durdur: str | None = None  # dolu ise yeni iş başlamaz; yürüyenler biter
        self.limit: tuple[str, float | None] | None = None
        self.ilk_iz = kos.kod_izi()  # bekleyişte motor değişirse sürücü yeni süreçte yeniden başlar (bekçi diriltir)

    def _motor_degisti(self) -> bool:
        return kos.kod_izi() != self.ilk_iz

    # -- seçim -------------------------------------------------------------------------------------------------------
    def _yeni(self, k: int) -> str | None:
        """Yuva k için sıradaki iş. Dönüş: iş başladıysa None; yoksa neden (`DUR …`)."""

        from .hata import YhHata

        oturum = yuva.oturum_adi(k, "")
        try:
            with kos._ortam_gecici("CLAUDE_CODE_SESSION_ID", oturum):
                p = kos.sonraki(self.ayar, gozetimsiz=True, saat=self.saat, baglam_denetle=False)
        except YhHata as e:
            # MOT-KOS-81: seçim ile `basla` arasında yuva sayısı değişirse (hız / limit tavanı, `sahiplik.paralel_acik`)
            # seçilen iş kilit altında reddedilir. Hata koşuyu düşürmemeli: yürüyen işlerin kaydı (`_bitir`) hiç yapılmaz,
            # kapanışları ve iş ağaçları birleşmeden kalırdı. Yürüyen varsa bekle (biri bitince yeniden seçilir).
            if self.calisan:
                return f"BEKLE {e}"[:300]
            return kos._dur(f"başlatılamadı: {e}"[:300])
        if not p.startswith("PAKET "):
            return p
        if self.bosta_neden is not None:
            self.bosta_neden = None
            kos.bekleyis_bitti(self.ayar)
        if self.tazele is not None:
            kos.tazele_cagir(self.ayar, self.tazele)  # önceki commit ve ekip çekişi kurulumu eskitmiş olabilir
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
            _bosalt(self.ayar, m.id)
            return "BEKLE seri iş tek başına yürür"
        if neden := self._birlesmeyen_cakisma(m):  # MOT-KOS-80: kapanmış ama birleşmemiş işle çakışan başlamaz
            _bosalt(self.ayar, m.id)
            return f"BEKLE {neden}"
        model, efor = self.tekrar.get(m.id, (model, efor))
        wt, ayar_is = _agac_hazirla(self.ayar, m.kod, self.seri)
        if wt is None and m.kod in self.seri and self.calisan:  # MOT-KOS-78a: hazırlık tutmadı, seriye düştü
            _bosalt(self.ayar, m.id)
            return "BEKLE seri iş tek başına yürür"
        yer = "sürücü" if wt is None else "iş ağacı"
        yuva.ac(self.ayar, k, m, model, efor, yer, self.saat, makine="")
        hd = yuva.hesap_ata(self.ayar, k, self.saat())
        is_ = Is(k, m, model, efor, p, wt, ayar_is, kos._etiket(hd.name) if hd else "", oturum=oturum)
        f = self.havuz.submit(self._isci, is_)
        self.calisan[f] = is_
        self.tur += 1
        return None

    def _birlesmeyen_cakisma(self, m: Madde) -> str | None:
        """MOT-KOS-80: yuvası dolu her işle çakışma nedeni (yoksa None). Sahiplik yalnız `[/]` maddeyi görür; işçi `yh bitti`
        dedi ama sürücü onu henüz kaydedip birleştirmediyse madde kapalıdır, değişikliği açık dalda yoktur. Aynı dosyalı iş o
        an başlarsa iş ağacı eski tabandan açılır, birleşim çakışır, deneme boşa gider (yükte ikinci yuva geç dolunca)."""
        from . import sahiplik

        if not self.calisan:
            return None
        h = Harita.yukle(self.ayar)
        ortak, tahmin = sahiplik.ortak_dosyalar(self.ayar), sahiplik._tahmin(self.ayar)
        for is_ in self.calisan.values():
            x = h.maddeler.get(is_.madde.id, is_.madde)
            if x.id != m.id and (neden := sahiplik.cakisma(m, x, ortak, True, tahmin)):
                return f"{m.kod}: {x.kod} ile {neden}, o iş birleşmeyi bekliyor"
        return None

    def _isci(self, is_: Is) -> tuple[int, str]:
        istem = f"[ctx:atla]\n{is_.paket}\n\n{kos.SOZLESME}"
        try:
            return self.calistir(is_.ayar, istem, is_.model, is_.efor, is_.yuva)
        except Exception as e:  # noqa: BLE001 - işçi çökmesi koşuyu düşürmemeli
            return 1, f"işçi hatası: {e}"

    # -- kayıt -------------------------------------------------------------------------------------------------------
    def _bitir(self, f: Future[tuple[int, str]]) -> None:
        """Biten yuva: limit / duraklat denetimi, iş ağacı commit + birleştirme, kayıt, yuva boşalır."""
        from . import duraklat, olay

        is_ = self.calisan.pop(f)
        ayar, m = self.ayar, is_.madde
        rc, cikti = f.result()
        from . import yedek_motor

        kos.limit_yaz(ayar, kos.limit_ayikla(cikti), self.saat(), is_.hesap)
        dolu = kos.limit_doldu(ayar, self.saat(), is_.hesap)
        _motor_ayari = str(ayar.ham.get("kos", {}).get("motor", "oto")).strip().lower() or "oto"
        _claude_calisti = (not yedek_motor.yedekte_mi(ayar, m.id)) and _motor_ayari in ("claude", "oto")
        _limit_hatasi = bool(kos.LIMIT_DESENI.search(cikti))
        _yk = yedek_motor.karar(ayar, m, self.saat(), baslat=False)
        _yedek_acik = bool(_yk and _yk.yedek)
        _claude_limit = _claude_calisti and (dolu or _limit_hatasi)
        if rc != 0 and (_claude_limit or (not _claude_calisti and _limit_hatasi and not _yedek_acik)):
            olay.yaz(
                ayar.durum_dizini, "kos_limit", id=m.id, limit=dolu[0] if dolu else None,
                sifirlanma=dolu[1] if dolu else None, ozet=kos._ozet(cikti)[:300] or None,
            )
            yuva.kapat(ayar, is_.yuva, self.saat)  # madde `[/]`, iş ağacı yerinde kalır
            kos._sahiplik_birak(ayar, m.id)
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
            if self.surekli and kos.engelde_surer(ayar, m.id, k):
                kos._bildir(ayar, self.bildir, "yh: madde engellendi", f"{m.kod}: {k[:150]}")
                return  # MOT-KOS-128d: sorunla kapanan madde [!] kalır, sürekli koşu sürer
            self.durdur = k

    def _kaydet(self, is_: Is, rc: int, cikti: str) -> str:
        from . import koruma, olay

        ayar, m = self.ayar, is_.madde
        kapandi = Harita.yukle(ayar).etkin(Harita.yukle(ayar).madde(m.id)) in BITMIS
        sinir_notu = ""
        cakisan = self.cakisan.pop(m.id, None)
        if is_.wt is not None and kapandi and cakisan:  # MOT-KOS-93a: önce commit'leyen yuva aynı dosyaya yazdı
            _agac_commit(is_.wt, m.kod)
            sinir_notu = self._canli_seri(is_, cakisan)
            _bosalt(ayar, m.id)
            kapandi = False
        elif is_.wt is not None and kapandi:
            _agac_commit(is_.wt, m.kod)
            self._canli_denetle(is_)
            if ihlal := self._sinir(m):  # MOT-KOS-78c: başka yuvanın dosyasına yazdı: birleştirilmez
                sinir_notu = "yazma sınırı: " + ", ".join(f"{y} ({s})" for y, s in ihlal[:5]) + "; birleştirilmedi"
                self.seri.add(m.kod)
                _bosalt(ayar, m.id)
                kapandi = False
            else:
                r = _birlestir(ayar, m.kod)
                olay.yaz(
                    ayar.durum_dizini, "kos_birlestir", id=m.id, durum=r["durum"], yuva=is_.yuva,
                    **({"neden": r.get("neden")} if r["durum"] == "hata" else {}),
                )
                if r["durum"] in ("cakisma", "kirildi", "hata"):
                    self.seri.add(m.kod)
                    _bosalt(ayar, m.id)  # iş ana dala girmedi: madde bitmiş sayılmaz; deneme olarak kaydedilir
                    kapandi = False
        elif is_.wt is not None:
            _agac_commit(is_.wt, m.kod)  # yarım iş dalda saklanır; iş ağacı sonraki denemede yeniden kullanılır
            if cakisan:  # MOT-KOS-93a: ağaç kalkar (dal korunur), sonraki deneme ana kökte seri
                sinir_notu = self._canli_seri(is_, cakisan)
            else:
                self._canli_denetle(is_)
        elif kapandi and (m.kod in self.seri or _dal_var(ayar.kok, m.kod)):
            self.seri.discard(m.kod)  # tek başına yürüdü ve kapandı
            _eski_dal_sil(ayar.kok, m.kod)
        agacta = is_.wt is not None
        degisen = kos.commit_yollari(ayar, m.id, kos.madde_degisenleri(ayar, m.id)) if self.oto else []
        if agacta and not kos.yazi_kaydi(ayar, m.id):  # MOT-PRJ-14: iş dalda; ana kökteki fark başkasının
            degisen = []
        ozet = kos._ozet(cikti) if rc == 0 else f"claude çıkış {rc}: {kos._ozet(cikti)}"
        if sinir_notu:
            ozet = f"{sinir_notu} · {ozet}"
        k = kos.kaydet(ayar, m.id, ozet, kos.kullanim_ayikla(cikti, ayrinti=True), agacta=agacta)
        if self.oto and k.startswith("TAMAM"):
            yollar = sorted(set(degisen) | set(koruma.kasa_yollari(ayar, koruma.degisenler(ayar))))
            kos.madde_commit(ayar, Harita.yukle(ayar).madde(m.id), yollar, "yh gece" if self.gece else "yh kos")
        return k

    def _canli_denetle(self, is_: Is) -> None:
        """MOT-KOS-93a: yuva commit'ledi; dal farkı yürüyen öteki yuvaların iş ağacında dokunduğu dosyalarla kesişirse o
        öteki iş (sonraki iş) işaretlenir: bitince birleştirilmez, madde seriye döner. Denetim hatası koşuyu düşürmez."""
        from . import denetci, olay

        digerleri = [
            (i.madde.kod, i.wt) for i in self.calisan.values()
            if i.wt is not None and i.madde.id != is_.madde.id and i.madde.id not in self.cakisan
        ]
        if not digerleri:
            return
        try:
            bulgu = denetci.canli_cakisma(self.ayar, is_.madde.kod, digerleri)
        except OSError:
            return
        for i in list(self.calisan.values()):
            if (yollar := bulgu.get(i.madde.kod)) is None:
                continue
            self.cakisan[i.madde.id] = (is_.madde.kod, yollar)
            self.seri.add(i.madde.kod)
            olay.yaz(
                self.ayar.durum_dizini, "canli_cakisma", id=i.madde.id, madde=i.madde.kod, kaynak=is_.madde.kod,
                dosyalar=yollar[:20], yuva=i.yuva,
            )

    def _canli_seri(self, is_: Is, cakisan: tuple[str, list[str]]) -> str:
        """MOT-KOS-93a: işaretli iş bitti: dala commit'li işi birleştirilmez; iş ağacı kalkar (dal korunur), ara kayıt
        yazılır, sonraki deneme ana kökte tek başına (seri). Dönüş: kayıt özetine eklenecek not."""
        from . import ara, olay

        ayar, m = self.ayar, is_.madde
        kaynak, yollar = cakisan
        dal = is_agaci.dal(m.kod)
        self.seri.add(m.kod)
        ara.ekle(
            ayar, m.id, m.kod,
            f"canlı çakışma: {', '.join(yollar[:3])} önce commit'leyen {kaynak} işiyle ortak; dal {dal} korundu",
            sirada=f"tek başına (seri): dal {dal} işini ana dala al ya da yeniden yap",
        )
        is_agaci.kapat(ayar.kok, m.kod, dal_koru=True)
        olay.yaz(ayar.durum_dizini, "canli_cakisma_seri", id=m.id, kaynak=kaynak, dosyalar=yollar[:20], yuva=is_.yuva)
        return f"canlı çakışma: {', '.join(yollar[:5])} ({kaynak}); birleştirilmedi"

    def _sinir(self, m: Madde) -> list[tuple[str, str]]:
        """MOT-KOS-78c: dalın gerçek farkı; ihlal varsa iş ağacı kapanır (dal korunur), ara kayıt yazılır."""
        from . import ara, olay, paralel_plan, paralel_sinir

        ayar = self.ayar
        fark = paralel_sinir.dal_farki(ayar.kok, m.kod)
        if fark is None:  # MOT-BAS-116: dal farkı okunamadı: denetim körse birleşim yok (sessiz geçiş = sınır kapalı)
            olay.yaz(ayar.durum_dizini, "yazma_denetlenemedi", id=m.id)
            ara.ekle(
                ayar, m.id, m.kod, f"yazma sınırı denetlenemedi: dal {is_agaci.dal(m.kod)} farkı okunamadı",
                sirada="tek başına (seri) yeniden yap",
            )
            is_agaci.kapat(ayar.kok, m.kod)
            return [("dal farkı okunamadı", "denetim")]
        if not fark:
            return []
        h = Harita.yukle(ayar)
        mm = h.maddeler.get(m.id, m)
        digerleri = [h.maddeler.get(i.madde.id, i.madde) for i in self.calisan.values()]
        genis, ihlal = paralel_sinir.denetle(ayar, mm, fark, digerleri, paralel_plan._tahmin(ayar))
        if genis:
            olay.yaz(ayar.durum_dizini, "yazma_genisledi", id=m.id, dosyalar=genis[:20])
        if ihlal:
            sahip = sorted({s for _, s in ihlal})
            olay.yaz(ayar.durum_dizini, "yazma_cakisma", id=m.id, dosyalar=[y for y, _ in ihlal][:20], sahipler=sahip)
            dal = is_agaci.dal(m.kod)
            yollar = ", ".join(y for y, _ in ihlal[:3])
            ara.ekle(
                ayar, m.id, m.kod,
                f"yazma sınırı: {yollar} çalışan {', '.join(sahip)} işinin dosyası; dal {dal} korundu",
                sirada=f"tek başına (seri): dal {dal} işini ana dala al ya da yeniden yap",
            )
            is_agaci.kapat(ayar.kok, m.kod)  # dalda commit var: dal kalır, ağaç kalkar; sonraki deneme ana kökte seri
        return ihlal

    # -- sağlık ------------------------------------------------------------------------------------------------------
    def _aralik(self) -> float:
        """Geçerli sağlık aralığı. Kapalı tur (<= 0) kapalı kalır."""
        return self.saglik_aralik

    def _saglik_turu(self) -> None:
        """MOT-KOS-96: aralık dolduysa sağlık turu. Yürüyen işlerin kodları korunur (yuvaları dokunulmaz; süresi aşmışsa
        yalnız işçisi durur, future biter, `_bitir` kaydeder). Tur hatası koşuyu düşürmez."""
        from . import olay

        if self.saglik is None or self.saglik_aralik <= 0:
            return
        simdi = self.saat()
        if self.saglik_son is not None and simdi - self.saglik_son < self._aralik():
            return
        self.saglik_son = simdi
        try:
            self.saglik(self.ayar, {i.madde.kod for i in self.calisan.values()})
        except Exception as e:  # noqa: BLE001
            with contextlib.suppress(OSError):
                olay.yaz(self.ayar.durum_dizini, "saglik_hata", hata=str(e)[:200])

    def _bekleme(self) -> float | None:
        """Yürüyen işler beklenirken uyanma süresi: tur açıksa sıradaki tura kalan (tur iş sürerken de koşsun)."""
        if self.saglik is None or self.saglik_aralik <= 0:
            return None
        aralik = self._aralik()
        if self.saglik_son is None:
            return aralik
        return min(aralik, max(0.01, self.saglik_son + aralik - self.saat()))

    # -- döngü -------------------------------------------------------------------------------------------------------
    def calis(self) -> str:
        from . import olay

        sonuc = kos._dur("azami tur doldu")
        if self.dosya_ajani is not None:  # MOT-KOS-76b: dosyasız hazır işlere ucuz ajan; seçim tahmini kullanır
            with contextlib.suppress(Exception):  # tahmin turu koşuyu durdurmaz
                self.dosya_ajani(self.ayar)
        # MOT-KOS-75b: havuz en geniş hıza göre; yuva sayısı her dolumda yeniden okunur (`yh kos hiz` koşu sürerken)
        havuz_n = max(self.n, yuva.HIZ_AZAMI, yuva._tavan(self.ayar))
        with ThreadPoolExecutor(max_workers=havuz_n, thread_name_prefix="yuva") as havuz:
            self.havuz = havuz
            while True:
                son: str | None = None
                self._saglik_turu()  # MOT-KOS-96: başta ve her birkaç dakikada (yuvalar dolmadan önce)
                if self.durdur is None and self.dur_var():
                    self.durdur = kos._dur("dur isteği (kişi döndü)")
                # MOT-KOS-75c: oto kipte tavan limite duyarlı; değişince olay (sıfırlanınca geri gelir)
                yeni_n, neden = yuva.genislik_neden(self.ayar)
                yeni_n = min(havuz_n, yeni_n)
                if yeni_n != self.n:
                    olay.yaz(self.ayar.durum_dizini, "kos_tavan", eski=self.n, yeni=yeni_n, neden=neden[:200])
                self.n = yeni_n
                bos = [k for k in range(1, self.n + 1) if k not in {i.yuva for i in self.calisan.values()}]
                for k in bos:
                    if self.durdur or self.limit or self.tur >= self.azami:
                        break
                    son = self._yeni(k)
                    if son is not None:
                        break
                # MOT-KOS-77a: kaç ajan çalışıyor ve neden; boş yuva kaldıysa sürücünün nedeni
                with contextlib.suppress(OSError):
                    yuva.ozet_yaz(self.ayar, self.n, neden, len(self.calisan), son or "", self.saat)
                if self.calisan:
                    bitenler, _ = wait(list(self.calisan), timeout=self._bekleme(), return_when=FIRST_COMPLETED)
                    for f in bitenler:
                        self._bitir(f)
                    continue
                # yürüyen yok
                if self.durdur:
                    return self.durdur
                if self.limit is not None:
                    kos._limit_bekle(self.ayar, self.limit, self.uyku, self.saat)
                    self.limit = None
                    continue
                if self.tur >= self.azami:
                    return sonuc
                if son is not None and son.startswith("BEKLE"):
                    continue
                if son is not None and son.startswith("DUR limit") and self.bekle:
                    from . import yedek_motor

                    d = yedek_motor.bekleme_limiti(self.ayar, self.saat())
                    if d and d[1]:
                        kos._limit_bekle(self.ayar, d, self.uyku, self.saat)
                        continue
                def _bekle_dur() -> bool:
                    return self._motor_degisti() or self.dur_var()

                bekle_uyku = (
                    kos.uyanik_uyku(self.ayar, self.uyku, dur=_bekle_dur)
                    if self.uyku is time.sleep
                    else self.uyku
                )
                # öbür makine zinciri tutuyorsa gece koşusu çıkmaz, bekleyip yeniden seçer (en çok 12 saat)
                if (
                    son is not None
                    and son.startswith("DUR")
                    and self.bekle
                    and self.ekip_beklenen < kos.EKIP_BEKLE_AZAMI_SN
                    and kos.ekip_bekler_mi(self.ayar, son)
                ):
                    kos.ekip_bekle(self.ayar, son, bekle_uyku, dur=_bekle_dur)
                    self.ekip_beklenen += kos.EKIP_BEKLE_SN
                    if self._motor_degisti():
                        return MOTOR_DEGISTI
                    continue
                # MOT-KOS-128a: gece kipi kişi durdurana kadar sürer; soru / sorgu / hazır iş yokken bekleyip yeniden seçer
                if son is not None and self.bekle and self.surekli and kos.bosta_bekler_mi(son):
                    self.bosta_neden = kos.bosta_bekle(
                        self.ayar, son, bekle_uyku, self.bosta_neden, dur=_bekle_dur
                    )
                    if self._motor_degisti():
                        return MOTOR_DEGISTI
                    if self.tazele is not None:
                        kos.tazele_cagir(self.ayar, self.tazele)
                    continue
                return son or sonuc


def _dosya_ajani(a: Ayar) -> object:
    from . import dosya_ajan

    return dosya_ajan.tur(a, neden="kos")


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
    dosya_ajani: Callable[[Ayar], object] | None = None,
    saglik: Saglik | None = None,
    tazele: Callable[[Ayar], object] | None = None,
    surekli: bool = False,
) -> str:
    """Eşzamanlı döngü; dönüş `DUR <neden>` (sürücüyle aynı sözleşme). `dosya_ajani` verilmezse ucuz ajan turu (76b),
    `saglik` verilmezse `denetci.saglik_turu` (MOT-KOS-96)."""
    d = Dongu(
        ayar, calistir, azami, uyku, saat, bekle, oto, gece, dur_var, bildir, dosya_ajani or _dosya_ajani,
        saglik or _saglik, tazele, surekli,
    )
    with kos._ortam_gecici("YH_KOS_SURUCU", "1"), contextlib.suppress(KeyboardInterrupt):
        return d.calis()
    return kos._dur("kesildi")

