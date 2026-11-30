def merge_sort(items, key=lambda value: value, trace=None):
    if len(items) < 2:
        if trace is not None:
            trace.record("merge_sort", "base_case", {"items": [key(item) for item in items]})
        return list(items)
    middle = len(items) // 2
    if trace is not None:
        trace.record("merge_sort", "split", {"size": len(items), "left": middle,
                                             "right": len(items) - middle})
    left = merge_sort(items[:middle], key, trace)
    right = merge_sort(items[middle:], key, trace)
    result = []
    left_index = right_index = 0
    while left_index < len(left) and right_index < len(right):
        if trace is not None:
            trace.record("merge_sort", "compare", {"left_key": key(left[left_index]),
                                                    "right_key": key(right[right_index])})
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
                                                       "keys_partial": len(result) > 10})
    return result
