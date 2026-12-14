"""`yh eko saglik git` — Gitea kurulum sağlık denetimi (EKO-GIT-3c). `yh doktor` — genel sağlık (P31): son test, gece
koşusu, takılı işler, disk, olay günlüğü, OmniRoute / OpenCode / LM Studio, son yedek ve deneme."""

from __future__ import annotations

import contextlib
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple
from urllib.parse import urlsplit

from ..ayar import Ayar, eko_oku
from ..hata import YhHata
from ..ortam import GITEA_HOST
from ..saglayici import git_calistir, saglayici_oku


class SaglikSonucu(NamedTuple):
    servis: str
    http: str
    ssh: str
    surum: str
    temiz: bool
    uzak: str = "denetlenmiyor"


def _servis_durum(isim: str) -> str:
    try:
        c = subprocess.run(
            ["sc.exe", "query", isim],
            capture_output=True, text=True, errors="replace", timeout=5,
        )
        if "RUNNING" in c.stdout:
            return "çalışıyor"
        if "STOPPED" in c.stdout:
            return "durdurulmuş"
        return "bilinmiyor"
    except Exception as e:
        return f"hata: {e}"


def _http_durum(url: str, zaman_asimi: int = 3) -> str:
    try:
        with urllib.request.urlopen(url, timeout=zaman_asimi) as r:
            return f"{r.status} OK"
    except urllib.error.HTTPError as e:
        return f"{e.code} {e.reason}"
    except Exception as e:
        return f"bağlantı hatası: {e}"


def _surum_al(api_url: str, zaman_asimi: int = 3) -> str:
    try:
        with urllib.request.urlopen(api_url, timeout=zaman_asimi) as r:
            d = json.loads(r.read())
            return str(d.get("version", "bilinmiyor"))
    except Exception:
        return "bilinmiyor"


def _ssh_ls_remote(host: str, port: int, zaman_asimi: int = 5) -> str:
    try:
        c = subprocess.run(
            ["git", "ls-remote", f"ssh://git@{host}:{port}/"],
            capture_output=True, text=True, timeout=zaman_asimi,
        )
        if c.returncode == 0 or "repository" in c.stderr.lower():
            return "OK"
        return f"hata: {c.stderr.strip()[:80]}"
    except Exception as e:
        return f"hata: {e}"


def _uzak_durum(kok: Path, gitea_host: str) -> str:
    """Sağlayıcı gitea iken `origin` Gitea mı ve ana dalı `github` uzağıyla aynı mı (EKO-KSF-27)."""
    if saglayici_oku(kok) != "gitea":
        return "denetlenmiyor"
    kod, url, _ = git_calistir(kok, "config", "--get", "remote.origin.url")
    if kod != 0 or not url:
        return "uyarı: origin uzağı yok"
    # `ssh://git@ad:port/…` ya da kısa `git@ad:yol` biçimi
    host = urlsplit(url).hostname if "://" in url else url.split(":", 1)[0].rsplit("@", 1)[-1]
    if (host or "").lower() not in {GITEA_HOST, gitea_host.lower()}:
        return "uyarı: saglayici = gitea ama origin Gitea değil (git remote -v)"
    if git_calistir(kok, "config", "--get", "remote.github.url")[0] != 0:
        return "OK"
    uclar = {}
    for ad in ("origin", "github"):
        kod, cikti, _ = git_calistir(kok, "ls-remote", ad, "refs/heads/main", "refs/heads/master", zaman=15)
        if kod != 0:
            return f"uyarı: {ad} ana dalı okunamadı"
        uclar[ad] = cikti
    if uclar["origin"] != uclar["github"]:
        return "uyarı: origin (Gitea) ile github ana dalı farklı"
    return "OK"


def git_saglik(kok: Path) -> SaglikSonucu:
    """Gitea kurulumunu denetler: servis, HTTP 200, SSH ls-remote, sürüm, origin. Adres ve port `[eko]`'dan."""
    eko = eko_oku(kok)
    if eko.gitea_adres is None or eko.ssh_port is None:
        raise YhHata("ekosistem ayarı yok: .yolharitasi.toml [eko] gitea_adres ve ssh_port yaz")
    servis = _servis_durum(eko.gitea_servis) if eko.gitea_servis else "denetlenmiyor"
    http = _http_durum(eko.gitea_adres)
    surum = _surum_al(f"{eko.gitea_adres}/api/v1/version")
    ssh = _ssh_ls_remote(urlsplit(eko.gitea_adres).hostname or "", eko.ssh_port)
    uzak = _uzak_durum(kok, urlsplit(eko.gitea_adres).hostname or "")
    temiz = (
        (eko.gitea_servis is None or servis == "çalışıyor")
        and http.startswith("200")
        and surum != "bilinmiyor"
        and ssh == "OK"
        and not uzak.startswith("uyarı")
    )
    return SaglikSonucu(servis=servis, http=http, ssh=ssh, surum=surum, temiz=temiz, uzak=uzak)


def metin(s: SaglikSonucu) -> str:
    satırlar = [
        f"servis: {s.servis}",
        f"http: {s.http}",
        f"ssh: {s.ssh}",
        f"surum: {s.surum}",
        f"uzak: {s.uzak}",
    ]
    return "\n".join(satırlar)


# --- yh doktor (P31): genel sağlık ---------------------------------------------------------------------------------------
# Her denetim tek işlevdir: `(ayar, saat) -> Bulgu`. `DENETIMLER` listesine eklenen yeni denetim kendiliğinden koşar.
# Durum: `iyi` · `yok` (parça henüz kurulmamış; sorun değil, bilgi) · `uyari` · `kritik`. Sorunun önerisi tek satır Türkçe.

IYI, YOK, UYARI, KRITIK = "iyi", "yok", "uyari", "kritik"
HENUZ_YOK = "henüz yok"
HER_SEY_YOLUNDA = "Her şey yolunda"
DISK_UYARI_GB, DISK_KRITIK_GB = 10.0, 2.0
GUNLUK_UYARI_KAT = 3  # canlı olay günlüğü arşiv eşiğinin bu katını aştıysa arşivleme işlemiyor
GUNLUK_TOPLAM_UYARI = 200 * 1024 * 1024
YEDEK_UYARI_SN, YEDEK_KRITIK_SN = 2 * 86400, 7 * 86400
DENEME_UYARI_SN = 14 * 86400
TEST_UYARI_SN = 7 * 86400
OMNIROUTE_PORT, LMSTUDIO_PORT = 20128, 1234
YEDEK_ONEK = "yh-yedek-"
YEDEK_ZAMANI = re.compile(r"-(\d{8}-\d{6})\.zip$")  # araclar/yedek.py ad biçimi
BILDIRIM_DOSYASI = "doktor_bildirim.json"


class Bulgu(NamedTuple):
    ad: str
    durum: str
    ozet: str
    oneri: str = ""

    @property
    def sorun(self) -> bool:
        return self.durum in (UYARI, KRITIK)

    def satir(self) -> str:
        isaret = {IYI: "✓", YOK: "·", UYARI: "!", KRITIK: "✗"}[self.durum]
        metin = f"{isaret} {self.ad}: {self.ozet}"
        return f"{metin} — Öneri: {self.oneri}" if self.sorun and self.oneri else metin


def _yas(saat: float, zaman: object) -> float | None:
    from datetime import datetime

    try:
        return saat - datetime.fromisoformat(str(zaman)).timestamp()
    except (TypeError, ValueError):
        return None


def _sure_metni(sn: float) -> str:
    if sn < 3600:
        return f"{max(1, int(sn // 60))} dk önce"
    if sn < 2 * 86400:
        return f"{int(sn // 3600)} saat önce"
    return f"{int(sn // 86400)} gün önce"


def _son_olay(olaylar: list[dict[str, Any]], *adlar: str) -> dict[str, Any] | None:
    return next((o for o in reversed(olaylar) if o.get("olay") in adlar), None)


def test_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    """Son tam takım (`kos_tam_takim` olayı)."""
    from .. import olay

    son = _son_olay(olay.oku(ayar.durum_dizini), "kos_tam_takim")
    if son is None:
        return Bulgu("testler", YOK, f"tam takım kaydı {HENUZ_YOK}")
    yas = _yas(saat, son.get("zaman"))
    ne_zaman = _sure_metni(yas) if yas is not None else "zamanı bilinmiyor"
    ozet = f"son tam takım {son.get('sonuc')}: {son.get('test', '?')} test, {son.get('basarisiz', '?')} başarısız ({ne_zaman})"
    if son.get("sonuc") != "geçti":
        return Bulgu("testler", KRITIK, ozet, "Düşen testleri `yh kos durum` ile gör, kök nedenini düzeltip takımı yeniden koş.")
    if yas is None or yas > TEST_UYARI_SN:
        return Bulgu("testler", UYARI, ozet, "Tam takımı yeniden koş: son sonuç bir haftadan eski.")
    return Bulgu("testler", IYI, ozet)


def gece_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    """Gece koşusu: sürücü yaşıyor mu, son çıkışın nedeni."""
    from .. import olay

    son = _son_olay(olay.oku(ayar.durum_dizini), "kos_devret", "kos_sur_bitti")
    if son is None:
        return Bulgu("gece koşusu", YOK, f"koşu kaydı {HENUZ_YOK}")
    if son.get("olay") == "kos_devret":
        pid = int(son.get("pid") or 0)
        if pid and olay.pid_canli(pid):
            return Bulgu("gece koşusu", IYI, f"sürüyor (pid {pid})")
        return Bulgu("gece koşusu", UYARI, f"sürücü (pid {pid}) yaşamıyor ama çıkış kaydı yok",
                     "Koşuyu `yh kos devret` ile yeniden başlat; ölü sürücü kendiliğinden kapatılır.")
    neden = " ".join(str(son.get("neden") or "-").split())
    yas = _yas(saat, son.get("zaman"))
    ozet = f"son koşu bitti: {neden[:120]}" + (f" ({_sure_metni(yas)})" if yas is not None else "")
    if any(iz in neden.lower() for iz in ("ölü sürücü", "takıl", "hata", "traceback")):
        return Bulgu("gece koşusu", UYARI, ozet, "Son koşunun günlüğüne `yh kos durum` ile bak, nedeni giderip yeniden başlat.")
    return Bulgu("gece koşusu", IYI, ozet)


def takili_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    """`[/]` maddelerden son olayı `ekip.BAYAT_SN`'den eski olanlar (zamanı bilinmeyen de takılı sayılır)."""
    from .. import olay
    from ..ekip import BAYAT_SN
    from ..harita import Harita
    from ..sahiplik import yapilanlar

    suren = yapilanlar(Harita.yukle(ayar))
    if not suren:
        return Bulgu("takılı işler", IYI, "yürüyen iş yok")
    son_zaman: dict[str, float] = {}
    for o in olay.oku(ayar.durum_dizini):
        if (kimlik := o.get("id")) and (yas := _yas(saat, o.get("zaman"))) is not None:
            son_zaman[str(kimlik)] = yas
    takili = [m for m in suren if son_zaman.get(m.id, BAYAT_SN + 1) > BAYAT_SN]
    if not takili:
        return Bulgu("takılı işler", IYI, f"{len(suren)} iş yürüyor, takılı yok")
    kodlar = ", ".join(str(m.kod) for m in takili[:5]) + (f" (+{len(takili) - 5})" if len(takili) > 5 else "")
    return Bulgu("takılı işler", UYARI, f"{len(takili)} iş {BAYAT_SN // 3600} saattir ilerlemiyor: {kodlar}",
                 "Sahibini `yh kos durum` ile gör; sahibi kapandıysa işi `yh kos sonraki --zorla` ile devral.")


def disk_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    """Projenin bulunduğu diskte boş yer."""
    import shutil

    try:
        bos = shutil.disk_usage(ayar.kok).free / 1024**3
    except OSError as e:
        return Bulgu("disk", UYARI, f"okunamadı ({type(e).__name__})", "Diskin bağlı ve erişilebilir olduğunu denetle.")
    ozet = f"{bos:.1f} GB boş".replace(".", ",")
    if bos < DISK_KRITIK_GB:
        return Bulgu("disk", KRITIK, ozet, "Yer aç: geçici dosyaları, eski yedekleri ve kullanılmayan çalışma ağaçlarını sil.")
    if bos < DISK_UYARI_GB:
        return Bulgu("disk", UYARI, ozet, "Yer azalıyor: geçici dosyaları ve eski yedekleri temizle.")
    return Bulgu("disk", IYI, ozet)


def gunluk_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    """Olay günlüğü: canlı dosya arşivleniyor mu, toplam boyut."""
    from .. import olay

    canli = ayar.durum_dizini / olay.GUNLUK
    boyut = canli.stat().st_size if canli.is_file() else 0
    toplam = boyut + sum(p.stat().st_size for p in olay.parcalar(ayar.durum_dizini) if p.is_file())
    ozet = f"canlı {boyut / 1024**2:.1f} MB, toplam {toplam / 1024**2:.1f} MB".replace(".", ",")
    if boyut > GUNLUK_UYARI_KAT * olay.ARSIV_ESIK:
        return Bulgu("olay günlüğü", UYARI, ozet, "Günlük arşivlenmiyor: .yolharitasi klasörünün yazma iznini denetle.")
    if toplam > GUNLUK_TOPLAM_UYARI:
        return Bulgu("olay günlüğü", UYARI, ozet, "Eski olay arşivlerini başka diske taşı ya da sıkıştır.")
    return Bulgu("olay günlüğü", IYI, ozet)


def port_acik(port: int, zaman_asimi: float = 0.5) -> bool:
    import socket

    try:
        with socket.create_connection(("127.0.0.1", port), timeout=zaman_asimi):
            return True
    except OSError:
        return False


def _arac_denetimi(ad: str, komut: str, port: int | None, oneri: str) -> Bulgu:
    """Komut da port da yoksa `henüz yok` (sorun değil). Komut var, port kapalıysa: kurulu ama çalışmıyor (uyarı)."""
    import shutil

    yol = shutil.which(komut)
    acik = port is not None and port_acik(port)
    if acik:
        return Bulgu(ad, IYI, f"çalışıyor (port {port})")
    if yol is None:
        return Bulgu(ad, YOK, HENUZ_YOK)
    if port is None:
        return Bulgu(ad, IYI, "kurulu")
    return Bulgu(ad, UYARI, f"kurulu ama çalışmıyor (port {port} kapalı)", oneri)


def omniroute_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    return _arac_denetimi("OmniRoute", "omniroute", OMNIROUTE_PORT, "OmniRoute'u başlat: `omniroute` komutunu çalıştır.")


def opencode_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    return _arac_denetimi("OpenCode", "opencode", None, "")


def lmstudio_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    return _arac_denetimi("LM Studio", "lms", LMSTUDIO_PORT, "LM Studio sunucusunu başlat: `lms server start`.")


def _yedek_hedefleri(ayar: Ayar) -> list[Path]:
    ham = ayar.ham.get("yedek", {}).get("hedefler", [])
    ham = [ham] if isinstance(ham, str) else ham
    return [Path(str(h)).expanduser() for h in ham if str(h).strip()] if isinstance(ham, list) else []


def yedek_denetimi(ayar: Ayar, saat: float) -> Bulgu:
    """Son yedek (`[yedek] hedefler` altındaki `yh-yedek-*.zip`) ve son deneme (`onbellek/yedek_deneme.json`)."""
    from datetime import datetime

    from ..katman import onbellek_dizini

    hedefler = _yedek_hedefleri(ayar)
    if not hedefler:
        return Bulgu("yedek", YOK, f"yedek ayarı {HENUZ_YOK} ([yedek] hedefler)")
    zamanlar: list[float] = []
    for h in hedefler:
        for p in h.glob(f"*/{YEDEK_ONEK}*.zip") if h.is_dir() else []:
            if m := YEDEK_ZAMANI.search(p.name):
                with contextlib.suppress(ValueError):
                    zamanlar.append(datetime.strptime(m.group(1), "%Y%m%d-%H%M%S").timestamp())
    deneme: dict[str, Any] = {}
    with contextlib.suppress(OSError, ValueError):
        deneme = json.loads((onbellek_dizini(ayar) / "yedek_deneme.json").read_text(encoding="utf-8"))
    if not zamanlar:
        return Bulgu("yedek", KRITIK, "hedeflerde yedek yok ya da hedefe erişilemiyor",
                     "Yedek al: `py -3.12 araclar/yedek.py al`; hedef diskin takılı olduğunu denetle.")
    yas = saat - max(zamanlar)
    ozet = f"son yedek {_sure_metni(yas)}"
    deneme_yas = _yas(saat, deneme.get("zaman")) if deneme else None
    ozet += f" · deneme {deneme.get('sonuc')} ({_sure_metni(deneme_yas)})" if deneme_yas is not None else " · deneme henüz yok"
    if deneme.get("sonuc") == "kaldi":
        return Bulgu("yedek", KRITIK, ozet + f": {deneme.get('neden', '-')}"[:160],
                     "Yedek açılmıyor ya da bozuk: yeni yedek al ve `araclar/yedek.py dene` ile doğrula.")
    if yas > YEDEK_KRITIK_SN:
        return Bulgu("yedek", KRITIK, ozet, "Bir haftadır yedek yok: hemen `araclar/yedek.py al` çalıştır.")
    if yas > YEDEK_UYARI_SN:
        return Bulgu("yedek", UYARI, ozet, "Yedek iki günden eski: zamanlanmış görevin çalıştığını denetle.")
    if deneme_yas is None or deneme_yas > DENEME_UYARI_SN:
        return Bulgu("yedek", UYARI, ozet, "Yedeği dene: `py -3.12 araclar/yedek.py dene`.")
    return Bulgu("yedek", IYI, ozet)


Denetim = Callable[[Ayar, float], Bulgu]
DENETIMLER: list[Denetim] = [
    test_denetimi,
    gece_denetimi,
    takili_denetimi,
    disk_denetimi,
    gunluk_denetimi,
    omniroute_denetimi,
    opencode_denetimi,
    lmstudio_denetimi,
    yedek_denetimi,
]


def doktor(ayar: Ayar, saat: float | None = None, denetimler: list[Denetim] | None = None) -> list[Bulgu]:
    """Denetimleri sırayla koşar; çöken denetim `uyari` bulgusu olur, öbürlerini durdurmaz."""
    simdi = time.time() if saat is None else saat
    sonuc: list[Bulgu] = []
    for d in DENETIMLER if denetimler is None else denetimler:
        ad = getattr(d, "__name__", "denetim").removesuffix("_denetimi")
        try:
            sonuc.append(d(ayar, simdi))
        except Exception as e:  # noqa: BLE001 — bir denetimin hatası raporu düşürmez
            ozet = f"denetlenemedi ({type(e).__name__}: {e})"[:160]
            sonuc.append(Bulgu(ad, UYARI, ozet, "Denetim çöktü: `yh doktor --json` çıktısıyla hatayı bildir."))
    return sonuc


def genel_durum(bulgular: list[Bulgu]) -> str:
    if any(b.durum == KRITIK for b in bulgular):
        return KRITIK
    return UYARI if any(b.durum == UYARI for b in bulgular) else IYI


def doktor_metni(bulgular: list[Bulgu]) -> str:
    sorunlar = [b for b in bulgular if b.sorun]
    if not sorunlar:
        bas = HER_SEY_YOLUNDA
    else:
        kritik = sum(1 for b in sorunlar if b.durum == KRITIK)
        bas = f"{len(sorunlar)} sorun" + (f" ({kritik} kritik)" if kritik else "")
    return "\n".join([bas, *(f"  {b.satir()}" for b in sorted(bulgular, key=lambda b: not b.sorun))])


def doktor_json(bulgular: list[Bulgu], bildirildi: bool = False) -> dict[str, Any]:
    durum = genel_durum(bulgular)
    return {
        "durum": durum,
        "ozet": HER_SEY_YOLUNDA if durum == IYI else doktor_metni(bulgular).splitlines()[0],
        "bildirim": bildirildi,
        "denetimler": [{**b._asdict(), "satir": b.satir()} for b in bulgular],
    }


def kritik_bildir(ayar: Ayar, bulgular: list[Bulgu], saat: float | None = None) -> bool:
    """Kritik bulgu varsa `kanal.gonder` ile kişiye gider. Aynı kritik küme aynı gün bir kez gider (her `yh doktor`
    çağrısı telefonu çaldırmasın); küme değişirse ya da gün dönerse yeniden gider. Gönderildiyse True."""
    from datetime import datetime

    from .. import kanal
    from ..katman import onbellek_dizini

    kritik = [b for b in bulgular if b.durum == KRITIK]
    if not kritik:
        return False
    gun = datetime.fromtimestamp(time.time() if saat is None else saat).date().isoformat()
    imza = f"{gun}|" + "|".join(f"{b.ad}:{b.ozet}" for b in kritik)
    yol = onbellek_dizini(ayar) / BILDIRIM_DOSYASI
    with contextlib.suppress(OSError, ValueError):
        if json.loads(yol.read_text(encoding="utf-8")).get("imza") == imza:
            return False
    kayit = {
        "kimlik": f"DOKTOR-{gun}",
        "proje": ayar.ad,
        "kok": str(ayar.kok),
        "tur": "doktor",
        "soru": f"yh doktor: {len(kritik)} kritik sorun · " + " · ".join(b.satir() for b in kritik),
        "oneri": "",
        "secenekler": [],
    }
    gitti = kanal.gonder(ayar, kayit)
    if gitti:
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps({"imza": imza, "zaman": gun}, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return gitti
