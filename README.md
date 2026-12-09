# Pluck Agent Starter: MCP + x402 Ecommerce / TikTok Shop Template

A clean, runnable, zero-dependency starter for building agents on
[Pluck](https://plucklive.com), the AI live-shopping host and TikTok Shop
toolkit for Shopify and ecommerce sellers. Developer hub:
[plucklive.com/agents](https://plucklive.com/agents).

One Python file, standard library only (Python 3.9+), no API key, no
wallet, nothing to install. It calls Pluck's free preview endpoints and
the official Pluck MCP server live, and it can inspect (never pay) the
paid x402 endpoints.

## Quickstart

```bash
git clone <this-repo-url>
cd <this-repo>
python3 pluck_agent.py verify   # proves live access to every free route
python3 pluck_agent.py demo     # rank 3 TikTok hooks, then audit a storefront
```

`verify` exits 0 only if all six live checks pass. Real output captured
on 9 December 2026 is in [`examples/verify.json`](examples/verify.json):

```json
{
  "ok": true,
  "base": "https://plucklive.com",
  "checks": [
    { "check": "preview score-hook", "ok": true, "detail": "weak" },
    { "check": "preview seo-meta-audit", "ok": true, "detail": 68 },
    { "check": "preview domain-intel", "ok": true, "detail": 100 },
    { "check": "mcp initialize", "ok": true,
      "detail": { "name": "pluck-mcp", "version": "1.2.0" } },
    { "check": "mcp tools/list", "ok": true, "detail": 16 },
    { "check": "x402 challenge is 402 (unpaid)", "ok": true, "detail": 402 }
  ]
}
```

## Use Pluck inside Claude Code / Cursor

Add the official Pluck MCP server (registry name `com.plucklive/pluck`)
to Claude Code in one line:

```bash
claude mcp add --transport http pluck https://plucklive.com/api/mcp
```

For Claude Desktop, Cursor or Codex, paste the config from
[`mcp.json`](mcp.json):

```json
{
  "mcpServers": {
    "pluck": { "url": "https://plucklive.com/api/mcp" }
  }
}
```

That gives your agent 16 tools, including `score_tiktok_hook`,
`extract_shopify_product`, `check_tiktok_compliance`,
`audit_seo_geo_meta` and `extract_url_markdown`. Full list captured live
in [`examples/mcp-tools.json`](examples/mcp-tools.json).

## Commands

| Command | What it does | Route | Cost |
|---|---|---|---|
| `verify` | Six live checks across preview, MCP and x402 challenge | mixed | free |
| `demo` | Rank three hooks, then SEO/GEO audit a storefront | preview | free |
| `hook "<line>" [--product X]` | Score a 3-second TikTok hook, 0 to 3 | `/api/v1/score-hook` | free preview |
| `markdown <url> [--full]` | Clean Markdown, headings, price, JSON-LD | `/api/v1/url-markdown` | free preview |
| `seo <url>` | SEO + AI/GEO readiness score and fixes | `/api/v1/seo-meta-audit` | free preview |
| `domain <domain>` | DNS, SPF/DMARC, HTTPS security intel | `/api/v1/domain-intel` | free preview |
| `mcp-tools` | List the 16 tools on the Pluck MCP server | `/api/mcp` | free |
| `mcp-call <tool> '<json>'` | Call any MCP tool with JSON arguments | `/api/mcp` | free as tested |
| `x402-check <endpoint> [--param k=v]` | Print a paid endpoint's HTTP 402 challenge | `/api/x402/*` | read-only, never pays |

Examples:

```bash
python3 pluck_agent.py hook "POV: your matcha is finally emerald, not brown" --product "Uji matcha"
python3 pluck_agent.py markdown https://plucklive.com/for/skincare
python3 pluck_agent.py mcp-call score_tiktok_hook '{"hook": "I tested this serum for 30 days so you do not have to"}'
python3 pluck_agent.py x402-check shopify-extract --param url=https://plucklive.com/for/skincare
```

Real sample output from running these live on 9 December 2026 is committed
under [`examples/`](examples/): `verify.json`, `demo.json`,
`score-hook.json`, `url-markdown.json`, `mcp-tools.json`,
`mcp-call-score-hook.json` and `x402-challenge.json`. For example, the
hook scorer returned a score of 1.95 with verdict "strong" for the matcha
hook above, and 0.45 "weak" for "Stop scrolling if your skin is dry".

## Free vs paid, honestly

Pluck sells 16 pay-per-call endpoints under `/api/x402/*` (Base USDC via
x402 v2, or Tempo via MPP), priced from $0.002 to $0.05 per call. See the
full table at [plucklive.com/agents](https://plucklive.com/agents).
This starter deliberately does **not** pay: the `x402-check` command only
fetches and prints the HTTP 402 payment challenge so you can see the
price, network (`eip155:8453`), asset and `payTo` address before wiring
up a real x402 client or an `x-pluck-key`. Everything else here runs on
the free `/api/v1/*` preview mirrors and the MCP server, which needed no
auth when tested on 9 December 2026.

## Limitations

- Preview and MCP routes are Pluck's to change or rate-limit; `verify`
  is the fastest way to check they still work.
- Hook scores come from a model (`gemini-decision-1`) and vary slightly
  between identical calls (the same hook scored 1.95 and 1.92 minutes
  apart). Treat the score as a ranking signal, not a guarantee.
- The `markdown` command truncates long output by default; use `--full`.
- Paid endpoints are documented and inspectable here, not callable.
  Calling them needs an x402/MPP payment client or a Pluck key.

## Links

- Pluck: https://plucklive.com
- Agents and x402 developer hub: https://plucklive.com/agents
- MCP server: https://plucklive.com/api/mcp
- OpenAPI spec: https://plucklive.com/openapi.json

## Licence

MIT. See [LICENSE](LICENSE).

Built as an open-source example for a Pluck Taskmarket bounty.
