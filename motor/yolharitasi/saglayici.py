"""Sağlayıcı sınırı (MOT-VRM-6b-1): Claude'a bağlı dosya yerleri tek yerde.

Ayar dizini, oturum kaydı yolu ve hesap etiketi burada. Başka modül `~/.claude` ya da `CLAUDE_CONFIG_DIR` bilmez, buraya sorar.
Salt okuma; yalnız standart kitaplık.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from .olcum import skill_adi

VARSAYILAN_DIZIN = ".claude"


def ayar_dizini() -> Path:
    """Etkin Claude ayar dizini: `CLAUDE_CONFIG_DIR`, yoksa `~/.claude`."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / VARSAYILAN_DIZIN)


def tum_ayar_dizinleri() -> list[Path]:
    """Etkin dizin önde, ardından makinedeki bütün `~/.claude*` dizinleri (ikinci hesap dahil). Tekrarsız."""
    return list(dict.fromkeys([ayar_dizini(), *sorted(Path.home().glob(f"{VARSAYILAN_DIZIN}*"))]))


def proje_adi(kok: Path | str) -> str:
    """Claude'un proje dizin adı: yolun harf-rakam dışı her karakteri `-`."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(kok))


def kayit_tabanlari() -> list[Path]:
    """Oturum kaydı kök dizinleri (`<ayar>/projects`): etkin hesap önde, sonra öteki `~/.claude*` hesapları."""
    ana = ayar_dizini() / "projects"
    return list(dict.fromkeys([ana, *sorted(Path.home().glob(f"{VARSAYILAN_DIZIN}*/projects"))]))


def oturum_kaydi_yolu(kok: Path | str, oturum: str) -> Path | None:
    """Oturum kaydı: önce etkin hesapta proje dizini; yoksa bütün hesaplarda oturum kimliğine göre ara."""
    yol = ayar_dizini() / "projects" / proje_adi(kok) / f"{oturum}.jsonl"
    if yol.is_file():
        return yol
    for taban in kayit_tabanlari():
        try:
            for y in taban.glob(f"*/{oturum}.jsonl"):
                return y
        except OSError:
            continue
    return None


def hesap_etiketi() -> str:
    """Limit kaydının hesap etiketi: dizin adı (`.claude`); `.claude-<ad>-ikinci` gibi adlar `.claude-ikinci`."""
    d = os.environ.get("CLAUDE_CONFIG_DIR")
    return etiket(Path(d).name if d else "")


def etiket(ad: str) -> str:
    return f"{VARSAYILAN_DIZIN}-{ad.rsplit('-', 1)[1]}" if "-" in ad else ad or VARSAYILAN_DIZIN


def kanca_girdisi_oku() -> dict[str, Any]:
    """Claude kancasının stdin JSON'u. Boş, bozuk ya da nesne olmayan girdide `{}`."""
    try:
        ham = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        v = json.loads(ham) if ham.strip() else {}
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def oturum_kimligi(girdi: dict[str, Any], ortamdan: bool = True) -> str:
    """Kanca girdisinin `session_id`'si; `ortamdan` açıksa yoksa `CLAUDE_CODE_SESSION_ID`."""
    if ortamdan:
        return str(girdi.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    return str(girdi.get("session_id", ""))


def alt_oturum_mu() -> bool:
    """Sürücünün `claude -p` alt oturumu mu (`YH_KOS_SURUCU`): ana sohbetin kaydına karışmaz (MOT-KOS-20a)."""
    return bool(os.environ.get("YH_KOS_SURUCU"))


def karsilandi_yolu() -> Path:
    """Karşılama kaydı: etkin Claude ayar dizininde `yh-karsilandi.json`."""
    return ayar_dizini() / "yh-karsilandi.json"


# --- Ölçüm ve limit ayıklama (MOT-VRM-6b-3): `claude -p --output-format stream-json` çıktısı ---

LIMIT_ADI = {"five_hour": "5 saat", "seven_day": "hafta"}
Limitler = dict[str, dict[str, float | None]]


def _zaman(v: object) -> float | None:
    """resetsAt: epoch saniye / milisaniye ya da ISO metin -> epoch saniye (okunamazsa None)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) / 1000 if v > 1e11 else float(v)
    if isinstance(v, str):
        try:
            return _zaman(float(v))
        except ValueError:
            pass
        try:
            d = datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return None
        return (d if d.tzinfo else d.replace(tzinfo=UTC)).timestamp()
    return None


def _limit_bul(o: object, bulunan: Limitler) -> None:
    if isinstance(o, dict):
        ad = o.get("rateLimitType") or o.get("rate_limit_type") or o.get("type")
        u = o.get("utilization")
        if ad in LIMIT_ADI and isinstance(u, (int, float)) and not isinstance(u, bool):
            bulunan[str(ad)] = {
                "utilization": float(u) * 100 if u <= 1 else float(u),
                "resetsAt": _zaman(o.get("resetsAt", o.get("resets_at"))),
            }
        for k, v in o.items():
            if (
                k in LIMIT_ADI and isinstance(v, dict) and "type" not in v and "rateLimitType" not in v
            ):  # unifiedWindows: {five_hour: {…}}
                _limit_bul({**v, "rateLimitType": k}, bulunan)
            else:
                _limit_bul(v, bulunan)
    elif isinstance(o, list):
        for v in o:
            _limit_bul(v, bulunan)


def limit_ayikla(cikti: str) -> Limitler:
    """stream-json çıktısındaki rate_limit_event satırlarından five_hour / seven_day. Alan yoksa sessiz boş döner."""
    bulunan: Limitler = {}
    for satir in cikti.splitlines():
        satir = satir.strip()
        if not satir.startswith("{") or "rate_limit" not in satir:
            continue
        try:
            o = json.loads(satir)
        except ValueError:
            continue
        if isinstance(o, dict) and o.get("type") == "rate_limit_event":
            _limit_bul({k: v for k, v in o.items() if k != "type"}, bulunan)
    return bulunan


# MOT-VRM-2a: usage bileşenleri ayrı ölçülür (K-0179). `cache_creation` alt sözlüğü (5 dk / 1 sa) `cache_creation_input_tokens`
# toplamının dökümüdür, `output_tokens_details` de `output_tokens`ın: ikisi ayrıca sayılmaz.
BILESENLER = (
    ("girdi", "input_tokens"),
    ("cache_okuma", "cache_read_input_tokens"),
    ("cache_yazma", "cache_creation_input_tokens"),
    ("cikti", "output_tokens"),
)


def _bilesenler(u: object) -> dict[str, int]:
    if not isinstance(u, dict):
        return {ad: 0 for ad, _ in BILESENLER}
    return {ad: int(u.get(alan) or 0) for ad, alan in BILESENLER}


# MOT-VRM-2b (R-17): okuma araçlarının yol alanları; komut araçlarında komut metnindeki uzantılı sözcükler aday olur,
# yalnız depoda gerçekten var olan dosya sayılır (`paket_isabeti`).
_OKUMA_ARACLARI = {"Read": ("file_path",), "Grep": ("path",), "Glob": ("path",), "NotebookRead": ("notebook_path",)}
_KOMUT_ARACLARI = ("Bash", "PowerShell")
_YOL_ADAYI = re.compile(r"[\w.~/\\:-]*[\w-]\.[A-Za-z0-9]{1,8}\b")


def _okuma_adaylari(c: dict[str, Any]) -> list[str]:
    ad = str(c.get("name") or "")
    g = c.get("input")
    if not isinstance(g, dict):
        g = {}
    if ad in _OKUMA_ARACLARI:
        return [str(g[k]) for k in _OKUMA_ARACLARI[ad] if g.get(k)]
    if ad in _KOMUT_ARACLARI and isinstance(g.get("command"), str):
        return [t.strip("'\"`") for t in _YOL_ADAYI.findall(g["command"])]
    return []


def _kullanim_topla(olaylar: Iterator[object], ayrinti: bool = False) -> dict[str, Any] | None:
    """Claude Code olaylarından (stream-json ya da oturum kaydı satırları) araç çağrısı sayısı + token.
    `token` eski anlamıyla girdi + cache okuma + cache yazma (çıktı hariç). `result` olayının `usage`ı varsa toplam odur
    (model `modelUsage` anahtarlarından); yoksa asistan iletilerinin `usage`ı ileti kimliğiyle tekilleştirilip (aynı
    kimliğin son satırı) toplanır. `<synthetic>` gibi gerçek olmayan model adı sayılmaz. Asistan iletisi yoksa None.
    `ayrinti` (MOT-VRM-2a): bileşenler ve model de döner; yoksa eski biçim `{arac, token}` aynen korunur."""
    araclar: set[str] = set()
    iletiler: dict[str, dict[str, int]] = {}
    modeller: dict[str, str] = {}
    sonuc: dict[str, int] | None = None
    sonuc_modelleri: list[str] = []
    okunan: set[str] = set()
    skiller: set[str] = set()  # MOT-KOS-64a: bu denemede çağrılan skill adları (skill sağlığı)
    asistan = False
    for o in olaylar:
        if not isinstance(o, dict):
            continue
        if o.get("type") == "result" and isinstance(o.get("usage"), dict):
            sonuc = _bilesenler(o["usage"])
            if isinstance(o.get("modelUsage"), dict):
                sonuc_modelleri = sorted(str(k) for k in o["modelUsage"] if not str(k).startswith("<"))
        if o.get("type") != "assistant" or not isinstance(o.get("message"), dict):
            continue
        asistan = True
        ileti = o["message"]
        for c in ileti.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                araclar.add(str(c.get("id") or f"#{len(araclar)}"))
                if ayrinti:
                    okunan.update(_okuma_adaylari(c))
                    if (sk := skill_adi(c)) is not None:
                        skiller.add(sk)
        if isinstance(ileti.get("usage"), dict):
            kimlik = str(ileti.get("id") or f"#{len(iletiler)}")
            iletiler[kimlik] = _bilesenler(ileti["usage"])
            if (ad := str(ileti.get("model") or "")) and not ad.startswith("<"):
                modeller[kimlik] = ad
    if not asistan:
        return None
    b = sonuc if sonuc is not None else {ad: sum(x[ad] for x in iletiler.values()) for ad, _ in BILESENLER}
    olcum: dict[str, Any] = {"arac": len(araclar), "token": b["girdi"] + b["cache_okuma"] + b["cache_yazma"]}
    if not ayrinti:
        return olcum
    olcum.update(b, okunan=sorted(okunan))  # `okunan` ham aday listesi: olaya yazılmaz, `paket_isabeti`ne girer
    olcum["skill"] = sorted(skiller)  # boş liste = skill'siz deneme (skill sağlığının tabanı)
    if adlar := sonuc_modelleri or sorted(set(modeller.values())):
        olcum["model"] = ",".join(adlar)
    return olcum


def json_satirlari(metin: str) -> Iterator[object]:
    for satir in metin.splitlines():
        t = satir.strip()
        if t.startswith("{"):
            try:
                yield json.loads(t)
            except ValueError:
                continue


def kullanim_ayikla(cikti: str, ayrinti: bool = False) -> dict[str, Any] | None:
    """`claude -p --output-format stream-json` çıktısından madde ölçümü; okunamazsa None."""
    return _kullanim_topla(json_satirlari(cikti), ayrinti)


# --- Limit sorgusu (MOT-VRM-6b-3c): küçük `claude -p` çağrısının komutu ve ortamı ---


def limit_sorgu_komutu(claude: list[str]) -> list[str]:
    """Limit okumak için en küçük çağrı: `claude` komutu + stream-json çıktı (girdi `.`, araçsız, küçük model)."""
    return [*claude, "-p", "--output-format", "stream-json", "--verbose", "--model", "haiku", "--tools", ""]


def limit_sorgu_ortami(hesap: Path | None, temel: dict[str, str] | None = None) -> dict[str, str]:
    """Limit sorgusu alt oturumunun ortamı: kancalar ana sohbet kaydına karışmasın, hesap dizini verilmişse o hesap."""
    ortam = dict(os.environ if temel is None else temel)
    ortam["YH_KOS_SURUCU"] = "1"
    if hesap is not None:
        ortam["CLAUDE_CONFIG_DIR"] = str(hesap)
    return ortam


# --- Oturum başlatma (MOT-VRM-6b-4): `claude -p` komutu, bayraklar, hesap ortamı ---

HAFIF_ARACLAR = "Read,Edit,Write,Bash,Grep,Glob"


def claude_komutu(ham: str | None = None, ayar_degeri: str = "claude") -> list[str]:
    """`YH_CLAUDE` ortam değişkeni (ya da verilen `ham`) > `[kos] claude` ayarı (`ayar_degeri`) > `claude`."""
    metin = ham or os.environ.get("YH_CLAUDE") or ayar_degeri or "claude"
    parca = [p.strip('"') for p in shlex.split(metin, posix=os.name != "nt")]
    if len(parca) == 1 and (bulunan := shutil.which(parca[0])):
        parca[0] = bulunan
    return parca


def hafif_bayraklari(hafif: bool = True) -> list[str]:
    """Hafif kip: MCP, slash komutu / skill ve gereksiz araç tanımları açılış token'ına girmesin.
    `--bare` kullanılmaz: yalnız ANTHROPIC_API_KEY ile çalışır, abonelik girişi geçmez."""
    if not hafif:
        return []
    return ["--strict-mcp-config", "--disable-slash-commands", "--tools", HAFIF_ARACLAR]


def oturum_komutu(claude: list[str], model: str, efor: str, izin_kipi: str = "auto", hafif: bool = True) -> list[str]:
    """Yeni `claude -p` oturumunun komutu: istem stdin'den, stream-json çıktı, model, efor, izin kipi, hafif bayraklar."""
    komut = [*claude, "-p", "--output-format", "stream-json", "--verbose", "--model", model, "--effort", efor]
    komut += ["--permission-mode", izin_kipi]
    return komut + hafif_bayraklari(hafif)


def oturum_ortami(hesap: Path | None, temel: dict[str, str] | None = None) -> dict[str, str]:
    """Oturumun ortamı: `hesap` verilmişse `CLAUDE_CONFIG_DIR` o hesaba; yoksa claude kendi varsayılanıyla."""
    ortam = dict(os.environ if temel is None else temel)
    if hesap is not None:
        ortam["CLAUDE_CONFIG_DIR"] = str(hesap)
    return ortam


# ---------------------------------------------------------------------------
# Git sağlayıcı arayüzü (EKO-GIT-2a)
# ---------------------------------------------------------------------------

GIT_ZAMANI = 60


class GitSaglayici(Protocol):
    """Git işlemleri için ortak arayüz; `github` ve `gitea` uygulamaları bu protokolü karşılar."""

    def git_calistir(
        self, kok: Path, *argv: str, zaman: int = GIT_ZAMANI, ek_ortam: dict[str, str] | None = None
    ) -> tuple[int, str, str]: ...


class SubprocSaglayici:
    """Subprocess ile git komutu çalıştırır (hem github hem gitea için ortak taban)."""

    def git_calistir(
        self, kok: Path, *argv: str, zaman: int = GIT_ZAMANI, ek_ortam: dict[str, str] | None = None
    ) -> tuple[int, str, str]:
        ortam = {**os.environ, "GIT_TERMINAL_PROMPT": "0", **(ek_ortam or {})}
        try:
            r = subprocess.run(
                ["git", "-C", str(kok), *argv],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                check=False, timeout=zaman, stdin=subprocess.DEVNULL,
                env=ortam,
            )
        except subprocess.TimeoutExpired as e:
            return 1, "", f"zaman aşımı: {e}"
        except OSError as e:
            return 1, "", str(e)
        return r.returncode, r.stdout.strip(), r.stderr.strip()


class GithubSaglayici(SubprocSaglayici):
    """GitHub sağlayıcısı (gh, bugünkü davranış)."""


class GiteaSaglayici(SubprocSaglayici):
    """Gitea sağlayıcısı (REST v1, urllib; Forgejo da uyar) — subprocess tabanı, REST genişletme sonraki madde."""


_SAGLAYICI_TURLERI: dict[str, type[SubprocSaglayici]] = {
    "github": GithubSaglayici,
    "gitea": GiteaSaglayici,
}


def saglayici_oku(kok: Path) -> str:
    """`[git] saglayici` değeri `.yolharitasi.toml`'dan; ayar yoksa ya da okunamazsa boş dizi."""
    try:
        yol = kok / ".yolharitasi.toml"
        if yol.is_file():
            return str(tomllib.loads(yol.read_text("utf-8")).get("git", {}).get("saglayici", ""))
    except Exception:
        pass
    return ""


def saglayici_olustur(tur: str) -> SubprocSaglayici:
    """Tür adına göre git sağlayıcısı üretir; bilinmeyen ya da boş tur için `GithubSaglayici` döner."""
    return _SAGLAYICI_TURLERI.get(tur, GithubSaglayici)()


def git_calistir(
    kok: Path, *argv: str, zaman: int = GIT_ZAMANI, ek_ortam: dict[str, str] | None = None
) -> tuple[int, str, str]:
    """`[git] saglayici` ile yapılandırılmış sağlayıcı üzerinden git komutu çalıştırır.

    Ayar yoksa `GithubSaglayici` (mevcut davranış) devreye girer; davranış bit bit aynıdır.
    `ek_ortam` verilirse temel ortama eklenir (örn. commit kimliği için GIT_AUTHOR_NAME).
    """
    return saglayici_olustur(saglayici_oku(kok)).git_calistir(kok, *argv, zaman=zaman, ek_ortam=ek_ortam)
