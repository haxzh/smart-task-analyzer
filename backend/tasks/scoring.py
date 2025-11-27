from datetime import date
from typing import List, Dict, Tuple, Set

class CircularDependencyError(Exception):
    def __init__(self, cycle_nodes):
        self.cycle_nodes = cycle_nodes
        super().__init__("Circular dependency detected")


def _normalize(value: float, min_v: float, max_v: float) -> float:
    if value is None:
        return 0.5
    if max_v == min_v:
        return 0.5
    value = max(min_v, min(max_v, value))
    return (value - min_v) / (max_v - min_v)


def _urgency_score(due_date_str: str, today: date) -> float:
    if not due_date_str:
        return 0.5
    try:
        year, month, day = map(int, due_date_str.split("-"))
        due = date(year, month, day)
    except Exception:
        return 0.5

    delta_days = (due - today).days
    if delta_days < 0:
        return 1.0
    if delta_days <= 1:
        return 0.9
    if delta_days <= 3:
        return 0.8
    if delta_days <= 7:
        return 0.6
    if delta_days <= 14:
        return 0.4
    return 0.2


def _effort_score(estimated_hours) -> float:
    if estimated_hours is None:
        return 0.5
    try:
        h = float(estimated_hours)
        if h <= 0:
            return 0.8
    except (TypeError, ValueError):
        return 0.5
    if h >= 16:
        return 0.1
    return 1.0 / (1.0 + h / 2.0)


def _importance_score(importance) -> float:
    try:
        v = int(importance)
    except (TypeError, ValueError):
        return 0.5
    v = max(1, min(10, v))
    return v / 10.0


def _build_dependency_graph(tasks: List[Dict]) -> Dict:
    """Return adjacency list and id->task mapping.

    Tasks may provide their own `"id"`; if not, we generate an internal id.
    """
    id_map = {}
    adjacency = {}
    for idx, t in enumerate(tasks):
        tid = t.get("id") or f"task-{idx}"
        t["_internal_id"] = tid
        id_map[tid] = t
    for t in tasks:
        tid = t["_internal_id"]
        deps = t.get("dependencies") or []
        adjacency[tid] = []
        for dep in deps:
            if dep in id_map:
                adjacency[tid].append(dep)
    return {"adjacency": adjacency, "id_map": id_map}


def _detect_cycles(adjacency: Dict[str, List[str]]) -> Set[str]:
    """Return a set of node ids that participate in any cycle."""
    visited = set()
    stack = set()
    in_cycle = set()

    def dfs(node: str):
        if node in stack:
            in_cycle.update(stack)
            return
        if node in visited:
            return
        visited.add(node)
        stack.add(node)
        for neigh in adjacency.get(node, []):
            dfs(neigh)
        stack.remove(node)

    for node in adjacency.keys():
        if node not in visited:
            dfs(node)
    return in_cycle


def _dependency_impact_scores(tasks: List[Dict]) -> Dict[str, float]:
    """Compute how many tasks depend (directly) on each task.

    Returns mapping internal_id -> score in [0,1].
    """
    graph = _build_dependency_graph(tasks)
    adjacency = graph["adjacency"]
    dependents_count = {tid: 0 for tid in adjacency.keys()}
    for tid, deps in adjacency.items():
        for dep in deps:
            if dep in dependents_count:
                dependents_count[dep] += 1

    max_dep = max(dependents_count.values()) if dependents_count else 0
    scores = {}
    for tid, c in dependents_count.items():
        if max_dep == 0:
            scores[tid] = 0.0
        else:
            scores[tid] = c / max_dep
    return scores


def score_tasks(tasks: List[Dict], strategy: str = "smart_balance") -> Tuple[List[Dict], Dict]:
    """Score and sort tasks according to the given strategy.

    Returns (scored_tasks, meta) where each task has:
    - score
    - priority_band ("High"/"Medium"/"Low")
    - explanation
    - warnings (optional list of strings)
    """
    today = date.today()
    if not isinstance(tasks, list):
        raise ValueError("Tasks payload must be a list")

    graph = _build_dependency_graph(tasks)
    adjacency = graph["adjacency"]
    in_cycle = _detect_cycles(adjacency)
    dep_impact = _dependency_impact_scores(tasks)

    scored = []
    for t in tasks:
        tid = t["_internal_id"]
        warnings = []
        urgency = _urgency_score(t.get("due_date"), today)
        importance = _importance_score(t.get("importance"))
        effort = _effort_score(t.get("estimated_hours"))
        dependency_boost = dep_impact.get(tid, 0.0)

        if tid in in_cycle:
            warnings.append("Task participates in a circular dependency graph; review manually.")

        if strategy == "fastest_wins":
            score = 0.6 * effort + 0.3 * urgency + 0.1 * importance
            strategy_label = "Fastest Wins (low-effort first)"
        elif strategy == "high_impact":
            score = 0.6 * importance + 0.25 * urgency + 0.15 * dependency_boost
            strategy_label = "High Impact (importance-focused)"
        elif strategy == "deadline_driven":
            score = 0.7 * urgency + 0.2 * importance + 0.1 * effort
            strategy_label = "Deadline Driven (due-date focused)"
        else:
            score = (
                0.4 * urgency +
                0.3 * importance +
                0.2 * effort +
                0.1 * dependency_boost
            )
            strategy_label = "Smart Balance (urgency, impact, and effort)"

        if score >= 0.75:
            band = "High"
        elif score >= 0.5:
            band = "Medium"
        else:
            band = "Low"

        explanation_parts = [
            f"Strategy: {strategy_label}.",
            f"Urgency: {urgency:.2f} (due_date={t.get('due_date') or 'N/A'}).",
            f"Importance: {importance:.2f} (raw={t.get('importance', 'N/A')}).",
            f"Effort score: {effort:.2f} (estimated_hours={t.get('estimated_hours', 'N/A')}).",
        ]
        if dependency_boost > 0:
            explanation_parts.append(
                f"Dependency impact: {dependency_boost:.2f} (other tasks depend on this)."
            )
        if warnings:
            explanation_parts.append("Warnings: " + "; ".join(warnings))

        explanation = " ".join(explanation_parts)
        enriched = dict(t)
        enriched["score"] = round(float(score), 4)
        enriched["priority_band"] = band
        enriched["explanation"] = explanation
        if warnings:
            enriched["warnings"] = warnings
        scored.append(enriched)

    scored.sort(key=lambda x: x["score"], reverse=True)

    meta = {
        "strategy": strategy,
        "today": today.isoformat(),
        "cycle_nodes": sorted(list(in_cycle)),
    }
    return scored, meta