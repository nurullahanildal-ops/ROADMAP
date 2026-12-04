"""MOT-KOS-104b (F-0060): uzak yuva işçisi. Ajan ikinci makinede çalışır, sonucu ana makine alır ve birleştirir.

Akış (yalnız kendi iş ağacında yürüyen iş uzağa gider):
1. İş ağacının HEAD'i gizli bilgi kapısından geçer, uzak makineye yeni bir dala (`yh/uzak/<ad>`) itilir (force yok).
2. Uzakta o dal için ayrı çalışma ağacı açılır; `claude -p` orada koşar. İstem ssh stdin'inden gider (K-0265), oturum adı
   `<makine>-yuva-K`, hesap makine ayarındaki `hesap`. Çıktı satır satır geri akar.
3. İş uzakta ana kimlikle commit'lenir (`Yh-Makine: <ad>` izi, K-0262); `_durum/` commit'e girmez.
4. Dal geri çekilir, yerel iş ağacı yalnız ileri sarılır; bundan sonrası bugünkü yol (birleştirme, yazma sınırı, kayıt).

Uzakta yh komutu yoktur: işçi kanıtını çıkışa `kanit:` satırı olarak yazar, maddeyi ana makine kapatır (`islem.bitti`).
Karar veren tek sürücü ana makinededir.

MOT-KOS-104c makine seçimi: kişi maddesi, `paralel:: hayir`, başka makineyi söyleyen `makine::` ve karşılanmayan `gerek::`
uzağa gitmez; makinenin `[makine.yuk]` eşikleri aşılmışsa (ya da okunamıyorsa) da gitmez. Engel `UzakHazirDegil` olur:
iş yerelde yürür.
"""

from __future__ import annotations

import contextlib
import re
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path

from . import kos, sahiplik, sira, uzak, uzak_ssh
from . import makine as makine_modulu
from . import yuva as yuva_modeli
from .ayar import Ayar
from .bicim import Madde
from .harita import Harita
from .hata import YhHata
from .makine import Makine, YukEsigi
from .saglayici import oturum_komutu

ArgvYap = Callable[[Makine, str], list[str]]
GIT_ZAMANI = 600
STDIN_SINIRI = 4096  # ssh stdin'ine bundan büyük istem yazılmaz: uzak betik `ReadToEnd`'de takılır (MOT-BAS-157)
_YH = re.compile(r"^YH\|(kod|hata)\|(.*)$")


class UzakHazirDegil(YhHata):
    """Uzakta hiçbir şey başlamadan engel çıktı (gizli bilgi, kimlik, itme): iş yerelde yürüyebilir."""


def dagit(ayar: Ayar, ev: Path | None = None) -> dict[int, Makine]:
    """Yuva numarası → makine. Yuva 1 hep yerel; sonrakiler açık makinelere `yuva` sayıları kadar sırayla dağılır.
    `cikti` klasörü olmayan makine iş almaz. `[kos] makineler` kapalıysa boş (makine dosyası okunmaz)."""
    yerler = [m for m in makine_modulu.yukle(ayar.ham, ev).values() if m.cikti for _ in range(m.yuva)]
    return dict(enumerate(yerler, 2))


def madde_engeli(h: Harita, madde: Madde, m: Makine) -> str:
    """Madde bu makineye gidemez mi? Dönüş: neden (boş: gidebilir). `makine::` ad listesidir; `gerek::` yeteneklerinin
    hepsi makinede olmalı."""
    if madde.deger("kisi") or sira.elle_oturum(madde) or (sira.dis_eylem(madde) and not sira.onayli(madde)):
        return "kişi maddesi uzağa gitmez"
    if (kapi := sira.kapi(h, madde, True)) and kapi.startswith("kapı: kişi"):
        return f"kişi maddesi uzağa gitmez ({kapi})"
    if sahiplik.paralel_hayir(madde):
        return "`paralel:: hayir` uzağa gitmez"
    adlar = {p.strip().strip("`").lower() for v in madde.alanlar.get("makine", []) for p in v.split(",") if p.strip()}
    if adlar and m.ad not in adlar:
        return f"`makine:: {', '.join(sorted(adlar))}` bu makine değil ({m.ad})"
    if eksik := uzak.gerekler(madde.alanlar) - {y.lower() for y in m.yetenek}:
        return f"{m.ad} makinesinde yetenek yok: {', '.join(sorted(eksik))}"
    return ""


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


def _surec_adi(ad: str) -> str:
    return ad.strip().lower().removesuffix(".exe")


def yuk_karari(e: YukEsigi, cikti: str) -> str:
    """`yuk_betigi` çıktısından karar. Dönüş: makine meşgulse neden (boş: iş gidebilir). Eşiği tanımlı ölçüm
    okunamadıysa da iş gitmez. Pili olmayan makine (`yok`) pil eşiğine takılmaz."""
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


def yuk_engeli(m: Makine, calistir: Callable[..., uzak_ssh.Sonuc] | None = None) -> str:
    """Yük koruması: eşik yoksa uzağa hiç sorulmaz."""
    if m.yuk == YukEsigi():
        return ""
    try:
        s = (calistir or uzak_ssh.calistir)(m, yuk_betigi(m.yuk), dizin=m.cikti or None)
    except YhHata as e:
        return f"yük ölçülemedi: {e}"
    if not s.tamam:
        return f"yük ölçülemedi: {(s.hata or s.cikti or f'kod {s.kod}')[-160:]}"
    return yuk_karari(m.yuk, s.cikti)


def secim_engeli(ayar: Ayar, m: Makine, kod: str) -> str:
    """İş bu makineye gitmeden önceki son kural: önce madde (yerel, bedava), sonra makinenin yükü."""
    h = Harita.yukle(ayar)
    madde = next((x for x in h.maddeler.values() if x.kod == kod), None)
    if madde is None:
        return f"madde bulunamadı: {kod}"
    return madde_engeli(h, madde, m) or yuk_engeli(m)


def _hesap_dizini(m: Makine) -> str:
    """Uzak hesabın `CLAUDE_CONFIG_DIR`i (PowerShell ifadesi). `hesap` boşsa boş: uzak claude kendi varsayılanıyla."""
    h = m.hesap.strip()
    if not h:
        return ""
    if h.startswith("~"):
        return "($env:USERPROFILE+" + uzak._ps(h[1:]) + ")"
    if "/" in h or "\\" in h:
        return uzak._ps(h)
    ad = h if h.startswith(".") else f".claude-{h}"
    return "(Join-Path $env:USERPROFILE " + uzak._ps(ad) + ")"


def hesap_etiketi(m: Makine) -> str:
    """Limit kaydının hesap etiketi; makine ayrı hesap tanımlamadıysa boş (yerel hesap)."""
    h = m.hesap.strip().replace("\\", "/").rstrip("/")
    if not h:
        return ""
    ad = h.rsplit("/", 1)[-1]
    return kos._etiket(ad if ad.startswith(".") else f".claude-{ad}")


def _yol(*parca: str) -> str:
    return "/".join(p.strip().replace("\\", "/").rstrip("/") for p in parca)


def agac_yolu(m: Makine, ad: str) -> str:
    return _yol(m.cikti, f"is-{ad}")


def betik(m: Makine, ad: str, kod: str, komut: list[str], oturum: str, kimlik: tuple[str, str], durum: str) -> str:
    """Uzak PowerShell betiği (kısa tutulur: kodlu betik sınırı). İstem stdin'den okunur."""
    p = uzak._ps
    hesap = _hesap_dizini(m)
    cagri = " ".join(p(x) for x in komut)
    kim = f"-c {p('user.name=' + kimlik[0])} -c {p('user.email=' + kimlik[1])}"
    mesaj = f"-m {p('yh kos iş: ' + kod)} -m {p('Yh-Makine: ' + m.ad)}"
    return f"""
$ErrorActionPreference='Continue'
$u=New-Object Text.UTF8Encoding($false);$OutputEncoding=$u
$istem=(New-Object IO.StreamReader([Console]::OpenStandardInput(),$u)).ReadToEnd()
$kok={p(_yol(m.kok))};$w={p(agac_yolu(m, ad))}
function Say($a,$s){{Write-Output ("YH|{{0}}|{{1}}" -f $a,(($s -join ' ') -replace '[\\r\\n]',' '))}}
git -C $kok worktree add $w {p(uzak.DAL_ONEKI + ad)} *> $null
if($LASTEXITCODE -ne 0){{Say hata 'calisma agaci acilamadi';Say kod 125;exit 0}}
Set-Location -LiteralPath $w
$env:CLAUDE_CODE_SESSION_ID={p(oturum)}
{f"$env:CLAUDE_CONFIG_DIR={hesap}" if hesap else ""}
try{{$istem | & {cagri} 2>&1 | ForEach-Object {{"$_"}};$k=$LASTEXITCODE}}catch{{Say hata $_.Exception.Message;$k=127}}
git add -A *> $null
git reset -q -- {p(durum)} *> $null
git diff --cached --quiet
if($LASTEXITCODE -ne 0){{
git {kim} commit -q {mesaj} *> $null
if($LASTEXITCODE -ne 0){{Say hata 'commit atilamadi, calisma agaci korundu';Say kod 126;exit 0}}}}
Set-Location -LiteralPath $kok
git -C $kok worktree remove --force $w *> $null
Say kod $k
"""


def istem_uyarla(istem: str, yerel_kokler: list[Path], agac: str) -> str:
    """Yerel kök yolları uzak çalışma ağacına çevrilir; sözleşmenin yh'ye dayanan maddeleri geçersiz kılınır."""
    for k in sorted({str(x) for x in yerel_kokler}, key=len, reverse=True):
        for bicim in (k, k.replace("\\", "/")):
            istem = istem.replace(bicim, agac)
    return (
        f"{istem}\n\n## Uzak işçi (yukarıdaki sözleşmenin önüne geçer)\n\n"
        f"- İkinci makinedesin; kök `{agac}` (şu anki dizin). Yalnız burada yaz.\n"
        "- `yh` komutu yok: `yh bitti`, `yh ara`, `yh sor`, `yh ekle` çalıştırma; `_durum/` klasörüne ve haritaya yazma. "
        "Commit etme.\n"
        "- Maddeyi bitirdiysen son satırdan önce tek satır `kanit: <test N/N · dosya: yol>` yaz (uydurma yok); "
        "maddeyi ana makine kapatır.\n"
        "- Son satır yine `durum: bitti | kapanmadı`; soru gerekiyorsa `durum: kapanmadı · <soru>`."
    )


def _git(kok: Path, *argv: str) -> tuple[int, str]:
    try:
        r = subprocess.run(
            ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace",
            check=False, timeout=GIT_ZAMANI, stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    return r.returncode, (r.stdout if r.returncode == 0 else r.stderr + r.stdout).strip()


def _ssh_argv(m: Makine, bt: str) -> list[str]:
    return uzak_ssh.argv(m, bt, dizin=m.cikti)


def _hazirla(ayar: Ayar, m: Makine, wt: Path, ad: str) -> tuple[str, str]:
    """Gizli bilgi kapısı, ana commit kimliği, dalı itme. Dönüş: (ad, e-posta)."""
    ad_k = _git(wt, "config", "user.name")[1].strip()
    posta = _git(wt, "config", "user.email")[1].strip()
    if not ad_k or not posta:
        raise UzakHazirDegil("uzak: yerel git kimliği (user.name / user.email) yok")
    if _git(wt, "remote", "get-url", m.ad)[0] != 0:
        raise UzakHazirDegil(f"uzak: git bağlantısı `{m.ad}` yok; önce `yh makine kur {m.ad}`")
    if (bulgu := uzak.gizli_tara(wt, uzak._yerel_git)) and not m.gizli_izin:  # 105e: makine başına kalıcı onay
        raise UzakHazirDegil(f"uzak: gizli bilgi uzağa gitmez ({len(bulgu)} bulgu): {'; '.join(bulgu[:3])}")
    k, c = _git(wt, "push", "-q", m.ad, f"HEAD:refs/heads/{uzak.DAL_ONEKI}{ad}")
    if k != 0:
        raise UzakHazirDegil(f"uzak: dal itilemedi: {(c or 'git push başarısız').splitlines()[-1][:160]}")
    return ad_k, posta


def _cek(m: Makine, wt: Path, ad: str, durum: str) -> str:
    """Uzak dalı iş ağacına yalnız ileri sararak al. Dönüş: hata metni (boş: alındı)."""
    dal = uzak.DAL_ONEKI + ad
    k, c = _git(wt, "fetch", "-q", m.ad, f"refs/heads/{dal}")
    if k != 0:
        return f"uzak dal {dal} çekilemedi: {c[-120:]}"
    k, c = _git(wt, "diff", "--name-only", "HEAD...FETCH_HEAD", "--", durum)
    if k != 0 or c:
        return f"uzak dal {dal} `{durum}` değiştiriyor ya da okunamadı; alınmadı"
    k, c = _git(wt, "merge", "-q", "--ff-only", "FETCH_HEAD")
    return "" if k == 0 else f"uzak dal {dal} ileri sarılamadı: {c[-120:]}"


def calistir(
    ayar: Ayar, m: Makine, kod: str, istem: str, model: str, efor: str, yuva: int, argv_yap: ArgvYap | None = None
) -> tuple[int, str]:
    """`ayar`: işin iş ağacı ayarı. Dönüş `esdongu.Calistir` ile aynı: (çıkış kodu, çıktı). Uzakta başlamadan önceki engel
    `UzakHazirDegil` olarak yükselir."""
    if engel := secim_engeli(ayar, m, kod):
        raise UzakHazirDegil(f"uzak: {engel}")
    wt = ayar.kod_kok
    ad = uzak.ad_dogrula(f"{re.sub(r'[^a-z0-9_-]', '-', kod.lower())}-{time.time_ns():x}")
    durum = ayar.durum_dizini.resolve().relative_to(ayar.kok.resolve()).as_posix()
    kip = str(ayar.ham.get("kos", {}).get("izin_kipi", "auto"))
    komut = oturum_komutu(["claude"], model, efor, kip, bool(ayar.ham.get("kos", {}).get("hafif", True)))
    sn = int(ayar.ham.get("kos", {}).get("oturum_sn", 3600))
    oturum = yuva_modeli.oturum_adi(yuva, m.ad)
    istem = istem_uyarla(istem, [ayar.kok, wt], agac_yolu(m, ad))
    if (boyut := len(istem.encode("utf-8"))) > STDIN_SINIRI:  # dal itilmeden, ssh açılmadan (MOT-BAS-157)
        raise UzakHazirDegil(f"uzak: istem {boyut} bayt, ssh stdin sınırı {STDIN_SINIRI}; uzak betik takılır")
    kimlik = _hazirla(ayar, m, wt, ad)
    argv = (argv_yap or _ssh_argv)(m, betik(m, ad, kod, komut, oturum, kimlik, durum))
    try:
        p = subprocess.Popen(  # noqa: S603
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
        )
    except OSError as e:
        raise UzakHazirDegil(f"uzak: ssh başlatılamadı: {e}") from e
    with contextlib.suppress(OSError, ValueError):
        yuva_modeli.pid_yaz(ayar, yuva, p.pid)
    asildi = threading.Event()

    def kes() -> None:
        asildi.set()
        with contextlib.suppress(OSError):
            p.kill()

    def girdi() -> None:
        with contextlib.suppress(OSError, ValueError):
            assert p.stdin is not None
            p.stdin.write(istem)
            p.stdin.close()

    sayac = threading.Timer(sn, kes)
    sayac.start()
    threading.Thread(target=girdi, daemon=True).start()
    satirlar: list[str] = []
    uzak_kod: int | None = None
    hatalar: list[str] = []
    try:
        assert p.stdout is not None
        for satir in p.stdout:
            if isaret := _YH.match(satir.rstrip("\r\n")):
                if isaret.group(1) == "hata":
                    hatalar.append(isaret.group(2).strip())
                elif isaret.group(2).strip().lstrip("-").isdigit():
                    uzak_kod = int(isaret.group(2))
                continue
            satirlar.append(satir)
            for arac, ayrinti in kos._satir_adimlari(satir):
                yuva_modeli.arac(ayar, yuva, arac, ayrinti)
            if kos._satir_sonuc_mu(satir):
                yuva_modeli.arac_bitti(ayar, yuva)
        p.stdout.close()
        rc = p.wait()
    finally:
        sayac.cancel()
    cikti = "".join(satirlar)
    if asildi.is_set():
        return 124, f"{cikti}\nuzak {m.ad}: zaman aşımı ({sn} sn)"
    if uzak_kod is None:
        return rc or 1, f"{cikti}\nuzak {m.ad}: sonuç alınamadı (ssh çıkış kodu {rc})"
    hata = _cek(m, wt, ad, durum)
    if hata:
        hatalar.append(hata)
    sonuc = uzak_kod or (1 if hatalar else 0)
    if hatalar:
        cikti = f"{cikti}\nuzak {m.ad}: {'; '.join(hatalar)}"
    return sonuc, cikti


def kapanis(cikti: str) -> str:
    """Uzak işçinin `durum: bitti` ile bitirdiği çıktıdaki son `kanit:` satırı; bitmediyse ya da kanıt yoksa boş."""
    satir = [s.strip().strip("`*").strip() for s in kos._sonuc_metni(cikti).splitlines() if s.strip()]
    if not satir or not re.match(r"durum:\s*bitti\b", satir[-1]):
        return ""
    for s in reversed(satir[:-1]):
        if s.lower().startswith(("kanit:", "kanıt:")):
            return s.split(":", 1)[1].strip()
    return ""


def madde_kapat(ayar: Ayar, kimlik: str, cikti: str, oturum: str) -> str:
    """Uzak işçinin kanıtıyla maddeyi ana makinede kapat (bugünkü kanıt denetimi). Dönüş: kapanmadıysa neden."""
    from . import islem

    kanit = kapanis(cikti)
    if not kanit:
        return "uzak işçi kanıtla bitirmedi"
    try:
        with kos._ortam_gecici("CLAUDE_CODE_SESSION_ID", oturum):
            islem.bitti(ayar, kimlik, kanit)
    except YhHata as e:
        return f"uzak kanıt reddedildi: {e}"[:200]
    return ""
