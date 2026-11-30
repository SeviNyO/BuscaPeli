"""Eventos educativos acotados; no se instancia en las peticiones normales."""
from math import isfinite


def json_value(value):
    if isinstance(value, tuple):
        return [json_value(item) for item in value]
    if isinstance(value, set):
        return [json_value(item) for item in sorted(value, key=str)]
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    if isinstance(value, float) and not isfinite(value):
        return None  # null denota distancia infinita, nunca NaN/Infinity.
    if isinstance(value, list):
        return [json_value(item) for item in value]
    return value


class LabTrace:
    def __init__(self, limit=3000, level="detailed"):
        self.limit = limit
        self.level = level
        self.events = []
        self.total = 0
        self.stage = ""
        self.counts = {}

    def record(self, algorithm, kind, payload=None, state=None):
        self.total += 1
        self.counts[kind] = self.counts.get(kind, 0) + 1
        if len(self.events) >= self.limit:
            return
        if self.level == "summary" and kind not in {
            "initialize", "finish", "end_pass", "select_community",
            "filter_candidates", "build_subgraph", "ranked", "reach_limit",
            "union", "similarity_rejected", "early_stop",
        }:
            return
        event = {"sequence": self.total, "algorithm": algorithm, "stage": self.stage,
                 "type": kind, "payload": json_value(payload or {})}
        if state is not None:
            compact = {}
            for name, entries in state.items():
                if isinstance(entries, dict) and len(entries) > 40:
                    compact[name] = dict(list(entries.items())[:40])
                    compact[f"{name}_total"] = len(entries)
                    compact[f"{name}_partial"] = True
                elif isinstance(entries, list) and len(entries) > 40:
                    compact[name] = entries[:40]
                    compact[f"{name}_total"] = len(entries)
                    compact[f"{name}_partial"] = True
                else:
                    compact[name] = entries
            event["state"] = json_value(compact)
        self.events.append(event)

    @property
    def has_room(self):
        return len(self.events) < self.limit

    def report(self):
        return {"events": self.events, "total_operations": self.total,
                "captured_events": len(self.events),
                "partial": len(self.events) >= self.limit,
                "event_counts": self.counts,
                "infinity": "null en el campo de distancia significa ∞"}
