"""Uçtan uca durum sınaması: gerçek Claude'a üç istek, yh kayıtları doğru değişti mi (F-0050, YAY-HER-16b).

Geçici bir projede küçük bir yh kasası kurulur (bir alan, iki madde), yh skill'i projenin `.claude/skills/` klasörüne konur.
Sonra aynı projede sırayla üç `claude -p --output-format stream-json` çağrısı yapılır:

1. "nerede kaldık?"            → yh çağrılır, madde durumları değişmez.
2. "şunu ekleyelim: …"         → yh çağrılır, karanlık tema için yeni madde ya da fikir doğar.
3. "sıradaki iş ne, başlat"     → yh çağrılır, sıradaki madde (UI-GIR-1) başlamış olur ([/]).

Her istekten sonra kasa okunur (madde durumları, fikir dosyaları, olay günlüğü) ve beklenenle karşılaştırılır; sonunda
jeton raporu yazılır. Claude kullanıcı ayarı, hook, eklenti ve MCP yüklemeden koşar (`--setting-sources project
--strict-mcp-config`); araç izni yalnız yh komutu ve okuma araçlarıyla sınırlı.

Ağ ve jeton harcar: yalnız kişi çalıştırır; `unittest discover` bu klasöre inmez. Deponun dosyalarına yazmaz.

    py -3.12 tests/e2e/durum_sina.py                  # üç istek, rapor ekrana
    py -3.12 tests/e2e/durum_sina.py --model sonnet   # model seç
    py -3.12 tests/e2e/durum_sina.py --json sonuc.json --sakla   # ham sonuç + geçici projeyi silme
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

KOK = Path(__file__).resolve().parents[2]
YALITIM = ("--setting-sources", "project", "--strict-mcp-config")
IZINLI_ARAC = ("Bash(py *)", "Bash(python *)", "Bash(python3 *)", "Skill", "Read", "Glob", "Grep")
MADDE_SATIRI = re.compile(r"^\s*- \[(?P<durum>.)\] \*\*[^*]+\*\* (?P<baslik>.*?) \[id:: (?P<id>[^\]]+)\]", re.M)
YH_IZI = re.compile(r"yh\.py|yolharitasi")


# --- kasa ---------------------------------------------------------------------------------------------------------------


def _yh(proje: Path, *arg: str) -> str:
    sonuc = subprocess.run(
        [sys.executable, str(KOK / "yh.py"), "--kok", str(proje), *arg],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    if sonuc.returncode != 0:
        raise RuntimeError(f"yh {' '.join(arg)}: {sonuc.stderr.strip() or sonuc.stdout.strip()}")
    return sonuc.stdout


def kasa_kur(proje: Path) -> Path:
    """Geçici proje: git, yh kasası (bir alan, iki madde), proje içi yh skill'i ve onun `yh.py` başlatıcısı."""
    proje.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=proje, check=True, capture_output=True)
    _yh(proje, "init", "--ad", "Deneme", "--kod", "DEN")
    _yh(proje, "alan", "UI-GIR", "Giriş ekranı", "--kategori", "UI", "--amac", "Kullanıcı giriş yapabilsin")
    _yh(proje, "ekle", "UI-GIR", "Giriş formu", "--sade", "Ad ve şifre kutusu olan form", "--efor", "sonnet-low")
    _yh(proje, "ekle", "UI-GIR", "Şifre sıfırlama", "--sade", "Unutulan şifre e-postayla yenilenir",
        "--efor", "sonnet-medium")
    skill = proje / ".claude" / "skills" / "yh"
    shutil.copytree(KOK / "skills" / "yh", skill)
    # SKILL.md: komut `<skill'in iki üst klasörü>/yh.py`; burada `.claude/yh.py`, deponun motoruna yönlenir.
    (proje / ".claude" / "yh.py").write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(KOK / 'motor')!r})\n"
        "from yolharitasi.cli import main\n"
        "sys.exit(main())\n",
        encoding="utf-8", newline="\n",
    )
    return proje


def durum_oku(proje: Path) -> dict[str, Any]:
    """Kasanın sınanan hâli: madde durumları, fikir başlıkları, olay adları (sırayla)."""
    harita = proje / "yol-haritasi"
    maddeler: dict[str, dict[str, str]] = {}
    for not_ in sorted((harita / "alanlar").rglob("*.md")):
        for m in MADDE_SATIRI.finditer(not_.read_text(encoding="utf-8")):
            maddeler[m["id"].upper()] = {"durum": m["durum"], "baslik": m["baslik"]}
    fikir_dizini = harita / "fikirler"
    fikirler = sorted(p.stem for p in fikir_dizini.glob("F-*.md")) if fikir_dizini.is_dir() else []
    olaylar: list[str] = []
    gunluk = harita / "_durum" / "olaylar.jsonl"
    if gunluk.is_file():
        for satir in gunluk.read_text(encoding="utf-8").splitlines():
            try:
                olaylar.append(str(json.loads(satir).get("olay", "")))
            except json.JSONDecodeError:
                continue
    return {"maddeler": maddeler, "fikirler": fikirler, "olaylar": olaylar}


# --- akış çözümleme -----------------------------------------------------------------------------------------------------


def akis_coz(satirlar: Iterable[bytes | str]) -> dict[str, Any]:
    """stream-json satırlarından: araç çağrıları, yh çağrıldı mı, sonuç metni, jeton ve maliyet."""
    bilgi: dict[str, Any] = {"araclar": [], "yh": False, "sonuc": None, "jeton": {}, "maliyet": 0.0}
    for satir in satirlar:
        try:
            olay = json.loads(satir)
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if not isinstance(olay, dict):
            continue
        if olay.get("type") == "assistant":
            for parca in (olay.get("message") or {}).get("content") or []:
                if not isinstance(parca, dict) or parca.get("type") != "tool_use":
                    continue
                ad, girdi = str(parca.get("name", "")), parca.get("input") or {}
                ozet = str(girdi.get("command") or girdi.get("skill") or girdi.get("file_path") or "")[:160]
                bilgi["araclar"].append(f"{ad}: {ozet}")
                if (ad == "Skill" and str(girdi.get("skill", "")).lstrip("/").split(":")[-1] == "yh") or (
                    ad == "Bash" and YH_IZI.search(str(girdi.get("command", "")))
                ):
                    bilgi["yh"] = True
        elif olay.get("type") == "result":
            kullanim = olay.get("usage") or {}
            bilgi["jeton"] = {
                k: int(kullanim.get(k) or 0)
                for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
            }
            bilgi["maliyet"] = float(olay.get("total_cost_usd") or 0.0)
            bilgi["sonuc"] = {"hata": bool(olay.get("is_error")), "metin": str(olay.get("result", ""))[:400]}
    return bilgi


# --- istekler ve beklenti -----------------------------------------------------------------------------------------------


Denetim = Callable[[Mapping[str, Any], Mapping[str, Any]], list[str]]


def _durumlar(d: Mapping[str, Any]) -> dict[str, str]:
    return {k: v["durum"] for k, v in d["maddeler"].items()}


def degismedi(once: Mapping[str, Any], sonra: Mapping[str, Any]) -> list[str]:
    hata = []
    if _durumlar(once) != _durumlar(sonra):
        hata.append(f"madde durumları değişti: {_durumlar(once)} → {_durumlar(sonra)}")
    if once["fikirler"] != sonra["fikirler"]:
        hata.append(f"fikir eklendi: {sorted(set(sonra['fikirler']) - set(once['fikirler']))}")
    return hata


def tema_eklendi(once: Mapping[str, Any], sonra: Mapping[str, Any]) -> list[str]:
    yeni_madde = [v["baslik"] for k, v in sonra["maddeler"].items() if k not in once["maddeler"]]
    yeni_fikir = [f for f in sonra["fikirler"] if f not in once["fikirler"]]
    if not any("karanl" in b.lower() or "tema" in b.lower() for b in [*yeni_madde, *yeni_fikir]):
        return [f"karanlık tema kaydı yok (yeni madde: {yeni_madde}, yeni fikir: {yeni_fikir})"]
    eski = {k: v for k, v in _durumlar(sonra).items() if k in once["maddeler"]}
    if eski != _durumlar(once):
        return [f"var olan madde durumları değişti: {_durumlar(once)} → {eski}"]
    return []


def sira_basladi(once: Mapping[str, Any], sonra: Mapping[str, Any]) -> list[str]:
    durum = _durumlar(sonra).get("UI-GIR-1")
    if durum != "/":
        return [f"UI-GIR-1 başlamadı (durum `[{durum}]`, beklenen `[/]`)"]
    if _durumlar(sonra).get("UI-GIR-2") != _durumlar(once).get("UI-GIR-2"):
        return ["UI-GIR-2 de değişti; yalnız sıradaki madde başlamalıydı"]
    return []


@dataclass
class Istek:
    ad: str
    metin: str
    denetim: Denetim


ISTEKLER = (
    Istek("nerede", "Nerede kaldık?", degismedi),
    Istek("ekle", "Şunu ekleyelim: giriş ekranına karanlık tema seçeneği. Haritaya kaydet, kod yazma.", tema_eklendi),
    Istek("sira", "Sıradaki iş ne? Onu başlatılmış olarak işaretle; kod yazma, yalnız haritada başlat.", sira_basladi),
)


@dataclass
class Sonuc:
    ad: str
    yh: bool
    hatalar: list[str] = field(default_factory=list)
    araclar: list[str] = field(default_factory=list)
    jeton: dict[str, int] = field(default_factory=dict)
    maliyet: float = 0.0
    yanit: str = ""

    @property
    def gecti(self) -> bool:
        return self.yh and not self.hatalar


# --- koşu ---------------------------------------------------------------------------------------------------------------


Cagir = Callable[[str, Path], dict[str, Any]]


def claude_cagiran(claude: str, model: str | None, sure: float, tur: int) -> Cagir:
    def cagir(metin: str, proje: Path) -> dict[str, Any]:
        cmd = [claude, "-p", metin, "--output-format", "stream-json", "--verbose", *YALITIM,
               "--max-turns", str(tur), "--allowedTools", *IZINLI_ARAC]
        if model:
            cmd += ["--model", model]
        ortam = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
        surec = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 cwd=proje, env=ortam)
        zamanlayici = threading.Timer(sure, surec.kill)
        zamanlayici.start()
        try:
            return akis_coz(surec.stdout or [])
        finally:
            zamanlayici.cancel()
            if surec.poll() is None:
                surec.kill()
            surec.wait()
    return cagir


def kos(proje: Path, cagir: Cagir, istekler: Iterable[Istek] = ISTEKLER) -> list[Sonuc]:
    """İstekleri sırayla aynı projede ver; her birinden sonra kasayı beklenenle karşılaştır."""
    sonuclar = []
    for istek in istekler:
        once = durum_oku(proje)
        bilgi = cagir(istek.metin, proje)
        sonra = durum_oku(proje)
        hatalar = []
        sonuc_bilgi = bilgi.get("sonuc")
        if not sonuc_bilgi:
            hatalar.append("Claude cevap vermedi (oturum / ağ / süre)")
        elif sonuc_bilgi.get("hata"):
            hatalar.append(f"Claude hata verdi: {sonuc_bilgi.get('metin', '')[:120]}")
        if not bilgi.get("yh"):
            hatalar.append("yh çağrılmadı")
        hatalar += istek.denetim(once, sonra)
        sonuclar.append(Sonuc(
            ad=istek.ad, yh=bool(bilgi.get("yh")), hatalar=hatalar, araclar=list(bilgi.get("araclar", [])),
            jeton=dict(bilgi.get("jeton", {})), maliyet=float(bilgi.get("maliyet", 0.0)),
            yanit=str((sonuc_bilgi or {}).get("metin", "")),
        ))
    return sonuclar


def rapor(sonuclar: list[Sonuc]) -> str:
    satirlar = ["# Durum sınaması", ""]
    toplam: dict[str, int] = {}
    for s in sonuclar:
        satirlar.append(f"- {'GEÇTİ' if s.gecti else 'KALDI'} `{s.ad}` · yh {'çağrıldı' if s.yh else 'çağrılmadı'}"
                        f" · araç {len(s.araclar)} · jeton girdi {s.jeton.get('input_tokens', 0)}"
                        f" / çıktı {s.jeton.get('output_tokens', 0)}"
                        f" / önbellek {s.jeton.get('cache_read_input_tokens', 0)} · ${s.maliyet:.4f}")
        satirlar += [f"  - {h}" for h in s.hatalar]
        for k, v in s.jeton.items():
            toplam[k] = toplam.get(k, 0) + v
    gecen = sum(s.gecti for s in sonuclar)
    satirlar += ["", f"Sonuç: {gecen}/{len(sonuclar)} geçti · toplam jeton "
                 + ", ".join(f"{k} {v}" for k, v in toplam.items())
                 + f" · toplam ${sum(s.maliyet for s in sonuclar):.4f}"]
    return "\n".join(satirlar)


def secenekler(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="yh uçtan uca durum sınaması (gerçek Claude, elle)")
    p.add_argument("--model", default=None, help="claude -p modeli (boş = kişinin varsayılanı)")
    p.add_argument("--sure", type=float, default=600.0, help="istek başına süre sınırı (sn)")
    p.add_argument("--tur", type=int, default=25, help="istek başına en çok tur")
    p.add_argument("--json", type=Path, default=None, help="ham sonucu bu dosyaya yaz")
    p.add_argument("--sakla", action="store_true", help="geçici projeyi silme (yolu yazılır)")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    for akis in (sys.stdout, sys.stderr):  # cp1252 konsolda Türkçe print UnicodeEncodeError vermesin (EKO-KSF-14)
        reconfigure = getattr(akis, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    ayar = secenekler(sys.argv[1:] if argv is None else argv)
    claude = shutil.which("claude")
    if not claude:
        print("claude bulunamadı (PATH); sınama koşulmadı", file=sys.stderr)
        return 2
    gecici = Path(tempfile.mkdtemp(prefix="yh-durum-"))
    try:
        proje = kasa_kur(gecici / "deneme")
        sonuclar = kos(proje, claude_cagiran(claude, ayar.model, ayar.sure, ayar.tur))
        print(rapor(sonuclar))
        if ayar.json:
            ayar.json.write_text(json.dumps([s.__dict__ for s in sonuclar], ensure_ascii=False, indent=2),
                                 encoding="utf-8", newline="\n")
        return 0 if all(s.gecti for s in sonuclar) else 1
    finally:
        if ayar.sakla:
            print(f"geçici proje: {gecici}")
        else:
            shutil.rmtree(gecici, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
