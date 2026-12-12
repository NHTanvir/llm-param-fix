"""Apply the rules in data/rules.json to one request."""

import json
from copy import deepcopy
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files
from typing import Any

from .models import canonical, matches
from .paths import MISSING, get, put, remove

PROVIDERS = ("openai", "anthropic", "gemini")


class ParamError(ValueError):
    """A parameter has no safe fix, or strict mode found a change."""


@dataclass(frozen=True)
class Change:
    rule: str
    action: str
    path: str
    before: Any
    after: str
    why: str
    source: str

    def __str__(self) -> str:
        return f"{self.path}: {self.after} ({self.why}) {self.source}"


@dataclass
class Result:
    params: dict[str, Any]
    changes: list[Change] = field(default_factory=list)


@cache
def load_rules() -> tuple[dict[str, Any], ...]:
    text = files("llm_param_fix").joinpath("data/rules.json").read_text("utf-8")
    return tuple(json.loads(text)["rules"])


def rules_for(provider: str, model: str, api: str = "chat") -> list[dict[str, Any]]:
    if provider not in PROVIDERS:
        raise ValueError(f"unknown provider {provider!r}, expected one of: {', '.join(PROVIDERS)}")
    name = canonical(model)
    return [
        rule
        for rule in load_rules()
        if rule["provider"] == provider
        and rule.get("api", api) == api
        and matches(name, rule["models"])
    ]


def _applies(rule: dict[str, Any], params: dict[str, Any]) -> bool:
    if get(params, rule["path"]) is MISSING:
        return False
    for path, operator, expected in rule.get("when", []):
        value = get(params, path)
        if operator == "equals" and value != expected:
            return False
        if operator == "not-equals" and value == expected:
            return False
        if operator == "exists" and (value is not MISSING) != expected:
            return False
    return True


def _apply(rule: dict[str, Any], params: dict[str, Any]) -> str:
    path, action = rule["path"], rule["action"]
    if action == "drop":
        remove(params, path)
        return "dropped"
    if action == "set":
        put(params, path, deepcopy(rule["value"]))
        return f"set to {json.dumps(rule['value'])}"
    value = rule.get("value", get(params, path))
    remove(params, path)
    if get(params, rule["to"]) is MISSING:
        put(params, rule["to"], value)
    return f"renamed to {rule['to']}"


def normalize(
    provider: str,
    model: str,
    params: dict[str, Any],
    *,
    api: str = "chat",
    as_model: str | None = None,
    strict: bool = False,
) -> Result:
    """Return a copy of ``params`` the model accepts, and what was changed."""
    result = Result(deepcopy(params))
    for rule in rules_for(provider, as_model or model, api):
        if not _applies(rule, result.params):
            continue
        before = deepcopy(get(result.params, rule["path"]))
        if rule["action"] == "block" or strict:
            raise ParamError(f"{model}: {rule['path']}={before!r}: {rule['why']} ({rule['source']})")
        after = _apply(rule, result.params)
        result.changes.append(
            Change(rule["id"], rule["action"], rule["path"], before, after, rule["why"], rule["source"])
        )
    return result
