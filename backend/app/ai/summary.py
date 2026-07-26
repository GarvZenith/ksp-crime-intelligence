"""AI case summaries + strategic insights.

Pattern: analytics compute FACTS (deterministic, from data) -> LLM only
NARRATES them. The model never invents numbers; it turns computed facts into
investigator-readable prose. The same FACTS power the mock provider's
template rendering, so offline output stays truthful.
"""
from __future__ import annotations

import json

import pandas as pd

from app.ai.provider import safe_complete
from app.analytics.similarity import get_index

SYSTEM = ("You are an analytical assistant for Karnataka State Police investigators. "
          "Use ONLY the facts provided. Be concise, factual, and structured. "
          "Never invent names, numbers, or events.")


def _render_case_mock(f: dict) -> str:
    lines = [
        f"CASE SUMMARY — {f['fir_number']} ({f['crime_type']}, severity {f['severity']}/5)",
        f"Occurred {f['occurred_at']} in {f['district']} under {f['station']} jurisdiction. Status: {f['status']}.",
        f"MO indicators: {f['mo_tags'] or 'none recorded'}.",
    ]
    if f["offenders"]:
        lines.append("Linked persons: " + "; ".join(
            f"{o['name']} ({o['role']}{', gang: ' + o['gang'] if o['gang'] else ''})"
            for o in f["offenders"]))
    if f["similar_cases"]:
        lines.append("Pattern link: {} similar case(s) detected — strongest match {} (score {}), shared elements: {}.".format(
            len(f["similar_cases"]), f["similar_cases"][0]["fir_number"],
            f["similar_cases"][0]["score"], ", ".join(f["similar_cases"][0]["matched_terms"][:3])))
        lines.append("Recommended action: review linked FIRs for common suspects and coordinate with the concerned stations.")
    return "\n".join(lines)


def summarize_case(case_id: int, cases: pd.DataFrame, case_detail: dict) -> dict:
    sim = get_index(cases).similar(case_id, 3)
    detail_idx = cases.set_index("id")
    for s in sim:
        s["fir_number"] = detail_idx.loc[s["case_id"], "fir_number"]

    facts = {
        **{k: case_detail[k] for k in
           ("fir_number", "crime_type", "severity", "occurred_at", "district",
            "station", "status", "mo_tags")},
        "offenders": case_detail["offenders"],
        "similar_cases": sim,
    }
    facts["_mock_rendering"] = _render_case_mock(facts)

    prompt = (f"Write a brief investigation summary for this case using only these facts:\n"
              f"<FACTS>{json.dumps(facts)}</FACTS>\n"
              "Structure: 1) What happened 2) Linked persons 3) Pattern connections "
              "4) One recommended next step.")
    text, provider = safe_complete(SYSTEM, prompt)
    return {"case_id": case_id, "summary": text, "provider": provider,
            "similar_cases": sim}


def _render_insights_mock(f: dict) -> str:
    lines = ["STATE CRIME INTELLIGENCE BRIEF"]
    if f["spikes"]:
        s = f["spikes"][0]
        lines.append(
            f"ALERT: {s['crime_type']} in {s['district']} is at {s['current_30d']} incidents "
            f"in 30 days vs a historical average of {s['historical_avg_30d']} "
            f"({s['ratio']}x normal, z={s['z_score']}). Recommend targeted deployment.")
    if f["trends"]:
        t = f["trends"][0]
        lines.append(f"EMERGING: {t['crime_type']} is the fastest-growing category "
                     f"({t['growth_pct_per_month']}% per month over 6 months).")
    if f["risk"]:
        r = f["risk"][0]
        lines.append(f"HIGHEST RISK: {r['district']} (score {r['risk_score']}/100, "
                     f"forecast {int(r['forecast_next_30d'])} incidents next 30 days).")
    if f["network"]:
        lines.append(f"NETWORKS: {f['network']['components']} active co-offending groups "
                     f"tracked; largest has {f['network']['largest']} members.")
    return "\n".join(lines)


def strategic_insights(spikes: list, trends: list, risk: list, network: dict) -> dict:
    facts = {
        "spikes": spikes[:3], "trends": trends[:3], "risk": risk[:3],
        "network": {"components": len(network.get("components", [])),
                    "largest": network["components"][0]["size"] if network.get("components") else 0},
    }
    facts["_mock_rendering"] = _render_insights_mock(facts)
    prompt = (f"Write a short strategic intelligence brief for SCRB command using only:\n"
              f"<FACTS>{json.dumps(facts)}</FACTS>\n"
              "Cover: active spikes, emerging trends, highest-risk districts, network activity. "
              "End with 2 actionable recommendations.")
    text, provider = safe_complete(SYSTEM, prompt)
    return {"brief": text, "provider": provider, "facts": {k: facts[k] for k in
            ("spikes", "trends", "risk", "network")}}
