"""Ekip kipi (MOT-EKP-1a, F-0067): makineler arası madde sahipliği uzak git ref'iyle tutulur.

`refs/yh/sahip/<id>` ebeveynsiz bir commit'i gösterir; commit iletisi JSON'dur (makine, zaman, dal). Ref
`--force-with-lease=<ref>:` (beklenen değer boş = yalnız yoksa oluştur) ile itilir: iki makine aynı maddeyi alamaz.
"""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .hata import YhHata

ONEK = "refs/yh/sahip/"
UZAK = "origin"
GIT_ZAMANI = 60
_KIMLIK_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class SahipVar(YhHata):
    """Madde uzakta zaten sahipli."""


@dataclass(frozen=True)
class Sahiplik:
    id: str  # küçük harf
    makine: str
    zaman: str  # ISO 8601, saat dilimli
    dal: str
    sha: str


def _git(kok: Path, *argv: str) -> tuple[int, str, str]:
    # Sahiplik commit'i kişinin git kimliğini taşımaz; taze klonda kimlik ayarı da gerekmez.
    ortam = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_AUTHOR_NAME": "yh",
        "GIT_AUTHOR_EMAIL": "yh@localhost",
        "GIT_COMMITTER_NAME": "yh",
        "GIT_COMMITTER_EMAIL": "yh@localhost",
    }
    try:
        r = subprocess.run(
            ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace",
            check=False, timeout=GIT_ZAMANI, stdin=subprocess.DEVNULL, env=ortam,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, "", str(e)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def _zorunlu(kok: Path, *argv: str) -> str:
    kod, cikti, uyari = _git(kok, *argv)
    if kod != 0:
        raise YhHata(f"ekip: `git {argv[0]}` başarısız: {uyari or cikti or kod}")
    return cikti


def _kimlik(id_: str) -> str:
    k = id_.strip().lower()  # Windows'ta ref dosya adı büyük / küçük harf ayırmaz
    if not _KIMLIK_RE.fullmatch(k):
        raise YhHata(f"ekip: geçersiz madde kimliği: {id_!r}")
    return k


def makine_adi(kok: Path) -> str:
    """`git config yh.makine`, yoksa bilgisayar adı; dal adında kullanılabilecek biçimde."""
    ham = _git(kok, "config", "--get", "yh.makine")[1] or socket.gethostname()
    return re.sub(r"[^a-z0-9_-]+", "-", ham.lower()).strip("-") or "makine"


def _uzak_refler(kok: Path, uzak: str, desen: str = ONEK + "*") -> dict[str, str]:
    """Madde kimliği → uzaktaki sahiplik commit'i."""
    s: dict[str, str] = {}
    for satir in _zorunlu(kok, "ls-remote", uzak, desen).splitlines():
        sha, _, ref = satir.partition("\t")
        if ref.startswith(ONEK):
            s[ref[len(ONEK) :]] = sha
    return s


def _oku(kok: Path, id_: str, sha: str) -> Sahiplik:
    """Yerelde bulunan sahiplik commit'ini okur. Okunamayan içerik de sahipliktir: alanlar boş kalır."""
    govde = _zorunlu(kok, "cat-file", "commit", sha).partition("\n\n")[2]
    try:
        v = json.loads(govde)
    except ValueError:
        v = None
    if not isinstance(v, dict):
        v = {}
    return Sahiplik(id_, str(v.get("makine") or ""), str(v.get("zaman") or ""), str(v.get("dal") or ""), sha)


def _getir(kok: Path, uzak: str, refler: dict[str, str]) -> list[Sahiplik]:
    eksik = [ONEK + k for k, sha in refler.items() if _git(kok, "cat-file", "-e", sha)[0] != 0]
    if eksik:
        _zorunlu(kok, "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", uzak, *eksik)
    return [_oku(kok, k, sha) for k, sha in sorted(refler.items())]


def liste(kok: Path, uzak: str = UZAK) -> list[Sahiplik]:
    """Uzaktaki bütün sahiplikler, kimlik sırasıyla."""
    try:
        return _getir(kok, uzak, _uzak_refler(kok, uzak))
    except YhHata:
        # Listeleme ile getirme arasında bir ref silinmiş / değişmiş olabilir: bir kez daha bakılır.
        return _getir(kok, uzak, _uzak_refler(kok, uzak))


def al(kok: Path, id_: str, dal: str = "", uzak: str = UZAK) -> Sahiplik:
    """Maddeyi bu makine adına sahiplenir. Ref uzakta varsa `SahipVar`; uzağa ulaşılamazsa `YhHata`."""
    k = _kimlik(id_)
    ref = ONEK + k
    makine = makine_adi(kok)
    dal = dal or f"yh/{makine}/{k}"
    zaman = datetime.now().astimezone().isoformat(timespec="seconds")
    # `no`: aynı içerikli iki commit aynı sha olur ve ikinci itme "güncel" diye başarılı sayılırdı.
    ileti = json.dumps({"makine": makine, "zaman": zaman, "dal": dal, "no": uuid.uuid4().hex}, ensure_ascii=False)
    agac = _zorunlu(kok, "mktree")
    sha = _zorunlu(kok, "commit-tree", agac, "-m", ileti)
    kod, cikti, uyari = _git(kok, "push", "--quiet", f"--force-with-lease={ref}:", uzak, f"{sha}:{ref}")
    if kod == 0:
        return Sahiplik(k, makine, zaman, dal, sha)
    var = _uzak_refler(kok, uzak, ref)
    if k not in var:
        raise YhHata(f"ekip: {k.upper()} sahiplenilemedi: {uyari or cikti or kod}")
    if var[k] == sha:  # itme uzağa işlendi, yanıt yolda kayboldu
        return Sahiplik(k, makine, zaman, dal, sha)
    s = _getir(kok, uzak, {k: var[k]})[0]
    raise SahipVar(f"ekip: {k.upper()} zaten sahipli: makine {s.makine or '?'}, {s.zaman or '?'}")


def birak(kok: Path, id_: str, uzak: str = UZAK, zorla: bool = False) -> bool:
    """Sahiplik ref'ini siler. Ref yoksa False. Başka makinenin sahipliği yalnız `zorla` ile silinir."""
    k = _kimlik(id_)
    ref = ONEK + k
    var = _uzak_refler(kok, uzak, ref)
    if k not in var:
        return False
    if not zorla:
        s = _getir(kok, uzak, {k: var[k]})[0]
        if s.makine != makine_adi(kok):
            raise SahipVar(f"ekip: {k.upper()} başka makinenin: {s.makine or '?'}; bırakılmadı")
    # Beklenen değer okunan commit: arada sahip değiştiyse silme reddedilir.
    _zorunlu(kok, "push", "--quiet", f"--force-with-lease={ref}:{var[k]}", uzak, f":{ref}")
    return True
