"""Bounded, local evidence lookup for explicitly requested fields."""

from collections import defaultdict
from dataclasses import dataclass
from typing import Literal, Protocol

from .contracts import Evidence, EvidenceGraph, EvidenceLink


@dataclass(frozen=True)
class EvidenceKey:
    subject: str
    field: str
    version: str | None = None


@dataclass(frozen=True)
class Lookup:
    state: Literal["found", "missing", "limit"]
    records: tuple[Evidence, ...] = ()


class EvidenceProvider(Protocol):
    def lookup(self, key: EvidenceKey, *, max_records: int) -> Lookup: ...


class LocalEvidenceProvider:
    """Index once and look up exact keys without scanning unrelated records."""

    def __init__(self, graph: EvidenceGraph):
        self._records: dict[EvidenceKey, list[Evidence]] = defaultdict(list)
        self._links: dict[str, list[EvidenceLink]] = defaultdict(list)
        snapshot = graph.model_copy(deep=True)
        for record in snapshot.records:
            self._records[EvidenceKey(record.subject, record.field)].append(record)
            self._records[EvidenceKey(record.subject, record.field, record.version)].append(record)
        for link in snapshot.links:
            self._links[link.source].append(link)

    def lookup(self, key: EvidenceKey, *, max_records: int) -> Lookup:
        records = self._records.get(key, ())
        if not records:
            return Lookup("missing")
        if len(records) > max_records:
            # A partial bucket could conceal a conflicting verified record.
            return Lookup("limit")
        return Lookup("found", tuple(record.model_copy(deep=True) for record in records))

    def links_between(self, record_ids: set[str], *, max_links: int) -> list[EvidenceLink]:
        # Visit selected sources only. If a source exceeds the edge budget,
        # omit its advisory links rather than walking a large adjacency list.
        links: list[EvidenceLink] = []
        remaining = max_links
        for source in sorted(record_ids):
            adjacent = self._links.get(source, ())
            if len(adjacent) > remaining:
                continue
            remaining -= len(adjacent)
            links.extend(link.model_copy() for link in adjacent if link.target in record_ids)
        return links


@dataclass(frozen=True)
class RecoveryResult:
    evidence: EvidenceGraph
    missing: tuple[EvidenceKey, ...]
    deferred: tuple[EvidenceKey, ...]
    lookups: int
    selected_bytes: int


def recover(
    keys: list[EvidenceKey],
    provider: EvidenceProvider,
    *,
    max_keys: int = 8,
    max_records: int = 16,
    max_links: int = 32,
) -> RecoveryResult:
    """Recover complete evidence buckets within one request's lookup budget."""
    if min(max_keys, max_records, max_links) < 0:
        raise ValueError("recovery limits must be nonnegative")
    records: dict[str, Evidence] = {}
    missing, deferred = [], []
    lookups = 0
    for key in dict.fromkeys(keys):
        remaining = max_records - len(records)
        if lookups >= max_keys or not remaining:
            deferred.append(key)
            continue
        result = provider.lookup(key, max_records=remaining)
        lookups += 1
        if result.state == "missing":
            missing.append(key)
        elif result.state == "limit" or len(result.records) > remaining:
            deferred.append(key)
        else:
            for record in result.records:
                if (record.subject, record.field) != (key.subject, key.field) or (
                    key.version is not None and record.version != key.version
                ):
                    raise ValueError("provider returned evidence outside the requested key")
                if record.id in records and records[record.id] != record:
                    raise ValueError("provider returned different records with the same evidence ID")
                records[record.id] = record

    links = provider.links_between(set(records), max_links=max_links) if isinstance(provider, LocalEvidenceProvider) else []
    graph = EvidenceGraph(records=list(records.values()), links=links)
    return RecoveryResult(
        evidence=graph,
        missing=tuple(missing),
        deferred=tuple(deferred),
        lookups=lookups,
        selected_bytes=len(graph.model_dump_json().encode("utf-8")),
    )
