"""Tetik ölçümü: yh skill / komut açıklamaları doğru istekte devreye giriyor mu, gerçek Claude ile ölçülür (F-0050).

skill-creator resmi eklentisinin (K-0208) `run_eval` / `run_loop` işlevleri olduğu gibi çağrılır; kodu depoya kopyalanmaz.
Bu dosya yalnız Windows uyumu ve yalıtım ekler:

- `select.select` Windows'ta pipe beklemez: yerine PeekNamedPipe ile bekleyen sürüm konur.
- Süreç havuzu yerine iş parçacığı havuzu: yamalar alt süreçte kaybolmaz; iş zaten `claude -p` beklemek.
- `claude -p` kullanıcı ayarı, hook, eklenti ve MCP yüklemeden koşar (`--setting-sources project --strict-mcp-config`):
  kurulu gerçek yh skill'i sahte komutla yarışmaz, kişisel hook'lar sonucu bozmaz. Ön sınama bunu ölçümden önce denetler.
- Geçici boş proje (içinde `.claude/` ve `.yolharitasi.toml`): deponun `.claude/` klasörüne yazılmaz.

Ağ ve jeton harcar: yalnız kişi çalıştırır; `unittest discover` bu klasöre inmez. SKILL.md ve komut dosyaları değişmez.

    py -3.12 tests/e2e/tetik_olc.py                        # üç küme, 3 tekrar; rapor docs/TETIK-OLCUMU.md
    py -3.12 tests/e2e/tetik_olc.py --skill yh --tekrar 1  # ucuz deneme
    py -3.12 tests/e2e/tetik_olc.py --dongu 3 --model M    # açıklama döngüsü: öneri rapora yazılır, kişi onaylar
    py -3.12 tests/e2e/tetik_olc.py --kume-denetle         # yalnız kümeleri denetle, Claude çağrılmaz
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
from collections.abc import Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any

KOK = Path(__file__).resolve().parents[2]
KUME_DIZINI = Path(__file__).resolve().parent / "tetik"
RAPOR = KOK / "docs" / "TETIK-OLCUMU.md"
KAYNAK = {
    "eko-git": ".claude/skills/eko-git/SKILL.md",
    "mot-bas": ".claude/skills/mot-bas/SKILL.md",
    "mot-bey": ".claude/skills/mot-bey/SKILL.md",
    "mot-kos": ".claude/skills/mot-kos/SKILL.md",
    "yh": "skills/yh/SKILL.md",
    "yh-fikir": "commands/yh-fikir.md",
    "yh-kos": "commands/yh-kos.md",
}
YALITIM = ("--setting-sources", "project", "--strict-mcp-config")
OLCUM_BAS, OLCUM_SON = "<!-- tetik:olcum -->", "<!-- /tetik:olcum -->"
ONERI_BAS, ONERI_SON = "<!-- tetik:oneri -->", "<!-- /tetik:oneri -->"
EN_AZ = 10
TR_HARF = frozenset("çğıöşüÇĞİÖŞÜ")
BLOK = ("|", ">", "|-", ">-")


# --- kaynak ve küme ---------------------------------------------------------------------------------------------------


def on_bilgi(metin: str) -> dict[str, str]:
    """Ön bilgiyi (iki `---` arası) düz `anahtar: değer` olarak okur; girintili devam satırları tek satıra katılır."""
    satirlar = metin.replace("\r\n", "\n").split("\n")
    if not satirlar or satirlar[0].strip() != "---":
        return {}
    alan: dict[str, str] = {}
    anahtar = ""
    for satir in satirlar[1:]:
        if satir.strip() == "---":
            break
        if anahtar and satir[:1] in (" ", "\t"):
            alan[anahtar] = f"{alan[anahtar]} {satir.strip()}".strip()
            continue
        ad, ayrac, deger = satir.partition(":")
        if not ayrac:
            continue
        anahtar, deger = ad.strip(), deger.strip()
        alan[anahtar] = "" if deger in BLOK else deger.strip('"').strip("'")
    return alan


def govde(metin: str) -> str:
    """Ön bilgiden sonraki metin."""
    satirlar = metin.replace("\r\n", "\n").split("\n")
    if satirlar and satirlar[0].strip() == "---":
        for i, satir in enumerate(satirlar[1:], start=1):
            if satir.strip() == "---":
                return "\n".join(satirlar[i + 1 :])
    return metin


def aciklama_oku(ad: str, kok: Path = KOK) -> str:
    """Skill ya da komut dosyasındaki `description`; ölçülen metin budur."""
    aciklama = on_bilgi((kok / KAYNAK[ad]).read_text(encoding="utf-8")).get("description", "")
    if not aciklama:
        raise SystemExit(f"açıklama yok: {KAYNAK[ad]}")
    return aciklama


def skill_md(ad: str, kok: Path = KOK) -> str:
    """Açıklama döngüsü için SKILL.md metni: skill ise olduğu gibi, komut ise ad + açıklama + gövdeden kurulur."""
    metin = (kok / KAYNAK[ad]).read_text(encoding="utf-8").replace("\r\n", "\n")
    if KAYNAK[ad].endswith("SKILL.md"):
        return metin
    return f"---\nname: {ad}\ndescription: {aciklama_oku(ad, kok)}\n---\n{govde(metin)}"


def kume_denetle(kume: object) -> list[str]:
    """skill-creator biçimi (liste; `query` + `should_trigger`), en az 10 + 10, yinelenmesiz, çoğu Türkçe."""
    if not isinstance(kume, list):
        return ["küme liste değil"]
    sorun: list[str] = []
    gorulen: set[str] = set()
    evet = hayir = turkce = 0
    for i, oge in enumerate(kume):
        if not isinstance(oge, dict) or set(oge) != {"query", "should_trigger"}:
            sorun.append(f"{i}: alanlar yalnız query + should_trigger olmalı")
            continue
        istek, beklenen = oge["query"], oge["should_trigger"]
        if not isinstance(istek, str) or not istek.strip() or not isinstance(beklenen, bool):
            sorun.append(f"{i}: query dolu metin, should_trigger true / false olmalı")
            continue
        anahtar = " ".join(istek.casefold().split())
        if anahtar in gorulen:
            sorun.append(f"{i}: yinelenen istek")
        gorulen.add(anahtar)
        evet, hayir = evet + int(beklenen), hayir + int(not beklenen)
        turkce += int(bool(TR_HARF & set(istek)))
    if evet < EN_AZ or hayir < EN_AZ:
        sorun.append(f"en az {EN_AZ} tetiklemeli + {EN_AZ} tetiklememeli gerekir (şimdi {evet} + {hayir})")
    if turkce * 2 < len(kume):
        sorun.append("isteklerin çoğu Türkçe olmalı")
    return sorun


def kume_oku(ad: str, dizin: Path = KUME_DIZINI) -> list[dict[str, Any]]:
    kume = json.loads((dizin / f"{ad}.json").read_text(encoding="utf-8"))
    sorun = kume_denetle(kume)
    if sorun:
        raise SystemExit(f"{ad}.json: " + "; ".join(sorun))
    return list(kume)


# --- skill-creator uyumu ----------------------------------------------------------------------------------------------


def skill_creator_bul(ortam: Mapping[str, str] = os.environ, ev: Path | None = None) -> Path | None:
    """skill-creator klasörü (içinde `scripts/run_eval.py`): YH_SKILL_CREATOR, yoksa eklenti pazarı, yoksa en yeni önbellek."""
    aday = ortam.get("YH_SKILL_CREATOR")
    if aday:
        yol = Path(aday)
        return yol if (yol / "scripts" / "run_eval.py").is_file() else None
    eklenti = (ev or Path.home()) / ".claude" / "plugins"
    bulunan = sorted(eklenti.glob("marketplaces/*/plugins/skill-creator/skills/skill-creator/scripts/run_eval.py"))
    if not bulunan:
        onbellek = eklenti.glob("cache/*/skill-creator/*/skills/skill-creator/scripts/run_eval.py")
        bulunan = sorted(onbellek, key=lambda p: p.stat().st_mtime)
    return bulunan[-1].parents[1] if bulunan else None


def pipe_bekle(okunan: list[Any], yazilan: list[Any], hata: list[Any], sure: float | None = None) -> tuple[list[Any], ...]:
    """`select.select` yerine (yalnız okuma, tek pipe): veri gelince ya da pipe kapanınca hazır döner."""
    if os.name != "nt":
        import select

        return select.select(okunan, yazilan, hata, sure)
    import ctypes
    import msvcrt

    kulp = ctypes.c_void_p(msvcrt.get_osfhandle(okunan[0].fileno()))
    bekleyen = ctypes.c_ulong(0)
    bitis = None if sure is None else time.monotonic() + sure
    while True:
        tamam = ctypes.windll.kernel32.PeekNamedPipe(kulp, None, 0, None, ctypes.byref(bekleyen), None)
        if not tamam or bekleyen.value:
            return okunan, [], []
        if bitis is not None and time.monotonic() >= bitis:
            return [], [], []
        time.sleep(0.05)


class AltSurec:
    """skill-creator modüllerindeki `subprocess` yerine: `claude` tam yola çevrilir, yalıtım bayrakları eklenir."""

    PIPE = subprocess.PIPE
    DEVNULL = subprocess.DEVNULL
    TimeoutExpired = subprocess.TimeoutExpired

    def __init__(self, claude: str, ek: Iterable[str] = YALITIM) -> None:
        self.claude = claude
        self.ek = tuple(ek)

    def komut(self, cmd: list[str]) -> list[str]:
        if cmd and cmd[0] == "claude":
            return [self.claude, *cmd[1:], *self.ek]
        return list(cmd)

    def Popen(self, cmd: list[str], **kw: Any) -> subprocess.Popen[bytes]:
        return subprocess.Popen(self.komut(cmd), **kw)

    def run(self, cmd: list[str], **kw: Any) -> subprocess.CompletedProcess[Any]:
        return subprocess.run(self.komut(cmd), **kw)


def uyumla(modul: Any, alt: AltSurec) -> None:
    """skill-creator modülüne Windows ve yalıtım yamalarını uygular (yalnız modülde var olan adlar değişir)."""
    if hasattr(modul, "select"):
        modul.select = types.SimpleNamespace(select=pipe_bekle)
    if hasattr(modul, "ProcessPoolExecutor"):
        modul.ProcessPoolExecutor = ThreadPoolExecutor
    if hasattr(modul, "subprocess"):
        modul.subprocess = alt


def gecici_proje(dizin: Path) -> Path:
    """Ölçüm projesi: `.claude/commands/` (skill-creator geçici komutu buraya koyar) ve boş `.yolharitasi.toml`."""
    (dizin / ".claude" / "commands").mkdir(parents=True, exist_ok=True)
    (dizin / ".yolharitasi.toml").write_text("# tetik ölçümü için boş kasa\n", encoding="utf-8", newline="\n")
    return dizin


# --- ön sınama --------------------------------------------------------------------------------------------------------


def _ad(oge: object) -> str:
    ad = str(oge.get("name", "")) if isinstance(oge, dict) else str(oge)
    return ad.lstrip("/").split(":")[-1]


def on_sinama_coz(satirlar: Iterable[bytes | str]) -> dict[str, Any]:
    """stream-json satırlarından: yüklü skill / komut adları, model, sürüm, sonuç hatası."""
    bilgi: dict[str, Any] = {"adlar": [], "sonuc": None}
    for satir in satirlar:
        try:
            olay = json.loads(satir)
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if not isinstance(olay, dict):
            continue
        if olay.get("type") == "system" and olay.get("subtype") == "init":
            ogeler = [*(olay.get("skills") or []), *(olay.get("slash_commands") or []), *(olay.get("plugins") or [])]
            bilgi["adlar"] = sorted({_ad(o) for o in ogeler})
            bilgi["model"] = olay.get("model", "")
            bilgi["surum"] = olay.get("claude_code_version", "")
        elif olay.get("type") == "result":
            bilgi["sonuc"] = {"hata": bool(olay.get("is_error")), "metin": str(olay.get("result", ""))[:200]}
            break
    return bilgi


def yalitim_sorunu(bilgi: Mapping[str, Any]) -> str | None:
    """Ölçüm güvenilmezse nedeni: oturum açılmadı, Claude hata verdi ya da gerçek yh skill'i yüklü (sahteyle yarışır)."""
    sonuc = bilgi.get("sonuc")
    if not sonuc:
        return "Claude cevap vermedi (oturum / ağ / süre); ölçüm koşulmadı"
    if sonuc.get("hata"):
        return f"Claude hata verdi: {sonuc.get('metin', '')}"
    yaris = sorted(a for a in bilgi.get("adlar", []) if a == "yh" or a.startswith("yh-"))
    if yaris:
        return "yalıtım tutmadı, yüklü yh adları sahte komutla yarışır: " + ", ".join(yaris)
    return None


def on_sinama(claude: str, proje: Path, model: str | None, sure: float = 180.0) -> dict[str, Any]:
    """Tek kısa çağrı: oturum açılıyor mu, yalıtım tutuyor mu. Süre aşılırsa süreç öldürülür."""
    cmd = [claude, "-p", "Yalnız 'tamam' yaz.", "--output-format", "stream-json", "--verbose", *YALITIM]
    if model:
        cmd += ["--model", model]
    ortam = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    surec = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=proje, env=ortam)
    zamanlayici = threading.Timer(sure, surec.kill)
    zamanlayici.start()
    try:
        return on_sinama_coz(surec.stdout or [])
    finally:
        zamanlayici.cancel()
        if surec.poll() is None:
            surec.kill()
        surec.wait()


# --- ölçüm ve rapor ---------------------------------------------------------------------------------------------------


def sirala(sonuc: dict[str, Any], kume: list[dict[str, Any]]) -> dict[str, Any]:
    """run_eval sonuçları bitiş sırasıyla gelir; küme sırasına dizilir."""
    yer = {oge["query"]: i for i, oge in enumerate(kume)}
    sonuc["results"] = sorted(sonuc["results"], key=lambda r: yer.get(r["query"], len(yer)))
    return sonuc


def ozet(sonuc: Mapping[str, Any]) -> dict[str, int]:
    sonuclar = sonuc["results"]
    tet = [r for r in sonuclar if r["should_trigger"]]
    tetme = [r for r in sonuclar if not r["should_trigger"]]
    return {
        "gecen": sum(1 for r in sonuclar if r["pass"]),
        "toplam": len(sonuclar),
        "tet_dogru": sum(1 for r in tet if r["pass"]),
        "tet_toplam": len(tet),
        "tetme_dogru": sum(1 for r in tetme if r["pass"]),
        "tetme_toplam": len(tetme),
    }


def olcum_bolumu(olcumler: Mapping[str, Mapping[str, Any]], bilgi: Mapping[str, Any]) -> str:
    satirlar = [
        OLCUM_BAS,
        f"## Son ölçüm: {bilgi['tarih']}",
        "",
        f"- model: {bilgi['model'] or 'varsayılan'} · Claude Code {bilgi['surum'] or '?'} · "
        f"istek başına {bilgi['tekrar']} tekrar · eşik {bilgi['esik']}",
        f"- yalıtım: `{' '.join(YALITIM)}`, geçici boş proje; ön sınama geçti",
        "",
        "| küme | geçen | tetiklemeli doğru | tetiklememeli doğru |",
        "|---|---|---|---|",
    ]
    for ad, sonuc in olcumler.items():
        o = ozet(sonuc)
        satirlar.append(
            f"| {ad} | {o['gecen']}/{o['toplam']} | {o['tet_dogru']}/{o['tet_toplam']} | {o['tetme_dogru']}/{o['tetme_toplam']} |"
        )
    for ad, sonuc in olcumler.items():
        kalan = [r for r in sonuc["results"] if not r["pass"]]
        satirlar += ["", f"### {ad}: geçmeyen {len(kalan)}", ""]
        satirlar += [
            f"- {'tetiklenmedi' if r['should_trigger'] else 'yanlış tetik'} ({r['triggers']}/{r['runs']}): {r['query']}"
            for r in kalan
        ] or ["- yok"]
    satirlar.append(OLCUM_SON)
    return "\n".join(satirlar)


def oneri_bolumu(donguler: Mapping[str, Mapping[str, Any]]) -> str:
    satirlar = [ONERI_BAS, "## Açıklama önerisi (kişi onaylamadan SKILL.md / komut dosyası değişmez)"]
    for ad, d in donguler.items():
        satirlar += [
            "",
            f"### {ad}",
            "",
            f"- en iyi: sınama {d.get('best_test_score')} · eğitim {d.get('best_train_score')} · {d.get('iterations_run')} tur",
            f"- şimdiki: {d.get('original_description')}",
            f"- önerilen: {d.get('best_description')}",
        ]
    satirlar.append(ONERI_SON)
    return "\n".join(satirlar)


def rapor_guncelle(yol: Path, bas: str, son: str, bolum: str) -> None:
    """İşaretler arasını yeni bölümle değiştirir; işaret yoksa sona ekler. Önceki ölçüm git geçmişinde kalır."""
    metin = yol.read_text(encoding="utf-8") if yol.exists() else ""
    i, j = metin.find(bas), metin.find(son)
    if i != -1 and j > i:
        metin = metin[:i] + bolum + metin[j + len(son) :]
    else:
        metin = metin.rstrip("\n") + ("\n\n" if metin else "") + bolum + "\n"
    yol.write_text(metin, encoding="utf-8", newline="\n")


def secenekler(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="yh tetik ölçümü: skill-creator + gerçek Claude (ağ ve jeton harcar)")
    p.add_argument("--skill", action="append", choices=sorted(KAYNAK), help="ölçülecek küme (yinelenebilir; boş = hepsi)")
    p.add_argument("--tekrar", type=int, default=3, help="istek başına koşu (skill-creator varsayılanı 3)")
    p.add_argument("--isci", type=int, default=6, help="aynı anda koşan claude -p sayısı")
    p.add_argument("--sure", type=int, default=60, help="istek başına saniye")
    p.add_argument("--esik", type=float, default=0.5, help="tetik oranı eşiği")
    p.add_argument("--model", default=None, help="claude -p modeli (boş = kişinin varsayılanı)")
    p.add_argument("--dongu", type=int, default=0, help="açıklama döngüsü tur sayısı (0 = yok; --model gerekir)")
    p.add_argument("--rapor", type=Path, default=RAPOR)
    p.add_argument("--json", type=Path, default=None, help="ham sonuçların yazılacağı dosya")
    p.add_argument("--skill-creator", type=Path, default=None, help="skill-creator klasörü (boş = eklentiden bul)")
    p.add_argument("--kume-denetle", action="store_true", help="yalnız kümeleri denetle; Claude çağrılmaz")
    return p.parse_args(argv)


def _dongu(ad: str, kume: list[dict[str, Any]], run_loop: Any, proje: Path, ayar: argparse.Namespace) -> dict[str, Any]:
    dizin = proje / "_skill" / ad
    dizin.mkdir(parents=True, exist_ok=True)
    (dizin / "SKILL.md").write_text(skill_md(ad), encoding="utf-8", newline="\n")
    with contextlib.chdir(proje):  # run_loop proje kökünü çalışma dizininden bulur
        sonuc: dict[str, Any] = run_loop.run_loop(
            eval_set=kume, skill_path=dizin, description_override=None, num_workers=ayar.isci, timeout=ayar.sure,
            max_iterations=ayar.dongu, runs_per_query=ayar.tekrar, trigger_threshold=ayar.esik, holdout=0.4,
            model=ayar.model, verbose=True, live_report_path=None, log_dir=None,
        )
    return sonuc


def _olc(kumeler: Mapping[str, list[dict[str, Any]]], sc: Path, claude: str, ayar: argparse.Namespace) -> int:
    sys.path.insert(0, str(sc))
    run_eval = importlib.import_module("scripts.run_eval")
    alt = AltSurec(claude)
    uyumla(run_eval, alt)
    with tempfile.TemporaryDirectory(prefix="yh-tetik-", ignore_cleanup_errors=True) as gecici:
        proje = gecici_proje(Path(gecici))
        bilgi = on_sinama(claude, proje, ayar.model)
        sorun = yalitim_sorunu(bilgi)
        if sorun:
            print(f"ön sınama: {sorun}", file=sys.stderr)
            return 2
        olcumler: dict[str, dict[str, Any]] = {}
        for ad, kume in kumeler.items():
            print(f"{ad}: {len(kume)} istek × {ayar.tekrar}", file=sys.stderr)
            sonuc = run_eval.run_eval(
                eval_set=kume, skill_name=ad, description=aciklama_oku(ad), num_workers=ayar.isci, timeout=ayar.sure,
                project_root=proje, runs_per_query=ayar.tekrar, trigger_threshold=ayar.esik, model=ayar.model,
            )
            olcumler[ad] = sirala(sonuc, kume)
        donguler: dict[str, dict[str, Any]] = {}
        if ayar.dongu:
            uyumla(importlib.import_module("scripts.improve_description"), alt)
            run_loop = importlib.import_module("scripts.run_loop")
            donguler = {ad: _dongu(ad, kume, run_loop, proje, ayar) for ad, kume in kumeler.items()}
    ust = {"tarih": datetime.now().strftime("%Y-%m-%d %H:%M"), "model": ayar.model or bilgi.get("model", ""),
           "surum": bilgi.get("surum", ""), "tekrar": ayar.tekrar, "esik": ayar.esik}
    rapor_guncelle(ayar.rapor, OLCUM_BAS, OLCUM_SON, olcum_bolumu(olcumler, ust))
    if donguler:
        rapor_guncelle(ayar.rapor, ONERI_BAS, ONERI_SON, oneri_bolumu(donguler))
    if ayar.json:
        veri = {"bilgi": ust, "olcumler": olcumler, "donguler": donguler}
        ayar.json.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    for ad, sonuc in olcumler.items():
        o = ozet(sonuc)
        print(f"{ad}: {o['gecen']}/{o['toplam']} geçti (tetiklemeli {o['tet_dogru']}/{o['tet_toplam']}, "
              f"tetiklememeli {o['tetme_dogru']}/{o['tetme_toplam']})")
    print(f"rapor: {ayar.rapor}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    for akis in (sys.stdout, sys.stderr):  # motor cli ile aynı: Windows konsolunda Türkçe harf bozulmasın
        reconfigure = getattr(akis, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    ayar = secenekler(argv)
    kumeler = {ad: kume_oku(ad) for ad in (ayar.skill or list(KAYNAK))}
    if ayar.kume_denetle:
        for ad, kume in kumeler.items():
            evet = sum(1 for oge in kume if oge["should_trigger"])
            print(f"{ad}: {evet} tetiklemeli + {len(kume) - evet} tetiklememeli, biçim uygun")
        return 0
    if not sys.flags.utf8_mode:  # skill-creator dosyaları kodlama vermeden yazar / okur; Türkçe açıklama bozulmasın
        return subprocess.call([sys.executable, "-X", "utf8", str(Path(__file__).resolve()), *argv])
    if ayar.dongu and not ayar.model:
        raise SystemExit("--dongu için --model gerekir (skill-creator açıklama döngüsü modeli zorunlu tutar)")
    claude = shutil.which("claude")
    if not claude:
        raise SystemExit("claude komutu bulunamadı (PATH)")
    sc = ayar.skill_creator or skill_creator_bul()
    if not sc or not (sc / "scripts" / "run_eval.py").is_file():
        raise SystemExit("skill-creator bulunamadı: eklentiyi aç (K-0208) ya da --skill-creator / YH_SKILL_CREATOR ver")
    return _olc(kumeler, sc, claude, ayar)


if __name__ == "__main__":
    raise SystemExit(main())
