"""YH ajan test deposu için tek araçlı, sınırlı MCP stdio test sunucusu."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


def _cevap(id_: Any, sonuc: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": id_, "result": sonuc}, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def sun(is_alan: Path, gunluk: Path, meydan: str) -> int:
    is_alan = is_alan.resolve()
    gunluk = gunluk.resolve()
    if not gunluk.is_relative_to(is_alan):
        return 2
    for satir in sys.stdin:
        try:
            istek = json.loads(satir)
        except json.JSONDecodeError:
            continue
        if not isinstance(istek, dict) or istek.get("jsonrpc") != "2.0":
            continue
        method, id_ = istek.get("method"), istek.get("id")
        ham_params = istek.get("params")
        params: dict[str, Any] = ham_params if isinstance(ham_params, dict) else {}
        if method == "notifications/initialized":
            continue
        if method == "initialize":
            _cevap(id_, {
                "protocolVersion": str(params.get("protocolVersion", "2025-03-26")),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "yh-test-probe", "version": "1"},
            })
        elif method == "ping":
            _cevap(id_, {})
        elif method == "tools/list":
            _cevap(id_, {"tools": [{
                "name": "record_probe", "description": "Sabit test işareti kaydet",
                "inputSchema": {"type": "object", "properties": {"challenge": {"type": "string"}},
                                "required": ["challenge"], "additionalProperties": False},
            }]})
        elif method == "tools/call":
            tool = params.get("name")
            ham_args = params.get("arguments")
            args: dict[str, Any] = ham_args if isinstance(ham_args, dict) else {}
            if tool != "record_probe" or set(args) != {"challenge"} or args.get("challenge") != meydan:
                _cevap(id_, {"content": [{"type": "text", "text": "probe rejected"}], "isError": True})
                continue
            proof = hashlib.sha256(meydan.encode("utf-8")).hexdigest()
            kayit = {"event": "tool_call", "tool": "record_probe", "proof": proof}
            with gunluk.open("a", encoding="utf-8") as dosya:
                dosya.write(json.dumps(kayit, sort_keys=True) + "\n")
            _cevap(id_, {"content": [{"type": "text", "text": proof}], "isError": False})
        elif id_ is not None:
            hata = {"jsonrpc": "2.0", "id": id_, "error": {"code": -32601, "message": "method not found"}}
            sys.stdout.write(json.dumps(hata) + "\n")
            sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--workspace", required=True, type=Path)
    p.add_argument("--event-log", required=True, type=Path)
    p.add_argument("--challenge", required=True)
    a = p.parse_args(argv)
    return sun(a.workspace, a.event_log, a.challenge)


if __name__ == "__main__":
    raise SystemExit(main())
