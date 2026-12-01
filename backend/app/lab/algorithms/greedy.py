def greedy_top_n(ranked_items, count, trace=None):
    result = []
    for item in ranked_items:
        if len(result) >= max(0, count):
            if trace is not None:
                trace.record("greedy", "reach_limit", {"selected": len(result), "limit": count})
            break
        result.append(item)
        if trace is not None:
            trace.record("greedy", "select_item", {"position": len(result),
                                                   "movie_id": (item.get("movie", {}).get("movie_id")
                                                                if isinstance(item, dict) else None)})
    if trace is not None:
        trace.record("greedy", "finish", {"selected": len(result), "candidates": len(ranked_items)})
    return result
