"""
BrandShield Autonomous Innovation Lab — 100-Point Scorecard & Hard-Gate Engine

Computes evidence-adjusted scores, enforces hard gates, and classifies each
innovation candidate into FINAL GO / CONDITIONAL GO / NEEDS EXPERIMENT / PIVOT / REJECT.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import yaml

LAB_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = LAB_ROOT / "config" / "research_config.yaml"
SCORECARD_CSV = LAB_ROOT / "reports" / "evaluation_scorecard.csv"

EVIDENCE_MULTIPLIERS = {
    "VERIFIED": 1.00,
    "STRONGLY_SUPPORTED": 0.85,
    "HYPOTHESIS": 0.60,
    "UNKNOWN": 0.25,
}

CRITERIA_MAX = {
    "customer_problem_severity": 20.0,
    "commercial_wtp_evidence": 15.0,
    "competitive_differentiation": 20.0,
    "scientific_technical_contribution": 15.0,
    "verified_dataset_feasibility": 15.0,
    "experimental_mvp_feasibility": 10.0,
    "operational_cost_advantage": 5.0,
}


@dataclass
class CandidateEvaluation:
    idea_id: str
    name_vi: str
    # Raw scores (0..max) and evidence tags per criterion
    scores_raw: Dict[str, float]
    evidence_tags: Dict[str, str]
    # Hard gates (True = passed, False = failed)
    hard_gates: Dict[str, bool]
    red_team_verdict: str  # ACCEPT / IMPROVE / PIVOT / REJECT
    red_team_key_objection: str
    dataset_status: str  # VERIFIED / PARTIAL / BLOCKED / REJECTED
    experiment_status: str  # EXECUTED / NOT_TESTED / FAILED


def evaluate_candidate(c: CandidateEvaluation) -> Dict[str, object]:
    adjusted: Dict[str, float] = {}
    total = 0.0
    for crit, max_pts in CRITERIA_MAX.items():
        raw = min(max(float(c.scores_raw.get(crit, 0.0)), 0.0), max_pts)
        tag = c.evidence_tags.get(crit, "UNKNOWN")
        mult = EVIDENCE_MULTIPLIERS.get(tag, 0.25)
        # Missing critical dataset cannot receive full credit
        if crit == "verified_dataset_feasibility" and c.dataset_status != "VERIFIED":
            raw = min(raw, 10.0 if c.dataset_status == "PARTIAL" else 4.0)
        adj = round(raw * mult, 2)
        adjusted[crit] = adj
        total += adj

    total = round(total, 2)
    failed_gates = [g for g, ok in c.hard_gates.items() if not ok]
    all_gates_passed = len(failed_gates) == 0

    # Strict Investment Committee decision logic
    if c.red_team_verdict == "REJECT" or c.dataset_status == "REJECTED":
        decision = "REJECT"
    elif not all_gates_passed:
        if c.dataset_status == "VERIFIED" and c.experiment_status == "NOT_TESTED":
            decision = "NEEDS EXPERIMENT"
        elif total >= 60.0 and c.red_team_verdict in ("ACCEPT", "IMPROVE"):
            decision = "NEEDS EXPERIMENT" if "reproducible_baseline_comparison" in failed_gates else "PIVOT"
        else:
            decision = "PIVOT"
    else:
        # All hard gates passed
        if total >= 90.0 and c.red_team_verdict == "ACCEPT" and c.experiment_status == "EXECUTED":
            decision = "CONDITIONAL GO"  # FINAL GO for commercial deployment still requires real-customer validation + human approval
        elif total >= 75.0 and c.experiment_status == "EXECUTED":
            decision = "CONDITIONAL GO"
        else:
            decision = "NEEDS EXPERIMENT"

    return {
        "idea_id": c.idea_id,
        "name_vi": c.name_vi,
        **{f"{k}_adj": v for k, v in adjusted.items()},
        "total_score_100": total,
        "all_hard_gates_passed": all_gates_passed,
        "failed_hard_gates": "; ".join(failed_gates) if failed_gates else "NONE",
        "dataset_status": c.dataset_status,
        "experiment_status": c.experiment_status,
        "red_team_verdict": c.red_team_verdict,
        "committee_decision": decision,
        "red_team_key_objection": c.red_team_key_objection,
    }


def write_scorecard(evaluations: List[CandidateEvaluation]) -> List[Dict[str, object]]:
    SCORECARD_CSV.parent.mkdir(parents=True, exist_ok=True)
    rows = [evaluate_candidate(c) for c in evaluations]
    rows.sort(key=lambda r: float(r["total_score_100"]), reverse=True)
    for idx, r in enumerate(rows, start=1):
        r["rank"] = idx

    fieldnames = [
        "rank", "idea_id", "name_vi",
        "customer_problem_severity_adj", "commercial_wtp_evidence_adj",
        "competitive_differentiation_adj", "scientific_technical_contribution_adj",
        "verified_dataset_feasibility_adj", "experimental_mvp_feasibility_adj",
        "operational_cost_advantage_adj", "total_score_100",
        "all_hard_gates_passed", "failed_hard_gates",
        "dataset_status", "experiment_status",
        "red_team_verdict", "committee_decision", "red_team_key_objection"
    ]
    with open(SCORECARD_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return rows


if __name__ == "__main__":
    print("Scorecard Engine loaded successfully.")
