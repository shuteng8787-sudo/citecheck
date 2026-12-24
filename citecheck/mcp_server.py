"""CiteCheck MCP Server (Stdio JSON-RPC 2.0, SSRF-proof allowlisted registries & offline benchmark)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "data"
sys.path.insert(0, str(HERE))
import parser as ref_parser  # noqa: E402
import verifier  # noqa: E402

TOOLS = [
    {
        "name": "citecheck_parse_references",
        "description": "Deterministically parse BibTeX or plain-text reference lists into structured DOI/title/year objects (100% offline).",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "BibTeX or plain-text citation list"}},
            "required": ["text"],
        },
    },
    {
        "name": "citecheck_lookup_benchmark",
        "description": "Query offline pre-generated CiteCheck open-science hallucination detection benchmark results (0 outbound requests).",
        "inputSchema": {
            "type": "object",
            "properties": {"verdict": {"type": "string", "description": "Optional verdict filter"}},
        },
    },
    {
        "name": "citecheck_verify_doi",
        "description": "Verify a single DOI + optional claimed title/year against strictly allowlisted public Crossref/OpenAlex registries.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "doi": {"type": "string"},
                "title": {"type": "string", "default": ""},
                "year": {"type": "integer"},
            },
            "required": ["doi"],
        },
    },
]


def _load_benchmark(verdict_filter: str = "") -> dict[str, Any]:
    p = DATA_DIR / "citecheck_latest.json"
    if not p.exists():
        return {"count": 0, "cases": [], "disclaimer": verifier.DISCLAIMER}
    data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    cases = data.get("cases") if isinstance(data.get("cases"), list) else []
    vf = verdict_filter.strip().lower()
    if vf:
        cases = [c for c in cases if str(c.get("verdict", "")).lower() == vf]
    return {"generated_at": data.get("generated_at"), "count": len(cases), "cases": cases[:30], "disclaimer": verifier.DISCLAIMER}


def handle_rpc(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = str(req.get("method") or "")
    params = req.get("params") if isinstance(req.get("params"), dict) else {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2025-03-26",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "citecheck-openref", "version": "0.1.0"},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        tname = str(params.get("name") or "")
        targs = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        if tname == "citecheck_parse_references":
            out = {"references": ref_parser.parse_references(str(targs.get("text") or "")), "disclaimer": verifier.DISCLAIMER}
        elif tname == "citecheck_lookup_benchmark":
            out = _load_benchmark(str(targs.get("verdict") or ""))
        elif tname == "citecheck_verify_doi":
            out = verifier.verify_reference({
                "cite_key": "mcp-call",
                "doi": ref_parser.normalize_doi(str(targs.get("doi") or "")),
                "title": str(targs.get("title") or ""),
                "year": targs.get("year"),
            })
            out["disclaimer"] = verifier.DISCLAIMER
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}]}}
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        resp = handle_rpc(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
