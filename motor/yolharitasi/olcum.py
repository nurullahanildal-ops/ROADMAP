"""Araç ölçümü (EKL-KUR-6a): son N günün oturum kaydından kanca başına bayt, MCP sunucusu başına çağrı, skill çağrısı.

Salt okuma. Kayıt: `<~/.claude*>/projects/<kök, harf-rakam dışı '-'>/*.jsonl`. Kanca baytı = kancanın bağlama eklediği
metin (`hook_*` ekleri); aynı metin iki ekte geçerse bir kez sayılır. Token tahmini kaba: bayt / BAYT_TOKEN.
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .ayar import Ayar

BAYT_TOKEN = 3.5  # Türkçe + kod karışık metinde kaba bayt/token oranı
KANCA_EKLERI = ("hook_success", "hook_additional_context", "hook_system_message")


def kayit_dizinleri(ayar: Ayar) -> list[Path]:
    """Bu projenin oturum kaydı dizinleri (ana ve öteki hesap)."""
    ad = re.sub(r"[^A-Za-z0-9]", "-", str(ayar.kok))
    tabanlar = [Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects"] if os.environ.get("CLAUDE_CONFIG_DIR") else []
    tabanlar += sorted(Path.home().glob(".claude*/projects"))
    return [d for d in dict.fromkeys(t / ad for t in tabanlar) if d.is_dir()]


def _metinler(icerik: Any) -> list[str]:
    if isinstance(icerik, str):
        return [icerik]
    if isinstance(icerik, list):
        return [m for e in icerik for m in _metinler(e)]
    return []


def _zaman(deger: Any) -> datetime | None:
    try:
        z = datetime.fromisoformat(str(deger).replace("Z", "+00:00"))
    except ValueError:
        return None
    return z if z.tzinfo else z.replace(tzinfo=UTC)


def _dosya(yol: Path, kanca: Counter[str], mcp: Counter[str], skill: Counter[str], sinir: datetime | None) -> int:
    """Bir oturum dosyasını sayar; okunan kayıt sayısı döner. Bozuk satır atlanır."""
    sayilan = 0
    gorulen: set[tuple[str, str]] = set()
    try:
        with yol.open(encoding="utf-8", errors="replace") as f:
            satirlar = list(f)
    except OSError:
        return 0
    for satir in satirlar:
        try:
            k = json.loads(satir)
        except ValueError:
            continue
        if not isinstance(k, dict):
            continue
        z = _zaman(k.get("timestamp")) if k.get("timestamp") else None
        if sinir and z and z < sinir:
            continue
        sayilan += 1
        if k.get("type") == "attachment" and isinstance(k.get("attachment"), dict):
            ek = k["attachment"]
            if ek.get("type") in KANCA_EKLERI:
                ad = str(ek.get("hookName") or "?")
                for m in _metinler(ek.get("content")):
                    if (ad, m) not in gorulen:
                        gorulen.add((ad, m))
                        kanca[ad] += len(m.encode("utf-8"))
        elif k.get("type") == "assistant" and isinstance(k.get("message"), dict):
            icerik = k["message"].get("content")
            for b in icerik if isinstance(icerik, list) else []:
                if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                    continue
                ad = str(b.get("name") or "")
                if ad.startswith("mcp__"):
                    mcp[ad.split("__")[1]] += 1
                elif ad == "Skill":
                    girdi = b.get("input")
                    skill[str(girdi.get("skill") or "?") if isinstance(girdi, dict) else "?"] += 1
    return sayilan


def tahmin_token(bayt: int) -> int:
    return round(bayt / BAYT_TOKEN)


def olc(dizinler: list[Path], gun: int = 30, simdi: datetime | None = None) -> dict[str, Any]:
    """`{"gun", "oturum", "kanca": {ad: bayt}, "mcp": {sunucu: çağrı}, "skill": {ad: çağrı}, "kanca_token": {ad: tahmin}}`."""
    simdi = simdi or datetime.now(UTC)
    sinir = simdi - timedelta(days=gun)
    kanca: Counter[str] = Counter()
    mcp: Counter[str] = Counter()
    skill: Counter[str] = Counter()
    oturum = 0
    for d in dizinler:
        for y in sorted(d.glob("*.jsonl")):
            if _dosya(y, kanca, mcp, skill, sinir):
                oturum += 1
    return {
        "gun": gun,
        "oturum": oturum,
        "kanca": dict(kanca.most_common()),
        "mcp": dict(mcp.most_common()),
        "skill": dict(skill.most_common()),
        "kanca_token": {a: tahmin_token(b) for a, b in kanca.most_common()},
    }


def metin(r: dict[str, Any], en_cok: int = 8) -> str:
    st = [f"son {r['gun']} gün, {r['oturum']} oturum"]
    if r["kanca"]:
        kancalar = list(r["kanca"].items())[:en_cok]
        st.append("kanca: " + ", ".join(f"{a} {b} bayt (~{r['kanca_token'][a]} token)" for a, b in kancalar))
    if r["mcp"]:
        st.append("MCP çağrı: " + ", ".join(f"{a} {n}" for a, n in list(r["mcp"].items())[:en_cok]))
    if r["skill"]:
        st.append("skill çağrı: " + ", ".join(f"{a} {n}" for a, n in list(r["skill"].items())[:en_cok]))
    return " · ".join(st)
