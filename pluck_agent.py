#!/usr/bin/env python3
"""Pluck ecommerce / TikTok Shop agent starter.

A zero-dependency (Python 3.9+ standard library only) command line agent
that calls Pluck's live APIs at https://plucklive.com :

* Free preview endpoints under /api/v1/* (no key, no wallet, no payment).
* The official Pluck MCP server (Streamable HTTP JSON-RPC) at /api/mcp,
  the same server you can add to Claude Code with:

      claude mcp add --transport http pluck https://plucklive.com/api/mcp

* A read-only inspector for the paid /api/x402/* endpoints: it fetches the
  HTTP 402 payment challenge and prints it. It never signs or pays.

Examples:
    python3 pluck_agent.py verify
    python3 pluck_agent.py hook "Stop scrolling if your skin is dry" --product "hydrating serum"
    python3 pluck_agent.py demo
    python3 pluck_agent.py markdown https://plucklive.com/for/skincare
    python3 pluck_agent.py seo https://plucklive.com
    python3 pluck_agent.py domain shopify.com
    python3 pluck_agent.py mcp-tools
    python3 pluck_agent.py mcp-call score_tiktok_hook '{"hook": "POV: your matcha is finally emerald"}'
    python3 pluck_agent.py x402-check score-hook

Built as an open-source example for a Pluck Taskmarket bounty.
MIT licensed. See README.md.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://plucklive.com"
MCP_URL = BASE + "/api/mcp"
USER_AGENT = "pluck-agent-starter/1.0 (+https://plucklive.com/agents)"
TIMEOUT = 60


class PluckError(Exception):
    """A clean, user-facing error (printed as JSON, no stack trace)."""


def http_json(method: str, url: str, payload: dict | None = None) -> tuple[int, dict, dict]:
    """Send one HTTP request and return (status, headers, parsed JSON body).

    A 402 from a paid endpoint is returned, not raised, so callers can
    inspect the payment challenge. Network failures raise PluckError.
    """
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("User-Agent", USER_AGENT)
    req.add_header("Accept", "application/json, text/event-stream")
    # Optional free evaluation / Pro key (see plucklive.com/agents). Unkeyed
    # previews are rate-limited, so PLUCK_KEY raises the daily allowance.
    # The key is read from the environment only and never printed.
    pluck_key = os.environ.get("PLUCK_KEY")
    if pluck_key:
        req.add_header("x-pluck-key", pluck_key)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            status, headers, raw = resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:  # 402 lands here; that is expected
        status, headers, raw = exc.code, dict(exc.headers or {}), exc.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise PluckError(f"network error reaching {url}: {exc}") from exc
    try:
        body = json.loads(raw.decode("utf-8", "replace"))
    except json.JSONDecodeError:
        body = {"raw": raw.decode("utf-8", "replace")[:2000]}
    return status, headers, body


def preview(path: str, params: dict) -> dict:
    """Call a free /api/v1/* preview endpoint and return its JSON body."""
    url = f"{BASE}/api/v1/{path}?" + urllib.parse.urlencode(params)
    status, _headers, body = http_json("GET", url)
    if status != 200:
        raise PluckError(f"GET {url} returned HTTP {status}: {json.dumps(body)[:300]}")
    return body


def mcp_call(method: str, params: dict, request_id: int = 1) -> dict:
    """Send one JSON-RPC request to the Pluck MCP server, return `result`."""
    status, _headers, body = http_json(
        "POST", MCP_URL,
        {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params},
    )
    if status != 200 or "result" not in body:
        raise PluckError(f"MCP {method} failed (HTTP {status}): {json.dumps(body)[:300]}")
    return body["result"]


def emit(obj: object) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- commands

def cmd_hook(args: argparse.Namespace) -> int:
    params = {"hook": args.hook}
    if args.product:
        params["product"] = args.product
    emit(preview("score-hook", params))
    return 0


def cmd_markdown(args: argparse.Namespace) -> int:
    body = preview("url-markdown", {"url": args.url})
    if (not args.full and isinstance(body.get("markdown"), str)
            and len(body["markdown"]) > 1200):
        body = dict(body, markdown=body["markdown"][:1200] + "\n... [truncated, use --full]")
    emit(body)
    return 0


def cmd_seo(args: argparse.Namespace) -> int:
    emit(preview("seo-meta-audit", {"url": args.url}))
    return 0


def cmd_domain(args: argparse.Namespace) -> int:
    emit(preview("domain-intel", {"domain": args.domain}))
    return 0


def cmd_mcp_tools(_args: argparse.Namespace) -> int:
    init = mcp_call("initialize", {
        "protocolVersion": "2025-06-18", "capabilities": {},
        "clientInfo": {"name": "pluck-agent-starter", "version": "1.0"},
    })
    tools = mcp_call("tools/list", {}, request_id=2)["tools"]
    emit({
        "server": init.get("serverInfo"),
        "protocolVersion": init.get("protocolVersion"),
        "toolCount": len(tools),
        "tools": [{"name": t.get("name"), "description": t.get("description", "")}
                  for t in tools],
    })
    return 0


def cmd_mcp_call(args: argparse.Namespace) -> int:
    try:
        arguments = json.loads(args.arguments)
    except json.JSONDecodeError as exc:
        raise PluckError(f"arguments must be a JSON object: {exc}") from exc
    if not isinstance(arguments, dict):
        raise PluckError("arguments must be a JSON object, e.g. '{\"hook\": \"...\"}'")
    result = mcp_call("tools/call", {"name": args.tool, "arguments": arguments}, request_id=3)
    # MCP returns tool output as text content; unwrap JSON text when present.
    # Every content block is shown, and a tool-level error exits non-zero.
    texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
    if not texts:
        emit(result)
    for text in texts:
        try:
            emit(json.loads(text))
        except json.JSONDecodeError:
            print(text)
    return 1 if result.get("isError") else 0


def cmd_x402_check(args: argparse.Namespace) -> int:
    """Inspect a paid endpoint's 402 challenge. Never signs, never pays.

    HTTP 402 here is the expected, healthy result: it is the payment
    challenge (price, network, asset, payTo), not a broken tool. A real
    x402 client or an x-pluck-key is what resolves it.
    """
    params = {}
    for pair in args.param:
        if "=" not in pair:
            raise PluckError(f"--param must be key=value, got {pair!r}")
        key, value = pair.split("=", 1)
        params[key] = value
    url = f"{BASE}/api/x402/{args.endpoint}?" + urllib.parse.urlencode(params)
    status, headers, body = http_json("GET", url)
    emit({
        "url": url,
        "httpStatus": status,
        "paymentRequired": status == 402,
        "challenge": body,
        "note": "Read-only inspection. This starter never signs or pays; "
                "use an x402 client or an x-pluck-key to call paid endpoints.",
    })
    # 402 is success for an inspector; anything else (404, 429, 5xx) is not.
    return 0 if status == 402 else 1


DEMO_HOOKS = [
    "Stop scrolling if your skin is dry",
    "POV: your matcha is finally emerald, not brown",
    "I tested this serum for 30 days so you do not have to",
]


def cmd_demo(_args: argparse.Namespace) -> int:
    """A small end-to-end agent workflow: rank hooks, then audit the store."""
    ranked = []
    for hook in DEMO_HOOKS:
        result = preview("score-hook", {"hook": hook})
        ranked.append({"hook": hook, "score": result.get("score"),
                       "verdict": result.get("verdict")})
    ranked.sort(key=lambda row: row["score"] if isinstance(row["score"], (int, float)) else -1,
                reverse=True)
    emit({
        "workflow": "rank TikTok hooks, then SEO/GEO audit the storefront",
        "rankedHooks": ranked,
        "winner": ranked[0],
        "storeAudit": preview("seo-meta-audit", {"url": "https://plucklive.com"}),
    })
    return 0


def cmd_verify(_args: argparse.Namespace) -> int:
    """Prove live access to every free route this starter uses. Exit 0 = OK."""
    started = time.time()
    checks = []

    def check(name: str, fn, valid=lambda detail: detail is not None) -> None:
        try:
            detail = fn()
            checks.append({"check": name, "ok": bool(valid(detail)), "detail": detail})
        except (PluckError, KeyError, TypeError) as exc:
            checks.append({"check": name, "ok": False, "detail": str(exc)})

    check("preview score-hook", lambda: preview(
        "score-hook", {"hook": DEMO_HOOKS[0]}).get("verdict"))
    check("preview seo-meta-audit", lambda: preview(
        "seo-meta-audit", {"url": "https://plucklive.com"}).get("seoGeoScore"),
        valid=lambda detail: isinstance(detail, (int, float)))
    check("preview domain-intel", lambda: preview(
        "domain-intel", {"domain": "shopify.com"}).get("securityScore"),
        valid=lambda detail: isinstance(detail, (int, float)))
    check("mcp initialize", lambda: mcp_call("initialize", {
        "protocolVersion": "2025-06-18", "capabilities": {},
        "clientInfo": {"name": "pluck-agent-starter", "version": "1.0"},
    }).get("serverInfo"))
    check("mcp tools/list", lambda: len(mcp_call("tools/list", {}, request_id=2)["tools"]),
        valid=lambda detail: isinstance(detail, int) and detail > 0)
    check("x402 challenge is 402 (unpaid)", lambda: http_json(
        "GET", BASE + "/api/x402/score-hook?hook=test")[0],
        valid=lambda detail: detail == 402)

    ok = all(c["ok"] for c in checks)
    emit({"ok": ok, "base": BASE, "elapsedSeconds": round(time.time() - started, 2),
          "checks": checks})
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pluck_agent.py",
        description="Zero-dependency starter agent for Pluck (https://plucklive.com). "
                    "Free preview + MCP routes only; paid x402 routes are inspected, never paid.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("verify", help="prove live access to all free routes")
    p.set_defaults(fn=cmd_verify)

    p = sub.add_parser("demo", help="rank three hooks, then audit a storefront")
    p.set_defaults(fn=cmd_demo)

    p = sub.add_parser("hook", help="score a 3-second TikTok Shop hook (free preview)")
    p.add_argument("hook")
    p.add_argument("--product", help="optional product name")
    p.set_defaults(fn=cmd_hook)

    p = sub.add_parser("markdown", help="extract clean Markdown from a URL (free preview)")
    p.add_argument("url")
    p.add_argument("--full", action="store_true", help="do not truncate the markdown field")
    p.set_defaults(fn=cmd_markdown)

    p = sub.add_parser("seo", help="SEO + AI/GEO readiness audit (free preview)")
    p.add_argument("url")
    p.set_defaults(fn=cmd_seo)

    p = sub.add_parser("domain", help="DNS / SPF / DMARC / HTTPS intel (free preview)")
    p.add_argument("domain")
    p.set_defaults(fn=cmd_domain)

    p = sub.add_parser("mcp-tools", help="list tools on the Pluck MCP server")
    p.set_defaults(fn=cmd_mcp_tools)

    p = sub.add_parser("mcp-call", help="call one Pluck MCP tool with JSON arguments")
    p.add_argument("tool")
    p.add_argument("arguments", help='JSON object, e.g. \'{"hook": "..."}\'')
    p.set_defaults(fn=cmd_mcp_call)

    p = sub.add_parser("x402-check", help="inspect a paid endpoint's 402 challenge (never pays)")
    p.add_argument("endpoint", help="e.g. score-hook, shopify-extract, url-markdown")
    p.add_argument("--param", action="append", default=[],
                   help="query parameter as key=value (repeatable)")
    p.set_defaults(fn=cmd_x402_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except PluckError as exc:
        emit({"error": str(exc), "hint": "Check connectivity to plucklive.com and retry."})
        return 1


if __name__ == "__main__":
    sys.exit(main())
