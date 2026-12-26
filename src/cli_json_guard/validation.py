"""Validate the entire contract before looking at the report."""

import json
from collections.abc import Iterator
from decimal import Decimal

TYPES = {
    str: "string",
    bool: "boolean",
    int: "integer",
    Decimal: "number",
    type(None): "null",
    dict: "object",
    list: "array",
}


class ContractError(ValueError):
    """A rule is malformed, even if no report field would reach it."""


def child(path: str, key: str) -> str:
    if key.isascii() and key.isidentifier():
        return f"{path}.{key}"
    return f"{path}[{json.dumps(key, ensure_ascii=True)}]"


def validate_contract(rule: object, path: str = "$") -> None:
    if isinstance(rule, dict):
        for key, subrule in rule.items():
            validate_contract(subrule, child(path, key))
    elif isinstance(rule, list):
        if len(rule) != 1:
            raise ContractError(f"{path}: expected exactly one array item rule")
        validate_contract(rule[0], path + "[*]")
    elif isinstance(rule, str):
        base = rule.removesuffix("?")
        if base not in TYPES.values() or rule == "null?":
            raise ContractError(f"{path}: invalid type name")
    else:
        raise ContractError(f"{path}: expected a type name, object or array rule")


def violations(rule: object, value: object, path: str = "$") -> Iterator[str]:
    """Yield differences in contract order. Never interpolate report values."""
    actual = TYPES[type(value)]
    if isinstance(rule, str):
        expected = rule.removesuffix("?")
        if value is None and rule.endswith("?"):
            return
        if expected == "number" and actual == "integer":
            return
        if actual != expected:
            yield f"{path}: expected {rule}, got {actual}"
    elif isinstance(rule, dict):
        if not isinstance(value, dict):
            yield f"{path}: expected object, got {actual}"
            return
        for key, subrule in rule.items():
            at = child(path, key)
            if key not in value:
                yield f"{at}: missing required field"
            else:
                yield from violations(subrule, value[key], at)
    elif isinstance(rule, list):
        if not isinstance(value, list):
            yield f"{path}: expected array, got {actual}"
            return
        for index, item in enumerate(value):
            yield from violations(rule[0], item, f"{path}[{index}]")
