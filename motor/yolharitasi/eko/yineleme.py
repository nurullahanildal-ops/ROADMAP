"""EKO-IDX-9: taban görevlerini başlangıç commit'indeki kopyada yeni oturum olarak yineleyen sürücü.

`yh eko yinele <taban.json> <tablo.md> [--gorev X] [--kuru]`
- `taban.json`: `[{"gorev", "oturum", "model": [..]}]`; görev metni o oturum kaydının ilk kullanıcı iletisi.
- `tablo.md`: `| görev | `commit` | …` satırları (başlangıç commit'i).

Her görev depo dışında ayrı bir `git worktree` kopyasında koşar; metindeki eski kök kopyanın yoluyla değiştirilir.
Maddede `surucu:: eko yinele <taban.json> <tablo.md>` varsa koşu sürücüsü komutu işçiden önce kendisi koşar
(`surucu_eki`, EKO-IDX-10): oturum açamayan işçi yalnız sonucu alır.

Bütün görevlerin girdisi doğrulanmadan hiçbir oturum başlamaz. Oturumda git ağ / dosya aktarımı kapalıdır
(`protocol.allow=never`): kopya depoyla aynı uzakları paylaşır. Kopyalar silinmez. Ölçüm yapmaz, oturum kimliğini kaydeder.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

import yolharitasi

from .. import saglayici
from ..ayar import Ayar
from ..harita import Harita
from ..hata import YhHata
from . import baglam

Calistir = Callable[[list[str], str, Path, dict[str, str], int], "tuple[int, str]"]

EFOR = "medium"
INDEKS_EKI = (
    "\n\nİndeks: dosya okumadan önce yeri bul: "
    '`PYTHONPATH="{motor}" py -3.12 -m yolharitasi --kok "{kopya}" eko ara <sembol>`\n'
)


class Gorev(NamedTuple):
    gorev: str
    commit: str
    model: str
    efor: str
    metin: str
    eski_kok: str


def _ilk_ileti(yol: Path) -> str:
    with yol.open(encoding="utf-8", errors="replace") as f:
        for satir in f:
            try:
                k = json.loads(satir)
            except ValueError:
                continue
            m = k.get("message") if isinstance(k, dict) and k.get("type") == "user" else None
            icerik = m.get("content") if isinstance(m, dict) else None
            if isinstance(icerik, list):
                icerik = "\n".join(str(b.get("text", "")) for b in icerik if isinstance(b, dict))
            if isinstance(icerik, str) and icerik.strip():
                return icerik
    return ""


def _git(kok: Path, *a: str) -> tuple[int, str]:
    p = subprocess.run(  # noqa: S603
        ["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300
    )
    return p.returncode, (p.stdout + p.stderr).strip()


def gorevler_oku(ayar: Ayar, taban: Path, tablo: Path, secilen: list[str] | None = None) -> list[Gorev]:
    """Taban kaydı + commit tablosu + oturum metinleri. Eksik olan her girdide `YhHata`."""
    try:
        satirlar = json.loads(taban.read_text(encoding="utf-8"))
        commitler = dict(  # ilk satır geçer: sonraki sonuç tablolarında aynı sütunda oturum kimliği durur
            re.findall(r"^\|\s*([\w-]+)[^|\n]*\|\s*`([0-9a-f]{7,40})`", tablo.read_text(encoding="utf-8"), re.MULTILINE)[::-1]
        )
        kayitlar = {str(s["gorev"]): (str(s["oturum"]), str(s["model"][0])) for s in satirlar}
    except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
        raise YhHata(f"taban ya da tablo okunamadı: {e!r}") from e
    if yok := sorted(set(secilen or []) - set(kayitlar)):
        raise YhHata(f"tabanda olmayan görev: {', '.join(yok)}")
    gorevler = []
    for ad, (oturum, model) in kayitlar.items():
        if secilen and ad not in secilen:
            continue
        commit = commitler.get(ad)
        if not commit or _git(ayar.kod_kok, "cat-file", "-e", f"{commit}^{{commit}}")[0]:
            raise YhHata(f"{ad}: başlangıç commit'i tabloda ya da depoda yok")
        kayit = saglayici.oturum_kaydi_yolu(ayar.kok, oturum)
        metin = _ilk_ileti(kayit) if kayit else ""
        if not metin:
            raise YhHata(f"{ad}: oturum kaydı ya da görev metni yok: {oturum}")
        kok = re.search(r"^kök:\s*(.+?)\s+·", metin, re.MULTILINE)
        if not kok:
            raise YhHata(f"{ad}: görev metninde kök satırı yok; oturum asıl depoya yazabilir, başlatılmadı")
        efor = re.search(r"\befor:\s*([a-z]+)", metin)
        gorevler.append(Gorev(ad, commit, model, efor.group(1) if efor else EFOR, metin, kok.group(1)))
    return gorevler


def indeks_satirlari(ayar: Ayar, g: Gorev, kopya: Path) -> list[str]:
    """EKO-IDX-12: eski kopyanın indeksinden okunacak satırlar; görevin dosyaları henüz yoksa başlığıyla aranır."""
    alan = {a: m.group(1).strip() if (m := re.search(rf"^{a}:(.+)$", g.metin, re.MULTILINE)) else ""
            for a in ("görev", "dosyalar")}
    dosyalar = [d.strip() for d in alan["dosyalar"].split(",") if d.strip()]
    return baglam.paket_satirlari(ayar.kok, kopya, dosyalar, alan["görev"]) or baglam.paket_satirlari(
        ayar.kok, kopya, [], alan["görev"]
    )


def istem(g: Gorev, kopya: Path, motor: Path, satirlar: list[str]) -> str:
    """Eski kök (iki ayraçla, büyük / küçük harf ayrımsız) kopyanın yoluyla değişir; indeks satırları ve cümlesi eklenir."""
    parcalar = [re.escape(p) for p in re.split(r"[\\/]+", g.eski_kok.rstrip("\\/"))]
    desen = r"[\\/]+".join(parcalar) + r"(?![\w-])"
    metin = re.sub(desen, lambda _: kopya.as_posix(), g.metin, flags=re.IGNORECASE)
    ek = "\n".join(["", *satirlar]) if satirlar else ""
    return metin + ek + INDEKS_EKI.format(motor=motor.as_posix(), kopya=kopya.as_posix())


def ortam(hesap: Path | None, kopya: Path) -> dict[str, str]:
    o = saglayici.oturum_ortami(hesap)
    o["YH_KOS_SURUCU"] = "1"
    o["PYTHONPATH"] = str(kopya / "motor")  # görevin kendi komut ve testleri eski kodla koşar, asıl depoyla değil
    for ad in ("YH_KOK", "CLAUDE_CODE_SESSION_ID"):
        o.pop(ad, None)
    n = int(o.get("GIT_CONFIG_COUNT") or 0)
    o.update({f"GIT_CONFIG_KEY_{n}": "protocol.allow", f"GIT_CONFIG_VALUE_{n}": "never", "GIT_CONFIG_COUNT": str(n + 1)})
    return o


def _calistir(komut: list[str], metin: str, cwd: Path, env: dict[str, str], sn: int) -> tuple[int, str]:
    try:
        p = subprocess.run(  # noqa: S603
            komut, input=metin, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=sn,
        )
    except subprocess.TimeoutExpired as e:
        cikti = e.stdout or ""
        return 124, cikti.decode("utf-8", "replace") if isinstance(cikti, bytes) else cikti
    except OSError as e:
        return 127, f"claude başlatılamadı: {e}"
    return p.returncode, p.stdout


def sonuc_ayikla(cikti: str) -> tuple[str, int]:
    """stream-json çıktısından oturum kimliği ve `eko ara` içeren Bash çağrısı sayısı."""
    oturum, cagri = "", 0
    for k in saglayici.json_satirlari(cikti):
        if not isinstance(k, dict):
            continue
        oturum = oturum or str(k.get("session_id") or "")
        m = k.get("message") if k.get("type") == "assistant" else None
        for b in (m.get("content") or []) if isinstance(m, dict) else []:
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash":
                cagri += "eko ara " in str((b.get("input") or {}).get("command", ""))
    return oturum, cagri


def yinele(
    ayar: Ayar,
    taban: Path,
    tablo: Path,
    *,
    gorevler: list[str] | None = None,
    kuru: bool = False,
    kopya_koku: Path | None = None,
    calistir: Calistir = _calistir,
) -> list[dict[str, Any]]:
    """Görevleri sırayla yineler; her biten oturum `_durum/eko/yineleme.jsonl`ye hemen yazılır."""
    secili = gorevler_oku(ayar, taban, tablo, gorevler)
    if kuru:
        return [{"gorev": g.gorev, "commit": g.commit, "model": g.model, "efor": g.efor} for g in secili]
    from ..kos import claude_komutu, hesap_sec

    kos = ayar.ham.get("kos", {})
    koku = (kopya_koku or Path(tempfile.gettempdir()) / "yh-yineleme").resolve()
    koku.mkdir(parents=True, exist_ok=True)
    motor = Path(yolharitasi.__file__).resolve().parent.parent
    gunluk = ayar.durum_dizini / "eko" / "yineleme.jsonl"
    gunluk.parent.mkdir(parents=True, exist_ok=True)
    sonuclar = []
    for g in secili:
        kopya = Path(tempfile.mkdtemp(prefix=f"{g.gorev}-", dir=koku))
        rc, hata = _git(ayar.kod_kok, "worktree", "add", "--detach", str(kopya), g.commit)
        if rc:
            raise YhHata(f"{g.gorev}: kopya açılamadı: {hata}")
        komut = saglayici.oturum_komutu(
            claude_komutu(ayar), g.model, g.efor, str(kos.get("izin_kipi", "auto")), bool(kos.get("hafif", True))
        )
        if not (satirlar := indeks_satirlari(ayar, g, kopya)):
            raise YhHata(f"{g.gorev}: eski kopyadan indeks satırı çıkmadı; oturum ölçüme sayılmazdı, başlatılmadı")
        donus, cikti = calistir(
            komut, istem(g, kopya, motor, satirlar), kopya, ortam(hesap_sec(ayar), kopya), int(kos.get("oturum_sn", 3600))
        )
        oturum, cagri = sonuc_ayikla(cikti)
        s = {
            "gorev": g.gorev,
            "commit": g.commit,
            "model": g.model,
            "oturum": oturum,
            "donus": donus,
            "indeks_cagrisi": cagri,
            "indeks_satiri": sum(x.startswith("indeks: ") for x in satirlar),
            "kopya": kopya.as_posix(),
        }
        with gunluk.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
        sonuclar.append(s)
    return sonuclar


def metin(sonuclar: list[dict[str, Any]]) -> str:
    satirlar = []
    for s in sonuclar:
        satir = f"{s['gorev']} · {s['commit']} · {s['model']}"
        if "oturum" in s:
            satir += f" · oturum {s['oturum'] or '?'} · dönüş {s['donus']} · indeks çağrısı {s['indeks_cagrisi']}"
            satir += f" · indeks satırı {s.get('indeks_satiri', 0)}"
            if s["donus"] or not s.get("indeks_satiri"):
                satir += " · ÖLÇÜME SAYILMAZ"
        satirlar.append(satir)
    return "\n".join(satirlar)


def _olcumu_olan(gunluk: Path) -> dict[tuple[str, str], dict[str, Any]]:
    """Günlükte ölçüme sayılan (dönüş 0, isteme indeks satırı girmiş) oturumu olan (görev, commit) çiftleri."""
    try:
        satirlar = gunluk.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    olan = {}
    for satir in satirlar:
        try:
            s = json.loads(satir)
            if not s["donus"] and s["indeks_satiri"]:
                olan[(s["gorev"], s["commit"])] = s
        except (ValueError, KeyError, TypeError):
            continue
    return olan


def _surucu_komutu(ayar: Ayar, komut: str, calistir: Calistir, kopya_koku: Path | None) -> list[dict[str, Any]]:
    """Yalnız `eko yinele <taban> <tablo>` koşulur: alan harita notundan gelir, serbest komut çalıştırılmaz."""
    parcalar = komut.split()
    if len(parcalar) != 4 or parcalar[:2] != ["eko", "yinele"]:
        raise YhHata(f"sürücü komutu izinli değil: {komut[:80]} (yalnız `eko yinele <taban.json> <tablo.md>`)")
    kok = ayar.kod_kok.resolve()
    taban, tablo = ((kok / x).resolve() for x in parcalar[2:])
    if not (taban.is_relative_to(kok) and tablo.is_relative_to(kok)):
        raise YhHata("sürücü komutunun dosyası depo dışı")
    from ..kos import canli_nabiz

    gunluk = ayar.durum_dizini / "eko" / "yineleme.jsonl"
    sonuclar = []
    for g in gorevler_oku(ayar, taban, tablo):
        if not (s := _olcumu_olan(gunluk).get((g.gorev, g.commit))):
            canli_nabiz(ayar, None, f"sürücü komutu: {g.gorev} yeni oturumda")  # her oturum ayrı nabız: takıldı sanılmaz
            (s,) = yinele(ayar, taban, tablo, gorevler=[g.gorev], kopya_koku=kopya_koku, calistir=calistir)
        sonuclar.append(s)
    return sonuclar


def surucu_eki(ayar: Ayar, istem: str, *, calistir: Calistir = _calistir, kopya_koku: Path | None = None) -> str:
    """İşçi paketindeki maddede `surucu::` varsa komutu koşar ve sonucu pakete ekler; yoksa paketi aynen döner.

    Teşhis turunda koşmaz. Hata sürücüyü durdurmaz, pakete yazılır."""
    m = re.search(r"^PAKET (\S+)", istem, re.MULTILINE)
    if not m or "görev: TEŞHİS" in istem:
        return istem
    madde = next((x for x in Harita.yukle(ayar).maddeler.values() if x.kod == m.group(1)), None)
    komut = next(iter(madde.alanlar.get("surucu", [])), "") if madde else ""
    if not komut:
        return istem
    try:
        sonuc = metin(_surucu_komutu(ayar, komut, calistir, kopya_koku))
    except (YhHata, OSError) as e:
        sonuc = f"HATA: {e}"
    return (
        f"{istem}\n\nsürücü komutu `{komut}` işçiden önce koşuldu; oturumları yeniden başlatma, sonucu kullan "
        f"(ayrıntı: _durum/eko/yineleme.jsonl):\n{sonuc}"
    )
