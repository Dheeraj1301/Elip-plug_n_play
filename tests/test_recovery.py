from carl.contracts import Evidence, EvidenceGraph, EvidenceLink
from carl.recovery import EvidenceKey, LocalEvidenceProvider, recover


def record(id, field, version="v2"):
    return Evidence(id=id, subject="candidate", field=field, value=id, version=version,
                    source_ref=f"synthetic:{id}", observed_at="2026-01-01T00:00:00Z", state="verified")


def test_exact_version_and_provenance():
    graph = EvidenceGraph(records=[record("old", "cgpa", "v1"), record("new", "cgpa"), record("other", "degree")],
                          links=[EvidenceLink(source="new", target="old", relation="supersedes")])
    key = EvidenceKey("candidate", "cgpa", "v2")
    result = recover([key, key], LocalEvidenceProvider(graph))
    assert result.lookups == 1
    assert [item.source_ref for item in result.evidence.records] == ["synthetic:new"]
    assert result.evidence.links == []
    assert result.selected_bytes == len(result.evidence.model_dump_json().encode("utf-8"))


def test_budget_keeps_entire_conflicting_bucket_out():
    first = EvidenceKey("candidate", "cgpa")
    second = EvidenceKey("candidate", "degree")
    provider = LocalEvidenceProvider(EvidenceGraph(records=[record("a", "cgpa"), record("b", "cgpa")]))
    result = recover([first, second], provider, max_keys=1, max_records=1)
    assert result.evidence.records == []
    assert result.deferred == (first, second)
    assert result.missing == ()


def test_missing_key_and_links_between_requested_records():
    provider = LocalEvidenceProvider(EvidenceGraph(
        records=[record("a", "cgpa"), record("b", "degree")],
        links=[EvidenceLink(source="a", target="b", relation="supports")],
    ))
    missing = EvidenceKey("candidate", "skill")
    keys = [EvidenceKey("candidate", "cgpa"), EvidenceKey("candidate", "degree"), missing]
    result = recover(keys, provider)
    assert result.missing == (missing,)
    assert len(result.evidence.links) == 1
    assert recover(keys, provider, max_links=0).evidence.links == []
