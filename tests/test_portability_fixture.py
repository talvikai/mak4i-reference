"""Sanity checks for synthetic portability test data and fault injection."""

import pytest

from tests.helpers.portability import (
    FailAfterArtifactWrites,
    InjectedArtifactWriteError,
    build_portability_fixture,
)


def test_fixture_covers_lifecycle_conflicts_identity_mapping_and_tenant_scopes(tmp_path):
    fixture = build_portability_fixture(tmp_path)

    source = fixture.artifacts.all(fixture.organization_id, fixture.project_id)
    destination = fixture.artifacts.all(
        fixture.destination_organization_id, fixture.destination_project_id
    )
    unrelated = fixture.artifacts.all(
        fixture.foreign_organization_id, fixture.foreign_project_id
    )
    by_id = {item.artifact_id: item for item in source}

    assert set(by_id) == set(fixture.artifact_ids[:-1])
    assert {item.status for item in source} == {"active", "superseded", "withdrawn"}
    assert by_id[fixture.artifact_ids[0]].lineage_id == by_id[fixture.artifact_ids[1]].lineage_id
    assert by_id[fixture.artifact_ids[0]].superseded_by == fixture.artifact_ids[1]
    assert by_id[fixture.artifact_ids[1]].supersedes == fixture.artifact_ids[0]
    assert sum(item.status == "withdrawn" for item in source) == 1
    assert sum(item.status == "active" for item in source) >= 3
    assert destination == []
    assert {item.artifact_id for item in unrelated} == {fixture.artifact_ids[-1]}
    assert fixture.identity_map == {
        fixture.owner.principal_id: fixture.destination_owner.principal_id
    }
    assert fixture.organization_id != fixture.destination_organization_id
    assert fixture.organization_id != fixture.foreign_organization_id

    current = fixture.engine.get_current(principal=fixture.owner, project=fixture.project_id)
    assert any(conflict.subject_key == fixture.open_conflict_subject for conflict in current.conflicts)
    assert not any(conflict.subject_key == fixture.resolved_conflict_subject for conflict in current.conflicts)


def test_fault_injector_exposes_partial_artifact_writes_without_touching_source(tmp_path):
    fixture = build_portability_fixture(tmp_path / "fixture")
    source = fixture.artifacts.all(fixture.organization_id, fixture.project_id)
    destination_store = FailAfterArtifactWrites(
        type(fixture.artifacts)(tmp_path / "partial-destination"),
        fail_on_write=fixture.partial_failure_on_write,
    )

    destination_store.put_new(source[0])
    with pytest.raises(InjectedArtifactWriteError):
        destination_store.put_new(source[1])

    partial = destination_store.all(fixture.organization_id, fixture.project_id)
    assert [item.artifact_id for item in partial] == [source[0].artifact_id]
    source_after_failure = fixture.artifacts.all(fixture.organization_id, fixture.project_id)
    assert {item.artifact_id for item in source_after_failure} == {
        item.artifact_id for item in source
    }
    assert destination_store.successful_writes == 1
