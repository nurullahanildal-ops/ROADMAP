"""Ana dalın CI durumu: kırmızı kalan GitHub Actions fark edilsin (EKO-KSF-12).

Salt okur (`gh run list` / `gh run view`). Uzak depo GitHub değilse ya da iş akışı yoksa `gh` hiç çağrılmaz."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from . import birlestir, push
from .ayar import Ayar

KIRMIZI = ("failure", "startup_failure", "timed_out")
SAYILMAZ = ("cancelled", "skipped", "neutral", "")  # sonuç vermeyen run diziyi bozmaz
SINIR = 20


def _gh(kok: Path, *a: str) -> Any:
    """`gh` çıktısı (JSON); kurulu değilse, hata verirse ya da çıktı bozuksa None."""
    gh = shutil.which("gh")
    if not gh:
        return None
    try:
        r = subprocess.run(
            [gh, *a], cwd=kok, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15
        )
        return json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def _github_mi(ayar: Ayar) -> bool:
    if not any((ayar.kod_kok / ".github" / "workflows").glob("*.y*ml")):
        return False
    uzak = push.uzak_sec(ayar)
    if not uzak:
        return False
    rc, adres, _ = birlestir._g(ayar, "remote", "get-url", uzak)
    return rc == 0 and "github.com" in adres


def _adimsiz(kok: Path, kimlik: object) -> bool:
    """Hiçbir işte adım yok: iş koşucuda hiç başlamamış (kota / fatura belirtisi)."""
    v = _gh(kok, "run", "view", str(kimlik), "--json", "jobs")
    isler = v.get("jobs") if isinstance(v, dict) else None
    return isinstance(isler, list) and bool(isler) and not any(i.get("steps") for i in isler)


def uyarilar(ayar: Ayar) -> list[str]:
    """Her iş akışı için ana dalda son sonuç kırmızıysa bir uyarı: kaç run, ne zamandan beri."""
    if not _github_mi(ayar):
        return []
    dal = birlestir.ana_dal(ayar)
    if not dal:
        return []
    runlar = _gh(
        ayar.kod_kok, "run", "list", "--branch", dal, "--limit", str(SINIR),
        "--json", "conclusion,createdAt,databaseId,workflowName",
    )
    if not isinstance(runlar, list):
        return ["CI durumu okunamadı: elle bak (gh run list -L 5)"]
    akislar: dict[str, list[dict[str, Any]]] = {}
    for r in runlar:  # gh en yeniden eskiye sıralar
        if str(r.get("conclusion") or "") not in SAYILMAZ:
            akislar.setdefault(str(r.get("workflowName") or "CI"), []).append(r)
    st: list[str] = []
    for ad, liste in akislar.items():
        dizi: list[dict[str, Any]] = []
        for r in liste:
            if r["conclusion"] not in KIRMIZI:
                break
            dizi.append(r)
        if not dizi:
            continue
        en_az = "en az " if len(dizi) == len(liste) else ""
        son = dizi[0].get("databaseId")
        metin = (
            f"CI kırmızı: {ad} ({dal}) {en_az}{len(dizi)} run üst üste başarısız, "
            f"{str(dizi[-1].get('createdAt') or '')[:10]} tarihinden beri (gh run view {son})"
        )
        if _adimsiz(ayar.kod_kok, son):
            metin += " — hiçbir adım koşmamış: kota / fatura sınırına bak"
        st.append(metin)
    return st
