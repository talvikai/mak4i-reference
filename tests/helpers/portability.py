"""Synthetic multi-tenant fixture for native portability tests.

The fixture is deliberately independent of any package schema or import
semantics. It provides source, destination, and unrelated tenant state plus
an artifact lifecycle covering open and resolved conflicts.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from mak4i.api import MAK4IEngine
from mak4i.changes import SqlChangeFeed
from mak4i.identity import Authorizer, ControlPlane, Principal
from mak4i.identity.sql_store import SqlControlPlaneStore
from mak4i.models import Artifact
from mak4i.resolution.records import SqlResolutionStore
from mak4i.store.base import ArtifactStore
from mak4i.store.local_json import LocalJSONStore


@dataclass(frozen=True)
class PortabilityFixture:
    control_plane: ControlPlane
    engine: MAK4IEngine
    artifacts: LocalJSONStore
    organization_id: str
    owner: Principal
    project_id: str
    destination_organization_id: str
    destination_owner: Principal
    destination_project_id: str
    foreign_organization_id: str
    foreign_owner: Principal
    foreign_project_id: str
    identity_map: dict[str, str]
    artifact_ids: tuple[str, ...]
    open_conflict_subject: str
    resolved_conflict_subject: str
    partial_failure_on_write: int


def _create_pair(
    engine: MAK4IEngine, owner: Principal, project_id: str, *, prefix: str, subject: str
) -> tuple[Artifact, Artifact]:
    items = []
    for color in ("red", "yellow"):
        items.append(
            engine.create_artifact(
                principal=owner,
                project=project_id,
                artifact_id=f"synthetic-{prefix}-{color}",
                artifact_type="caching_decision",
                title=f"Synthetic {prefix} {color}",
                content=f"Synthetic {color} candidate for {subject}",
                subject_key=subject,
            )
        )
    return items[0], items[1]


def build_portability_fixture(root: Path) -> PortabilityFixture:
    """Build source/destination/foreign tenants and lifecycle-rich source data."""
    root.mkdir(parents=True, exist_ok=True)
    cp = ControlPlane(SqlControlPlaneStore(f"sqlite:///{root / 'control-plane.db'}", create_tables=True))
    artifacts = LocalJSONStore(root / "artifacts")
    feed = SqlChangeFeed(cp._store.engine)
    engine = MAK4IEngine(
        artifacts,
        authorizer=Authorizer(cp),
        control_plane=cp,
        resolutions=SqlResolutionStore(cp._store.engine),
        changes=feed,
    )

    org, owner = cp.onboard_organization(
        organization_name="Synthetic Source Organization",
        owner_display_name="Synthetic Source Owner",
    )
    project_id = cp.create_project(
        actor=owner, organization_id=org.organization_id, name="Synthetic Source Project"
    ).project_id
    cp.grant(
        actor=owner, principal_id=owner.principal_id, project_id=project_id,
        permissions=["read", "write", "resolve"],
    )

    destination_org, destination_owner = cp.onboard_organization(
        organization_name="Synthetic Destination Organization",
        owner_display_name="Synthetic Destination Owner",
    )
    destination_project_id = cp.create_project(
        actor=destination_owner,
        organization_id=destination_org.organization_id,
        name="Synthetic Destination Project",
    ).project_id
    cp.grant(
        actor=destination_owner,
        principal_id=destination_owner.principal_id,
        project_id=destination_project_id,
        permissions=["read", "write", "resolve"],
    )

    foreign_org, foreign_owner = cp.onboard_organization(
        organization_name="Synthetic Unrelated Organization",
        owner_display_name="Synthetic Unrelated Owner",
    )
    foreign_project_id = cp.create_project(
        actor=foreign_owner,
        organization_id=foreign_org.organization_id,
        name="Synthetic Unrelated Project",
    ).project_id
    cp.grant(
        actor=foreign_owner, principal_id=foreign_owner.principal_id,
        project_id=foreign_project_id, permissions=["read", "write"],
    )

    first = engine.create_artifact(
        principal=owner, project=project_id, artifact_id="synthetic-source-artifact-v1",
        artifact_type="database_decision", title="Synthetic source artifact",
        content="Synthetic content version one", subject_key="synthetic-source-subject",
    )
    second = engine.supersede_artifact(
        principal=owner, project=project_id, old_id=first.artifact_id,
        content="Synthetic content version two", reason="Fixture lifecycle coverage",
    )

    open_pair = _create_pair(
        engine, owner, project_id, prefix="open-conflict", subject="synthetic-open-conflict"
    )
    resolved_pair = _create_pair(
        engine, owner, project_id, prefix="resolved-conflict", subject="synthetic-resolved-conflict"
    )
    open_conflict = next(
        conflict for conflict in engine.get_current(principal=owner, project=project_id).conflicts
        if conflict.subject_key == "synthetic-open-conflict"
    )
    resolved_conflict = next(
        conflict for conflict in engine.get_current(principal=owner, project=project_id).conflicts
        if conflict.subject_key == "synthetic-resolved-conflict"
    )
    engine.resolve_conflict(
        principal=owner,
        project=project_id,
        conflict_id=resolved_conflict.conflict_id,
        candidate_artifact_ids=[candidate.artifact_id for candidate in resolved_conflict.candidates],
        action="select_winner",
        winner_artifact_id=resolved_pair[0].artifact_id,
        reason="Synthetic fixture resolution",
    )

    foreign = engine.create_artifact(
        principal=foreign_owner, project=foreign_project_id,
        artifact_id="synthetic-foreign-artifact", artifact_type="database_decision",
        title="Synthetic unrelated artifact", content="Must remain outside source scope",
        subject_key="synthetic-foreign-subject",
    )

    return PortabilityFixture(
        control_plane=cp,
        engine=engine,
        artifacts=artifacts,
        organization_id=org.organization_id,
        owner=owner,
        project_id=project_id,
        destination_organization_id=destination_org.organization_id,
        destination_owner=destination_owner,
        destination_project_id=destination_project_id,
        foreign_organization_id=foreign_org.organization_id,
        foreign_owner=foreign_owner,
        foreign_project_id=foreign_project_id,
        identity_map={owner.principal_id: destination_owner.principal_id},
        artifact_ids=(
            first.artifact_id, second.artifact_id,
            open_pair[0].artifact_id, open_pair[1].artifact_id,
            resolved_pair[0].artifact_id, resolved_pair[1].artifact_id,
            foreign.artifact_id,
        ),
        open_conflict_subject="synthetic-open-conflict",
        resolved_conflict_subject="synthetic-resolved-conflict",
        partial_failure_on_write=2,
    )


class InjectedArtifactWriteError(RuntimeError):
    """Deterministic failure used to exercise partial destination writes."""


class FailAfterArtifactWrites:
    """ArtifactStore proxy that fails immediately before a selected write."""

    def __init__(self, delegate: ArtifactStore, *, fail_on_write: int):
        if fail_on_write < 1:
            raise ValueError("fail_on_write must be positive")
        self._delegate = delegate
        self._fail_on_write = fail_on_write
        self.successful_writes = 0

    def __getattr__(self, name):
        return getattr(self._delegate, name)

    def _before_write(self):
        if self.successful_writes + 1 == self._fail_on_write:
            raise InjectedArtifactWriteError(
                f"injected failure before artifact write {self._fail_on_write}"
            )

    def put_new(self, artifact: Artifact) -> None:
        self._before_write()
        self._delegate.put_new(artifact)
        self.successful_writes += 1

    def put_if_match(self, artifact: Artifact, expected_version_token: str) -> None:
        self._before_write()
        self._delegate.put_if_match(artifact, expected_version_token)
        self.successful_writes += 1
