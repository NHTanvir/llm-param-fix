"""Command line: check a request, compare two models, or list rules."""

import argparse
import json
import sys
from pathlib import Path

from . import PROVIDERS, ParamError, __version__, normalize, rules_for


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llm-param-fix", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="show what a model would reject in a request")
    check.add_argument("file", help="JSON request body, or - for stdin")
    check.add_argument("--model", help="default: the request's own model field")
    check.add_argument("--json", action="store_true", help="print the fixed request as JSON")

    diff = commands.add_parser("diff", help="compare the rules of two models")
    diff.add_argument("--from", dest="old", required=True)
    diff.add_argument("--to", dest="new", required=True)

    rules = commands.add_parser("rules", help="list the rules for one model")
    rules.add_argument("--model", required=True)

    for sub in (check, diff, rules):
        sub.add_argument("--provider", required=True, choices=PROVIDERS)
        sub.add_argument("--api", default="chat", choices=("chat", "responses"), help="OpenAI only")
    return parser


def _line(rule: dict) -> str:
    when = " and ".join(f"{path} {op} {value}" for path, op, value in rule.get("when", []))
    return f"{rule['action']:6} {rule['path']}{f' when {when}' if when else ''}: {rule['why']}"


def _check(args: argparse.Namespace) -> int:
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text("utf-8")
    request = json.loads(text)
    if not isinstance(request, dict):
        raise ValueError("the request must be a JSON object")
    model = args.model or request.get("model")
    if not model:
        raise ValueError("no model: add one to the request or pass --model")
    try:
        result = normalize(args.provider, model, request, api=args.api)
    except ParamError as error:
        print(f"no safe fix: {error}", file=sys.stderr)
        return 3
    for change in result.changes:
        print(change, file=sys.stderr if args.json else sys.stdout)
    if args.json:
        print(json.dumps(result.params, indent=2, ensure_ascii=False))
    elif not result.changes:
        print("ok")
    return 1 if result.changes else 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "check":
            return _check(args)
        if args.command == "rules":
            for rule in rules_for(args.provider, args.model, args.api):
                print(_line(rule))
            return 0
        old = {r["id"]: r for r in rules_for(args.provider, args.old, args.api)}
        new = {r["id"]: r for r in rules_for(args.provider, args.new, args.api)}
        for sign, left, right in (("+", new, old), ("-", old, new)):
            for key, rule in left.items():
                if key not in right:
                    print(sign, _line(rule))
        return 0
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
