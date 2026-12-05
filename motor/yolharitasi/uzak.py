"""MOT-KOS-103a (F-0060): `yh uzak <makine> -- <komut>`: ağır komutu ikinci makinede koş.

Akış:
1. Yerelde HEAD, uzak makinenin git bağlantısına yeni bir dala (`yh/uzak/<ad>`) itilir (force yok, mevcut dala dokunulmaz).
2. Uzakta o dal için ayrı çalışma ağacı açılır (`<çıktı>/is-<ad>`); uzak ana ağaç değişmez.
3. Komut o ağaçta koşar; tam günlük `<çıktı>/<ad>.log` dosyasına yazılır.
4. Çıkış kodu + günlüğün son satırları geri gelir; çalışma ağacı kaldırılır (günlük ve dal kalır).

Gizli bilgi kapısı (103b): itmeden önce HEAD ağacı taranır (gizli dosya adı: `.env`, anahtar; gizlilik denetimine takılan içerik).
Bulgu varsa dal itilmez, kişiye sorulur; kişi onaylarsa `izin=True` (`--gizli-izin`) ile geçilir.

Yerel ana ağaca, stash'e ve commit'siz değişikliğe dokunulmaz: yalnız commit'lenmiş HEAD gider.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .hata import YhHata
from .makine import AD_BICIMI, Makine, YukEsigi

DAL_ONEKI = "yh/uzak/"
SON_SATIR = 15
ZAMAN_ASIMI = 3600.0
_KOMUT_EN_COK = 1000  # kodlu betik sınırı (uzak_ssh.KODLU_EN_COK) için pay


class GizliEngel(YhHata):
    """HEAD'de gizli bilgi var: uzağa gitmez, kişiye sorulur."""

    def __init__(self, bulgu: list[str]):
        self.bulgu = bulgu
        ilk = "; ".join(bulgu[:5]) + (f" (+{len(bulgu) - 5})" if len(bulgu) > 5 else "")
        super().__init__(
            f"uzak: gizli bilgi uzağa gitmez ({len(bulgu)} bulgu): {ilk}. "
            "Kişi onaylamadan geçilmez: onaylarsa `--gizli-izin` ile yeniden koş"
        )


@dataclass
class Sonuc:
    ad: str
    dal: str
    kod: int
    log: str = ""
    son: list[str] = field(default_factory=list)
    uyari: list[str] = field(default_factory=list)

    @property
    def tamam(self) -> bool:
        return self.kod == 0


def yeni_ad(simdi: float | None = None) -> str:
    return "uzak-" + time.strftime("%Y%m%d-%H%M%S", time.localtime(simdi))


def ad_dogrula(ad: str) -> str:
    if not AD_BICIMI.fullmatch(ad or ""):
        raise YhHata(f"uzak koşu adı geçersiz (küçük harf, rakam, - _): {ad!r}")
    return ad


def _ps(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def betik(m: Makine, ad: str, komut: str) -> str:
    """Uzak PowerShell betiği: ayrı çalışma ağacı aç, komutu koş, günlüğü yaz, özet bas, ağacı kaldır."""
    kok = m.kok.strip().replace("\\", "/")
    cikti = m.cikti.strip().replace("\\", "/")
    return f"""
$ProgressPreference='SilentlyContinue'
$ErrorActionPreference='Continue'
$kok={_ps(kok)};$ad={_ps(ad)};$dal={_ps(DAL_ONEKI + ad)}
$w=Join-Path {_ps(cikti)} ('is-'+$ad);$log=Join-Path {_ps(cikti)} ($ad+'.log')
function Say($a,$s){{ Write-Output ("YH|{{0}}|{{1}}" -f $a,(($s -join ' ') -replace '[\\r\\n]',' ')) }}
function Duz($x){{ if ($x -is [System.Management.Automation.ErrorRecord]) {{ $x.ToString() }} else {{ $x }} }}
git -C $kok worktree add --detach $w $dal *> $null
if ($LASTEXITCODE -ne 0) {{ Say kod 125; Say hata 'calisma agaci acilamadi'; exit 0 }}
Set-Location -LiteralPath $w
$global:LASTEXITCODE=0
try {{ & ([scriptblock]::Create({_ps(komut)})) *>&1 | ForEach-Object {{ Duz $_ }} | Out-File -Encoding utf8 -LiteralPath $log
  $k=$LASTEXITCODE; if (-not $?) {{ if (-not $k) {{ $k=1 }} }} }}
catch {{ $_.Exception.Message | Out-File -Encoding utf8 -Append -LiteralPath $log; $k=1 }}
if ($null -eq $k) {{ $k=0 }}
Say kod $k
Say log $log
if (Test-Path -LiteralPath $log) {{ Get-Content -LiteralPath $log -Tail {SON_SATIR} | ForEach-Object {{ Say son $_ }} }}
Set-Location -LiteralPath $kok
git -C $kok worktree remove --force $w *> $null
"""


def ayristir(cikti: str) -> tuple[int | None, str, list[str], str]:
    """(çıkış kodu, günlük yolu, son satırlar, hata) ; kod yoksa None."""
    kod: int | None = None
    log = hata = ""
    son: list[str] = []
    for s in cikti.splitlines():
        m = re.match(r"^YH\|(kod|log|son|hata)\|(.*)$", s.rstrip("\r"))
        if not m:
            continue
        a, d = m.group(1), m.group(2)
        if a == "kod":
            try:
                kod = int(d.strip())
            except ValueError:
                kod = None
        elif a == "log":
            log = d.strip()
        elif a == "son":
            son.append(d)
        else:
            hata = d.strip()
    return kod, log, son, hata


def _yerel_git(kok: Path, argv: list[str]) -> tuple[int, str]:
    from . import makine

    return makine._yerel_git(kok, argv)


def _uzak_calistir(m: Makine, bt: str, zaman: float) -> Any:
    from . import uzak_ssh

    return uzak_ssh.calistir(m, bt, dizin=m.cikti, zaman_asimi=zaman)


_ORNEK = re.compile(r"(?i)(example|sample|template|dist|schema)(\.|$)")  # `.env.example` gizli değil
_GREP_SATIR = re.compile(r"^HEAD:(.+?):(\d+):(.*)$")


def gizli_tara(yerel: Path, git: Any) -> list[str]:
    """HEAD'deki gizli dosya adları + gizlilik denetimine takılan içerik; 'yol: neden' listesi (değer yazılmaz)."""
    from . import gizlilik, koruma

    bulgu: list[str] = []
    gorulen: set[str] = set()
    k, c = git(yerel, ["ls-tree", "-r", "--name-only", "-z", "HEAD"])
    if k == 0:
        for y in c.split("\0"):
            if y and koruma.gizli_mi(y) and not _ORNEK.search(y.rsplit("/", 1)[-1]):
                bulgu.append(f"{y}: gizli dosya adı")
                gorulen.add(y)
    terim = gizlilik.terimler(yerel)
    kamu = gizlilik.kamu_kimligi(yerel)
    ev_adi = gizlilik._ev_adi()
    acik = gizlilik.serbest(yerel)
    k, c = git(yerel, ["grep", "-I", "-n", "--no-color", "-e", ".", "HEAD"])
    if k == 0:
        for satir in c.splitlines():
            m = _GREP_SATIR.match(satir)
            if not m or m.group(1) in gorulen:
                continue
            for tur, _parca in gizlilik.satir_denetle(m.group(3), terim, ev_adi, kamu, acik):
                bulgu.append(f"{m.group(1)}: içerik {tur} (satır {m.group(2)})")
                gorulen.add(m.group(1))
                break
    return bulgu


def calistir(
    m: Makine,
    yerel: Path,
    komut: str,
    ad: str | None = None,
    zaman: float = ZAMAN_ASIMI,
    git: Any = None,
    uzakta: Any = None,
    izin: bool = False,
) -> Sonuc:
    """Dalı uzağa it, uzakta koş. `git(kok, argv)` ve `uzakta(m, betik, zaman)` sınama için değiştirilebilir."""
    komut = (komut or "").strip()
    if not komut:
        raise YhHata("uzak: komut boş (`yh uzak <makine> -- <komut>`)")
    if len(komut) > _KOMUT_EN_COK:
        raise YhHata(f"uzak: komut çok uzun ({len(komut)} > {_KOMUT_EN_COK}); betiği depoya koyup çağır")
    if not m.cikti:
        raise YhHata(f"uzak: makine `{m.ad}` için makineler.toml'da `cikti` klasörü tanımlı değil")
    ad = ad_dogrula(ad or yeni_ad())
    git = git or _yerel_git
    uzakta = uzakta or _uzak_calistir
    dal = DAL_ONEKI + ad

    kod, _ = git(yerel, ["remote", "get-url", m.ad])
    if kod != 0:
        raise YhHata(f"uzak: git bağlantısı `{m.ad}` yok; önce `yh makine kur {m.ad}`")
    sonuc = Sonuc(ad=ad, dal=dal, kod=-1)
    gizli = gizli_tara(yerel, git)
    izin = izin or m.gizli_izin  # makineler.toml'da kişinin kalıcı onayı (105e)
    if gizli and not izin:
        raise GizliEngel(gizli)
    if gizli:
        sonuc.uyari.append(f"gizli bilgi bulgusu kişi onayıyla geçti ({len(gizli)})")
    k, c = git(yerel, ["status", "--porcelain"])
    if k == 0 and c.strip():
        sonuc.uyari.append("commit'lenmemiş yerel değişiklik uzağa gitmez (yalnız HEAD)")
    k, c = git(yerel, ["push", m.ad, f"HEAD:refs/heads/{dal}"])
    if k != 0:
        raise YhHata(f"uzak: dal itilemedi: {(c or 'git push başarısız').splitlines()[-1][:160]}")

    s = uzakta(m, betik(m, ad, komut), zaman)
    kod_u, log, son, hata = ayristir(s.cikti)
    sonuc.log = log
    sonuc.son = son
    if kod_u is None:
        neden = (s.hata or s.cikti or f"ssh çıkış kodu {s.kod}").strip().splitlines()
        sonuc.kod = s.kod if s.kod else 1
        sonuc.uyari.append(f"uzaktan sonuç alınamadı: {neden[0][:140] if neden else 'boş çıktı'}")
        return sonuc
    sonuc.kod = kod_u
    if hata:
        sonuc.uyari.append(hata)
    return sonuc


def rapor(m: Makine, s: Sonuc) -> str:
    satir = [f"uzak {m.ad}: {'tamam' if s.tamam else 'başarısız'} · çıkış kodu {s.kod} · dal {s.dal}"]
    if s.log:
        satir.append(f"günlük (uzakta): {s.log}")
    satir += [f"uyarı: {u}" for u in s.uyari]
    if s.son:
        satir.append(f"son {len(s.son)} satır:")
        satir += [f"  {x}" for x in s.son]
    return "\n".join(satir)


# --- MOT-KOS-103c: madde testi uzakta ----------------------------------------------------------------------------------
def _liste(v: Any) -> list[str]:
    if isinstance(v, str):
        v = [v]
    return [x.strip() for x in v if isinstance(x, str) and x.strip()] if isinstance(v, list) else []


def gerekler(alanlar: dict[str, list[str]]) -> set[str]:
    """Maddenin `gerek::` yetenekleri (virgülle, küçük harf)."""
    return {p.strip().strip("`").lower() for v in alanlar.get("gerek", []) for p in v.split(",") if p.strip()}


def test_makinesi(
    ham: dict[str, Any], alanlar: dict[str, list[str]], komut: str, makineler: dict[str, Makine]
) -> Makine | None:
    """Maddenin testi uzakta koşacak mı? Önce `gerek::` yetenekleri (hepsini taşıyan ilk açık makine), sonra `[kos]
    uzak_komut` kalıpları (regex; komutta geçerse `[kos] uzak_makine` ya da ilk açık makine). Eşleşme yoksa None."""
    if not makineler:
        return None
    ger = gerekler(alanlar)
    if ger:
        for m in makineler.values():
            if ger <= {y.lower() for y in m.yetenek}:
                return m
        return None  # gerek var ama taşıyan makine yok: test yerelde kalır
    kos = ham.get("kos", {})
    kos = kos if isinstance(kos, dict) else {}
    for kalip in _liste(kos.get("uzak_komut")):
        try:
            tut = re.search(kalip, komut) is not None
        except re.error:
            raise YhHata(f"ayar [kos] uzak_komut kalıbı geçersiz: {kalip!r}") from None
        if tut:
            ad = kos.get("uzak_makine")
            if isinstance(ad, str) and ad.strip():
                return makineler.get(ad.strip())
            return next(iter(makineler.values()))
    return None


def test_satiri(m: Makine, komut: str) -> str | None:
    """Paket satırı: testi uzakta koşturan `yh uzak` komutu. Komut sınırı aşılırsa None (yerel liste kalır)."""
    if not komut.strip() or len(komut) > _KOMUT_EN_COK or "\n" in komut:
        return None
    return (
        f"uzak test ({m.ad}): yh uzak {m.ad} -- {komut.strip()} "
        "· yalnız commit'lenmiş HEAD gider; yazdığın test commit'siz kalırsa yerelde koş"
    )


# --- Yük koruması (tam takım uzak için, `kos.tam_takim_makinesi`) -----------------------------------------------

def _surec_adi(ad: str) -> str:
    return ad.strip().lower().removesuffix(".exe")


def yuk_betigi(e: YukEsigi) -> str:
    """Yalnız eşiği tanımlı ölçümleri okuyan salt okur uzak betik; son satır `YH|son|ok`."""
    satir = ["$ErrorActionPreference='Continue'"]
    if e.surec:
        satir.append("Get-Process | ForEach-Object { 'YH|surec|' + $_.ProcessName } | Sort-Object -Unique")
    if e.gpu_sicaklik is not None:
        satir.append(
            "try{$g=& nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits 2>$null;"
            "if($LASTEXITCODE -eq 0){$g | ForEach-Object { 'YH|gpu|' + $_ }}}catch{}"
        )
    if e.pil_alti is not None:
        satir.append(
            "try{$b=@(Get-CimInstance Win32_Battery -ErrorAction Stop);if($b.Count -eq 0){'YH|pil|yok'}"
            "else{$b | ForEach-Object { 'YH|pil|' + $_.EstimatedChargeRemaining }}}catch{}"
        )
    satir.append("'YH|son|ok'")
    return "\n".join(satir)


def yuk_karari(e: YukEsigi, cikti: str) -> str:
    """`yuk_betigi` çıktısından karar. Dönüş: makine meşgulse neden (boş: iş gidebilir)."""
    olcum: dict[str, list[str]] = {}
    for s in cikti.splitlines():
        p = s.strip().split("|", 2)
        if len(p) == 3 and p[0] == "YH":
            olcum.setdefault(p[1], []).append(p[2].strip())
    if "son" not in olcum:
        return "yük ölçümü tamamlanmadı"
    if e.surec:
        kosan = {_surec_adi(x) for x in olcum.get("surec", [])}
        if not kosan:
            return "süreç listesi okunamadı"
        if var := [x for x in e.surec if _surec_adi(x) in kosan]:
            return f"süreç koşuyor: {', '.join(var)}"
    if e.gpu_sicaklik is not None:
        isi = [int(x) for x in olcum.get("gpu", []) if x.isdigit()]
        if not isi:
            return "GPU sıcaklığı okunamadı"
        if max(isi) > e.gpu_sicaklik:
            return f"GPU sıcaklığı {max(isi)} °C > {e.gpu_sicaklik} °C"
    if e.pil_alti is not None:
        ham = olcum.get("pil", [])
        if ham != ["yok"]:
            pil = [int(x) for x in ham if x.isdigit()]
            if not pil:
                return "pil durumu okunamadı"
            if min(pil) < e.pil_alti:
                return f"pil %{min(pil)} < %{e.pil_alti}"
    return ""


def yuk_engeli(m: Makine, calistir: Callable[..., Any] | None = None) -> str:
    """Yük koruması: eşik yoksa uzağa hiç sorulmaz."""
    from . import uzak_ssh

    if m.yuk == YukEsigi():
        return ""
    try:
        s = (calistir or uzak_ssh.calistir)(m, yuk_betigi(m.yuk), dizin=m.cikti or None)
    except YhHata as e:
        return f"yük ölçülemedi: {e}"
    if not s.tamam:
        return f"yük ölçülemedi: {(s.hata or s.cikti or f'kod {s.kod}')[-160:]}"
    return yuk_karari(m.yuk, s.cikti)
