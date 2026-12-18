"""OpenCode'suz doğrudan loopback HTTP yerel araç/kodlama döngüsü (`yh_ajan.yerel_dongu`).

VAREZ'in yerel Qwen4 sunucusu (`127.0.0.1:8091/v1`) ile sıfır CLI başlatma gecikmesiyle
konuşur:
- Sohbet / sesli / salt-okuma hızlı isteklerde tek turda `enable_thinking: False`.
- Basit / orta kodlama (`S`/`M`) işlerinde yalnız 5 yalın araç (`dosya_oku`, `dosya_duzenle`,
  `dosya_ara`, `klasor_listele`, `komut_calistir`) + `YasakYolBekcisi` + Qwen4 `reasoning_content`
  korumalı çok-turlu döngü.
- Sunucu kapalıysa (<1 sn) veya yerel model 3 kez takılırsa `calistir()`'ın Codex/Gemini/Claude'a
  devredebilmesi için temiz `hata_sinifi` döner.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .adaptorler import loopback_mu
from .guvenlik import temiz_ortam
from .tipler import AjanIstegi, AjanOlay, AjanSonucu, OlayDinleyici

_ATLANAN_DIZINLER = frozenset({
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".mypy_cache",
    ".ruff_cache",
})

_KIRMIZI_PARCALAR = frozenset({".git", ".claude", ".ssh", ".gnupg", ".aws"})
_KIRMIZI_DOSYALAR = frozenset({".env", "id_rsa", "id_ed25519", "credentials.json"})

_ARAC_SEMALARI_OKUMA: tuple[dict[str, Any], ...] = (
    {
        "type": "function",
        "function": {
            "name": "klasor_listele",
            "description": "Çalışma dizini içindeki bir klasörü listeler.",
            "parameters": {
                "type": "object",
                "properties": {"yol": {"type": "string", "description": "Göreli klasör yolu (varsayılan '.')"}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dosya_oku",
            "description": "Çalışma dizini içindeki bir metin dosyasını satır aralığıyla okur.",
            "parameters": {
                "type": "object",
                "properties": {
                    "yol": {"type": "string", "description": "Göreli dosya yolu"},
                    "baslangic": {"type": "integer", "description": "Başlangıç satırı (1 tabanlı)"},
                    "satir_sayisi": {"type": "integer", "description": "En çok okunacak satır (varsayılan 160)"},
                },
                "required": ["yol"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dosya_ara",
            "description": "Çalışma dizinindeki metin dosyalarında desen (alt dizgi veya regex) arar.",
            "parameters": {
                "type": "object",
                "properties": {
                    "desen": {"type": "string", "description": "Aranacak metin veya regex"},
                    "yol": {"type": "string", "description": "Göreli alt klasör (varsayılan '.')"},
                },
                "required": ["desen"],
            },
        },
    },
)

_ARAC_SEMALARI_YAZMA: tuple[dict[str, Any], ...] = (
    *_ARAC_SEMALARI_OKUMA,
    {
        "type": "function",
        "function": {
            "name": "dosya_duzenle",
            "description": (
                "Göreli yoldaki dosyayı düzenler veya oluşturur. "
                "`eski` verilirse birebir değiştirir; `eski` boşsa yeni dosya yazar."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "yol": {"type": "string", "description": "Göreli dosya yolu"},
                    "eski": {"type": "string", "description": "Değiştirilecek mevcut metin (yeni dosyada boş)"},
                    "yeni": {"type": "string", "description": "Yeni metin"},
                },
                "required": ["yol", "yeni"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "komut_calistir",
            "description": "Çalışma dizininde doğrulama/test/lint komutu çalıştırır (en çok 30 sn).",
            "parameters": {
                "type": "object",
                "properties": {"komut": {"type": "string", "description": "Çalıştırılacak kabuk komutu"}},
                "required": ["komut"],
            },
        },
    },
)

_SISTEM_KOD = (
    "Sen yerel çalışan hızlı ve titiz bir yazılım/dosya ajanısın. "
    "Verilen görevi yalnız tanımlı araçları kullanarak çöz. "
    "Dosyayı düzenlemeden önce mutlaka `dosya_oku` ile oku. "
    "Düzenleme sonrası ilgili test veya doğrulama komutunu `komut_calistir` ile çalıştır. "
    "İş bitince kısa, net ve Türkçe özet ver."
)

_SISTEM_SOHBET = (
    "Kısa, net, doğrudan ve Türkçe yanıt ver. Uydurma yapma; bilmediğin güncel bilgiyi açıkça belirt."
)


def _guvenli_yol(kok: Path, goreli: str, yasak_yollar: tuple[str, ...]) -> Path:
    ham = (goreli or ".").strip().strip('"').strip("'")
    if not ham:
        ham = "."
    p = Path(ham)
    hedef = p.resolve() if p.is_absolute() else (kok / p).resolve()
    kok_r = kok.resolve()
    if not hedef.is_relative_to(kok_r):
        raise ValueError(f"çalışma dizini dışı yol yasak: {goreli}")
    rel = hedef.relative_to(kok_r).as_posix()
    parcalar = set(hedef.relative_to(kok_r).parts)
    if parcalar & _KIRMIZI_PARCALAR or hedef.name.lower() in _KIRMIZI_DOSYALAR or hedef.name.lower().startswith(".env."):
        raise ValueError(f"korunan kırmızı yol yasak: {rel}")
    for y in yasak_yollar:
        yn = y.replace("\\", "/").strip("/")
        if yn and (rel == yn or rel.startswith(yn + "/")):
            raise ValueError(f"yasak yol: {rel}")
    return hedef


def _arac_uygula(
    ad: str,
    arg: dict[str, Any],
    kok: Path,
    *,
    salt_okuma: bool,
    yasak_yollar: tuple[str, ...],
) -> str:
    try:
        if ad == "klasor_listele":
            hedef = _guvenli_yol(kok, str(arg.get("yol") or "."), yasak_yollar)
            if not hedef.is_dir():
                return f"HATA: klasör değil: {hedef.name}"
            ogeler = sorted(
                (p for p in hedef.iterdir() if p.name not in _ATLANAN_DIZINLER),
                key=lambda x: (not x.is_dir(), x.name.lower()),
            )[:60]
            satir = [f"[dir] {p.name}" if p.is_dir() else f"{p.name} ({p.stat().st_size} B)" for p in ogeler]
            return "\n".join(satir) or "(boş klasör)"

        if ad == "dosya_oku":
            hedef = _guvenli_yol(kok, str(arg.get("yol") or ""), yasak_yollar)
            if not hedef.is_file():
                return f"HATA: dosya yok: {arg.get('yol')}"
            bas = max(1, int(arg.get("baslangic") or 1))
            adet = max(1, min(300, int(arg.get("satir_sayisi") or 160)))
            satirlar = hedef.read_text(encoding="utf-8", errors="replace").splitlines()
            dilim = satirlar[bas - 1 : bas - 1 + adet]
            num = [f"{bas + i}: {s}" for i, s in enumerate(dilim)]
            son = f"\n... (toplam {len(satirlar)} satır)" if bas - 1 + adet < len(satirlar) else ""
            return ("\n".join(num) + son)[:8000]

        if ad == "dosya_ara":
            desen = str(arg.get("desen") or "").strip()
            if not desen:
                return "HATA: desen boş"
            hedef = _guvenli_yol(kok, str(arg.get("yol") or "."), yasak_yollar)
            try:
                rx = re.compile(desen, re.IGNORECASE)
            except re.error:
                rx = re.compile(re.escape(desen), re.IGNORECASE)
            bulunan: list[str] = []
            kok_r = kok.resolve()
            for root, dirs, files in os.walk(hedef):
                dirs[:] = [d for d in dirs if d not in _ATLANAN_DIZINLER]
                for fn in files:
                    fp = Path(root) / fn
                    if fp.stat().st_size > 512_000:
                        continue
                    try:
                        metin = fp.read_text(encoding="utf-8", errors="replace")
                    except OSError:
                        continue
                    for idx, line in enumerate(metin.splitlines(), 1):
                        if rx.search(line):
                            rel = fp.resolve().relative_to(kok_r).as_posix()
                            bulunan.append(f"{rel}:{idx}: {line.strip()[:140]}")
                            if len(bulunan) >= 35:
                                return "\n".join(bulunan) + "\n... (ilk 35 eşleşme)"
            return "\n".join(bulunan) or "(eşleşme yok)"

        if ad == "dosya_duzenle":
            if salt_okuma:
                return "HATA: salt okuma kipinde yazma yasak"
            hedef = _guvenli_yol(kok, str(arg.get("yol") or ""), yasak_yollar)
            eski = str(arg.get("eski") or "")
            yeni = str(arg.get("yeni") if arg.get("yeni") is not None else "")
            if eski:
                if not hedef.is_file():
                    return f"HATA: düzenlenecek dosya yok: {arg.get('yol')}"
                mevcut = hedef.read_text(encoding="utf-8", errors="replace")
                if eski not in mevcut:
                    return "HATA: 'eski' metin dosyada bulunamadı; önce dosya_oku ile birebir oku"
                guncel = mevcut.replace(eski, yeni, 1)
                hedef.write_text(guncel, encoding="utf-8", newline="\n")
                return f"OK: güncellendi ({hedef.name})"
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_text(yeni, encoding="utf-8", newline="\n")
            return f"OK: yazıldı ({hedef.name}, {len(yeni)} karakter)"

        if ad == "komut_calistir":
            if salt_okuma:
                return "HATA: salt okuma kipinde komut yasak"
            komut = str(arg.get("komut") or "").strip()
            if not komut:
                return "HATA: komut boş"
            r = subprocess.run(
                komut,
                cwd=kok,
                shell=True,  # noqa: S602
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=temiz_ortam(),
                timeout=30,
                check=False,
            )
            cikti = ((r.stdout or "") + ("\n" + r.stderr if r.stderr else "")).strip()
            return f"rc={r.returncode}\n{cikti[-3500:]}"

        return f"HATA: bilinmeyen araç: {ad}"
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        return f"HATA: {e}"


class DirectToolLoop:
    """OpenCode'suz doğrudan loopback OpenAI-uyumlu HTTP araç ve sohbet yürütücüsü."""

    def __init__(self, base_url: str, *, api_key: str = "", azami_tur: int = 10) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.azami_tur = azami_tur

    def _istek_at(self, govde: dict[str, Any], zaman_asimi: float) -> dict[str, Any]:
        url = self.base_url + ("/chat/completions" if self.base_url.endswith("/v1") else "/v1/chat/completions")
        baslik = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.api_key:
            baslik["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(govde, ensure_ascii=False).encode("utf-8"),
            headers=baslik,
        )
        with urllib.request.urlopen(req, timeout=zaman_asimi) as r:
            return json.loads(r.read().decode("utf-8", errors="replace"))

    def calistir(
        self,
        istek: AjanIstegi,
        model: str,
        *,
        olay_cb: OlayDinleyici | None = None,
        iptal_olayi: threading.Event | None = None,
    ) -> AjanSonucu:
        bas = time.monotonic()
        if not loopback_mu(self.base_url):
            hata = f"loopback dışı direct_http adresi reddedildi: {self.base_url}"
            return AjanSonucu(False, 2, "direct_http", model, ozet=hata, hata=hata, hata_sinifi="gizlilik")

        kok = Path(istek.calisma_dizini).resolve()
        kod_modu = istek.arac_gerekli and not istek.salt_okuma
        # Hızlı sesli/sohbet/dosya: düşünme kapalı (en düşük ms); kodlama/hata: efor low değilse düşünme açık
        dusunme_acik = (
            istek.gorev_turu in ("kod", "kod_yazma", "hata_ayiklama", "kod_inceleme", "mimari", "mimari_planlama")
            and istek.efor != "low"
            and istek.arac_gerekli
        )
        araclar_sema = (
            ()
            if not istek.arac_gerekli
            else (_ARAC_SEMALARI_OKUMA if istek.salt_okuma else _ARAC_SEMALARI_YAZMA)
        )
        sistem = _SISTEM_KOD if istek.arac_gerekli else _SISTEM_SOHBET
        mesajlar: list[dict[str, Any]] = [
            {"role": "system", "content": sistem},
            {"role": "user", "content": istek.istem},
        ]

        girdi_tok = 0
        cikti_tok = 0
        arac_gecmisi: list[str] = []
        tekrar_sayac: dict[str, int] = {}
        tur_siniri = self.azami_tur if istek.arac_gerekli else 1
        gercek_model = model
        ham_parcalar: list[str] = []

        for _ in range(tur_siniri):
            if iptal_olayi is not None and iptal_olayi.is_set():
                return AjanSonucu(
                    False, 130, "direct_http", gercek_model, ozet="iptal edildi",
                    hata="iptal edildi", hata_sinifi="iptal", sure_sn=round(time.monotonic() - bas, 3),
                )
            kalan = max(5.0, min(120.0, istek.zaman_asimi_sn - (time.monotonic() - bas)))
            govde: dict[str, Any] = {
                "model": model,
                "messages": mesajlar,
                "temperature": 0.1 if (kod_modu or istek.arac_gerekli) else 0.3,
                "max_tokens": 2048 if dusunme_acik else 768,
                "stream": False,
                "chat_template_kwargs": {"enable_thinking": bool(dusunme_acik)},
            }
            if not dusunme_acik:
                govde["reasoning_effort"] = "none"
            if araclar_sema:
                govde["tools"] = list(araclar_sema)
                govde["tool_choice"] = "auto"
            if istek.sema is not None and not araclar_sema:
                govde["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {"name": "yh_cikti", "strict": True, "schema": istek.sema},
                }

            try:
                yanit = self._istek_at(govde, kalan)
            except urllib.error.HTTPError as e:
                detay = ""
                with contextlib.suppress(Exception):
                    detay = e.read().decode("utf-8", errors="replace")[:300]
                sinif = "limit" if e.code == 429 else "erisim"
                return AjanSonucu(
                    False, 1, "direct_http", gercek_model,
                    ozet=f"HTTP {e.code}: {detay}", hata=f"HTTP {e.code}: {detay}",
                    hata_sinifi=sinif, sure_sn=round(time.monotonic() - bas, 3),
                )
            except (OSError, TimeoutError, urllib.error.URLError, ValueError) as e:
                return AjanSonucu(
                    False, 1, "direct_http", gercek_model,
                    ozet=f"yerel servis erişilemedi: {e}", hata=str(e),
                    hata_sinifi="erisim", sure_sn=round(time.monotonic() - bas, 3),
                )

            gercek_model = str(yanit.get("model") or gercek_model)
            u = yanit.get("usage") if isinstance(yanit.get("usage"), dict) else {}
            girdi_tok += int(u.get("prompt_tokens") or 0)
            cikti_tok += int(u.get("completion_tokens") or 0)

            sec = (yanit.get("choices") or [{}])[0]
            msg = sec.get("message") if isinstance(sec, dict) and isinstance(sec.get("message"), dict) else {}
            icerik = str(msg.get("content") or "").strip()
            dusunce = str(msg.get("reasoning_content") or "")
            cagrilar = msg.get("tool_calls") if isinstance(msg.get("tool_calls"), list) else []

            if cagrilar:
                asistan_msg: dict[str, Any] = {"role": "assistant", "content": icerik or None, "tool_calls": cagrilar}
                # Qwen4 çok turlu araç doğrulamasında reasoning_content korunmalı
                if dusunce:
                    asistan_msg["reasoning_content"] = dusunce
                mesajlar.append(asistan_msg)

                for c in cagrilar[:4]:
                    fn = c.get("function") if isinstance(c, dict) and isinstance(c.get("function"), dict) else {}
                    ad = str(fn.get("name") or "").strip()
                    ham_arg = fn.get("arguments")
                    if isinstance(ham_arg, str):
                        try:
                            arg = json.loads(ham_arg) if ham_arg.strip() else {}
                        except ValueError:
                            arg = {}
                    elif isinstance(ham_arg, dict):
                        arg = ham_arg
                    else:
                        arg = {}
                    anahtar = f"{ad}:{json.dumps(arg, sort_keys=True, ensure_ascii=False)}"
                    tekrar_sayac[anahtar] = tekrar_sayac.get(anahtar, 0) + 1
                    if tekrar_sayac[anahtar] >= 3:
                        hata_t = f"yerel araç döngüsü takıldı ({ad} 3 kez yinelendi)"
                        return AjanSonucu(
                            False, 1, "direct_http", gercek_model,
                            ozet=hata_t, hata=hata_t, hata_sinifi="calisma",
                            araclar=tuple(arac_gecmisi),
                            sure_sn=round(time.monotonic() - bas, 3),
                        )
                    arac_gecmisi.append(ad)
                    if olay_cb is not None:
                        ayr = str(arg.get("yol") or arg.get("komut") or arg.get("desen") or "")[:80]
                        olay_cb(AjanOlay("tool_start", arac=ad, ayrinti=ayr, zaman=time.time()))
                    cikti = _arac_uygula(
                        ad,
                        arg,
                        kok,
                        salt_okuma=istek.salt_okuma,
                        yasak_yollar=istek.yasak_yollar,
                    )
                    if olay_cb is not None:
                        olay_cb(AjanOlay("tool_end", arac=ad, cikti=(cikti[-300:],) if cikti else (), zaman=time.time()))
                    mesajlar.append({
                        "role": "tool",
                        "tool_call_id": str(c.get("id") or f"call_{len(arac_gecmisi)}"),
                        "name": ad,
                        "content": cikti[:4000],
                    })
                continue

            if icerik:
                ham_parcalar.append(icerik)
                if olay_cb is not None:
                    olay_cb(AjanOlay("text", metin=icerik, zaman=time.time()))
                kullanim = {
                    "girdi": girdi_tok,
                    "cikti": cikti_tok,
                    "cache_okuma": 0,
                    "cache_yazma": 0,
                    "arac": len(arac_gecmisi),
                    "token": girdi_tok + cikti_tok,
                }
                if olay_cb is not None:
                    olay_cb(AjanOlay("done", kullanim=kullanim, model=gercek_model, zaman=time.time()))
                return AjanSonucu(
                    ok=True,
                    cikis_kodu=0,
                    motor="direct_http",
                    model=gercek_model,
                    ozet=icerik,
                    ham_cikti="\n".join(ham_parcalar),
                    kullanim=kullanim,
                    araclar=tuple(arac_gecmisi),
                    sure_sn=round(time.monotonic() - bas, 3),
                )

        hata_s = f"yerel araç döngüsü {tur_siniri} turda sonuca ulaşamadı"
        return AjanSonucu(
            False, 1, "direct_http", gercek_model,
            ozet=hata_s, hata=hata_s, hata_sinifi="calisma",
            araclar=tuple(arac_gecmisi),
            sure_sn=round(time.monotonic() - bas, 3),
        )


__all__ = ["DirectToolLoop"]
