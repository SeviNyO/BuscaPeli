"""Distribución Graphviz para los grafos didácticos del laboratorio."""
import re

import graphviz as gv


def _short(text, limit=28):
    value = " ".join(str(text or "").split())
    return value if len(value) <= limit else f"{value[: limit - 1]}…"


def _safe_id(prefix, value):
    clean = re.sub(r"[^A-Za-z0-9_-]", "-", str(value))
    return f"{prefix}-{clean}"


def _graph(kind, engine, rankdir, pinned=False):
    graph = (gv.Digraph("G", engine=engine) if kind == "directed"
             else gv.Graph("G", engine=engine))
    splines = "spline" if pinned else "true"
    graph.attr(bgcolor="transparent", fontname="system-ui, sans-serif",
               overlap="false" if pinned else "prism", splines=splines,
               sep="+90", nodesep="1.15", ranksep="1.5", pad="0.6")
    if rankdir:
        graph.attr(rankdir=rankdir)
    return graph


def build_svg(payload):
    """Devuelve un único SVG con identificadores estables para nodos y aristas."""
    engine = payload.get("engine") or "neato"
    rankdir = payload.get("rankdir") or None
    detail = bool(payload.get("detail"))
    detail_label = payload.get("detail_label") or "distancia"
    height = payload.get("height") or 0
    pinned = any(node.get("x") is not None and node.get("y") is not None
                 for node in payload.get("nodes") or [])
    graph = _graph("directed" if payload.get("directed") else "undirected",
                   engine, rankdir, pinned)
    node_ids = {}
    level_ids = {}
    for index, node in enumerate(payload.get("nodes") or []):
        svg_id = f"node-{index}"
        node_ids[str(node.get("id"))] = svg_id
        if node.get("level") is not None:
            level_ids.setdefault(int(node["level"]), []).append(svg_id)
        label = _short(node.get("label"))
        if detail:
            placeholder = "costo 00.00" if detail_label == "costo" else "distancia 0"
            label = f"{label}\n{placeholder}"
        kind = node.get("type") or ""
        fill = {
            "dataset-user": "#28618e", "movie": "#6550a0",
            "keyword": "#167b75", "genre": "#167b75",
        }.get(kind, "#6f879c")
        if node.get("source"):
            fill = "#a83b54"
        extra = {}
        if node.get("x") is not None and node.get("y") is not None:
            y_pos = height - float(node["y"]) if height else float(node["y"])
            extra["pos"] = f"{float(node['x']):.2f},{y_pos:.2f}!"
        graph.node(
            svg_id, label=label, id=svg_id, class_=f"lab-node lab-{kind}",
            shape="box", style="rounded,filled", fillcolor=fill,
            color="#f7fbff", fontcolor="#f7fbff", fontname="system-ui, sans-serif",
            fontsize="16", penwidth="2", margin="0.18,0.10", **extra,
        )
    if level_ids:
        for level in sorted(level_ids):
            with graph.subgraph() as sub:
                sub.attr(rank="same")
                for svg_id in level_ids[level]:
                    sub.node(svg_id)
    edge_pairs = []
    for index, edge in enumerate(payload.get("edges") or []):
        source = node_ids.get(str(edge.get("source")))
        target = node_ids.get(str(edge.get("target")))
        if not source or not target:
            continue
        svg_id = f"edge-{index}"
        edge_pairs.append({"id": svg_id, "source": str(edge.get("source")),
                           "target": str(edge.get("target"))})
        label = edge.get("label")
        graph.edge(
            source, target, label=_short(label, 18) if label else "",
            id=svg_id, class_="lab-edge", color="#6f879c", fontcolor="#ffe08a",
            fontname="system-ui, sans-serif", fontsize="15", penwidth="2.2",
        )
    svg = graph.pipe(format="svg", **({"neato_no_op": 2} if pinned else {})).decode("utf-8")
    svg = re.sub(r'id="node&#45;(\d+)" class="node"',
                 r'id="node-\1" class="lab-node"', svg)
    svg = re.sub(r'id="edge&#45;(\d+)" class="edge"',
                 r'id="edge-\1" class="lab-edge"', svg)
    return {"svg": svg, "detail": detail, "node_ids": node_ids, "edges": edge_pairs}
