"""Criminal network & link analysis — pure-Python graph (no networkx).

Graph model:
  nodes = offenders (+ optional case/location context)
  edge (A, B) if A and B are co-accused on >= 1 common case; weight = #shared cases

Outputs:
  - full network: connected components (= gangs/associations), degree centrality
  - ego network: offender + neighbors up to `depth` hops (for the graph view)

Association detection = connected components with >= 3 members that share
multiple cases — exactly the "hidden associations" the challenge asks for.
Complexity: edges O(sum k_c^2) over cases (k_c = offenders per case, small);
components via BFS O(V+E).
"""
from __future__ import annotations

from collections import defaultdict, deque

import pandas as pd


def build_graph(case_offenders: pd.DataFrame) -> tuple[dict, dict]:
    """Return (adj weights {a: {b: w}}, offender -> set(case_ids))."""
    cases_of = defaultdict(set)
    for r in case_offenders.itertuples(index=False):
        cases_of[int(r.offender_id)].add(int(r.case_id))

    members = defaultdict(list)
    for r in case_offenders.itertuples(index=False):
        members[int(r.case_id)].append(int(r.offender_id))

    adj: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for offs in members.values():
        uniq = sorted(set(offs))
        for i in range(len(uniq)):
            for j in range(i + 1, len(uniq)):
                a, b = uniq[i], uniq[j]
                adj[a][b] += 1
                adj[b][a] += 1
    return {k: dict(v) for k, v in adj.items()}, dict(cases_of)


def connected_components(adj: dict) -> list[set[int]]:
    seen: set[int] = set()
    comps = []
    for start in adj:
        if start in seen:
            continue
        comp, queue = set(), deque([start])
        while queue:
            u = queue.popleft()
            if u in comp:
                continue
            comp.add(u)
            queue.extend(v for v in adj.get(u, {}) if v not in comp)
        seen |= comp
        comps.append(comp)
    return comps


def _nodes_payload(ids, offenders: pd.DataFrame, adj, cases_of):
    off = offenders.set_index("id")
    nodes = []
    for oid in ids:
        if oid not in off.index:
            continue
        row = off.loc[oid]
        nodes.append({
            "id": int(oid),
            "name": str(row["name"]),
            "gang": str(row["known_gang"]) if pd.notna(row["known_gang"]) and row["known_gang"] else None,
            "degree": len(adj.get(oid, {})),
            "case_count": len(cases_of.get(oid, set())),
        })
    return nodes


def full_network(case_offenders: pd.DataFrame, offenders: pd.DataFrame,
                 min_component_size: int = 3) -> dict:
    """Whole-state association map: components that look like organized groups."""
    adj, cases_of = build_graph(case_offenders)
    comps = [c for c in connected_components(adj) if len(c) >= min_component_size]
    keep = set().union(*comps) if comps else set()

    edges = []
    for a in keep:
        for b, w in adj.get(a, {}).items():
            if a < b and b in keep:
                edges.append({"source": a, "target": b, "weight": w})

    return {
        "nodes": _nodes_payload(sorted(keep), offenders, adj, cases_of),
        "edges": edges,
        "components": [
            {"size": len(c), "members": sorted(c),
             "total_shared_cases": sum(len(cases_of.get(m, set())) for m in c)}
            for c in sorted(comps, key=len, reverse=True)
        ],
    }


def ego_network(offender_id: int, case_offenders: pd.DataFrame,
                offenders: pd.DataFrame, depth: int = 2) -> dict:
    """Neighborhood graph around one offender (for the investigator drill-down)."""
    adj, cases_of = build_graph(case_offenders)
    frontier, keep = {offender_id}, {offender_id}
    for _ in range(depth):
        nxt = set()
        for u in frontier:
            nxt |= set(adj.get(u, {}))
        nxt -= keep
        keep |= nxt
        frontier = nxt

    edges = [{"source": a, "target": b, "weight": w}
             for a in keep for b, w in adj.get(a, {}).items() if a < b and b in keep]
    return {
        "center": offender_id,
        "nodes": _nodes_payload(sorted(keep), offenders, adj, cases_of),
        "edges": edges,
    }
