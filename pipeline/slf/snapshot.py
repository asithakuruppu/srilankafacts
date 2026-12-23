"""Immutable snapshots of source files.

A snapshot is the exact bytes retrieved from a source, stored under
``raw/{source}/{dataset}/{retrieved_at}/{filename}`` with a ``.meta.json`` beside it recording
the URL, retrieval time, sha256 and any licence note. Identical content already snapshotted for
the same dataset is not stored twice.
"""

from __future__ import annotations

import hashlib
import json
import ssl
import urllib.request
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime

from slf.storage import Storage

USER_AGENT = "srilankafacts-pipeline/0.0.1"


@dataclass(frozen=True)
class SnapshotRef:
    key: str
    sha256: str
    url: str | None
    retrieved_at: str
    size_bytes: int
    licence_note: str | None = None
    reused: bool = False


def _timestamp(now: datetime | None = None) -> str:
    return (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")


def snapshot_bytes(
    storage: Storage,
    *,
    source: str,
    dataset: str,
    filename: str,
    content: bytes,
    url: str | None = None,
    licence_note: str | None = None,
    now: datetime | None = None,
    known: dict[str, SnapshotRef] | None = None,
) -> SnapshotRef:
    """Store ``content`` as a new snapshot, or return the existing one with the same hash.

    ``known`` (sha256 to snapshot) replaces the search of the dataset's folder. Pass it when storing
    thousands of files, so that each one does not read every record already there.
    """
    digest = hashlib.sha256(content).hexdigest()
    prefix = f"raw/{source}/{dataset}"
    if known is not None and digest in known:
        return replace(known[digest], reused=True)
    for key in storage.list(prefix) if known is None else ():
        if key.endswith(".meta.json"):
            meta = json.loads(storage.get(key))
            if meta.get("sha256") == digest:
                return SnapshotRef(**{**meta, "reused": True})

    retrieved_at = _timestamp(now)
    key = f"{prefix}/{retrieved_at}/{filename}"
    ref = SnapshotRef(
        key=key,
        sha256=digest,
        url=url,
        retrieved_at=retrieved_at,
        size_bytes=len(content),
        licence_note=licence_note,
    )
    storage.put(key, content)
    meta = {k: v for k, v in asdict(ref).items() if k != "reused"}
    storage.put(f"{key}.meta.json", json.dumps(meta, indent=2).encode())
    return ref


def snapshot_url(
    storage: Storage,
    *,
    source: str,
    dataset: str,
    url: str,
    filename: str | None = None,
    licence_note: str | None = None,
    timeout: float = 60.0,
    ssl_context: ssl.SSLContext | None = None,
) -> SnapshotRef:
    """Fetch ``url`` and snapshot the response body.

    ``ssl_context`` lets a caller pass a verifying context with a different CA bundle (certificate
    checks are never turned off).
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout, context=ssl_context) as response:
        content = response.read()
    name = filename or url.rstrip("/").rsplit("/", 1)[-1] or "download"
    return snapshot_bytes(
        storage,
        source=source,
        dataset=dataset,
        filename=name,
        content=content,
        url=url,
        licence_note=licence_note,
    )
