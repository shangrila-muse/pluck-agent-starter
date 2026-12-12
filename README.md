# Pluck Agent Starter: MCP + x402 Ecommerce / TikTok Shop Template

A clean, runnable, zero-dependency starter for building agents on
[Pluck](https://plucklive.com), the AI live-shopping host and TikTok Shop
toolkit for Shopify and ecommerce sellers. Developer hub:
[plucklive.com/agents](https://plucklive.com/agents).

One Python file, standard library only (Python 3.9+), no wallet and
nothing to install. It calls Pluck's free preview endpoints and the
official Pluck MCP server live, and it can inspect (never pay) the paid
x402 endpoints.

## Quickstart

```bash
git clone https://github.com/shangrila-muse/pluck-agent-starter.git
cd pluck-agent-starter
python3 pluck_agent.py demo     # rank 3 TikTok hooks, then audit a storefront
python3 pluck_agent.py verify   # six live checks across preview, MCP and x402
```

Start with `demo`: it makes four preview calls. `verify` makes three
more, and unkeyed previews are limited (see "Rate limits and keys"
below), so running both back to back can exhaust a day's unkeyed
allowance. `verify` exits 0 only if all six checks pass; it covers the
score-hook, SEO/GEO and domain-intel previews, MCP `initialize` and
`tools/list`, and the unpaid x402 challenge. It does not test
url-markdown or an MCP `tools/call` — run those commands directly.

Real output captured live on 12 December 2026 is committed under
[`examples/`](examples/) (see the capture dates in the table below).
The demo ranked the matcha hook first at 1.92 "strong" and scored
plucklive.com 76 (grade B) on SEO/GEO readiness:

```json
{
  "workflow": "rank TikTok hooks, then SEO/GEO audit the storefront",
  "rankedHooks": [
    { "hook": "POV: your matcha is finally emerald, not brown",
      "score": 1.92, "verdict": "strong" },
    { "hook": "I tested this serum for 30 days so you do not have to",
      "score": 1.17, "verdict": "average" },
    { "hook": "Stop scrolling if your skin is dry",
      "score": 0.45, "verdict": "weak" }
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

As of 12 December 2026 the [agents page](https://plucklive.com/agents)
advertises 23 MCP tools, including `score_tiktok_hook`,
`extract_shopify_product`, `check_tiktok_compliance`,
`audit_seo_geo_meta` and `extract_url_markdown`. Tool counts change as
Pluck ships; `python3 pluck_agent.py mcp-tools` prints the live count
and full list. The committed
[`examples/mcp-tools.json`](examples/mcp-tools.json) is the 9 December
2026 capture (16 tools then) and is kept as a dated sample, not a
current catalogue.

MCP tools and paid endpoints are two different surfaces: MCP tools are
what an MCP client (Claude Code, Cursor, Codex) calls through
`/api/mcp`; the paid `/api/x402/*` endpoints are the pay-per-call HTTP
APIs underneath. Their counts differ (23 tools vs 33 endpoints on
12 December 2026) and neither number implies the other.

## Commands

| Command | What it does | Route | Cost |
|---|---|---|---|
| `demo` | Rank three hooks, then SEO/GEO audit a storefront | preview | free |
| `verify` | Six live checks across preview, MCP and x402 challenge | mixed | free |
| `hook "<line>" [--product X]` | Score a 3-second TikTok hook, 0 to 3 | `/api/v1/score-hook` | free preview |
| `markdown <url> [--full]` | Clean Markdown, headings, price, JSON-LD | `/api/v1/url-markdown` | free preview |
| `seo <url>` | SEO + AI/GEO readiness score and fixes | `/api/v1/seo-meta-audit` | free preview |
| `domain <domain>` | DNS, SPF/DMARC, HTTPS security intel | `/api/v1/domain-intel` | free preview |
| `mcp-tools` | List the tools on the Pluck MCP server | `/api/mcp` | free as tested |
| `mcp-call <tool> '<json>'` | Call any MCP tool with JSON arguments | `/api/mcp` | free as tested |
| `x402-check <endpoint> [--param k=v]` | Print a paid endpoint's HTTP 402 challenge | `/api/x402/*` | read-only, never pays |

Examples:

```bash
python3 pluck_agent.py hook "POV: your matcha is finally emerald, not brown" --product "Uji matcha"
python3 pluck_agent.py markdown https://plucklive.com/for/skincare
python3 pluck_agent.py mcp-call score_tiktok_hook '{"hook": "I tested this serum for 30 days so you do not have to"}'
python3 pluck_agent.py x402-check score-hook --param hook=test
```

## Captured live output

Every file below is real output from running this script against
https://plucklive.com, committed with its capture date:

| File | Captured | What it shows |
|---|---|---|
| [`examples/demo.json`](examples/demo.json) | 12 Dec 2026 | Three ranked hooks (1.92 / 1.17 / 0.45) + storefront audit, SEO/GEO 76 |
| [`examples/score-hook.json`](examples/score-hook.json) | 12 Dec 2026 | Matcha hook scored 1.95, verdict "strong", engine `gemini-decision-1` |
| [`examples/url-markdown.json`](examples/url-markdown.json) | 12 Dec 2026 | Clean Markdown extraction of plucklive.com/for/skincare |
| [`examples/x402-challenge.json`](examples/x402-challenge.json) | 12 Dec 2026 | Unpaid HTTP 402 payment challenge for `score-hook` |
| [`examples/verify.json`](examples/verify.json) | 9 Dec 2026 | All six verify checks passing (SEO 68 and 16 MCP tools that day) |
| [`examples/mcp-tools.json`](examples/mcp-tools.json) | 9 Dec 2026 | MCP server `pluck-mcp` 1.2.0, 16 tools listed |
| [`examples/mcp-call-score-hook.json`](examples/mcp-call-score-hook.json) | 9 Dec 2026 | MCP `score_tiktok_hook` call returning 1.15 "average" |

## Rate limits and keys

As of 12 December 2026, unkeyed previews stop at 5 calls per day. A
free 30-day evaluation key from
[plucklive.com/agents](https://plucklive.com/agents) raises that to
10 calls per day across `/api/v1/*` and MCP. This starter picks the key
up from the environment and sends it as the `x-pluck-key` header; the
key is never printed:

```bash
PLUCK_KEY=plk1... python3 pluck_agent.py demo
```

## Free vs paid, honestly

Pluck sells pay-per-call endpoints under `/api/x402/*` (Base USDC via
x402 v2, or Tempo via MPP) — 33 endpoints priced from $0.002 to $0.25
per call as of 12 December 2026. See the full table at
[plucklive.com/agents](https://plucklive.com/agents).
This starter deliberately does **not** pay: the `x402-check` command
only fetches and prints the HTTP 402 payment challenge so you can see
the price, network (`eip155:8453`), asset and `payTo` address before
wiring up a real x402 client or an `x-pluck-key`. An HTTP 402 from
`x402-check` is the expected, healthy result — it is the challenge
itself, not a broken tool; a payment client or key is what resolves it.
Everything else here runs on the free `/api/v1/*` preview mirrors and
the MCP server, which needed no auth when tested on 9 December 2026,
subject to the rate limits above.

## Limitations

- Preview and MCP routes are Pluck's to change or rate-limit; `verify`
  is the fastest way to check they still work, and the dated examples
  above show what they returned on the day they were captured.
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
