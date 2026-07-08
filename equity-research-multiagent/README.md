# ResearchDesk AI — Multi-Agent Equity Research Analyst

**Agentic AI Learners' Space 2026 — Week 4 Capstone Project**
Ishitva Yadav · 24B0400 · B.Tech Chemical Engineering, IIT Bombay

---

## Why this problem

This summer I'm preparing for finance internships — equity research and
credit risk roles specifically — alongside building financial models
(a DCF for Infosys, an FCFE model for HDFC Bank, Varsity's Fundamental
Analysis module) as part of FinSearch and Summer of Science. Every time I
value a company, the workflow is the same three-step slog: pull the
fundamentals, run the valuation math, then separately sanity-check the
balance sheet for red flags before writing anything up. Each step needs a
genuinely different frame of mind — a researcher gathering facts, an
analyst doing arithmetic, and a skeptic looking for what could go wrong.
Bolting all three onto one prompt produces shallow, generic output;
that's precisely the "single agent with extra steps" trap the brief warns
against.

So this capstone automates that exact workflow as a **team of four
specialized agents** that mirrors how a real research desk operates: a
junior analyst gathers data, a valuation analyst does the numbers, a
credit/risk analyst stress-tests the balance sheet, and a senior analyst
(the Supervisor) reconciles all three into one recommendation — the same
way I'd want a real desk to challenge my own Infosys DCF before I trusted
its output.

## What it does

Given a company name (`"Infosys"`, `"TCS"`, `"HDFC Bank"`), ResearchDesk AI
produces a complete equity research note with a **BUY / HOLD / SELL**
call, backed by:

- A from-scratch 5-year DCF (explicit forecast + Gordon-growth terminal
  value, discounted at WACC)
- Standard ratios: P/E, ROE, EV/EBITDA
- A credit-risk screen: Debt/Equity, Interest Coverage, and news-derived
  red flags
- A synthesis paragraph that explicitly reconciles the valuation view
  with the risk view (a cheap stock with high risk gets capped at HOLD,
  not BUY — see [Design Decisions](#design-decisions))

## Architecture — Supervisor Pattern

```
                    ┌──────────────┐
        ┌──────────►│  Supervisor  │◄──────────────┐
        │           │   (router)   │                │
        │           └──────┬───────┘                │
        │                  │ routes by               │
        │                  │ completed_agents        │
        │      ┌───────────┼────────────┐            │
        │      ▼           ▼            ▼            │
        │  ┌────────┐ ┌───────────┐ ┌──────┐         │
        │  │Research│ │ Valuation │ │ Risk │         │
        │  │ Agent  │ │  Agent    │ │Agent │         │
        │  └───┬────┘ └─────┬─────┘ └──┬───┘         │
        │      │            │           │             │
        └──────┴────────────┴───────────┘             │
                        (report back to supervisor)    │
                                                        │
                        once all 3 done ─────► Synthesize ──► END
                                              (BUY/HOLD/SELL)
```

**Why Supervisor, not Pipeline:** Research must run first (everyone
depends on its output), but Valuation and Risk are logically independent
consumers of that research — a Pipeline would force an arbitrary
ordering between them and make it awkward to add a 4th independent
worker later (e.g. an ESG Agent). The Supervisor pattern makes this
explicit: a central router (`agents/supervisor.py::supervisor_route`)
decides the next node purely from `state["completed_agents"]`, and
workers never call each other directly. Adding a new worker agent is a
one-line change to the routing table, with zero changes to existing
agents.

### The four agents

| Agent | File | Responsibility |
|---|---|---|
| **Research** | `agents/research_agent.py` | Loads fundamentals, pulls recent news (DuckDuckGo, with offline fallback) |
| **Valuation** | `agents/valuation_agent.py` | Runs the DCF + ratios (deterministic math), writes commentary |
| **Risk** | `agents/risk_agent.py` | Leverage/coverage screen + news-flag detection, credit-risk rating |
| **Supervisor** | `agents/supervisor.py` | Routes workers, then reconciles their outputs into one recommendation |

A deliberate design choice: **valuation and risk math are plain
deterministic Python functions** (`tools/dcf.py`), not LLM output. The
LLM is only used for *commentary* — explaining numbers in prose. This
mirrors real research practice: you don't want your fair-value estimate
to vary between runs because the model felt chatty.

## Design decisions worth flagging

1. **The financial-sector DCF caveat.** Running the standard
   Enterprise-Value DCF bridge on HDFC Bank in testing produced a fair
   value of ₹65 against a ₹1,642 market price — a nonsensical -96%
   "downside." The bug wasn't in the code; it's that debt and cash are
   *operating* inputs for a bank, not discretionary financing choices, so
   the standard EV bridge (subtract debt, add cash) double-counts them.
   Rather than silently emit a broken number, the Valuation Agent detects
   `sector == "Banking & Financial Services"` and attaches an explicit
   caveat recommending an FCFE/P-B-ROE framework instead — the same
   distinction I had to work through when building the HDFC FCFE model
   for Summer of Science.

2. **Risk can override valuation.** `_decide_recommendation()` in
   `supervisor.py` caps the call at HOLD if Risk rates the company High,
   even when the DCF shows >15% upside. A senior analyst wouldn't rubber
   -stamp a cheap stock sitting on thin interest coverage, and neither
   should this system.

3. **Everything degrades gracefully offline.** Both the news tool and
   every agent's LLM call are wrapped in `try/except` with a deterministic
   fallback (bundled headlines; a templated commentary string). The whole
   pipeline — routing, DCF math, risk scoring, recommendation logic — runs
   and is fully testable with **zero API keys and zero network access**.
   The 21-test suite in `tests/` exercises this path in CI.

## Quickstart

```bash
git clone <this-repo-url>
cd equity-research-multiagent
pip install -r requirements.txt
cp .env.example .env
# edit .env: add your free Groq key from https://console.groq.com
#   (or set LLM_PROVIDER=ollama to run fully local — see below)

python main.py "Infosys"
python main.py "TCS" --save              # writes outputs/TCS_report.md
python main.py "HDFC Bank" --provider ollama
python main.py --list                    # see bundled companies
```

### Running fully local (no API key)

```bash
# Install Ollama: https://ollama.com
ollama pull llama3.1
export LLM_PROVIDER=ollama
python main.py "Infosys"
```

### Running the tests

```bash
pytest tests/ -v
# 21 passed — routing logic, DCF math, ratio edge cases, and full
# end-to-end graph execution, all offline.
```

## Sample output

See [`outputs/INFY_report.md`](outputs/INFY_report.md),
[`outputs/TCS_report.md`](outputs/TCS_report.md), and
[`outputs/HDFCBANK_report.md`](outputs/HDFCBANK_report.md) for full
generated reports (these three were produced by an actual run of the
pipeline — the DCF numbers, ratios, and risk flags are real outputs, not
mocked; only the prose commentary shown there used the offline fallback
since that run had no LLM key configured).

Orchestration trace for a real run (`python main.py "Infosys"`):

```
--- Orchestration trace ---
  [research] Gathered fundamentals + 3 headlines for Infosys Limited (INFY).
  [valuation] DCF fair value 1096.47 (-27.5% vs market) | P/E 23.43 | ROE 31.69%
  [risk] Rating=Low | D/E=0.04 | IntCov=161.43x | 0 flag(s)
  [supervisor] Synthesis complete -> SELL
```

## Extending the dataset

`tools/financial_data.py` reads from `data/sample_companies.json`, which
ships with three companies (INFY, TCS, HDFCBANK) so the whole system runs
offline out of the box. To point it at real data instead, replace
`load_company()` with a call to a real vendor (yfinance, Screener.in,
Alpha Vantage) — no agent code needs to change, since the tool layer is
the only place that touches raw data I/O.

## Project structure

```
equity-research-multiagent/
├── main.py                    # CLI entry point
├── graph.py                   # LangGraph wiring (Supervisor pattern)
├── state.py                   # Shared AgentState TypedDict
├── agents/
│   ├── research_agent.py
│   ├── valuation_agent.py
│   ├── risk_agent.py
│   └── supervisor.py          # routing + final synthesis
├── tools/
│   ├── dcf.py                 # deterministic DCF + ratio math
│   ├── financial_data.py      # fundamentals loader
│   └── web_search.py          # news search w/ offline fallback
├── data/
│   └── sample_companies.json  # bundled offline dataset
├── outputs/                   # generated reports land here
├── tests/                     # 21 tests, fully offline
├── requirements.txt
└── .env.example
```

## Orchestration pattern used

**Supervisor** (per the assignment's four options: Supervisor, Pipeline,
Parallel+Aggregator, Hierarchical) — a central router node makes all
control-flow decisions based on shared state, and worker agents are
decoupled from each other. See [Architecture](#architecture--supervisor-pattern)
above for the reasoning.

## What I'd add next

- A 4th worker agent for ESG/governance screening (the routing table
  already supports this with a one-line change)
- Swap the bundled JSON for a live data vendor
- A Parallel+Aggregator variant where Valuation and Risk literally run
  concurrently (currently sequential through the Supervisor for
  simplicity and easier tracing) — LangGraph supports fan-out/fan-in
  natively and would cut latency roughly in half
