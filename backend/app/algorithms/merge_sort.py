def merge_sort(items, key=lambda value: value, trace=None):
    def movie_id(item):
        return item.get("movie", {}).get("movie_id") if isinstance(item, dict) else None

    if len(items) < 2:
        if trace is not None:
            trace.record("merge_sort", "base_case", {"items": [key(item) for item in items],
                                                     "movie_ids": [movie_id(item) for item in items]})
        return list(items)
    middle = len(items) // 2
    if trace is not None:
        trace.record("merge_sort", "split", {"size": len(items), "left": middle,
                                             "right": len(items) - middle,
                                             "left_ids": [movie_id(item) for item in items[:middle][:8]],
                                             "right_ids": [movie_id(item) for item in items[middle:][:8]]})
    left = merge_sort(items[:middle], key, trace)
    right = merge_sort(items[middle:], key, trace)
    result = []
    left_index = right_index = 0
    while left_index < len(left) and right_index < len(right):
        if trace is not None:
            trace.record("merge_sort", "compare", {"left_key": key(left[left_index]),
                                                    "right_key": key(right[right_index]),
                                                    "left_movie_id": movie_id(left[left_index]),
                                                    "right_movie_id": movie_id(right[right_index]),
                                                    "left_title": left[left_index].get("movie", {}).get("title")
                                                    if isinstance(left[left_index], dict) else None,
                                                    "right_title": right[right_index].get("movie", {}).get("title")
                                                    if isinstance(right[right_index], dict) else None})
        if key(left[left_index]) <= key(right[right_index]):
            result.append(left[left_index])
            left_index += 1
        else:
            result.append(right[right_index])
            right_index += 1
    result += left[left_index:] + right[right_index:]
    if trace is not None:
        trace.record("merge_sort", "merge_complete", {"size": len(result),
                                                        "keys": [key(item) for item in result[:10]],
                                                        "movie_ids": [movie_id(item) for item in result[:10]],
                                                        "preview": [{"movie_id": movie_id(item),
                                                                     "title": item["movie"]["title"],
                                                                     "key": key(item)}
                                                                    for item in result[:6]
                                                                    if isinstance(item, dict) and "movie" in item],
                                                        "keys_partial": len(result) > 10})
    return result
