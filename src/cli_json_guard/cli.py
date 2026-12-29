"""Local JSON contract checks for pipelines and files."""

import argparse
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from itertools import islice
from pathlib import Path

from . import __version__
from .validation import ContractError, validate_contract, violations

MAX_BYTES = 16 * 1024 * 1024
MAX_ERRORS = 20
MAX_DEPTH = 512
_SURROGATE = re.compile(r"[\ud800-\udfff]")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _invalid_number(token):
    raise ValueError("non-finite number")


def _check_input(value: object, label: str, depth: int = 0) -> None:
    """Enforce input limits even in fields the contract doesn't visit."""
    if isinstance(value, str):
        # The decoder already combines valid UTF-16 escape pairs.
        if _SURROGATE.search(value):
            raise ValueError(f"unpaired surrogate in {label}")
    elif isinstance(value, (dict, list)):
        if depth >= MAX_DEPTH:
            raise ValueError(f"{label} JSON nesting is too deep (limit {MAX_DEPTH})")
        if isinstance(value, dict):
            for key in value:
                _check_input(key, label, depth + 1)
            value = value.values()
        for item in value:
            _check_input(item, label, depth + 1)


def read_json(filename: str, label: str) -> object:
    try:
        if filename == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(filename).open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
    except OSError:
        raise ValueError(f"cannot read {label}") from None
    if len(raw) > MAX_BYTES:
        raise ValueError(f"{label} exceeds 16 MiB")
    try:
        value = json.loads(
            raw.decode("utf-8-sig"),
            object_pairs_hook=_unique_object,
            parse_float=Decimal,
            parse_constant=_invalid_number,
        )
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"invalid {label} JSON at line {exc.lineno}, column {exc.colno}"
        ) from None
    except (ValueError, InvalidOperation):
        raise ValueError(f"invalid {label} encoding, number or duplicate key") from None
    _check_input(value, label)
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cli-json-guard", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="compare a JSON report with a contract")
    check.add_argument("contract", help="JSON contract file")
    check.add_argument("report", nargs="?", default="-", help="JSON file (default: stdin)")
    args = parser.parse_args(argv)
    if args.contract == "-":
        parser.error("provide the contract as a file")
    try:
        rule = read_json(args.contract, "contract")
        validate_contract(rule)
        report = read_json(args.report, "report")
        errors = list(islice(violations(rule, report), MAX_ERRORS + 1))
    except ContractError as exc:
        print(f"invalid contract at {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except RecursionError:
        print("error: JSON nesting is too deep", file=sys.stderr)
        return 2

    if errors:
        for error in errors[:MAX_ERRORS]:
            print(error, file=sys.stderr)
        if len(errors) > MAX_ERRORS:
            print("additional errors omitted", file=sys.stderr)
        return 1
    print("OK: JSON matches contract")
    return 0
