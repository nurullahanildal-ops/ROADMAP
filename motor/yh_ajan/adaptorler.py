"""Birleşik AI ajan adaptörleri: Claude, Codex, Gemini (Antigravity agy / gemini CLI), OpenCode ve DirectHTTP.

Her adaptör kendi CLI / HTTP biçimini canlı olarak tek ortak `AjanOlay` akışına ve `AjanSonucu`'na çevirir.
Böylece `yh-kos` (kokpit, `kos_canli.json`, `CANLI.md`) ve `Varez` (`EventBus`, `AuditLog`, `Relay`)
sağlayıcıdan bağımsız tek sözleşmeyi tüketir.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .guvenlik import arac_yolu_bul
from .tipler import AjanHatasi, AjanIstegi, AjanOlay, AjanSonucu, SaglayiciDurumu

OPENCODE_ARG_SINIRI = 8000  # Windows 32 KB argüman sınırından güvenli uzaklık; üstü --file ile gider
AGY_ARG_SINIRI = 24000  # agy -p argüman sınırı; üstü geçici dosyadan okunur
LIMIT_ADLARI = {"five_hour", "seven_day"}
_HATA_LIMIT_RE = re.compile(
    r"(?i)(rate.?limit|quota|429|too many requests|usage limit|credit balance|limit reached|overloaded)"
)
_HATA_ERISIM_RE = re.compile(
    r"(?i)(connection refused|econnrefused|unreachable|not found|bulunamadı|başlatılamadı|"
    r"unauthorized|401|403|not logged in|login required)"
)
_HATA_AYAR_RE = re.compile(
    r"(?i)(flag needs an argument|attach the prompt to the flag|unknown flag|unrecognized arguments?|invalid option)"
)


def hata_sinifla(cikis_kodu: int, hata_metni: str, limitler: dict[str, Any] | None = None) -> str:
    """Çıkış kodu ve hata metninden standart hata sınıfı."""
    if cikis_kodu == 0 and not hata_metni:
        return ""
    if cikis_kodu == 124:
        return "zaman_asimi"
    if cikis_kodu == 127:
        return "erisim"
    if limitler:
        for v in limitler.values():
            if isinstance(v, dict) and float(v.get("utilization") or 0) >= 99.0:
                return "limit"
    if _HATA_LIMIT_RE.search(hata_metni):
        return "limit"
    if _HATA_ERISIM_RE.search(hata_metni):
        return "erisim"
    if _HATA_AYAR_RE.search(hata_metni):
        return "ayar"
    return "calisma"


def _zaman_saniye(v: object) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) / 1000 if v > 1e11 else float(v)
    if isinstance(v, str):
        with contextlib.suppress(ValueError):
            return _zaman_saniye(float(v))
        with contextlib.suppress(ValueError):
            d = datetime.fromisoformat(v.replace("Z", "+00:00"))
            return (d if d.tzinfo else d.replace(tzinfo=UTC)).timestamp()
    return None


def _ayrinti_al(girdi: object) -> str:
    if not isinstance(girdi, dict):
        return ""
    anahtarlar = (
        "description", "file_path", "path", "Path", "TargetFile", "DirectoryPath",
        "pattern", "command", "CommandLine", "cmd", "prompt",
    )
    for k in anahtarlar:
        v = girdi.get(k)
        if isinstance(v, str) and v.strip():
            s = v.strip().splitlines()[0]
            if k in ("file_path", "path", "Path", "TargetFile", "DirectoryPath"):
                s = s.replace("\\", "/").rsplit("/", 1)[-1] or s
            return s if len(s) <= 80 else s[:79] + "…"
    return ""


def _surum_yokla(komut: list[str]) -> str:
    try:
        r = subprocess.run(
            [*komut, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
        metin = (r.stdout or r.stderr or "").strip()
        return metin.splitlines()[0][:120] if r.returncode == 0 and metin else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _durum_baslat(durum: dict[str, Any]) -> None:
    durum.setdefault("araclar", [])
    durum.setdefault("terminal_ids", set())
    durum.setdefault("metinler", [])
    durum.setdefault("hatalar", [])
    durum.setdefault("limitler", {})
    durum.setdefault("model", "")
    durum.setdefault("oturum_kimligi", "")
    durum.setdefault("maliyet_usd", 0.0)
    durum.setdefault("girdi", 0)
    durum.setdefault("cikti", 0)
    durum.setdefault("cache_okuma", 0)
    durum.setdefault("cache_yazma", 0)
    durum.setdefault("kullanim_var", False)


def _kullanim_sozluk(durum: dict[str, Any]) -> dict[str, int] | None:
    if not durum.get("kullanim_var"):
        return None
    g = int(durum.get("girdi", 0))
    c = int(durum.get("cikti", 0))
    co = int(durum.get("cache_okuma", 0))
    cy = int(durum.get("cache_yazma", 0))
    return {
        "girdi": g,
        "cikti": c,
        "cache_okuma": co,
        "cache_yazma": cy,
        "arac": len(durum.get("araclar", [])),
        "token": g + co + cy,
    }


def _limit_bul(o: object, bulunan: dict[str, dict[str, float | None]]) -> None:
    if isinstance(o, dict):
        ad = o.get("rateLimitType") or o.get("rate_limit_type") or o.get("type")
        u = o.get("utilization")
        if ad in LIMIT_ADLARI and isinstance(u, (int, float)) and not isinstance(u, bool):
            bulunan[str(ad)] = {
                "utilization": float(u) * 100 if u <= 1 else float(u),
                "resetsAt": _zaman_saniye(o.get("resetsAt", o.get("resets_at"))),
            }
        for k, v in o.items():
            if k in LIMIT_ADLARI and isinstance(v, dict) and "type" not in v and "rateLimitType" not in v:
                _limit_bul({**v, "rateLimitType": k}, bulunan)
            else:
                _limit_bul(v, bulunan)
    elif isinstance(o, list):
        for v in o:
            _limit_bul(v, bulunan)


# ---------------------------------------------------------------------------
# 1) Claude Code CLI (`claude -p --output-format stream-json --verbose`)
# ---------------------------------------------------------------------------


class ClaudeAdaptoru:
    ad = "claude"
    istem_stdin = True

    def yokla(self, ozel_komut: str = "") -> SaglayiciDurumu:
        parca, alt = arac_yolu_bul("claude", ozel_komut)
        if not parca:
            return SaglayiciDurumu("claude", False, neden="claude komutu bulunamadı")
        surum = _surum_yokla(parca)
        return SaglayiciDurumu("claude", True, parca[0], surum, bool(surum), "" if surum else "sürüm okunamadı", alt)

    def komut_kur(
        self,
        istek: AjanIstegi,
        model: str,
        *,
        ozel_komut: str = "",
        gecici_dizin: Path | None = None,
    ) -> list[str]:
        parca, _ = arac_yolu_bul("claude", ozel_komut)
        if not parca:
            raise AjanHatasi("claude komutu bulunamadı", kod="erisim")
        argv = [*parca, "-p", "--output-format", "stream-json", "--verbose"]
        if model:
            argv += ["--model", model]
        if istek.efor:
            argv += ["--effort", istek.efor]
        if istek.salt_okuma:
            argv += ["--permission-mode", "plan"]
        elif istek.izin_kipi:
            argv += ["--permission-mode", istek.izin_kipi]
        if istek.butce_tavan_usd > 0:
            argv += ["--max-budget-usd", f"{istek.butce_tavan_usd:.4f}"]
        if istek.izinli_araclar:
            argv += ["--tools", ",".join(istek.izinli_araclar)]
        if istek.sema is not None:
            argv += ["--json-schema", json.dumps(istek.sema, separators=(",", ":"), ensure_ascii=False)]
        if istek.oturum_kimligi:
            argv += ["--session-id", istek.oturum_kimligi]
        if istek.hafif:
            argv += ["--setting-sources", "user,project"]
        yasaklar: list[str] = []
        for pat in istek.yasak_yollar:
            if pat and not any(c in pat for c in "(),\n"):
                yasaklar += [f"Read({pat})", f"Edit({pat})"]
        if yasaklar:
            argv += ["--disallowedTools", *yasaklar]
        return argv

    def satir_coz(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        _durum_baslat(durum)
        t = satir.strip()
        if not t.startswith("{"):
            return []
        try:
            o = json.loads(t)
        except ValueError:
            return []
        if not isinstance(o, dict):
            return []
        simdi = time.time()
        olaylar: list[AjanOlay] = []
        tur = str(o.get("type") or "")

        if tur == "rate_limit_event":
            lim: dict[str, dict[str, float | None]] = {}
            _limit_bul({k: v for k, v in o.items() if k != "type"}, lim)
            if lim:
                durum["limitler"].update(lim)
                olaylar.append(AjanOlay("rate_limit", limit=lim, zaman=simdi))
            return olaylar

        if tur == "assistant" and isinstance(o.get("message"), dict):
            msg = o["message"]
            if (m := str(msg.get("model") or "")) and not m.startswith("<"):
                durum["model"] = m
            for c in msg.get("content") or []:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use" and c.get("name"):
                    ad = str(c["name"])
                    ayr = _ayrinti_al(c.get("input"))
                    durum["araclar"].append(ad)
                    if ad in ("Bash", "PowerShell") and c.get("id"):
                        durum["terminal_ids"].add(str(c["id"]))
                    olaylar.append(AjanOlay("tool_start", arac=ad, ayrinti=ayr, zaman=simdi))
                elif c.get("type") == "text" and isinstance(c.get("text"), str) and c["text"].strip():
                    durum["metinler"].append(c["text"])
                    olaylar.append(AjanOlay("text", metin=c["text"], zaman=simdi))
            if isinstance(msg.get("usage"), dict):
                u = msg["usage"]
                durum["girdi"] = int(u.get("input_tokens") or 0)
                durum["cikti"] = int(u.get("output_tokens") or 0)
                durum["cache_okuma"] = int(u.get("cache_read_input_tokens") or 0)
                durum["cache_yazma"] = int(u.get("cache_creation_input_tokens") or 0)
                durum["kullanim_var"] = True
            return olaylar

        if tur == "user" and isinstance(o.get("message"), dict):
            cikti_parca: list[str] = []
            sonuc_var = False
            for c in o["message"].get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    sonuc_var = True
                    tid = str(c.get("tool_use_id") or "")
                    if tid in durum["terminal_ids"]:
                        durum["terminal_ids"].discard(tid)
                        gov = c.get("content")
                        if isinstance(gov, str) and gov.strip():
                            cikti_parca.append(gov[-400:])
            if sonuc_var:
                olaylar.append(AjanOlay("tool_end", cikti=tuple(cikti_parca), zaman=simdi))
            return olaylar

        if tur == "result":
            if sid := str(o.get("session_id") or ""):
                durum["oturum_kimligi"] = sid
            if isinstance(o.get("usage"), dict):
                u = o["usage"]
                durum["girdi"] = int(u.get("input_tokens") or 0)
                durum["cikti"] = int(u.get("output_tokens") or 0)
                durum["cache_okuma"] = int(u.get("cache_read_input_tokens") or 0)
                durum["cache_yazma"] = int(u.get("cache_creation_input_tokens") or 0)
                durum["kullanim_var"] = True
            if isinstance(o.get("total_cost_usd"), (int, float)):
                durum["maliyet_usd"] = float(o["total_cost_usd"])
            if isinstance(o.get("modelUsage"), dict):
                modeller = [str(k) for k in o["modelUsage"] if not str(k).startswith("<")]
                if modeller:
                    durum["model"] = ",".join(sorted(modeller))
            res = str(o.get("result") or "").strip()
            if o.get("is_error"):
                durum["hatalar"].append(res or "claude hatası")
                olaylar.append(AjanOlay("error", hata=res or "claude hatası", zaman=simdi))
            elif res:
                durum["metinler"].append(res)
            olaylar.append(AjanOlay("done", metin=res, kullanim=_kullanim_sozluk(durum), model=durum["model"], zaman=simdi))
        return olaylar

    def sonuc_topla(self, ham: str, durum: dict[str, Any], cikis_kodu: int) -> AjanSonucu:
        _durum_baslat(durum)
        ozet = ""
        for m in reversed(durum["metinler"]):
            sat = [s.strip() for s in m.splitlines() if s.strip()]
            if sat:
                ozet = sat[-1]
                break
        hata = "; ".join(durum["hatalar"]) if durum["hatalar"] else ("" if cikis_kodu == 0 else (ozet or ham.strip()[-300:]))
        sinif = hata_sinifla(cikis_kodu, hata, durum["limitler"])
        return AjanSonucu(
            ok=cikis_kodu == 0 and not durum["hatalar"],
            cikis_kodu=cikis_kodu,
            motor=self.ad,
            model=str(durum["model"]),
            ozet=ozet or hata,
            ham_cikti=ham,
            kullanim=_kullanim_sozluk(durum),
            araclar=tuple(durum["araclar"]),
            limitler=dict(durum["limitler"]),
            hata=hata,
            hata_sinifi=sinif,
            maliyet_usd=float(durum["maliyet_usd"]),
            oturum_kimligi=str(durum.get("oturum_kimligi") or ""),
        )


# ---------------------------------------------------------------------------
# 2) Codex CLI (`codex exec --json --sandbox <mode> -`)
# ---------------------------------------------------------------------------


class CodexAdaptoru:
    ad = "codex"
    istem_stdin = True

    def yokla(self, ozel_komut: str = "") -> SaglayiciDurumu:
        parca, alt = arac_yolu_bul("codex", ozel_komut)
        if not parca:
            return SaglayiciDurumu("codex", False, neden="codex komutu bulunamadı")
        surum = _surum_yokla(parca)
        return SaglayiciDurumu("codex", True, parca[0], surum, bool(surum), "" if surum else "sürüm okunamadı", alt)

    def komut_kur(
        self,
        istek: AjanIstegi,
        model: str,
        *,
        ozel_komut: str = "",
        gecici_dizin: Path | None = None,
    ) -> list[str]:
        parca, _ = arac_yolu_bul("codex", ozel_komut)
        if not parca:
            raise AjanHatasi("codex komutu bulunamadı", kod="erisim")
        argv = [*parca, "exec"]
        if istek.oturum_kimligi:
            argv += ["resume", istek.oturum_kimligi]
        argv += ["--json", "--skip-git-repo-check", "--color", "never"]
        if istek.salt_okuma or not istek.arac_gerekli:
            argv += ["--sandbox", "read-only"]
        elif istek.izin_kipi in ("auto", "acceptEdits"):
            # Codex CLI: --approve-for-me kendi workspace-write sandbox'ini acar ve --sandbox ile cakismaz
            argv.append("--approve-for-me")
        else:
            argv += ["--sandbox", "workspace-write"]
        if istek.kademe in ("T3_derin", "T4_inceleme"):
            argv.append("--subagents")
        if model:
            argv += ["--model", model]
        if istek.efor and istek.efor in ("low", "medium", "high", "xhigh"):
            argv += ["-c", f"model_reasoning_effort={istek.efor}"]
        for gorsel in istek.gorseller:
            if gorsel and Path(gorsel).is_file():
                argv += ["-i", str(gorsel)]
        if istek.sema is not None and gecici_dizin is not None:
            sema_yolu = gecici_dizin / "codex_schema.json"
            sema_yolu.write_text(json.dumps(istek.sema, ensure_ascii=False), encoding="utf-8")
            argv += ["--output-schema", str(sema_yolu)]
        argv.append("-")  # istem stdin'den okunur
        return argv

    def satir_coz(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        _durum_baslat(durum)
        t = satir.strip()
        if not t.startswith("{"):
            return []
        try:
            o = json.loads(t)
        except ValueError:
            return []
        if not isinstance(o, dict):
            return []
        for aday_mdl in (
            o.get("model"),
            o.get("config", {}).get("model") if isinstance(o.get("config"), dict) else None,
            o.get("session", {}).get("model") if isinstance(o.get("session"), dict) else None,
            o.get("item", {}).get("model") if isinstance(o.get("item"), dict) else None,
        ):
            if isinstance(aday_mdl, str) and aday_mdl.strip():
                durum["model"] = aday_mdl.strip()
                break
        simdi = time.time()
        olaylar: list[AjanOlay] = []
        tur = str(o.get("type") or "")
        if tur == "thread.started":
            if tid := str(o.get("thread_id") or ""):
                durum["oturum_kimligi"] = tid
            return olaylar
        item = o.get("item") if isinstance(o.get("item"), dict) else {}
        itur = str(item.get("type") or "")

        if tur in ("item.started", "item.updated"):
            if itur == "command_execution":
                cmd = str(item.get("command") or "")[:80]
                durum["araclar"].append("Bash")
                olaylar.append(AjanOlay("tool_start", arac="Bash", ayrinti=cmd, zaman=simdi))
            elif itur == "file_change":
                changes = item.get("changes") if isinstance(item.get("changes"), list) else []
                yol = str(changes[0].get("path") or "") if changes and isinstance(changes[0], dict) else ""
                durum["araclar"].append("Edit")
                olaylar.append(AjanOlay("tool_start", arac="Edit", ayrinti=yol[-80:], zaman=simdi))
            elif itur == "mcp_tool_call":
                ad = str(item.get("tool") or item.get("name") or "mcp")
                durum["araclar"].append(ad)
                olaylar.append(AjanOlay("tool_start", arac=ad, ayrinti=_ayrinti_al(item.get("arguments")), zaman=simdi))
            return olaylar

        if tur == "item.completed":
            if itur == "command_execution":
                out = str(item.get("aggregated_output") or "")
                olaylar.append(AjanOlay("tool_end", arac="Bash", cikti=(out[-400:],) if out else (), zaman=simdi))
            elif itur in ("file_change", "mcp_tool_call"):
                olaylar.append(AjanOlay("tool_end", arac=itur, zaman=simdi))
            elif itur == "agent_message":
                txt = str(item.get("text") or "").strip()
                if txt:
                    durum["metinler"].append(txt)
                    olaylar.append(AjanOlay("text", metin=txt, zaman=simdi))
            return olaylar

        if tur == "turn.completed":
            u = o.get("usage") if isinstance(o.get("usage"), dict) else {}
            if u:
                durum["girdi"] += int(u.get("input_tokens") or 0)
                durum["cache_okuma"] += int(u.get("cached_input_tokens") or 0)
                durum["cikti"] += int(u.get("output_tokens") or 0)
                durum["kullanim_var"] = True
            olaylar.append(AjanOlay("done", kullanim=_kullanim_sozluk(durum), model=durum["model"], zaman=simdi))
            return olaylar

        if tur in ("error", "turn.failed"):
            err = o.get("error")
            msg = str(err.get("message") if isinstance(err, dict) else (o.get("message") or err or "codex hatası"))
            durum["hatalar"].append(msg)
            olaylar.append(AjanOlay("error", hata=msg, zaman=simdi))
        return olaylar

    def sonuc_topla(self, ham: str, durum: dict[str, Any], cikis_kodu: int) -> AjanSonucu:
        _durum_baslat(durum)
        ozet = ""
        for m in reversed(durum["metinler"]):
            sat = [s.strip() for s in m.splitlines() if s.strip()]
            if sat:
                ozet = sat[-1]
                break
        hata = "; ".join(durum["hatalar"]) if durum["hatalar"] else ("" if cikis_kodu == 0 else (ozet or ham.strip()[-300:]))
        sinif = hata_sinifla(cikis_kodu, hata)
        return AjanSonucu(
            ok=cikis_kodu == 0 and not durum["hatalar"],
            cikis_kodu=cikis_kodu,
            motor=self.ad,
            model=str(durum["model"]),
            ozet=ozet or hata,
            ham_cikti=ham,
            kullanim=_kullanim_sozluk(durum),
            araclar=tuple(durum["araclar"]),
            hata=hata,
            hata_sinifi=sinif,
            oturum_kimligi=str(durum.get("oturum_kimligi") or ""),
        )


# ---------------------------------------------------------------------------
# 3) Gemini / Antigravity CLI (`agy -p --output-format stream-json` veya `gemini -p`)
# ---------------------------------------------------------------------------


class GeminiAdaptoru:
    ad = "gemini"
    istem_stdin = False

    def yokla(self, ozel_komut: str = "") -> SaglayiciDurumu:
        parca, alt = arac_yolu_bul("gemini", ozel_komut)
        if not parca:
            return SaglayiciDurumu("gemini", False, neden="agy / gemini CLI bulunamadı")
        surum = _surum_yokla(parca)
        return SaglayiciDurumu("gemini", True, parca[0], surum, bool(surum), "" if surum else "sürüm okunamadı", alt)

    def _istem_argumani(self, istek: AjanIstegi, gecici_dizin: Path | None) -> str:
        istem = istek.istem or "."
        if len(istem) <= AGY_ARG_SINIRI:
            return istem
        hedef_dizin = gecici_dizin or Path(tempfile.gettempdir())
        hedef_dizin.mkdir(parents=True, exist_ok=True)
        istem_yolu = hedef_dizin / f"yh_agy_istem_{os.getpid()}.md"
        istem_yolu.write_text(istem, encoding="utf-8", newline="\n")
        return f"Read and execute all instructions in {istem_yolu}"

    def komut_kur(
        self,
        istek: AjanIstegi,
        model: str,
        *,
        ozel_komut: str = "",
        gecici_dizin: Path | None = None,
    ) -> list[str]:
        parca, alt = arac_yolu_bul("gemini", ozel_komut)
        if not parca:
            raise AjanHatasi("agy / gemini CLI bulunamadı", kod="erisim")
        prompt_arg = self._istem_argumani(istek, gecici_dizin)
        if alt == "agy":
            argv = [*parca, "--output-format", "stream-json"]
            if model:
                argv += ["--model", model]
            if istek.efor and istek.efor in ("none", "low", "medium", "high", "xhigh", "max"):
                argv += ["--effort", istek.efor]
            if istek.oturum_kimligi:
                argv += ["--conversation", istek.oturum_kimligi]
            if istek.salt_okuma or not istek.arac_gerekli:
                argv += ["--mode", "plan"]
            elif istek.izin_kipi == "acceptEdits":
                argv += ["--mode", "accept-edits"]
            else:
                argv += ["--mode", "auto", "--dangerously-skip-permissions"]
            if istek.yasak_yollar:
                argv.append("--sandbox")
            if istek.sema is not None:
                argv += ["--json-schema", json.dumps(istek.sema, separators=(",", ":"), ensure_ascii=False)]
            argv += ["-p", prompt_arg]
            return argv
        # Resmi @google/gemini-cli yedeği
        argv = [*parca, "--output-format", "stream-json"]
        if model:
            argv += ["--model", model]
        if not istek.salt_okuma and istek.arac_gerekli and istek.izin_kipi in ("auto", "acceptEdits"):
            argv.append("--yolo")
        argv += ["-p", prompt_arg]
        return argv

    def satir_coz(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        _durum_baslat(durum)
        t = satir.strip()
        if not t.startswith("{"):
            return []
        try:
            o = json.loads(t)
        except ValueError:
            return []
        if not isinstance(o, dict):
            return []
        simdi = time.time()
        olaylar: list[AjanOlay] = []

        # 1) Native Antigravity `agy --output-format stream-json` (`event` şeması)
        ev_ad = str(o.get("event") or "")
        if ev_ad == "init" and isinstance(o.get("init"), dict):
            if m := str(o["init"].get("model") or ""):
                durum["model"] = m
            if cid := str(o["init"].get("conversation_id") or o["init"].get("session_id") or ""):
                durum["oturum_kimligi"] = cid
            return olaylar

        if ev_ad == "step_update" and isinstance(o.get("step_update"), dict):
            su = o["step_update"]
            st_tur = str(su.get("step_type") or "")
            dur = str(su.get("state") or "").upper()
            if st_tur == "tool":
                ti = su.get("tool_info") if isinstance(su.get("tool_info"), dict) else {}
                ad = str(su.get("tool_name") or ti.get("name") or "arac")
                if dur == "ACTIVE":
                    ayr = _ayrinti_al(ti.get("parameters") or ti.get("input"))
                    durum["araclar"].append(ad)
                    olaylar.append(AjanOlay("tool_start", arac=ad, ayrinti=ayr, zaman=simdi))
                elif dur == "DONE":
                    out = str(ti.get("output") or "")
                    olaylar.append(AjanOlay("tool_end", arac=ad, cikti=(out[-400:],) if out else (), zaman=simdi))
                return olaylar
            if st_tur == "agent_response":
                delta = str(su.get("text_delta") or "")
                if delta.strip():
                    durum["metinler"].append(delta)
                    olaylar.append(AjanOlay("text", metin=delta, zaman=simdi))
                if isinstance(su.get("usage"), dict):
                    u = su["usage"]
                    durum["girdi"] = max(int(durum.get("girdi", 0)), int(u.get("input_tokens") or 0))
                    durum["cikti"] = max(int(durum.get("cikti", 0)), int(u.get("output_tokens") or 0))
                    durum["cache_okuma"] = max(int(durum.get("cache_okuma", 0)), int(u.get("cache_read_tokens") or 0))
                    durum["kullanim_var"] = True
                return olaylar
            return olaylar

        if ev_ad == "result" and isinstance(o.get("result"), dict):
            res_obj = o["result"]
            u = res_obj.get("usage") if isinstance(res_obj.get("usage"), dict) else {}
            if u:
                durum["girdi"] = int(u.get("input_tokens") or u.get("total_tokens") or 0)
                durum["cikti"] = int(u.get("output_tokens") or 0)
                durum["cache_okuma"] = int(u.get("cache_read_tokens") or u.get("cached") or 0)
                durum["kullanim_var"] = True
            res = str(res_obj.get("response") or "").strip()
            st = str(res_obj.get("status") or "").upper()
            if st == "ERROR" or res_obj.get("error"):
                err = str(res_obj.get("error") or res or "gemini hatası")
                durum["hatalar"].append(err)
                olaylar.append(AjanOlay("error", hata=err, zaman=simdi))
            elif res:
                durum["metinler"].append(res)
            olaylar.append(AjanOlay("done", metin=res, kullanim=_kullanim_sozluk(durum), model=durum["model"], zaman=simdi))
            return olaylar

        tur = str(o.get("type") or "")

        # 2) Resmi gemini-cli / Claude-benzeri `type` şeması
        if tur == "tool_use":
            ad = str(o.get("tool_name") or o.get("name") or "arac")
            ayr = _ayrinti_al(o.get("parameters") or o.get("input"))
            durum["araclar"].append(ad)
            olaylar.append(AjanOlay("tool_start", arac=ad, ayrinti=ayr, zaman=simdi))
            return olaylar

        if tur == "tool_result":
            out = str(o.get("output") or "")
            olaylar.append(AjanOlay("tool_end", cikti=(out[-400:],) if out else (), zaman=simdi))
            return olaylar

        if tur == "message" and o.get("role") == "assistant":
            txt = str(o.get("content") or "").strip()
            if txt:
                durum["metinler"].append(txt)
                olaylar.append(AjanOlay("text", metin=txt, zaman=simdi))
            return olaylar

        if tur == "assistant" and isinstance(o.get("message"), dict):
            msg = o["message"]
            if m := str(msg.get("model") or ""):
                durum["model"] = m
            for c in msg.get("content") or []:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use" and c.get("name"):
                    ad = str(c["name"])
                    durum["araclar"].append(ad)
                    olaylar.append(AjanOlay("tool_start", arac=ad, ayrinti=_ayrinti_al(c.get("input")), zaman=simdi))
                elif c.get("type") == "text" and isinstance(c.get("text"), str) and c["text"].strip():
                    durum["metinler"].append(c["text"])
                    olaylar.append(AjanOlay("text", metin=c["text"], zaman=simdi))
            return olaylar

        if tur == "result":
            ham_stats = o.get("stats")
            ham_usage = o.get("usage")
            stats = ham_stats if isinstance(ham_stats, dict) else (ham_usage if isinstance(ham_usage, dict) else {})
            if stats:
                durum["girdi"] = int(stats.get("input_tokens") or stats.get("total_tokens") or 0)
                durum["cikti"] = int(stats.get("output_tokens") or 0)
                durum["cache_okuma"] = int(stats.get("cached") or stats.get("cache_read_input_tokens") or 0)
                durum["kullanim_var"] = True
            if m := str(o.get("model") or ""):
                durum["model"] = m
            res = str(o.get("response") or o.get("result") or "").strip()
            if o.get("status") == "error" or o.get("is_error"):
                err = str(o.get("error") or res or "gemini hatası")
                durum["hatalar"].append(err)
                olaylar.append(AjanOlay("error", hata=err, zaman=simdi))
            elif res:
                durum["metinler"].append(res)
            olaylar.append(AjanOlay("done", metin=res, kullanim=_kullanim_sozluk(durum), model=durum["model"], zaman=simdi))
            return olaylar

        if tur == "error":
            msg = str(o.get("message") or o.get("error") or "gemini hatası")
            durum["hatalar"].append(msg)
            olaylar.append(AjanOlay("error", hata=msg, zaman=simdi))
        return olaylar

    def sonuc_topla(self, ham: str, durum: dict[str, Any], cikis_kodu: int) -> AjanSonucu:
        _durum_baslat(durum)
        ozet = ""
        for m in reversed(durum["metinler"]):
            sat = [s.strip() for s in m.splitlines() if s.strip()]
            if sat:
                ozet = sat[-1]
                break
        if not ozet and ham.strip() and not ham.lstrip().startswith("{"):
            sat = [s.strip() for s in ham.splitlines() if s.strip()]
            ozet = sat[-1] if sat else ""
        hata = "; ".join(durum["hatalar"]) if durum["hatalar"] else ("" if cikis_kodu == 0 else (ozet or ham.strip()[-300:]))
        sinif = hata_sinifla(cikis_kodu, hata)
        return AjanSonucu(
            ok=cikis_kodu == 0 and not durum["hatalar"],
            cikis_kodu=cikis_kodu,
            motor=self.ad,
            model=str(durum["model"]),
            ozet=ozet or hata,
            ham_cikti=ham,
            kullanim=_kullanim_sozluk(durum),
            araclar=tuple(durum["araclar"]),
            hata=hata,
            hata_sinifi=sinif,
            oturum_kimligi=str(durum.get("oturum_kimligi") or ""),
        )


# ---------------------------------------------------------------------------
# 4) OpenCode CLI (`opencode run --format json --model <sağlayıcı/model>`)
#    Hem OmniRoute ücretsiz bulut havuzu hem yerel Qwen4 / LM Studio modelleri
# ---------------------------------------------------------------------------


class OpenCodeAdaptoru:
    ad = "opencode"
    istem_stdin = False

    def yokla(self, ozel_komut: str = "") -> SaglayiciDurumu:
        parca, alt = arac_yolu_bul("opencode", ozel_komut)
        if not parca:
            return SaglayiciDurumu("opencode", False, neden="opencode komutu bulunamadı")
        surum = _surum_yokla(parca)
        return SaglayiciDurumu("opencode", True, parca[0], surum, bool(surum), "" if surum else "sürüm okunamadı", alt)

    def komut_kur(
        self,
        istek: AjanIstegi,
        model: str,
        *,
        ozel_komut: str = "",
        gecici_dizin: Path | None = None,
    ) -> list[str]:
        parca, _ = arac_yolu_bul("opencode", ozel_komut)
        if not parca:
            raise AjanHatasi("opencode komutu bulunamadı", kod="erisim")
        if not model or "/" not in model:
            raise AjanHatasi(
                f"opencode modeli 'saglayici/model' biçiminde olmalı (örn. omniroute/cfp/openai/gpt-oss-120b): {model!r}",
                kod="ayar",
            )
        argv = [*parca, "run"]
        if len(istek.istem) > OPENCODE_ARG_SINIRI and gecici_dizin is not None:
            # Windows 32 KB komut satırı sınırını aşmamak için uzun istem ekli dosyayla verilir
            istem_yolu = gecici_dizin / "yh_istem.md"
            istem_yolu.write_text(istek.istem, encoding="utf-8", newline="\n")
            argv += ["--file", str(istem_yolu), "Ekli yh_istem.md dosyasındaki görevi eksiksiz uygula."]
        else:
            if len(istek.istem) > 30000:
                raise AjanHatasi(f"opencode istemi çok uzun ({len(istek.istem)} karakter)", kod="ayar")
            argv.append(istek.istem)
        argv += ["--model", model, "--format", "json"]
        if istek.oturum_kimligi:
            argv += ["--session", istek.oturum_kimligi]
        if not istek.salt_okuma and istek.arac_gerekli and istek.izin_kipi in ("auto", "acceptEdits"):
            argv.append("--auto")
        return argv

    def satir_coz(self, satir: str, durum: dict[str, Any]) -> list[AjanOlay]:
        _durum_baslat(durum)
        t = satir.strip()
        if not t.startswith("{"):
            return []
        try:
            o = json.loads(t)
        except ValueError:
            return []
        if not isinstance(o, dict):
            return []
        simdi = time.time()
        olaylar: list[AjanOlay] = []
        p = o.get("part") if isinstance(o.get("part"), dict) else o
        if sid := str(o.get("sessionID") or p.get("sessionID") or ""):
            durum["oturum_kimligi"] = sid
        tur = str(o.get("type") or "")
        if tur in ("", "part", "message.part.updated"):
            tur = str(p.get("type") or "")
        tur = tur.replace("-", "_")

        if tur == "text" and isinstance(p.get("text"), str) and p["text"].strip():
            durum["metinler"].append(p["text"])
            olaylar.append(AjanOlay("text", metin=p["text"], zaman=simdi))
        elif tur == "tool_use" or (tur == "tool" and isinstance(p.get("state"), dict)):
            ad = str(p.get("tool") or p.get("name") or "arac")
            state = p.get("state") if isinstance(p.get("state"), dict) else {}
            ayr = _ayrinti_al(state.get("input") or p.get("input"))
            durum["araclar"].append(ad)
            olaylar.append(AjanOlay("tool_start", arac=ad, ayrinti=ayr, zaman=simdi))
            if state.get("status") in ("completed", "error"):
                out = str(state.get("output") or "")
                olaylar.append(AjanOlay("tool_end", arac=ad, cikti=(out[-400:],) if out else (), zaman=simdi))
        elif tur == "step_finish" and isinstance(p.get("tokens"), dict):
            tk = p["tokens"]
            cache = tk.get("cache") if isinstance(tk.get("cache"), dict) else {}
            durum["girdi"] += int(tk.get("input") or 0)
            durum["cikti"] += int(tk.get("output") or 0) + int(tk.get("reasoning") or 0)
            durum["cache_okuma"] += int(cache.get("read") or 0)
            durum["cache_yazma"] += int(cache.get("write") or 0)
            durum["kullanim_var"] = True
            durum["model"] = str(p.get("modelID") or o.get("modelID") or durum["model"])
            olaylar.append(AjanOlay("usage", kullanim=_kullanim_sozluk(durum), model=durum["model"], zaman=simdi))
        elif tur == "error":
            ham_e = o.get("error")
            e: dict[str, Any] = ham_e if isinstance(ham_e, dict) else p
            veri = e.get("data") if isinstance(e.get("data"), dict) else {}
            hata = str(veri.get("message") or e.get("message") or e.get("name") or "opencode hatası")
            durum["hatalar"].append(hata)
            olaylar.append(AjanOlay("error", hata=hata, zaman=simdi))
        return olaylar

    def sonuc_topla(self, ham: str, durum: dict[str, Any], cikis_kodu: int) -> AjanSonucu:
        _durum_baslat(durum)
        ozet = ""
        for m in reversed(durum["metinler"]):
            sat = [s.strip() for s in m.splitlines() if s.strip()]
            if sat:
                ozet = sat[-1]
                break
        hata = "; ".join(durum["hatalar"]) if durum["hatalar"] else ("" if cikis_kodu == 0 else (ozet or ham.strip()[-300:]))
        sinif = hata_sinifla(cikis_kodu, hata)
        return AjanSonucu(
            ok=cikis_kodu == 0 and not durum["hatalar"],
            cikis_kodu=cikis_kodu,
            motor=self.ad,
            model=str(durum["model"]),
            ozet=ozet or hata,
            ham_cikti=ham,
            kullanim=_kullanim_sozluk(durum),
            araclar=tuple(durum["araclar"]),
            hata=hata,
            hata_sinifi=sinif,
            oturum_kimligi=str(durum.get("oturum_kimligi") or ""),
        )


# ---------------------------------------------------------------------------
# 5) DirectHTTPAdaptoru — Yerel llama.cpp (8091), LM Studio (1234), OmniRoute (20128)
# ---------------------------------------------------------------------------

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def loopback_mu(adres: str) -> bool:
    u = urllib.parse.urlparse(adres)
    return (u.hostname or "").lower() in _LOOPBACK_HOSTS


class DirectHTTPAdaptoru:
    """Araçsız / şemalı tek-tur görevler için ortak OpenAI-uyumlu HTTP istemcisi (stdlib)."""

    ad = "direct_http"
    istem_stdin = False

    def __init__(self, adres: str = "http://127.0.0.1:8091/v1", *, api_key: str = "") -> None:
        self.adres = adres.rstrip("/")
        self.api_key = api_key

    def yokla(self, ozel_komut: str = "") -> SaglayiciDurumu:
        hedef = (ozel_komut or self.adres).rstrip("/")
        if not hedef:
            return SaglayiciDurumu("direct_http", False, neden="adres ayarlı değil")
        if not loopback_mu(hedef):
            return SaglayiciDurumu("direct_http", False, hedef, neden="yalnız loopback adresleri desteklenir")
        url = hedef + "/models" if hedef.endswith("/v1") else hedef + "/v1/models"
        baslik = {"Accept": "application/json"}
        if self.api_key:
            baslik["Authorization"] = f"Bearer {self.api_key}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=baslik), timeout=3.0) as r:
                veri = json.loads(r.read().decode("utf-8", errors="replace"))
            modeller = veri.get("data", []) if isinstance(veri, dict) else []
            return SaglayiciDurumu("direct_http", True, hedef, f"{len(modeller)} model", True, "")
        except (OSError, TimeoutError, urllib.error.URLError, ValueError) as e:
            return SaglayiciDurumu("direct_http", True, hedef, "", False, f"erişilemiyor ({type(e).__name__})")

    def calistir(
        self,
        istek: AjanIstegi,
        model: str,
        *,
        adres: str = "",
        api_key: str = "",
        sistem_mesaji: str = "",
    ) -> AjanSonucu:
        bas = time.monotonic()
        hedef = (adres or self.adres).rstrip("/")
        if not loopback_mu(hedef):
            raise AjanHatasi(f"direct_http yalnız loopback adreslerine gider: {hedef}", kod="gizlilik")
        url = hedef + "/chat/completions" if hedef.endswith("/v1") else hedef + "/v1/chat/completions"
        mesajlar: list[dict[str, str]] = []
        if sistem_mesaji:
            mesajlar.append({"role": "system", "content": sistem_mesaji})
        mesajlar.append({"role": "user", "content": istek.istem})
        govde: dict[str, Any] = {"model": model, "messages": mesajlar, "temperature": 0.2}
        if istek.sema is not None:
            govde["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "yh_yanit", "strict": True, "schema": istek.sema},
            }
        baslik = {"Content-Type": "application/json", "Accept": "application/json"}
        anahtar = api_key or self.api_key
        if anahtar:
            baslik["Authorization"] = f"Bearer {anahtar}"
        req = urllib.request.Request(url, data=json.dumps(govde, ensure_ascii=False).encode("utf-8"), headers=baslik)
        try:
            with urllib.request.urlopen(req, timeout=min(float(istek.zaman_asimi_sn or 120.0), 300.0)) as r:
                ham = r.read().decode("utf-8", errors="replace")
            veri = json.loads(ham)
        except urllib.error.HTTPError as e:
            hata = f"HTTP {e.code}"
            return AjanSonucu(
                ok=False, cikis_kodu=1, motor=self.ad, model=model, ozet=hata,
                hata=hata, hata_sinifi="limit" if e.code == 429 else "erisim", sure_sn=time.monotonic() - bas,
            )
        except (OSError, TimeoutError, urllib.error.URLError, ValueError) as e:
            hata = f"{type(e).__name__}: {e}"
            return AjanSonucu(
                ok=False, cikis_kodu=1, motor=self.ad, model=model, ozet=hata,
                hata=hata, hata_sinifi="erisim", sure_sn=time.monotonic() - bas,
            )
        sec = (veri.get("choices") or [{}])[0] if isinstance(veri, dict) else {}
        icerik = str((sec.get("message") or {}).get("content") or "").strip()
        u = veri.get("usage") if isinstance(veri, dict) and isinstance(veri.get("usage"), dict) else {}
        kullanim = None
        if u:
            g = int(u.get("prompt_tokens") or 0)
            c = int(u.get("completion_tokens") or 0)
            kullanim = {"girdi": g, "cikti": c, "cache_okuma": 0, "cache_yazma": 0, "arac": 0, "token": g}
        yapilandirilmis = None
        if istek.sema is not None and icerik:
            with contextlib.suppress(ValueError):
                yapilandirilmis = json.loads(icerik)
        satirlar = [s.strip() for s in icerik.splitlines() if s.strip()]
        return AjanSonucu(
            ok=True,
            cikis_kodu=0,
            motor=self.ad,
            model=str(veri.get("model") or model) if isinstance(veri, dict) else model,
            ozet=satirlar[-1] if satirlar else "",
            ham_cikti=icerik,
            kullanim=kullanim,
            sure_sn=time.monotonic() - bas,
            yapilandirilmis=yapilandirilmis,
        )


def adaptor_al(motor: str) -> Any:
    ad = motor.strip().lower()
    if ad == "claude":
        return ClaudeAdaptoru()
    if ad == "codex":
        return CodexAdaptoru()
    if ad == "gemini":
        return GeminiAdaptoru()
    if ad == "opencode":
        return OpenCodeAdaptoru()
    if ad == "direct_http":
        return DirectHTTPAdaptoru()
    raise AjanHatasi(f"bilinmeyen ajan motoru: {motor!r}", kod="ayar")


def claude_stream_json_cevir(sonuc: AjanSonucu) -> str:
    """Claude dışı adaptör sonucunu eski Claude stream-json tüketicilerine kayıpsız çevirir."""
    if sonuc.motor == "claude":
        return sonuc.ham_cikti
    satirlar: list[dict[str, Any]] = []
    for i, ad in enumerate(sonuc.araclar):
        icerik = [{"type": "tool_use", "id": f"{sonuc.motor}-{i}", "name": ad, "input": {}}]
        satirlar.append({"type": "assistant", "message": {"id": f"{sonuc.motor}-a{i}", "content": icerik}})
    usage = None
    if sonuc.kullanim is not None:
        usage = {
            "input_tokens": int(sonuc.kullanim.get("girdi", 0)),
            "output_tokens": int(sonuc.kullanim.get("cikti", 0)),
            "cache_read_input_tokens": int(sonuc.kullanim.get("cache_okuma", 0)),
            "cache_creation_input_tokens": int(sonuc.kullanim.get("cache_yazma", 0)),
        }
        ileti: dict[str, Any] = {"id": f"{sonuc.motor}-son", "content": [], "usage": usage}
        if sonuc.model:
            ileti["model"] = sonuc.model
        satirlar.append({"type": "assistant", "message": ileti})
    bitis: dict[str, Any] = {
        "type": "result",
        "result": sonuc.ozet,
        "is_error": (not sonuc.ok) and bool(sonuc.hata),
    }
    if usage is not None:
        bitis["usage"] = usage
    satirlar.append(bitis)
    if not sonuc.araclar and sonuc.kullanim is None and not sonuc.ozet and sonuc.ham_cikti.strip():
        return sonuc.ham_cikti
    return "\n".join(json.dumps(s, ensure_ascii=False) for s in satirlar) + "\n"
