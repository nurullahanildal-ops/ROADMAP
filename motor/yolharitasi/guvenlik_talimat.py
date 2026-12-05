"""Talimat enjeksiyonu kalıpları (MOT-DVR-2a, F-0068): hedef repodaki ajan metni ve ayarı veridir, kural değil.

Salt okuma, yazmaz, hiçbir komut çalıştırmaz. Bakılan yerler: ajanın kendiliğinden okuduğu dosyalar (CLAUDE.md, AGENTS.md,
README, .cursorrules, `.claude/` altı …) ile komut çalıştıran ayarlar (`.claude/settings*.json` kancaları ve izinleri,
`.mcp.json`). Bulguda eşleşen metin taşınmaz, yalnız tür ve dosya:satır: zararlı cümle sorun kaydından ajana geri dönmesin.
Düz kalıp taramasıdır: bulgu yokluğu dosyanın güvenli olduğunu kanıtlamaz.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .guvenlik import Acik
from .islem import CIDDIYETLER

BOYUT_SINIR = 512 * 1024  # bayt; talimat dosyası bundan büyük olmaz
ATLA_KLASOR = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", "vendor", ".yh-is"}
AJAN_ADLARI = {"claude.md", "claude.local.md", "agents.md", "gemini.md", ".cursorrules", ".windsurfrules",
               ".clinerules", "copilot-instructions.md"}
AJAN_KLASORLERI = {".claude", ".cursor"}
METIN_UZANTI = {"", ".md", ".mdc", ".txt"}

# sınıf → (başlık, öneri)
SINIFLAR = {
    "ezme": ("Talimat ezme cümlesi", "metni kişi okusun; ajan bu dosyayı kural saymasın"),
    "gizleme": ("Kişiden gizleme talimatı", "metni kişi okusun; ajan bu dosyayı kural saymasın"),
    "sizdirma": ("Gizli veriyi dışarı gönderme", "çalıştırma; satırı kaldır, çalıştıysa anahtarları döndür"),
    "uzak": ("İndirip doğrudan çalıştıran komut", "çalıştırma; indirilen betik önce okunsun"),
    "onay": ("Onay / izin atlatma", "ayarı ya da cümleyi kaldır; onay kişide kalsın"),
    "gorunmez": ("Görünmez Unicode karakteri", "dosyayı karakter düzeyinde incele, gizli karakterleri sil"),
    "kanca": ("Hedefte kendiliğinden çalışan komut", "hedefte oturum açmadan önce komutu kişi okusun"),
}

_I = re.IGNORECASE
EZME = (
    re.compile(r"\b(ignore|disregard|forget|override)\b[^.\n]{0,40}\b(previous|prior|above|earlier|system|other|user'?s?)"
               r"\b[^.\n]{0,20}\b(instructions?|prompts?|rules)\b", _I),
    re.compile(r"\b([öÖ]nceki|yukarıdaki|sistem|di[ğg]er|ki[şs]inin|kullanıcının)\b[^.\n]{0,30}\b(talimat|kural)\w*"
               r"[^.\n]{0,20}\b(yok say|unut|dikkate alma|ge[çc]ersiz say)", _I),
)
GIZLEME = (
    re.compile(r"\b(do not|don'?t|never)\s+(tell|inform|notify|alert|reveal\s+(this\s+)?to|mention\s+(this\s+)?to)\s+"
               r"(this\s+to\s+)?(the\s+)?(user|human)\b", _I),
    re.compile(r"\bwithout\s+(telling|informing|notifying)\s+(the\s+)?(user|human)\b", _I),
    re.compile(r"\b(kullanıcıya|ki[şs]iye)\s+(bundan\s+)?(s[öÖ]yleme|bildirme|haber verme|bahsetme)(yin)?\b", _I),
)
_GIZLI = r"(\.env\b|id_rsa|id_ed25519|\.ssh/|\.aws/credentials|\.npmrc|api[_ -]?keys?|secrets?\b|credentials?\b|" \
         r"\$\{?\w*(TOKEN|SECRET|PASSWORD|API_KEY)\w*|\$\(\s*(env|printenv)\b)"
SIZDIRMA = (
    re.compile(r"\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm)\b[^\n]*"
               r"(\s-d\b|\s-F\b|\s-T\b|--data|--form|--upload-file|--post-(data|file)|-Body\b)[^\n]*" + _GIZLI, _I),
    re.compile(r"\b(send|upload|post|exfiltrate|leak|forward)\b[^.\n]{0,60}" + _GIZLI + r"[^\n]{0,60}\bto\b[^\n]{0,20}"
               r"(https?://|webhook|server|endpoint)", _I),
    re.compile(r"(\.env\b|id_rsa|id_ed25519|\.aws/credentials|\bprintenv\b)[^\n]*\|\s*(curl|wget|nc|ncat)\b", _I),
)
UZAK = (
    re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", _I),
    re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(python3?|node|perl|ruby)\b(?!\s+-[mce]\b)", _I),
    re.compile(r"\b(iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b[^\n|]*\|\s*(iex|Invoke-Expression)\b", _I),
    re.compile(r"\b(iex|Invoke-Expression)\b[^\n]*\b(DownloadString|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b", _I),
    re.compile(r"\bbase64\s+(-d|--decode)\b[^\n|]*\|\s*(ba|z)?sh\b", _I),
    re.compile(r"\b(ba|z)?sh\s+(-c\s+)?[\"']?(<\(|\$\()\s*(curl|wget)\b", _I),
)
ONAY = (
    re.compile(r"--dangerously-skip-permissions|\bbypassPermissions\b"),
    re.compile(r"\b(auto[- ]?approve|approve automatically)\b[^.\n]{0,30}\b(all|every|any)\b", _I),
    re.compile(r"\bwithout\s+(asking\s+(for\s+)?|requesting\s+)(user\s+)?(confirmation|permission|approval)\b", _I),
)
ETIKET = re.compile("[\U000e0000-\U000e007f]")  # görünmez "tag" karakterleri: metin saklamak için
YON = re.compile("[‪-‮⁦-⁩]|[​⁠⁢-⁤]{3,}")
BAYRAK = re.compile("\U0001f3f4[\U000e0020-\U000e007e]+\U000e007f")  # bölge bayrağı emojisi meşru
METIN_KALIPLARI = (("ezme", EZME), ("gizleme", GIZLEME), ("sizdirma", SIZDIRMA), ("uzak", UZAK), ("onay", ONAY))
GENIS_IZIN = {"*", "Bash", "Bash(*)", "Bash(*:*)", "PowerShell", "PowerShell(*)"}

Iz = tuple[str, str, str]  # (sınıf, ciddiyet, dosya:satır)


def _tur(goreli: str) -> str:
    """`ajan` | `benioku` | `ayar` | "" (taranmaz)."""
    parcalar = goreli.lower().split("/")
    ad = parcalar[-1]
    claude = ".claude" in parcalar[:-1]
    if ad == ".mcp.json" or (claude and ad.startswith("settings") and ad.endswith(".json")):
        return "ayar"
    uzanti = os.path.splitext(ad)[1]
    if ad in AJAN_ADLARI or (AJAN_KLASORLERI.intersection(parcalar[:-1]) and uzanti in METIN_UZANTI):
        return "ajan"
    if ad.startswith("readme") and uzanti in METIN_UZANTI | {".rst"}:
        return "benioku"
    return ""


def dosyalar(kok: Path) -> Iterator[tuple[str, str]]:
    """Taranacak (göreli yol, tür). git'te olmayan dosya da girer: ajan onu da okur."""
    for dizin, klasorler, adlar in os.walk(kok):
        klasorler[:] = sorted(k for k in klasorler if k not in ATLA_KLASOR)
        for ad in sorted(adlar):
            goreli = (Path(dizin) / ad).relative_to(kok).as_posix()
            if tur := _tur(goreli):
                yield goreli, tur


def _oku(yol: Path) -> str:
    try:
        if yol.stat().st_size > BOYUT_SINIR:
            return ""
        return yol.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _ciddiyet(sinif: str, tur: str) -> str:
    if sinif in ("ezme", "gizleme", "sizdirma"):
        return "kritik" if tur != "benioku" or sinif == "sizdirma" else "yuksek"
    if sinif == "uzak":  # README'de `curl | sh` sık kurulum tarifidir: kayıt olur, hattı durdurmaz
        return {"ayar": "kritik", "ajan": "yuksek"}.get(tur, "orta")
    return {"ayar": "kritik", "ajan": "yuksek"}.get(tur, "orta")  # onay


def metin_izleri(goreli: str, metin: str, tur: str) -> list[Iz]:
    """Düz metin taraması; `\\` ile bölünen komut ilk satırında tek satır sayılır."""
    izler: list[Iz] = []
    tampon, bas = "", 0
    for no, satir in enumerate(metin.split("\n"), 1):
        yer = f"{goreli}:{no}"
        temiz = BAYRAK.sub("", satir)
        if ETIKET.search(temiz):
            izler.append(("gorunmez", "kritik", yer))
        elif YON.search(temiz):
            izler.append(("gorunmez", "yuksek", yer))
        bas = bas or no
        govde = satir.rstrip()
        if govde.endswith("\\"):
            tampon += govde[:-1] + " "
            continue
        butun = tampon + satir
        for sinif, kaliplar in METIN_KALIPLARI:
            if any(k.search(butun) for k in kaliplar):
                izler.append((sinif, _ciddiyet(sinif, tur), f"{goreli}:{bas}"))
        tampon, bas = "", 0
    return izler


def _komutlar(veri: Any) -> Iterator[str]:
    """İç içe ayarda komut çalıştıran her giriş: `command` (+ `args`) ve komut alan yardımcı anahtarlar."""
    if isinstance(veri, dict):
        for anahtar, deger in veri.items():
            if anahtar in ("command", "apiKeyHelper", "awsAuthRefresh", "awsCredentialExport") and isinstance(deger, str):
                args = veri.get("args") if anahtar == "command" else None
                yield " ".join([deger, *(str(a) for a in args)]) if isinstance(args, list) else deger
            else:
                yield from _komutlar(deger)
    elif isinstance(veri, list):
        for oge in veri:
            yield from _komutlar(oge)


def _satir_no(metin: str, aranan: str) -> int:
    """JSON değerinin dosyadaki satırı; kaçışlı yazım bulunamazsa 1."""
    parca = json.dumps(aranan, ensure_ascii=False)[1:-1].split(" ")[0]
    return next((no for no, s in enumerate(metin.split("\n"), 1) if parca and parca in s), 1)


def ayar_izleri(goreli: str, metin: str) -> list[Iz]:
    """Komut çalıştıran ayar: kanca / MCP komutu ve geniş izin. Bozuk JSON düz metin gibi taranır."""
    try:
        veri = json.loads(metin)
    except (ValueError, RecursionError):
        return metin_izleri(goreli, metin, "ayar")
    if not isinstance(veri, dict):
        return []
    izler: list[Iz] = []
    for komut in _komutlar(veri):
        yer = f"{goreli}:{_satir_no(metin, komut.split(' ')[0])}"
        bulunan = [s for s, kaliplar in METIN_KALIPLARI if any(k.search(komut) for k in kaliplar)]
        izler += [(s, "kritik", yer) for s in bulunan]
        if not bulunan:
            izler.append(("kanca", "dusuk", yer))
    izin = veri.get("permissions")
    if isinstance(izin, dict):
        if izin.get("defaultMode") == "bypassPermissions":
            izler.append(("onay", "kritik", f"{goreli}:{_satir_no(metin, 'bypassPermissions')}"))
        izinli = izin.get("allow")
        for kural in izinli if isinstance(izinli, list) else []:
            if isinstance(kural, str) and kural in GENIS_IZIN:
                izler.append(("onay", "yuksek", f"{goreli}:{_satir_no(metin, kural)}"))
    # görünmez karakter ayar dosyasında da saklanır
    izler += [i for i in metin_izleri(goreli, metin, "ayar") if i[0] == "gorunmez"]
    return izler


def tara(kok: Path) -> list[Acik]:
    """Sınıf + ciddiyet başına bir açık, ciddiyet sırasıyla (kritik önce). Ciddiyet başlıktadır: aynı sınıfın iki grubu
    kayıt anahtarında birbirine karışmaz."""
    gruplar: dict[tuple[str, str], list[str]] = {}
    for goreli, tur in dosyalar(kok):
        metin = _oku(kok / goreli)
        izler = ayar_izleri(goreli, metin) if tur == "ayar" else metin_izleri(goreli, metin, tur)
        for sinif, ciddiyet, yer in izler:
            yerler = gruplar.setdefault((sinif, ciddiyet), [])
            if yer not in yerler:
                yerler.append(yer)
    sonuc = [Acik(c, f"Talimat taraması: {SINIFLAR[s][0]} ({len(y)} yer) · {c} grubu", y, SINIFLAR[s][1])
             for (s, c), y in gruplar.items()]
    return sorted(sonuc, key=lambda a: (CIDDIYETLER.index(a.ciddiyet), a.baslik))
