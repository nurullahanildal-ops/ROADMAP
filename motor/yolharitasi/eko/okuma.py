"""EKO-IDX-1a: okuma ölçümü — PostToolUse (Read / Grep / Bash) günlüğü, `_durum/eko/okuma.jsonl`.

`python -m yolharitasi.eko.okuma`: kanca (stdin JSON). Sessizdir ve aracı hiçbir hatada bozmaz.
`… okuma ozet [--ctx-bayt N]`: günlük özeti; N, context-mode `ctx_stats`ın bağlama giren bayt sayısıdır.
`… okuma gercek <oturum.jsonl>`: oturum kaydından gerçek token (`olcum.gercek_token`).
`… okuma oturum <oturum.jsonl>`: bitmiş oturumun okuma özeti (`oturumdan`; günlüğe yazmaz).

Yalnız `[eko]` bölümü olan projede yazar. Komut ve arama deseni saklanmaz (gizli değer taşıyabilir): yalnız özeti.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .. import olcum, saglayici
from ..ayar import Ayar, yukle

ARACLAR = ("Read", "Grep", "Bash")


def gunluk_yolu(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "eko" / "okuma.jsonl"


def _cikti(arac: str, yanit: Any) -> str:
    """Araç yanıtının bağlama giren metni; biçim tanınmazsa yanıtın tamamı."""
    if isinstance(yanit, str):
        return yanit
    if isinstance(yanit, dict):
        dosya = yanit.get("file")
        if arac == "Read" and isinstance(dosya, dict) and isinstance(dosya.get("content"), str):
            return str(dosya["content"])
        if arac == "Bash" and "stdout" in yanit:
            return str(yanit.get("stdout") or "") + str(yanit.get("stderr") or "")
        if arac == "Grep":
            if yanit.get("content"):
                return str(yanit["content"])
            if isinstance(yanit.get("filenames"), list):
                return "\n".join(map(str, yanit["filenames"]))
    return "" if yanit is None else json.dumps(yanit, ensure_ascii=False)


def _goreli(yol: str, kok: Path) -> str:
    try:
        return Path(yol).resolve().relative_to(kok.resolve()).as_posix()
    except (OSError, ValueError):
        return Path(yol).as_posix()


def kayit(girdi: dict[str, Any], kok: Path, simdi: datetime | None = None) -> dict[str, Any] | None:
    """Kanca girdisinden günlük satırı; ölçülmeyen araçta None. `anahtar` aynı isteğin yinelenmesini tanır."""
    arac = girdi.get("tool_name")
    istek = girdi.get("tool_input")
    if arac not in ARACLAR or not isinstance(istek, dict):
        return None
    bayt = len(_cikti(arac, girdi.get("tool_response")).encode("utf-8", errors="replace"))
    yol = istek.get("file_path") if arac == "Read" else istek.get("path") if arac == "Grep" else None
    ayirt = {k: v for k, v in istek.items() if k != "description"}
    ozet = hashlib.sha256(json.dumps([arac, ayirt], sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return {
        "zaman": (simdi or datetime.now(UTC)).isoformat(timespec="seconds"),
        "oturum": str(girdi.get("session_id") or ""),
        "ajan": str(girdi.get("agent_id") or ""),
        "arac": arac,
        "dosya": _goreli(str(yol), kok) if yol else None,
        "bayt": bayt,
        "token": olcum.tahmin_token(bayt),
        "anahtar": ozet,
    }


def oturumdan(yol: Path, kok: Path) -> list[dict[str, Any]]:
    """Oturum kaydından (jsonl) günlük satırları; bayt, modelin gördüğü `tool_result` içeriğinden sayılır.

    Kaydın `toolUseResult` alanı kullanılmaz: ham araç çıktısıdır, bağlama giren metinden sapar (ders, EKO-KSF-60).
    Kayıtta yinelenen aynı çağrı kimliği bir kez sayılır.
    """
    cagrilar: dict[str, dict[str, Any]] = {}
    sayilan: set[str] = set()
    out: list[dict[str, Any]] = []
    with yol.open(encoding="utf-8", errors="replace") as f:
        for satir in f:
            try:
                k = json.loads(satir)
            except ValueError:
                continue
            m = k.get("message") if isinstance(k, dict) else None
            icerik = m.get("content") if isinstance(m, dict) else None
            if not isinstance(icerik, list):
                continue
            for b in icerik:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    cagrilar[str(b.get("id"))] = b
                    continue
                cagri = cagrilar.pop(str(b.get("tool_use_id")), None) if b.get("type") == "tool_result" else None
                if cagri is None or str(b.get("tool_use_id")) in sayilan:
                    continue
                sayilan.add(str(b.get("tool_use_id")))
                sonuc = b.get("content")
                if isinstance(sonuc, list):
                    sonuc = "".join(str(x.get("text") or "") for x in sonuc if isinstance(x, dict))
                girdi = {
                    "session_id": k.get("sessionId"),
                    "agent_id": k.get("agentId"),
                    "tool_name": cagri.get("name"),
                    "tool_input": cagri.get("input"),
                    "tool_response": str(sonuc or ""),
                }
                zaman = str(k.get("timestamp") or "")
                gunluk_satiri = kayit(girdi, kok, datetime.fromisoformat(zaman) if zaman else None)
                if gunluk_satiri is not None:
                    out.append(gunluk_satiri)
    return out


def yaz(girdi: dict[str, Any]) -> bool:
    """Girdinin `cwd`'sindeki projeye tek satır ekler; `[eko]` yoksa ya da araç ölçülmüyorsa False."""
    ayar = yukle(_proje_koku(Path(str(girdi.get("cwd") or Path.cwd()))))
    if "eko" not in ayar.ham:
        return False
    k = kayit(girdi, ayar.kod_kok)
    if k is None:
        return False
    yol = gunluk_yolu(ayar)
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(k, ensure_ascii=False) + "\n")
    return True


def _proje_koku(bas: Path) -> Path:
    for aday in (bas, *bas.parents):
        if (aday / ".yolharitasi.toml").is_file():
            return aday
    return bas


def oku(yol: Path) -> list[dict[str, Any]]:
    """Günlük satırları; dosya yoksa boş, bozuk satır atlanır."""
    try:
        satirlar = yol.read_text(encoding="utf-8", errors="replace").splitlines()
    except FileNotFoundError:
        return []
    out = []
    for s in satirlar:
        try:
            k = json.loads(s)
        except ValueError:
            continue
        if isinstance(k, dict) and isinstance(k.get("bayt"), int):
            out.append(k)
    return out


def ozet(kayitlar: list[dict[str, Any]]) -> dict[str, Any]:
    """Toplam ve yinelenen okuma: aynı oturum ve ajanda aynı isteğin ikinci ve sonraki çağrıları."""
    gorulen: set[tuple[Any, ...]] = set()
    arac: Counter[str] = Counter()
    dosya: Counter[str] = Counter()
    tekrar = tekrar_bayt = bayt = 0
    for k in kayitlar:
        bayt += k["bayt"]
        arac[str(k.get("arac"))] += k["bayt"]
        if k.get("dosya"):
            dosya[str(k["dosya"])] += k["bayt"]
        anahtar = (k.get("oturum"), k.get("ajan"), k.get("anahtar"))
        if anahtar in gorulen:
            tekrar += 1
            tekrar_bayt += k["bayt"]
        gorulen.add(anahtar)
    return {
        "cagri": len(kayitlar),
        "bayt": bayt,
        "token": olcum.tahmin_token(bayt),
        "tekrar": tekrar,
        "tekrar_bayt": tekrar_bayt,
        "arac": dict(arac.most_common()),
        "dosya": dict(dosya.most_common()),
    }


def metin(r: dict[str, Any], ctx_bayt: int | None = None, en_cok: int = 5) -> str:
    st = [
        f"{r['cagri']} çağrı, {r['bayt']} bayt (~{r['token']} token)",
        f"tekrar okuma {r['tekrar']} çağrı, {r['tekrar_bayt']} bayt",
    ]
    if r["arac"]:
        st.append(", ".join(f"{a} {b} bayt" for a, b in r["arac"].items()))
    if r["dosya"]:
        st.append("en çok: " + ", ".join(f"{d} {b} bayt" for d, b in list(r["dosya"].items())[:en_cok]))
    if ctx_bayt is not None:
        st.append(f"ctx_stats {ctx_bayt} bayt, günlükle fark {r['bayt'] - ctx_bayt} bayt")
    st.append(olcum.DUZEY_NOTU)
    return " · ".join(st)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="yolharitasi.eko.okuma")
    alt = ap.add_subparsers(dest="eylem")
    alt.add_parser("ozet").add_argument("--ctx-bayt", type=int)
    alt.add_parser("gercek").add_argument("oturum", type=Path)
    alt.add_parser("oturum").add_argument("oturum", type=Path)
    a = ap.parse_args(argv)
    if a.eylem is None:
        with contextlib.suppress(Exception):  # ölçüm aracı asla bozmaz
            yaz(saglayici.kanca_girdisi_oku())
        return 0
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.eylem == "ozet":
        print(metin(ozet(oku(gunluk_yolu(yukle()))), a.ctx_bayt))
        return 0
    if a.eylem == "oturum":
        print(metin(ozet(oturumdan(a.oturum, yukle().kod_kok))))
        return 0
    for k in olcum.gercek_token(a.oturum):
        print(json.dumps(k, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
