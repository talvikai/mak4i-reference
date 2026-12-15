"""Synthetic inputs only. Run against the v0.3 fixture worktree per README."""
import json
from pathlib import Path

import pytest
from sqlalchemy import select

from mak4i.identity import schema
from tests.helpers.portability import build_portability_fixture


@pytest.fixture
def source(tmp_path):
    world = build_portability_fixture(tmp_path)
    sibling = world.control_plane.create_project(
        actor=world.owner, organization_id=world.organization_id, name="Synthetic sibling"
    ).project_id
    world.control_plane.grant(
        actor=world.owner, principal_id=world.owner.principal_id,
        project_id=sibling, permissions=["read", "write"],
    )
    world.engine.create_artifact(
        principal=world.owner, project=sibling, artifact_id="legacy-sibling",
        artifact_type="database_decision", title="Synthetic sibling",
        content="Sibling only — café 🧪", subject_key=world.open_conflict_subject,
    )
    return world, sibling


def test_source_boundaries_and_resolution(source):
    world, sibling = source
    rows = world.artifacts.all(world.organization_id, world.project_id)
    ids = {row.artifact_id for row in rows}
    assert "synthetic-source-artifact-v1" in ids
    assert "legacy-sibling" not in ids
    assert "synthetic-foreign-artifact" not in ids
    assert len(world.artifacts.all(world.organization_id, sibling)) == 1
    table = schema.resolution_records
    with world.control_plane._store.engine.connect() as conn:
        record = conn.execute(select(table.c.record)).scalar_one()
    assert record["state"] == "completed"
    assert set(record["candidate_artifact_ids"]) <= ids
    assert record["project"] == world.project_id
    assert record["actor"] and record["completed_at"]


def test_scenario_coverage():
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    assert len({c["id"] for c in cases}) == len(cases)
    assert {n for c in cases for n in c["od"]} == set(range(1, 21))
    assert all(c["input"] and c["expect"] for c in cases)


def test_audit_limit_and_mixed_targets(source):
    from mak4i.identity.admin_events import SqlAdminEventSink, new_event

    world, sibling = source
    sink = SqlAdminEventSink(world.control_plane._store.engine)
    org = world.organization_id
    foreign = world.foreign_organization_id
    before = sink.list(foreign)
    baseline = sink.list(org, limit=1000)
    inserted = []
    for i in range(205):
        event = new_event(
            organization_id=org,
            actor_principal_id=world.owner.principal_id,
            actor_auth_method="synthetic",
            action="fixture.audit",
            targets={"project": world.project_id, "related": (
                world.foreign_project_id if i == 0 else sibling
            )},
            outcome="succeeded",
        )
        sink.record(event)
        inserted.append(event)
    assert len(sink.list(org)) == 200
    complete = sink.list(org, limit=1000)
    assert len(complete) == len(baseline) + 205
    assert {e.event_id for e in complete} == {e.event_id for e in baseline + inserted}
    assert inserted[0] in complete  # Org filter alone retains a foreign target.
    assert sink.list(foreign) == before


def test_pending_scope_trace(source):
    world, sibling = source
    feed = world.engine.change_feed
    org = world.organization_id
    foreign = world.foreign_organization_id
    project = world.project_id
    other = world.foreign_project_id
    sentinel = world.artifacts.all(foreign, other)
    assert len(sentinel) == 1
    foreign_head = feed.watermark(foreign, other)
    initial = feed.watermark(org, project)
    sibling_head = feed.watermark(org, sibling)

    def start(scope, key):
        return feed.begin(
            org, scope, "record.created",
            verify={"type": "artifact_exists", "artifact_id": key},
            artifact_id=key, lineage_id=key, artifact_type="database_decision",
        )

    first = start(project, "missing-first")
    second = start(project, "missing-second")
    third = start(sibling, "missing-sibling")
    assert len(feed.pending_events()) == 3
    feed.abandon(second)
    feed.abandon(third)
    assert feed.watermark(org, project) == initial
    assert feed.watermark(org, sibling) == sibling_head + 1
    assert len(feed.pending_events()) == 1
    feed.abandon(first)
    assert feed.watermark(org, project) == initial + 2
    assert not feed.pending_events()
    assert feed.watermark(foreign, other) == foreign_head
    assert world.artifacts.all(foreign, other) == sentinel
