# Fresh deterministic paper generation
This project starts a new simulated ledger with USD 2,000 per wolf (13 independent accounts). The previous private Wolves repository and its public archived checkpoint remain unchanged. No real broker account, broker order API, model API or language model is involved.

## Roles
- Scout: collect completed US/SG daily data, calculate bounded features, evaluate immutable rule predicates, report evidence gaps.
- Trader: queue immutable paper intents before the next session opens; record an opening-price proxy after that session has completed.
- Risk: cash reserves, per-position caps, no leverage, no shorting, no FX, fee and slippage estimates, chronology, T+1 US sale settlement, and reject insufficient cash. SG instruments are scanned but not traded with USD funding.
- Critic: net fees, closed trade count and drawdown; flag incomplete marks.
- Evolver: collect trade data without mutating rules; 30 closed trades is only a minimum research gate, not proof.
- Validator: no strategy promotion until a separate chronological holdout, fee/slippage stress, benchmark and independent review are implemented and passed. Current promotion is always blocked.

The current collector supports price/volume features, sector-relative return, and completed-session calendars. Other original predicates remain unavailable; there is no manufactured sentiment, fundamentals or event evidence. SG data availability is shown but SG screening/FX execution needs a verified adapter. Historical provider opens are explicitly proxies, not official exchange execution receipts. Corporate actions, dividend accounting and adjusted-history corrections require a more complete adapter; do not interpret returns as real achievable performance. Fee assumptions are documented in config.json; account eligibility and all US SG-broker regulatory pass-through charges need verification.

## ThinkPad primary

Create a separate clean clone of the **public DEDL** repository, configure Git authentication (a fine-grained token with repository contents write permission in the credential manager, never in notebooks or repository files), and use Python 3.12. In Jupyter:

```python
%pip install -r tools/wolf-runtime/requirements.txt
```

Then run `%run tools/wolf-runtime/thinkpad.py` in a dedicated notebook/kernel, which stays running every 30 minutes. Keep the PC awake. If push is rejected because GitHub advanced, the worker stops with its local commit intact; reconcile without forcing or modifying the journal. The GitHub fallback skips cycles with a ThinkPad heartbeat younger than 45 minutes. It runs hourly on a best-effort GitHub Actions schedule and publishes the resulting state by explicitly dispatching the existing Pages workflow. No additional ChatGPT automation or AI tokens.

Only synthetic paper accounts and derived strategy evidence are in the public repository. Never put private account data in this folder. Publishing on GitHub does not guarantee data provider availability; errors are visible. Historical state is append-only by convention and hash chained; do not reset it.

## Research inspiration
TradingAgents role separation; quant-strategies systematic playbooks; quant-trading indicators; OpenBar charting concepts; ML-Quant research discovery (not an automatic rule source); Graham quantitative trend and risk; Oracle3 fee-aware pretrade validation; Jane Street public engineering practices. Independent Python implementation; no repositories are executed as AI agents. 
