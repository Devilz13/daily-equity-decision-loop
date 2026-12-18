"""Export an allowlisted, dated paper-simulation checkpoint from the Wolves checkout.
No account credentials, device details, private ledger or source payload is exported.
"""
import argparse
import json
import re
from pathlib import Path

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def export(source, checkpoint):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-(?:SGX|US)-\d{4}", checkpoint):
        raise ValueError("Invalid checkpoint ID")
    base = source / "checkpoints" / checkpoint
    meta = read(base / "checkpoint.json")
    rules = read(source / "suite/config/rules-gen0.json")
    results = {r["wolf"]: r for r in read(base / "outcomes.json")}
    expected = {f"W{i:02}" for i in range(1, 14)}
    if {r["wolf"] for r in rules} != expected or set(results) != expected - {"W13"}:
        raise ValueError("Incomplete or unexpected Wolf population")
    wolves = []
    for rule in rules:
        wolf = rule["wolf"]
        result = results.get(wolf)
        row = {k: rule[k] for k in ("wolf", "name", "strategy_version", "entry_rule", "exit_rule", "position_cap", "cash_reserve", "drawdown_freeze")}
        if result:
            if result["strategy_version"] != rule["strategy_version"]:
                raise ValueError(f"{wolf} strategy version mismatch")
            passed = sorted(x["instrument"] for x in result["outcomes"] if x["passed"] is True)
            if passed != sorted(result["qualifying_candidates"]):
                raise ValueError(f"{wolf} inconsistent results")
            if any(not re.fullmatch(r"[A-Z0-9.:-]{1,40}", ticker) for ticker in passed):
                raise ValueError("Invalid public symbol")
            row.update(screened=len(result["outcomes"]), qualifying_symbols=passed, status="Archived screening")
        else:
            row.update(screened=None, qualifying_symbols=[], status="No fresh independent W13 screening certified" if meta.get("w13", {}).get("stale") else "Independent W13 result not included in this checkpoint")
        wolves.append(row)
    return {"schema_version": 1, "mode": "paper-simulation", "checkpoint": checkpoint, "evaluated_at": meta["evaluated_at"], "market": meta["market"], "transactions": meta["reconciliation"]["transactions"], "decisions": meta["reconciliation"]["decisions"], "checkpoint_result": "13 HOLD_CASH decisions; no retrospective fill" if meta["result"].startswith("13 HOLD_CASH") else "See reviewed checkpoint", "wolves": wolves}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--output", type=Path, default=Path("content/wolves.json"))
    args = p.parse_args()
    data = export(args.source, args.checkpoint)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Exported {len(data['wolves'])} paper strategies from {data['checkpoint']}")

if __name__ == "__main__":
    main()
