"""Classify brand aliases only; filenames never establish evidence validity or publication rights."""
from __future__ import annotations

import re
from datetime import datetime
from typing import NamedTuple, Iterable

_NAME = re.compile(r"(?:Mira|jonthon)-(US|ASIA|Daily)-(Report|R9-Evidence|Evidence)-([A-Za-z0-9_-]+)\.(md|json)")
_SHA256 = re.compile(r"[0-9a-f]{64}")

class ReportKey(NamedTuple):
    market: str
    kind: str
    node: str

class Artifact(NamedTuple):
    name: str
    file_id: str
    version: str | int | None
    digest: str

def parse_report_name(name: str) -> ReportKey | None:
    """Accept known historical and current filename conventions, not arbitrary paths."""
    if not isinstance(name, str):
        return None
    match = _NAME.fullmatch(name)
    if not match:
        return None
    market, kind, node, ext = match.groups()
    if (kind == "Report") != (ext == "md"):
        return None
    if (market == "Daily" and kind == "R9-Evidence") or (market != "Daily" and kind == "Evidence"):
        return None
    if market == "Daily":
        regex, fmt = r"\d{8}-\d{4}-BJT", "%Y%m%d-%H%M-BJT"
    elif node.startswith("MANUAL-"):
        regex, fmt = r"MANUAL-\d{8}T\d{6}Z", "MANUAL-%Y%m%dT%H%M%SZ"
    else:
        zone = "ET" if market == "US" else "JST"
        regex, fmt = r"\d{8}T\d{4}_" + zone, "%Y%m%dT%H%M_" + zone
    if not re.fullmatch(regex, node):
        return None
    try:
        datetime.strptime(node, fmt)
    except ValueError:
        return None
    return ReportKey(market, kind, node)

def classify_aliases(artifacts: Iterable[Artifact]) -> dict[ReportKey, str]:
    """Require independently verified full-file digests and version identities.

    Same node with different bytes is a conflict, never an instruction to overwrite,
    choose a winner, or publish. Unknown names/versions/digests fail closed.
    """
    groups: dict[ReportKey, list[str]] = {}
    identities: dict[tuple[str, str], ReportKey] = {}
    for record in artifacts:
        key = parse_report_name(record.name)
        valid_version = (isinstance(record.version, str) and bool(record.version.strip())) or (type(record.version) is int and record.version >= 0)
        if key is None or not isinstance(record.file_id, str) or not record.file_id.strip() or not valid_version or not isinstance(record.digest, str) or not _SHA256.fullmatch(record.digest):
            raise ValueError("unverified report identity or full-file digest")
        identity = (record.file_id, str(record.version))
        if identity in identities and identities[identity] != key:
            raise ValueError("same file/version assigned to different logical nodes")
        identities[identity] = key
        groups.setdefault(key, []).append(record.digest)
    return {key: ("CONFLICT" if len(set(digests)) > 1 else "SAME_CONTENT" if len(digests) > 1 else "UNIQUE") for key, digests in groups.items()}
