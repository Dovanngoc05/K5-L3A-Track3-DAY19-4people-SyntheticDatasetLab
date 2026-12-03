"""Strict, deterministic invoice verifier; no model calls or float arithmetic."""

import json
import re
from datetime import date
from decimal import Decimal

FIELDS = {"vendor", "invoice_id", "date", "total"}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"non-standard JSON constant: {value}")


def strict_loads(raw):
    return json.loads(raw, object_pairs_hook=_object, parse_constant=_constant)


def schema_errors(value, policy="strict-v1"):
    if policy not in {"strict-v1", "handoff-v1"}:
        raise ValueError(f"unknown verification policy: {policy}")
    if not isinstance(value, dict):
        return ["output must be a JSON object"]
    errors = []
    for field in sorted(FIELDS - value.keys()):
        errors.append(f"missing field: {field}")
    for field in sorted(value.keys() - FIELDS):
        errors.append(f"unexpected field: {field}")
    for field in sorted(FIELDS & value.keys()):
        item = value[field]
        if not isinstance(item, str):
            errors.append(f"{field}: must be a string")
            continue
        if field in {"vendor", "invoice_id"} and (not item.strip() or
                (policy == "strict-v1" and item != item.strip())):
            errors.append(f"{field}: must be nonempty without outer whitespace")
        if field == "date":
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", item):
                errors.append("date: expected YYYY-MM-DD")
            else:
                try:
                    date.fromisoformat(item)
                except ValueError:
                    errors.append("date: invalid calendar date")
        total_pattern = r"[0-9]+\.[0-9]{2}" if policy == "handoff-v1" else r"(?:0|[1-9][0-9]*)\.[0-9]{2}"
        if field == "total" and not re.fullmatch(total_pattern, item):
            errors.append("total: expected nonnegative decimal string, exactly 2 decimal places")
    return errors


def verify(raw, gold, policy="strict-v1"):
    """Return PASS/FAIL with reasons. Invalid gold is an environment error."""
    errors = schema_errors(gold, policy)
    if errors:
        raise ValueError("invalid gold: " + "; ".join(errors))
    try:
        if not isinstance(raw, str):
            raise ValueError("response must be text")
        value = strict_loads(raw)
    except (ValueError, TypeError, RecursionError) as exc:
        return {"status": "FAIL", "reasons": [f"invalid JSON: {exc}"]}
    errors = schema_errors(value, policy)
    if not errors:
        for field in sorted(FIELDS):
            actual, expected = value[field], gold[field]
            if policy == "handoff-v1":
                if field in {"vendor", "invoice_id"}:
                    actual, expected = actual.strip(), expected.strip()
                if field == "vendor":
                    actual, expected = actual.casefold(), expected.casefold()
                if field == "total":
                    actual, expected = Decimal(actual), Decimal(expected)
            if actual != expected:
                errors.append(f"{field}: expected {gold[field]!r}, got {value[field]!r}")
    return {"status": "FAIL" if errors else "PASS", "reasons": errors}
