"""Turn the model ID a caller uses into one canonical form."""

import re
from fnmatch import fnmatchcase

_PREFIX = re.compile(r"^(models/|openai/|anthropic/|google/|(us|eu|apac|global)\.|anthropic\.)")
_SNAPSHOT = re.compile(r"(-\d{4}-\d{2}-\d{2}|-\d{8})(-v\d+(:\d+)?)?$")


def canonical(model: str) -> str:
    """``us.anthropic.claude-opus-4.7`` -> ``claude-opus-4-7``."""
    name = model.strip().lower()
    while (stripped := _PREFIX.sub("", name)) != name:
        name = stripped
    name = _SNAPSHOT.sub("", name)
    if name.startswith("claude-"):
        name = name.replace(".", "-")
    return name


def matches(model: str, patterns: list[str]) -> bool:
    return any(fnmatchcase(model, pattern) for pattern in patterns)
