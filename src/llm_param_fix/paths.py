"""Read and edit nested dicts with dotted paths."""

from typing import Any

MISSING = object()


def get(data: dict[str, Any], path: str) -> Any:
    node: Any = data
    for key in path.split("."):
        if not isinstance(node, dict) or key not in node:
            return MISSING
        node = node[key]
    return node


def put(data: dict[str, Any], path: str, value: Any) -> None:
    *parents, last = path.split(".")
    for key in parents:
        if not isinstance(data.get(key), dict):
            data[key] = {}
        data = data[key]
    data[last] = value


def remove(data: dict[str, Any], path: str) -> None:
    """Delete the key, and any parent left empty by the delete."""
    head, _, rest = path.partition(".")
    if rest:
        remove(data[head], rest)
        if not data[head]:
            del data[head]
    else:
        del data[head]
