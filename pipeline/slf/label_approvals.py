"""Lead-approved type names and axis labels (LA-010).

Generated labels stay `machine_generated_draft` unless the exact text was approved for that space,
version, level and key in `catalog/labels/approved-labels.yaml` (AGENTS rule 7). A rebuild that
changes a label's text therefore shows it as a draft again.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import yaml

DRAFT = "machine_generated_draft"
APPROVED = "human_approved"
APPROVALS_FILE = Path(__file__).resolve().parents[2] / "catalog" / "labels" / "approved-labels.yaml"


@cache
def _approved(path: Path = APPROVALS_FILE) -> frozenset[tuple[str, str, str, int, str]]:
    if not path.exists():
        return frozenset()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return frozenset(
        (str(r["space"]), str(r["version"]), str(r["level"]), int(r["key"]), str(r["text"]))
        for r in data.get("labels", [])
    )


def status(space: str, version: str, level: str, key: int, text: str | None) -> str | None:
    """`human_approved` for an approved label text, else a machine draft; None stays None."""
    if text is None:
        return None
    return APPROVED if (space, version, level, int(key), text) in _approved() else DRAFT
