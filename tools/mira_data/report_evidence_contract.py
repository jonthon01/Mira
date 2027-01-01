"""Validate scheduled-report envelopes; structural success is not permission to publish."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
from datetime import datetime
from pathlib import Path

SCHEMAS = frozenset({"mira.us.r9", "mira.asia.r9", "mira.daily.r13"})
REQUIRED_TEXT = ("source_posture", "market_session", "freshness")
REQUIRED_LIST = ("source_names", "must_refresh_if")
_HEX = re.compile(r"[0-9a-f]{64}")
_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)")


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _time(value: object) -> datetime | None:
    if not isinstance(value, str) or not _TIMESTAMP.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _hex(value: object) -> bool:
    return isinstance(value, str) and bool(_HEX.fullmatch(value))


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict:
    output = {}
    for key, value in pairs:
        if key in output:
            raise ValueError("duplicate JSON key")
        output[key] = value
    return output


def _invalid_constant(_: str) -> None:
    raise ValueError("non-finite JSON number")


def validate_report_evidence(
    document: object, *, expected_schema: str, expected_producer_id: str,
    expected_context_version: str, expected_as_of: str,
    publication_authorized: bool = False,
) -> tuple[str, ...]:
    """Return all detectable structural errors, never infer rights from the payload.

    Expected identity/time and any publication authorization must originate
    from the trusted run context, not the file under validation. This checker
    neither grants market-data rights nor verifies business claims or delivery.
    """
    errors: list[str] = []
    if not isinstance(expected_schema, str) or expected_schema not in SCHEMAS:
        errors.append("invalid expected schema")
    if not _text(expected_producer_id):
        errors.append("invalid expected producer_id")
    if not _hex(expected_context_version):
        errors.append("invalid expected contextVersion")
    expected_time = _time(expected_as_of)
    if expected_time is None:
        errors.append("invalid expected as_of")
    if type(publication_authorized) is not bool:
        errors.append("publication_authorized must be an external boolean")
    if not isinstance(document, dict) or not isinstance(document.get("payload"), dict):
        return tuple(errors + ["invalid evidence wrapper: payload must be an object"])
    p = document["payload"]
    digest = document.get("sha256")
    if not _hex(digest):
        errors.append("invalid SHA256")
    try:
        canonical = json.dumps(p, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":"), allow_nan=False).encode("utf-8")
        computed = hashlib.sha256(canonical).hexdigest()
        if _hex(digest) and not hmac.compare_digest(digest, computed):
            errors.append("SHA256 mismatch")
    except (TypeError, ValueError, UnicodeError, OverflowError, RecursionError):
        errors.append("payload cannot be canonicalized")

    for key, expected in (("schema", expected_schema), ("producer_id", expected_producer_id),
                          ("contextVersion", expected_context_version)):
        if not _text(p.get(key)) or p[key] != expected:
            errors.append(f"{key} missing or inconsistent with run context")
    if not _hex(p.get("contextVersion")):
        errors.append("contextVersion must be 64 lowercase hex digits")
    for alias, canonical_key in (("automation_id", "producer_id"),
                                 ("context_version", "contextVersion")):
        if alias in p and p[alias] != p.get(canonical_key):
            errors.append(f"{alias} inconsistent with {canonical_key}")

    for key in REQUIRED_TEXT:
        if not _text(p.get(key)):
            errors.append(f"{key} must be a nonempty string")
    for key in REQUIRED_LIST:
        val = p.get(key)
        if not isinstance(val, list) or not val or not all(_text(x) for x in val):
            errors.append(f"{key} must be a nonempty string array")
    as_of, stale = _time(p.get("as_of")), _time(p.get("stale_after"))
    if as_of is None or expected_time is None or as_of != expected_time:
        errors.append("as_of must match trusted logical cutoff")
    if stale is None or as_of is None or stale <= as_of:
        errors.append("stale_after must be a timezone timestamp after as_of")

    hard, quality = p.get("hard_gate"), p.get("quality_gate")
    for key, value in (("hard_gate", hard), ("quality_gate", quality)):
        if not isinstance(value, str) or value.casefold() not in {"pass", "blocked", "unknown", "fail", "failed", "incomplete"}:
            errors.append(f"{key} missing or invalid")
    publish = p.get("can_publish")
    if "can_publish" in p and type(publish) is not bool:
        errors.append("can_publish must be boolean")
    if expected_schema != "mira.daily.r13" and "can_publish" not in p:
        errors.append("can_publish missing")
    grades = [p[k] for k in ("grade", "market_grade") if k in p]
    if any(not isinstance(g, str) or g not in {"A", "B", "C"} for g in grades):
        errors.append("invalid grade")
    if len(grades) == 2 and grades[0] != grades[1]:
        errors.append("conflicting grade and market_grade")
    if publish is True or "A" in grades:
        if (publication_authorized is not True or publish is not True
                or hard != "PASS" or quality != "PASS" or not grades
                or any(g != "A" for g in grades)):
            errors.append("publication is not authorized by independent rights and both gates")
    return tuple(errors)


def validate_file(path: Path, **kwargs: object) -> tuple[str, ...]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"),
                              object_pairs_hook=_unique_pairs,
                              parse_constant=_invalid_constant)
    except (OSError, UnicodeError, ValueError, RecursionError):
        return ("invalid or unreadable JSON evidence file",)
    return validate_report_evidence(document, **kwargs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--expected-schema", choices=sorted(SCHEMAS), required=True)
    parser.add_argument("--producer-id", required=True)
    parser.add_argument("--context-version", required=True)
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    errors = validate_file(args.file, expected_schema=args.expected_schema,
                           expected_producer_id=args.producer_id,
                           expected_context_version=args.context_version,
                           expected_as_of=args.as_of)
    for error in errors:
        print(f"FAIL: {error}")
    if not errors:
        print("PASS: envelope integrity and structure only; publication rights not granted")
    return int(bool(errors))

if __name__ == "__main__":
    raise SystemExit(main())
