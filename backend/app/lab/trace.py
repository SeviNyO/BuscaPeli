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
    def __init__(self, limit=3000, level="detailed", stage_cap=None):
        self.limit = limit
        self.level = level
        self.events = []
        self.total = 0
        self.stage = ""
        self.counts = {}
        self.stage_counts = {}
        self.stage_cap = stage_cap
        self.special_counts = {}

    def record(self, algorithm, kind, payload=None, state=None):
        self.total += 1
        self.counts[kind] = self.counts.get(kind, 0) + 1
        stage_count = self.stage_counts.get(self.stage, 0) + 1
        self.stage_counts[self.stage] = stage_count
        if len(self.events) >= self.limit:
            return
        # El recorrido real puede producir cientos de miles de operaciones. Se
        # conservan operaciones consecutivas al inicio de cada etapa, además de
        # decisiones y cierres, sin cambiar el algoritmo ni sus resultados.
        milestones = {"finish", "early_stop", "end_pass", "select_community",
                      "filter_candidates", "build_subgraph", "ranked", "reach_limit"}
        rare = kind in {"path_compression", "similarity_rejected", "cycle_rejected"} or (
            kind == "check_internal_similarity" and payload and payload.get("accepted") is False)
        if self.stage_cap and kind == "union_decision":
            rare = True
        # Aun cuando se agrupan miles de aristas, mantener descubrimientos de
        # nivel 2 y relajaciones de películas para el relato didáctico.
        special = None
        if self.stage_cap and kind == "discover_vertex" and payload and payload.get("depth") == 2:
            special = f"{self.stage}:depth2"
        elif self.stage_cap and kind == "dequeue" and payload and payload.get("node", [None])[0] in {"genre", "keyword", "user"}:
            special = f"{self.stage}:dequeue"
        elif self.stage_cap and kind == "already_visited" and payload and payload.get("depth") == 2:
            special = f"{self.stage}:visited"
        elif self.stage_cap and kind == "relaxation_success" and payload and payload.get("to", [None])[0] == "movie":
            special = f"{self.stage}:movie_relaxation"
        elif self.stage_cap and kind == "relaxation_rejected" and payload and payload.get("old_distance") is not None:
            special = f"{self.stage}:comparison"
        if rare and self.special_counts.get(kind, 0) < 5:
            self.special_counts[kind] = self.special_counts.get(kind, 0) + 1
        elif special and self.special_counts.get(special, 0) < (6 if "depth2" in special else 3):
            self.special_counts[special] = self.special_counts.get(special, 0) + 1
        elif self.stage_cap and stage_count > self.stage_cap and kind not in milestones and (
            stage_count > self.stage_cap + 100 or kind not in {"union", "similarity_rejected",
                                               "path_compression", "rank_updated",
                                               "merge_complete", "select_item"}
        ):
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
                 "partial": len(self.events) < self.total,
                "event_counts": self.counts,
                "infinity": "null en el campo de distancia significa ∞"}
