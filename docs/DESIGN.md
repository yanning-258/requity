# requity: Design

A multi-agent equity research system built on LangGraph. Given a ticker, it produces a
cited, initiation-style research note from SEC filings, XBRL financials and market data.

## Goals

- **Narrow and measurable.** One clear output (a 2–4 page note: thesis, financials, valuation, risks) that can be checked against ground truth.
- **Production-ready repo.** Data contracts, scripts to set up, start, stop and test, structured logging, tracing, CI, and a numbered-branch git workflow.
- **Portfolio value.** An eval suite with a results table, not just a demo.

### Non-goals

- Price predictions or "beat the market" claims. They're hard to prove, easy to get wrong through look-ahead bias, and reviewers distrust them.

## Design principles

1. **Every claim is cited.** A claim without at least one source is invalid. A critic agent rejects unsupported statements.
2. **Numbers come from code, not the LLM.** The LLM decides *what* to calculate; Python tools do the calculation.
3. **Typed contracts at every boundary.** Strict, immutable Pydantic models between EDGAR and agents, between agents, and between the graph and the API. Versioned and snapshot-tested as JSON Schema.
4. **Observable by default.** Structured logs and LLM traces share one `run_id`.

## Architecture

### Target graph

```
START → planner ──Send──┬─ filings     (10-K/10-Q search with section-level citations)
                        ├─ financials  (XBRL facts → ratios computed in Python)
                        ├─ valuation   (DCF / comps as code, human-approved assumptions)
                        └─ news        (recent events, management tone)
                              │
                              ▼
                           writer → critic ──(unsupported claims, max N revisions)──→ writer
                                       │
                                       └──→ END
```

### LangGraph features used

| Feature | Where | Why |
|---|---|---|
| Typed `StateGraph` with reducers | Graph state | Parallel agents append findings (`Annotated[list[Claim], operator.add]`) instead of overwriting each other |
| `Send` API | planner → specialists | Run specialists in parallel, not in sequence |
| Subgraphs | Each specialist | Each is its own small ReAct-style graph with its own tools |
| Conditional edges | critic → writer | Bounded revision loop with a max-revisions counter |
| Checkpointer (`InMemorySaver` → `SqliteSaver` / `PostgresSaver`) | Whole graph | Resume after failures, inspect and replay past runs |
| `interrupt()` | valuation | Pause so a person can approve or edit DCF assumptions |
| Streaming (`stream_mode="updates"` / `"messages"`) | API → UI | Show agent progress live |

Build the top-level graph by hand; don't use the prebuilt `create_react_agent` for everything.

**Why a graph instead of a plain loop?** Parallel work, resuming after failures, human review points, and bounded revision loops.

## Data contracts

All contracts inherit from a `Contract` base:

- `extra="forbid"`: unknown fields are an error, not silently dropped
- `frozen=True`: agents can't mutate each other's outputs
- `SCHEMA_VERSION` (semver; major = breaking change)

Contracts are exported to `schemas/*.json` and committed. A test fails if the committed schema doesn't match the code, which forces an explicit regenerate-and-version-bump on every change.

### Planned contracts

**EDGAR**

- `XbrlFact`: concept, unit, value (`Decimal`), period_start (optional, for point-in-time facts), period_end, fiscal_year, fiscal_period (`FY`/`Q1`–`Q4`), form, accession_number, filed
- `CompanyFacts`: cik (zero-padded 10 digits), entity_name, facts

**Research**

- `ResearchRequest`: ticker (normalized to uppercase, validated), optional `as_of` date (only use data filed on or before it)
- `Citation`: source_type (`filing` / `xbrl` / `market_data` / `news`), source_id, url, optional section and quote
- `Claim`: text, citations (**at least one**), agent
- `FinancialMetric`: name, value (`Decimal`), unit, period_end, fiscal_period, citation
- `ResearchReport`: ticker, generated_at, summary, claims, metrics, warnings

**Graph state** (`TypedDict`): request, plan, claims / metrics / warnings (with `operator.add` reducers), report

## Observability

| Layer | Tool | What you get |
|---|---|---|
| App logs | structlog | JSON (prod) or console (dev) logs; every line carries `run_id` and `ticker` via contextvars |
| LLM traces | LangSmith | Each node, LLM call and tool call, with inputs/outputs, tokens, cost and latency. Enabled through env vars |
| Run state | LangGraph checkpointer | State after every step, so runs can be inspected, resumed or replayed |

The same UUID is used as the log `run_id`, the LangSmith trace id (`RunnableConfig.run_id`) and the checkpointer `thread_id`, so a log line leads straight to its trace and saved state.

## Repo and tooling

| Concern | Choice |
|---|---|
| Python / packages | Python 3.12, `uv`, `src/` layout, `pyproject.toml` |
| Settings | `pydantic-settings`, loaded from env / `.env`; `.env.example` committed, `.env` ignored |
| API | FastAPI: `GET /health`, `POST /research` |
| Lint / format | ruff |
| Types | mypy (strict, pydantic plugin) |
| Tests | pytest: `tests/unit`, `tests/contract`; `integration` marker for external calls |
| Hooks | pre-commit: ruff, schema check, block commits to `stable`; pre-push: branch-name check |
| CI | GitHub Actions on PRs to `stable`: branch name, lint, types, contract snapshots, unit tests |

### Scripts

| Script | Does |
|---|---|
| `scripts/setup.sh` | Install Python and dependencies, create `.env`, install git hooks |
| `scripts/start.sh [--foreground]` | Start the API in the background (pid file, log file, waits for `/health`) or in the foreground with reload |
| `scripts/stop.sh` | Stop the API cleanly |
| `scripts/test.sh [all\|lint\|type\|unit\|contract]` | The quality gate. CI runs the same command |

A `Makefile` wraps these: `make setup / start / dev / stop / test / schemas / clean`.

## Git workflow

- `stable`: always green and runnable. Protected: no direct commits, merge by PR only.
- Feature branches: `NNN-short-name` (e.g. `002-edgar-client`), numbered from the roadmap.
- A PR merges when CI is green, the PR checklist is done, and the feature works end to end. Squash-merge, then delete the branch.
- Enforced locally by pre-commit hooks and on GitHub by branch protection and CI.

## Data sources

- **SEC EDGAR**: `companyfacts` XBRL API for financials, full-text filings for the qualitative parts. Requires a User-Agent with contact info.
- **FRED**: rates and macro data for discount rates
- **yfinance / Financial Modeling Prep / Alpha Vantage**: prices and market cap
- Earnings call transcripts: optional (hard to get for free)

## Evals

Golden set of 20–50 companies, run via LangSmith datasets:

- **Extraction accuracy**: agent-reported figures vs. XBRL ground truth
- **Citation faithfulness**: does the cited passage support the claim? (LLM judge + spot-checks by hand)
- **Report quality**: LLM judge with a written rubric, checked against hand ratings
- **Cost and latency per report**, compared across models and architectures (single vs. multi-agent, with vs. without critic)

Results go in a README table.

## Roadmap

| # | Branch | Scope |
|---|---|---|
| 001 | `001-project-scaffold` | Tooling, contracts, logging, tracing, CI, placeholder graph |
| 002 | `002-edgar-client` | SEC EDGAR client (companyfacts, submissions), rate limiting, caching |
| 003 | `003-filings-rag` | Filing sectioning, embeddings, retrieval with section-level citations |
| 004 | `004-financials-agent` | XBRL → ratios as tools; financials subgraph |
| 005 | `005-valuation-agent` | DCF / comps tools, `interrupt()` for assumption approval |
| 006 | `006-news-agent` | Recent news and events |
| 007 | `007-orchestrator-fanout` | Planner + `Send` fan-out, persistent checkpointer |
| 008 | `008-critic-loop` | Claim verification and bounded revise loop |
| 009 | `009-evals` | Golden set, LangSmith datasets, accuracy / faithfulness / cost results |
| 010 | `010-ui` | Streaming UI showing agent progress and the final report |
