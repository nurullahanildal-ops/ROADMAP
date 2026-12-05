"""MOT-KOS-102a: uzak makine ayarı (F-0060, K-0266).

Makineler kullanıcı düzeyinde `~/.yolharitasi/makineler.toml` dosyasında tanımlanır (liste biçimi, her makine bir
`[[makine]]` tablosu); bir proje yalnız `[kos] makineler` anahtarıyla açar. Anahtar yoksa, boşsa ya da `false`sa dosya
hiç okunmaz (kapalıyken davranış bit bit aynı). Motor deposunda kişiye özel değer yok: hepsi kişinin kendi dosyasında.

    [[makine]]
    ad = "ikinci"                 # zorunlu, `[a-z0-9_-]+`, benzersiz
    ssh = "kullanici@ana-bilgisayar"  # zorunlu: `ssh` hedefi (yalnız anahtar)
    kok = "D:/proje"              # zorunlu: uzakta proje kopyası kökü
    cikti = "D:/cikti"            # uzak çıktı / log klasörü (öntanım: yok)
    yuva = 1                      # uzakta en çok kaç yuva (öntanım 1)
    yetenek = ["gpu", "blender"]  # `makine::` / `gerek::` eşleşmesi için
    hesap = "ikinci"              # Claude hesabı adı (`[kos] hesaplar`); boş: yerelle aynı
    python = "py -3.14"           # uzakta Python komutu (öntanım "py -3"); uzak tam takım bununla koşar
    [makine.yuk]                  # yük koruması eşikleri (hepsi isteğe bağlı)
    surec = ["blender.exe"]       # bu süreçler koşarken iş gitmez
    gpu_sicaklik = 80             # °C üstünde iş gitmez
    pil_alti = 20                 # % altında iş gitmez
    # gizli_izin = true           # kişinin kalıcı onayı: gizli bilgi kapısı bu makineye karşı geçilir (öntanım false)
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .hata import YhHata

DOSYA_ADI = "makineler.toml"
AD_BICIMI = re.compile(r"[a-z0-9][a-z0-9_-]*")
_ALANLAR = {"ad", "ssh", "kok", "cikti", "yuva", "yetenek", "hesap", "yuk", "gizli_izin", "python"}
_YUK_ALANLARI = {"surec", "gpu_sicaklik", "pil_alti"}


@dataclass(frozen=True)
class YukEsigi:
    """Yük koruması kural ucu: makine meşgulken iş gitmez. Eşiği olmayan alan None / boş."""

    surec: tuple[str, ...] = ()
    gpu_sicaklik: int | None = None
    pil_alti: int | None = None


@dataclass(frozen=True)
class Makine:
    ad: str
    ssh: str
    kok: str
    cikti: str = ""
    yuva: int = 1  # 0: ajan yuvası yok, makine yalnız `yh uzak` (test / komut) için açık
    yetenek: tuple[str, ...] = ()
    hesap: str = ""
    yuk: YukEsigi = field(default_factory=YukEsigi)
    gizli_izin: bool = False  # kişinin kalıcı onayı: gizli bilgi kapısı bu makineye karşı geçilir (105e, K-0273)
    python: str = "py -3"  # uzakta Python komutu (MOT-KOS-119)


def dosya_yolu(ev: Path | None = None) -> Path:
    return (Path.home() if ev is None else ev) / ".yolharitasi" / DOSYA_ADI


def _hata(ne: str) -> YhHata:
    return YhHata(f"makine ayarı {ne} ({DOSYA_ADI}; `[kos] makineler` kaldırılırsa dosya okunmaz)")


def _yazi(t: dict[str, Any], alan: str, ad: str, zorunlu: bool = False) -> str:
    v = t.get(alan)
    if v is None:
        if zorunlu:
            raise _hata(f"`{ad}`: `{alan}` zorunlu")
        return ""
    if not isinstance(v, str):
        raise _hata(f"`{ad}`: `{alan}` yazı olmalı")
    v = v.strip()
    if zorunlu and not v:
        raise _hata(f"`{ad}`: `{alan}` boş olamaz")
    return v


def _tam(v: Any, ad: str, alan: str, alt: int, ust: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not alt <= v <= ust:
        raise _hata(f"`{ad}`: `{alan}` {alt}–{ust} arası tam sayı olmalı")
    return v


def _mantik(v: Any, ad: str, alan: str) -> bool:
    if not isinstance(v, bool):
        raise _hata(f"`{ad}`: `{alan}` true / false olmalı")
    return v


def _yazi_listesi(v: Any, ad: str, alan: str) -> tuple[str, ...]:
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        raise _hata(f"`{ad}`: `{alan}` yazı listesi olmalı")
    return tuple(x.strip() for x in v if x.strip())


def _makine(t: Any, sira: int) -> Makine:
    if not isinstance(t, dict):
        raise _hata(f"{sira}. kayıt tablo olmalı")
    ad = _yazi(t, "ad", f"#{sira}", zorunlu=True)
    if not AD_BICIMI.fullmatch(ad):
        raise _hata(f"`{ad}`: ad `[a-z0-9_-]` olmalı")
    bilinmeyen = sorted(set(t) - _ALANLAR)
    if bilinmeyen:
        raise _hata(f"`{ad}`: bilinmeyen alan {', '.join(bilinmeyen)}")
    yuk_ham = t.get("yuk", {})
    if not isinstance(yuk_ham, dict):
        raise _hata(f"`{ad}`: `yuk` tablo olmalı")
    kotu = sorted(set(yuk_ham) - _YUK_ALANLARI)
    if kotu:
        raise _hata(f"`{ad}`: bilinmeyen yük alanı {', '.join(kotu)}")
    yuk = YukEsigi(
        surec=_yazi_listesi(yuk_ham["surec"], ad, "yuk.surec") if "surec" in yuk_ham else (),
        gpu_sicaklik=_tam(yuk_ham["gpu_sicaklik"], ad, "yuk.gpu_sicaklik", 1, 150) if "gpu_sicaklik" in yuk_ham else None,
        pil_alti=_tam(yuk_ham["pil_alti"], ad, "yuk.pil_alti", 0, 100) if "pil_alti" in yuk_ham else None,
    )
    return Makine(
        ad=ad,
        ssh=_yazi(t, "ssh", ad, zorunlu=True),
        kok=_yazi(t, "kok", ad, zorunlu=True),
        cikti=_yazi(t, "cikti", ad),
        yuva=_tam(t["yuva"], ad, "yuva", 0, 16) if "yuva" in t else 1,
        yetenek=_yazi_listesi(t["yetenek"], ad, "yetenek") if "yetenek" in t else (),
        hesap=_yazi(t, "hesap", ad),
        yuk=yuk,
        gizli_izin=_mantik(t.get("gizli_izin", False), ad, "gizli_izin"),
        python=_python(t, ad),
    )


def _python(t: dict[str, Any], ad: str) -> str:
    """Uzak PowerShell komutuna aynen girer: boş, çift tırnak ve satır sonu olmaz."""
    if "python" not in t:
        return "py -3"
    v = _yazi(t, "python", ad, zorunlu=True)
    if any(c in v for c in '"\r\n'):
        raise _hata(f"`{ad}`: `python` çift tırnak / satır sonu içeremez")
    return v


def acik_adlar(ham: dict[str, Any]) -> tuple[str, ...] | None:
    """Proje `[kos] makineler`: ad listesi açar; `["*"]` ya da `true` hepsini açar (None = tüm tanımlı makineler).
    Anahtar yoksa, `false` ya da boş listeyse özellik kapalı: boş küme döner ve dosya okunmaz."""
    kos = ham.get("kos", {})
    if not isinstance(kos, dict):
        return ()
    v = kos.get("makineler")
    if v is None or v is False:
        return ()
    if v is True:
        return None
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        raise YhHata('ayar [kos] makineler ad listesi olmalı: makineler = ["ikinci"] (ya da true)')
    adlar = tuple(x.strip() for x in v if x.strip())
    return None if "*" in adlar else adlar


def oku(yol: Path) -> dict[str, Makine]:
    """Dosyadaki tüm makineler (ad sırasıyla eklenir). Dosya yoksa boş; geçersizse anlaşılır `YhHata`."""
    if not yol.is_file():
        return {}
    try:
        with yol.open("rb") as f:
            veri = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise _hata(f"çözülemedi: {e}") from e
    liste = veri.get("makine", [])
    if not isinstance(liste, list):
        raise _hata("`[[makine]]` liste biçiminde olmalı")
    sonuc: dict[str, Makine] = {}
    for i, t in enumerate(liste, 1):
        m = _makine(t, i)
        if m.ad in sonuc:
            raise _hata(f"`{m.ad}` iki kez tanımlı")
        sonuc[m.ad] = m
    return sonuc


def yukle(ham: dict[str, Any], ev: Path | None = None) -> dict[str, Makine]:
    """Projede açık makineler. `[kos] makineler` kapalıysa dosyaya hiç dokunulmaz. Açıkta adı olup tanımsız makine hata."""
    adlar = acik_adlar(ham)
    if adlar == ():
        return {}
    tum = oku(dosya_yolu(ev))
    if adlar is None:
        return tum
    eksik = [a for a in adlar if a not in tum]
    if eksik:
        raise YhHata(f"`[kos] makineler` içindeki makine {DOSYA_ADI} dosyasında tanımlı değil: {', '.join(eksik)}")
    return {a: tum[a] for a in adlar}


# --- MOT-KOS-102c: `yh makine denetle <ad>` (salt okur) -------------------------------------------------------------
# Uzakta tek PowerShell betiği koşar; her kontrol `YH|<ad>|ok|yok|<ayrıntı>` satırı basar. Hiçbir şey yazılmaz / kurulmaz.
# Python: Microsoft Store kısayolu (`...\WindowsApps\python.exe`) sayılmaz, gerçek kurulum aranır.
KONTROLLER = ("ssh", "git", "python", "node", "claude", "claude-giris", "yh", "bagimlilik")
_ETIKET = {
    "ssh": "SSH bağlantısı",
    "git": "git",
    "python": "Python 3.11+",
    "node": "Node",
    "claude": "claude",
    "claude-giris": "claude girişi",
    "yh": "yh sürümü",
    "bagimlilik": "bağımlılıklar",
}
PYTHON_EN_AZ = (3, 11)

DENETIM_BETIGI = r"""
$ErrorActionPreference='SilentlyContinue'
function Say($a,$d,$s){ Write-Output ("YH|{0}|{1}|{2}" -f $a,$d,(($s -join ' ') -replace '[\r\n|]',' ')) }
function Bul($adlar){ Get-Command $adlar -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1 }
Say ssh ok 'baglandi'
$g = Bul @('git'); if ($g) { Say git ok (& $g.Source --version) } else { Say git yok '' }
$py = Get-Command @('python','python3','py') -CommandType Application -ErrorAction SilentlyContinue |
  Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
if ($py) {
  Say python ok (& $py.Source --version 2>&1)
  & $py.Source -c "import tomllib,sys; sys.exit(0)" 2>$null
  if ($LASTEXITCODE -eq 0) { Say bagimlilik ok 'tomllib' } else { Say bagimlilik yok 'tomllib (Python 3.11+ gerekir)' }
  if ($KokVar) {
    $yhk = "import sys; sys.path.insert(0,'motor'); import yolharitasi; print(yolharitasi.__version__)"
    $yh = (& $py.Source -I -c $yhk 2>$null)
    if ($LASTEXITCODE -eq 0 -and $yh) { Say yh ok $yh }
    elseif (-not (Test-Path -LiteralPath (Join-Path $Kok 'motor'))) {
      Say yh yok 'kökte dosya yok: yerelden it (git push <makine> HEAD:<uzak dal>)' }
    else { Say yh yok 'proje kökünde yolharitasi yüklenemedi' }
  } else { Say yh yok "proje kökü yok: $Kok (yh makine kur)" }
} else {
  Say python yok 'Store kısayolu sayılmaz'
  Say bagimlilik yok 'Python yok'
  Say yh yok 'Python yok'
}
$n = Bul @('node'); if ($n) { Say node ok (& $n.Source --version) } else { Say node yok '' }
$c = Bul @('claude'); if ($c) { Say claude ok (& $c.Source --version) } else { Say claude yok '' }
$ev = $env:USERPROFILE
$giris = $false
if (Test-Path -LiteralPath "$ev\.claude\.credentials.json") { $giris = $true }
elseif ((Test-Path -LiteralPath "$ev\.claude.json") -and
  (Select-String -LiteralPath "$ev\.claude.json" -Pattern 'oauthAccount' -Quiet)) { $giris = $true }
elseif ($env:ANTHROPIC_API_KEY) { $giris = $true }
if ($giris) { Say claude-giris ok 'giris var' } else { Say claude-giris yok 'claude ile giriş yapılmamış' }
"""


def denetim_betigi(m: Makine) -> str:
    """Denetim betiği + kök yoklaması (kök varsa oraya geçilir; yoksa `$KokVar` yanlış)."""
    on = (
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8\n"
        f"$Kok={_ps(m.kok.strip())}\n"
        "$KokVar=Test-Path -LiteralPath $Kok\n"
        "if ($KokVar) { Set-Location -LiteralPath $Kok }\n"
    )
    return on + DENETIM_BETIGI


@dataclass(frozen=True)
class Bulgu:
    ad: str
    tamam: bool
    ayrinti: str = ""


def _surum_ayikla(metin: str) -> tuple[int, ...] | None:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", metin)
    return tuple(int(x) for x in m.groups() if x is not None) if m else None


def ayristir(cikti: str) -> list[Bulgu]:
    """Uzak çıktıyı kontrol listesine çevir. Satırı gelmeyen kontrol eksik sayılır; Python < 3.11 eksiktir."""
    ham: dict[str, tuple[bool, str]] = {}
    for satir in cikti.splitlines():
        p = satir.strip().split("|", 3)
        if len(p) == 4 and p[0] == "YH" and p[1] in KONTROLLER:
            ham[p[1]] = (p[2] == "ok", p[3].strip())
    sonuc: list[Bulgu] = []
    for k in KONTROLLER:
        tamam, ayr = ham.get(k, (False, "çıktıda yok"))
        if k == "python" and tamam:
            s = _surum_ayikla(ayr)
            if s is None or s[:2] < PYTHON_EN_AZ:
                tamam, ayr = False, f"{ayr} (en az {PYTHON_EN_AZ[0]}.{PYTHON_EN_AZ[1]} gerekir)"
        sonuc.append(Bulgu(k, tamam, ayr))
    return sonuc


def yerel_claude_surumu(calistir: Any = None) -> str | None:
    """Yerel `claude --version` çıktısı (105h); claude yoksa ya da koşmazsa None."""
    import shutil
    import subprocess

    if calistir is not None:
        v = calistir()
        return str(v) if v else None
    yol = shutil.which("claude")
    if not yol:
        return None
    try:
        s = subprocess.run([yol, "--version"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    if s.returncode != 0:
        return None
    return s.stdout.strip() or None


def claude_karsilastir(bulgular: list[Bulgu], yerel: str | None) -> list[Bulgu]:
    """MOT-KOS-105h: uzak claude yerelden eskiyse eksik say. Eski sürümde model takma adı (opus, sonnet)
    başka modele çözülür; ajan uzakta yerelden farklı modelle koşar. Sürüm okunamazsa bulgu aynen kalır."""
    ys = _surum_ayikla(yerel or "")
    if ys is None:
        return bulgular
    sonuc: list[Bulgu] = []
    for b in bulgular:
        us = _surum_ayikla(b.ayrinti) if b.ad == "claude" and b.tamam else None
        if us is not None and us < ys:
            ys_m, us_m = ".".join(map(str, ys)), ".".join(map(str, us))
            b = Bulgu(b.ad, False, f"uzak {us_m} < yerel {ys_m}: model takma adı başka modele gider (uzakta `claude update`)")
        elif us is not None:
            b = Bulgu(b.ad, True, f"{b.ayrinti} (yerel {'.'.join(map(str, ys))})")
        sonuc.append(b)
    return sonuc


def denetle(m: Makine, calistir: Any = None, yerel_claude: str | None = None) -> list[Bulgu]:
    """Makineyi salt okur denetle. SSH kurulamazsa ilk bulgu `ssh` eksik, ötekiler 'bağlanılamadı'.
    Uzak claude sürümü yerelle karşılaştırılır (105h): `yerel_claude` verilmezse gerçek koşuda (`calistir` yok)
    yerelde `claude --version` sorulur; sahte çalıştırıcıyla (test) karşılaştırma yapılmaz."""
    from . import uzak_ssh

    # Kurulumdan önce de çalışsın: kök yokken `uzak_ssh.calistir`ın `Set-Location` öneki betiği düşürüyor,
    # neden "SSH bağlantısı eksik" görünüyordu (105e). Kök betikte yoklanır, eksikse `yh` satırı söyler.
    cal = calistir or _uzak_calistir
    s = cal(m, denetim_betigi(m))
    if not s.tamam and not any(x.startswith("YH|") for x in s.cikti.splitlines()):
        neden = uzak_ssh.hata_ozeti(s.hata, s.cikti, s.kod)
        return [Bulgu("ssh", False, neden)] + [Bulgu(k, False, "bağlanılamadı") for k in KONTROLLER[1:]]
    if yerel_claude is None and calistir is None:
        yerel_claude = yerel_claude_surumu()
    return claude_karsilastir(ayristir(s.cikti), yerel_claude)


def rapor(m: Makine, bulgular: list[Bulgu]) -> str:
    satirlar = [f"makine {m.ad} ({m.ssh}):"]
    for b in bulgular:
        ek = f" · {b.ayrinti}" if b.ayrinti else ""
        satirlar.append(f"  {'hazır' if b.tamam else 'EKSİK'}  {_ETIKET.get(b.ad, b.ad)}{ek}")
    eksik = [_ETIKET.get(b.ad, b.ad) for b in bulgular if not b.tamam]
    satirlar.append("sonuç: " + (f"eksik {len(eksik)}: {', '.join(eksik)}" if eksik else "hazır"))
    return "\n".join(satirlar)


# --- MOT-KOS-102d: `yh makine kur <ad>` ------------------------------------------------------------------------------
# Kişi onayıyla (`--onay`) çalışır; onaysız yalnız ne yapılacağı yazılır. Her adım tekrar çalışınca bozmaz:
# var olan klasör / depo / ayar aynen kalır, yerelde başka değere işaret eden uzak bağlantı ve `core.sshCommand` ezilmez.
# Yönetici hakkı gerektiren işler (OpenSSH sunucusu, yönetici anahtar dosyası, git kurulumu) yapılmaz, kişiye söylenir.
SISTEM_SSH = "C:/Windows/System32/OpenSSH/ssh.exe"  # uzak_ssh.SISTEM_SSH ile aynı
SSH_KOMUTU = f"{SISTEM_SSH} -o BatchMode=yes"


def uzak_url(m: Makine) -> str:
    """Uzak proje kopyasının git adresi. Sürücülü Windows yolunda scp biçimi `kullanici@ana:D:/proje`: `ssh://…/D:/proje`
    uzakta `/D:/proje` olarak gidiyor, Windows git depoyu bulamıyordu (105e gerçek deneme). Öteki yollarda `ssh://`."""
    yol = m.kok.strip().replace(chr(92), "/")
    if re.match(r"^[A-Za-z]:/", yol):
        return f"{m.ssh}:{yol}"
    return f"ssh://{m.ssh}/{yol.lstrip('/')}"


def _eski_uzak_url(m: Makine) -> str:
    """105e öncesi `kur`un yazdığı adres; görülürse yenisine çevrilir."""
    return f"ssh://{m.ssh}/{m.kok.strip().replace(chr(92), '/').lstrip('/')}"


def kur_plani(m: Makine) -> list[str]:
    s = [
        f"uzakta ({m.ssh}) klasör: {m.kok}",
        f"uzakta git deposu + `receive.denyCurrentBranch updateInstead` ({m.kok})",
    ]
    if m.cikti:
        s.append(f"uzakta çıktı klasörü: {m.cikti}")
    s.append(f"yerelde git uzak bağlantısı `{m.ad}` -> {uzak_url(m)}")
    s.append(f"yerelde `core.sshCommand` = {SSH_KOMUTU} (sistem OpenSSH)")
    s.append(f"uzak depo boşsa ilk itme: yerel HEAD -> `{m.ad}` (uzağın çalışılan dalı; yalnız commit'lenmiş iş gider)")
    return s


def _ps(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def kur_betigi(m: Makine) -> str:
    """Uzak PowerShell betiği: klasör + git deposu + ayar. Yalnız eksik olanı yapar."""
    kok = m.kok.strip()
    cikti = m.cikti.strip()
    ust = f"""
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=[System.Text.Encoding]::UTF8
function Say($a,$d,$s){{ Write-Output ("YH|{{0}}|{{1}}|{{2}}" -f $a,$d,(($s -join ' ') -replace '[\\r\\n|]',' ')) }}
function Klasor($ad,$yol) {{
  if (Test-Path -LiteralPath $yol -PathType Container) {{ Say $ad var $yol; return }}
  try {{ New-Item -ItemType Directory -Force -Path $yol -ErrorAction Stop | Out-Null; Say $ad olustu $yol }}
  catch {{ Say $ad hata $_.Exception.Message }}
}}
$kok = {_ps(kok)}
Klasor kok $kok
"""
    if cikti:
        ust += f"Klasor cikti {_ps(cikti)}\n"
    alt = r"""
$g = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $g) { Say git yok 'git kurulu degil' }
elseif (-not (Test-Path -LiteralPath $kok -PathType Container)) { Say depo hata 'klasor yok' }
else {
  $ErrorActionPreference='Continue'
  & $g.Source -C $kok rev-parse --git-dir *> $null
  if ($LASTEXITCODE -eq 0) { Say depo var $kok }
  else {
    & $g.Source -C $kok init *> $null
    if ($LASTEXITCODE -eq 0) { Say depo olustu $kok } else { Say depo hata 'git init basarisiz' }
  }
  & $g.Source -C $kok config receive.denyCurrentBranch updateInstead *> $null
  if ($LASTEXITCODE -eq 0) { Say ayar ok 'receive.denyCurrentBranch=updateInstead' } else { Say ayar hata 'git config basarisiz' }
  & $g.Source -C $kok rev-parse --verify -q HEAD *> $null
  $icerik = if ($LASTEXITCODE -eq 0) { 'var' } else { 'bos' }
  $dal = (& $g.Source -C $kok symbolic-ref --short -q HEAD 2>$null)
  Say icerik $icerik $dal
}
"""
    return ust + alt


@dataclass(frozen=True)
class Adim:
    ad: str
    durum: str  # olustu | var | yapildi | hata | eksik | kisiye
    ayrinti: str = ""


_ADIM_AD = {
    "kok": "uzak klasör",
    "cikti": "uzak çıktı klasörü",
    "git": "uzak git",
    "depo": "uzak depo",
    "ayar": "uzak depo ayarı",
    "icerik": "uzak depo içeriği",
    "ilk-itme": "ilk itme (uzak kök dolar)",
}

_DAL_ADI = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,100}$")


def _uzak_calistir(m: Makine, betik: str) -> Any:
    """Klasör henüz yokken de çalışsın diye `uzak_ssh.calistir`ın `Set-Location` önekini kullanmaz."""
    import subprocess

    from . import uzak_ssh

    kok_yaz = m.kok.strip().replace("\\", "/")
    for yol in (kok_yaz, m.cikti.strip().replace("\\", "/") if m.cikti else ""):
        if yol and uzak_ssh._norm(yol) is None:
            raise YhHata(f"{m.ad}: yol mutlak Windows yolu olmalı (örn. D:/proje): {yol}")
    sec: list[str] = []
    for s in uzak_ssh._SECENEKLER:
        sec += ["-o", s]
    kodlu = uzak_ssh.kodla(betik)
    if len(kodlu) > uzak_ssh.KODLU_EN_COK:
        raise YhHata(f"{m.ad}: betik çok uzun")
    uzak_komut = f"powershell -NoProfile -NonInteractive -EncodedCommand {kodlu}"
    komut = [uzak_ssh.ssh_komutu(), *sec, "--", uzak_ssh.hedef_dogrula(m.ssh), uzak_komut]
    try:
        p = subprocess.run(
            komut,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=uzak_ssh.ZAMAN_ASIMI,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return uzak_ssh.Sonuc(124, "", f"{m.ad}: zaman aşımı ({uzak_ssh.ZAMAN_ASIMI:g} sn)")
    except FileNotFoundError:
        return uzak_ssh.Sonuc(255, "", f"{m.ad}: `ssh` bulunamadı (sistem OpenSSH kurulu değil)")
    return uzak_ssh.Sonuc(p.returncode, uzak_ssh.clixml_suz(p.stdout or ""), uzak_ssh.clixml_suz(p.stderr or ""))


def _yerel_git(kok: Path, argv: list[str]) -> tuple[int, str]:
    import subprocess

    try:
        p = subprocess.run(
            ["git", "-C", str(kok), *argv],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    # Başarısızlıkta neden stderr'dadır (git push); 105i ilk itme hatasını kişiye göstersin.
    return p.returncode, ((p.stdout or "") if p.returncode == 0 else (p.stderr or p.stdout or "")).strip()


def _uzak_adimlar(m: Makine, calistir: Any) -> list[Adim]:
    from . import uzak_ssh

    s = calistir(m, kur_betigi(m))
    satirlar = [x.strip().split("|", 3) for x in s.cikti.splitlines() if x.strip().startswith("YH|")]
    if not satirlar:
        neden = uzak_ssh.hata_ozeti(s.hata, s.cikti, s.kod)
        return [Adim("ssh", "kisiye", f"SSH bağlanamadı: {neden}")]
    sonuc: list[Adim] = []
    for p in satirlar:
        if len(p) != 4 or p[1] not in _ADIM_AD:
            continue
        d = {"ok": "yapildi"}.get(p[2], p[2])
        if p[1] == "icerik":
            # 105i: uzak deponun commit'i var mı + çalışılan dalı; ilk itme buna göre yapılır.
            sonuc.append(Adim("icerik", "bos" if p[2] == "bos" else "var", p[3].strip()))
        elif p[1] == "git" and d == "yok":
            sonuc.append(Adim("git", "kisiye", "uzakta git kurulu değil"))
        else:
            sonuc.append(Adim(p[1], d if d in ("olustu", "var", "yapildi", "hata") else "hata", p[3].strip()))
    if not any(a.ad == "ayar" for a in sonuc) and not any(a.durum in ("hata", "kisiye") for a in sonuc):
        sonuc.append(Adim("ayar", "hata", "çıktıda yok"))
    return sonuc


def _yerel_adimlar(m: Makine, yerel: Path, git: Any, ssh_var: bool) -> list[Adim]:
    sonuc: list[Adim] = []
    url = uzak_url(m)
    kod, mevcut = git(yerel, ["remote", "get-url", m.ad])
    if kod != 0 or not mevcut:
        k, c = git(yerel, ["remote", "add", m.ad, url])
        sonuc.append(Adim("uzak-bağlantı", "olustu" if k == 0 else "hata", url if k == 0 else c))
    elif mevcut == url:
        sonuc.append(Adim("uzak-bağlantı", "var", url))
    elif mevcut == _eski_uzak_url(m):
        k, c = git(yerel, ["remote", "set-url", m.ad, url])
        sonuc.append(Adim("uzak-bağlantı", "yapildi" if k == 0 else "hata", f"{mevcut} -> {url}" if k == 0 else c))
    else:
        sonuc.append(Adim("uzak-bağlantı", "hata", f"`{m.ad}` zaten başka adrese işaret ediyor ({mevcut}); dokunulmadı"))
    kod, mevcut = git(yerel, ["config", "--local", "--get", "core.sshCommand"])
    if kod == 0 and mevcut:
        if mevcut == SSH_KOMUTU:
            sonuc.append(Adim("ssh-komutu", "var", mevcut))
        else:
            sonuc.append(Adim("ssh-komutu", "hata", f"`core.sshCommand` zaten ayarlı ({mevcut}); dokunulmadı"))
    elif not ssh_var:
        neden = f"sistem OpenSSH yok ({SISTEM_SSH}); Windows'ta 'OpenSSH İstemcisi' özelliği yönetici ile kurulmalı"
        sonuc.append(Adim("ssh-komutu", "kisiye", neden))
    else:
        k, c = git(yerel, ["config", "--local", "core.sshCommand", SSH_KOMUTU])
        sonuc.append(Adim("ssh-komutu", "olustu" if k == 0 else "hata", SSH_KOMUTU if k == 0 else c))
    return sonuc


def kur(m: Makine, yerel: Path, calistir: Any = None, git: Any = None, ssh_var: bool | None = None) -> list[Adim]:
    """Önce uzak taraf, uzak hazırsa yerel bağlantı. Uzak başarısızsa yerele dokunulmaz."""
    uzak = _uzak_adimlar(m, calistir or _uzak_calistir)
    if any(a.durum in ("hata", "kisiye") for a in uzak):
        return uzak
    var = Path(SISTEM_SSH).is_file() if ssh_var is None else ssh_var
    icerik = next((a for a in uzak if a.ad == "icerik"), None)
    sonuc = [a for a in uzak if a.ad != "icerik"]
    g = git or _yerel_git
    yerel_a = _yerel_adimlar(m, yerel, g, var)
    sonuc += yerel_a
    if icerik is not None and not any(a.durum in ("hata", "kisiye") for a in yerel_a):
        sonuc.append(_ilk_itme(m, yerel, g, icerik))
    return sonuc


def _ilk_itme(m: Makine, yerel: Path, git: Any, icerik: Adim) -> Adim:
    """MOT-KOS-105i: kurulumdan sonra uzak kök boş kalmasın. Uzak depoda commit yoksa yerel HEAD uzağın çalışılan
    dalına itilir; `updateInstead` çalışma ağacını doldurur. Commit varsa itilmez (uzaktaki işin üstüne yazılmaz)."""
    if icerik.durum != "bos":
        return Adim("ilk-itme", "var", f"uzak depoda commit var ({icerik.ayrinti or 'dal ?'}); itilmedi")
    dal = icerik.ayrinti.strip()
    if not _DAL_ADI.match(dal) or ".." in dal:
        return Adim("ilk-itme", "hata", f"uzak çalışılan dal okunamadı ({dal or 'boş'})")
    k, c = git(yerel, ["rev-parse", "--verify", "-q", "HEAD"])
    if k != 0:
        return Adim("ilk-itme", "hata", "yerelde commit yok; önce commit, sonra bu komutu yeniden çalıştır")
    k, c = git(yerel, ["push", m.ad, f"HEAD:refs/heads/{dal}"])
    if k != 0:
        son = (c or "git push başarısız").strip().splitlines()
        return Adim("ilk-itme", "hata", f"itilemedi: {son[-1][:160] if son else 'git push başarısız'}")
    k, c = git(yerel, ["status", "--porcelain"])
    ek = " · commit'lenmemiş yerel değişiklik gitmedi" if k == 0 and c.strip() else ""
    return Adim("ilk-itme", "yapildi", f"HEAD -> {m.ad}/{dal}{ek}")


_KISIYE = {
    "ssh": "Uzak makinede OpenSSH sunucusu açık olmalı (yönetici: `Start-Service sshd`, "
    "`Set-Service sshd -StartupType Automatic`) "
    "ve bu makinenin açık anahtarı kullanıcının `authorized_keys` dosyasına eklenmeli "
    "(yönetici hesabıysa `C:\\ProgramData\\ssh\\administrators_authorized_keys`). Sonra `yh makine denetle` ile dene.",
    "git": "Uzak makinede git kurulmalı (yönetici gerekebilir); kurunca bu komutu yeniden çalıştır.",
    "ssh-komutu": "Yönetici: Ayarlar > Uygulamalar > Seçmeli özellikler > OpenSSH İstemcisi; sonra bu komutu yeniden çalıştır.",
}


def kur_raporu(m: Makine, adimlar: list[Adim]) -> str:
    etiket = {"olustu": "YAPILDI", "yapildi": "YAPILDI", "var": "zaten var", "hata": "HATA", "kisiye": "KİŞİYE"}
    s = [f"makine {m.ad} ({m.ssh}) kurulum:"]
    for a in adimlar:
        ek = f" · {a.ayrinti}" if a.ayrinti else ""
        s.append(f"  {etiket.get(a.durum, a.durum)}  {_ADIM_AD.get(a.ad, a.ad)}{ek}")
    for a in adimlar:
        if a.durum == "kisiye" and a.ad in _KISIYE:
            s.append(f"kişiye ({a.ad}): {_KISIYE[a.ad]}")
    kotu = [a for a in adimlar if a.durum in ("hata", "kisiye")]
    s.append("sonuç: " + (f"tamamlanmadı ({len(kotu)} adım)" if kotu else "kurulu"))
    return "\n".join(s)
