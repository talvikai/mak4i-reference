# Native organization/project portability: assessment and estimate

Status: proposed engineering assessment for owner review. Claude owns the portable protocol specification. This assessment does not establish a package schema, import semantics, or an owner-approved architecture.

## Minimum safe portability scope

The first release should support native MAK4I-to-MAK4I organization and project transfers only, with explicit operator-selected scope. It should not claim external-system conversion or selective partial exports.

**Organization export** includes the organization record, all of its projects, principals, agent IDs, relevant grants and client policies, and the selected artifacts and governance history for each project. **Project export** includes that project and its artifacts/history plus the minimum identity and permission dependencies needed to map it into a destination organization. Cross-organization/global records require an explicit include/withhold/report rule; never infer tenancy from a foreign key alone.

Essential integrity requirements:

- Preserve artifact IDs, types, versions, timestamps, status, lineage, supersession links, provenance, tags, subject keys, resolution references and merge lineage. Include active, superseded and withdrawn artifacts.
- Preserve relevant conflict-resolution records and retained change-feed events, sequence heads and pruning state. Report source-pruned history clearly; do not present a partial history as complete.
- Preserve identity relationships through an explicit, reviewed source-to-destination map. Apply no permissions beyond those approved by the destination owner. Reject missing or ambiguous identity mappings.
- Carry no usable credential token hashes, client-secret hashes, sign-in codes, browser sessions, authorization codes, or access/refresh token hashes. Reconcile client registrations and authorizations to the destination issuer, resource and endpoint. Record excluded/reissued security state without making old material usable.
- Verify package integrity independently, validate every relationship and scope before writes, and provide a dry run with a conflict and omission report.
- Reject destination collisions by default; never silently overwrite. Require a recoverable import job, keep the target scope unavailable until post-import validation, and define interrupted-job recovery before enabling the command.
- Produce evidence for captured counts, integrity checks, relationship validation and destination isolation. Preserve original timestamps and provenance rather than rewriting them as importer activity.

This is the smallest scope that supports meaningful native portability without discarding governance history or weakening isolation. It still depends on Claude's protocol contract for package representation and detailed semantics.

## Essential versus advanced capabilities

| Essential for initial safe release | Advanced follow-up |
| --- | --- |
| Org and project scope selection; dependency closure; source-consistent snapshot | Selective artifact filters, incremental/delta transfer and online concurrent-write export |
| Full artifact lifecycle, lineage, provenance, resolution and retained feed history | Transfer to non-MAK4I systems and destination-native semantic conversion |
| Explicit principal/project/permission mapping; destination collision rejection | Automatic identity discovery, many-to-one merge and policy transformation |
| Secret/token invalidation and destination OAuth/client/endpoint reconciliation | Credential continuity or automated federated identity hand-off |
| Digest/integrity checks, schema/version compatibility gate, dry-run | Broad multi-release conversion matrix and backward conversion tooling |
| Tenant leakage validation and withheld-data report | Operator UI, scheduled exports and large-scale parallel streaming |
| Recoverable import, empty-target protection, post-import verification | Rollback after destination writes and bidirectional synchronization |
| Required scoped audit/history preservation with explicit mixed/global event handling | Full instance-wide audit export and compliance-specific retention adapters |

## Existing backup/restore reuse

**Do not reuse the bootstrap backup as the portable export.** Its backup includes a full PostgreSQL dump, the entire artifact volume and `.env`; it has no safe row-level tenant filter. Its restore replaces the destination database and artifacts, so it can overwrite unrelated tenant data. PostgreSQL table selection is not equivalent to row filtering and cannot safely isolate tenant rows here.

Reusable pieces are limited to implementation patterns: custom-format dump validation for private recovery snapshots, checksum generation/verification, manifests and count checks, exact artifact file enumeration, health checks, and recovery backups. A temporary full clone may be useful inside the source security boundary for extraction/rehearsal, but the raw clone, `.env`, credentials and unrelated tenant rows must never enter the portable package or leave that boundary. Filtered payload construction and leakage validation must be separate, auditable steps.

The MIG-002 tools provide test patterns for staged artifacts, independent digest verification, failure injection, leakage diagnostics and credential reconciliation. Their WD-specific filters and identifiers are not product rules.

## Cross-store consistency and recoverable import

**Source capture:** the database and artifact store have no shared transaction. A temporary write freeze is the simplest initial consistency strategy if it is enforceable for every writer and can be verified. The safe sequence is: begin a scoped write fence; drain in-flight writes; reject new writes; verify no pending change-feed events or pending conflict resolutions; capture the control-plane/history snapshot and artifact objects; compare scope/counts/digests; then release the fence. A database transaction alone does not freeze artifact writes. If any write path bypasses the fence, capture must fail closed. A source-wide service stop is an alternative with broader downtime; organization suspension alone must not be assumed to drain already-running operations.

A scoped freeze simplifies snapshot consistency but creates a write outage for the affected organization/project. It does not solve filtering, leakage, package integrity or destination recovery. Start with a documented offline/quiesced operation and measure outage in rehearsals before considering online snapshots or change-feed deltas.

**Destination import:** PostgreSQL rows can be committed transactionally, but artifact objects cannot join that transaction. Before implementation, compare two recoverable patterns:

1. Stage and validate in an isolated destination namespace, then promote with a journal and create-if-absent/generation preconditions. This depends on a promotion mechanism that does not expose partial scope state.
2. Require an empty destination scope, fence it, write artifacts with a durable import journal, insert database rows in one transaction, and on failure either resume idempotently or remove only job-owned writes from the journal. Keep service reads/writes gated until a post-commit audit succeeds.

A recoverable job record/journal must distinguish staged, committed and validated states. A crash after database commit must be detectable and resumable; a crash during artifact writes must not expose a partial tenant. Never implement “best effort” cleanup without recording which exact writes belong to the job. Do not permit an empty-target check to race with destination writes; enforce it under the same fence/lock.

## Effort estimate and dependencies

Estimated **13–21 engineering days** for Reference implementation after the protocol decisions needed to define the package and import contract are available. Days are engineering days, not elapsed calendar time. Protocol-spec authoring and owner review are excluded.

| Capability | Estimate | Dependency and exit condition |
| --- | ---: | --- |
| Contract alignment and full entity/inclusion matrix | 1–2 days | Blocked on Claude's portable package scope, compatibility, history, identity and secret-handling decisions; owner resolves significant open policy questions |
| Enforceable source fence and consistent capture | 2–3 days | Depends on write-path inventory and selected freeze semantics; synthetic test proves in-flight drain, blocked writes, no pending events, and snapshot consistency |
| Scoped extraction and package integrity validation | 2–3 days | Depends on contract matrix; org/project dependency closure, all lifecycle states, integrity digests, malformed/tampered package rejection |
| Dry-run, identity/permission mapping and conflict report | 2–3 days | Depends on mapping/collision semantics; no writes in dry run and no implicit privilege grants |
| Recoverable destination import across DB and artifacts | 3–5 days | Depends on nonempty-target policy, lock/fence, journal and restart semantics; fault tests at every commit/checkpoint |
| CLI, operator guidance and evidence output | 1–2 days | Depends on stable library API and recovery procedures |
| Security, round-trip, negative and compatibility tests | 2–3 days | Runs alongside capabilities; includes tenant isolation, secret invalidation, history, tampering, collisions and failure recovery |
| **Total** | **13–21 days** | Some testing overlaps implementation; range assumes native MAK4I-only, empty target, and offline source capture |

Key estimate drivers: Claude's spec may expand or narrow the included governance/audit records; local vs GCS artifact promotion affects recovery; whether existing suspension can be made into an enforceable fence affects capture work and outage; and required version compatibility breadth. Supporting online capture, nonempty-destination merge, selective exports, or external adapters increases scope beyond this estimate.

## Synthetic preparation added

`tests/helpers/portability.py` now creates source, destination and unrelated organizations; an explicit principal map; a superseded lineage; an open conflict; a resolved conflict with one withdrawn artifact; and a deterministic artifact-store write failure after one successful write. `tests/test_portability_fixture.py` verifies those fixture properties and confirms the injected partial destination write leaves the synthetic source unchanged. It does **not** claim that an importer can recover; importer recovery tests must be added with the implementation.

## Owner questions to consolidate

1. Is an offline write freeze acceptable for the first release, with organization-scoped write downtime, or must initial export be online?
2. What audit-history disclosure policy applies to mixed/global admin events whose details mention multiple tenants?
3. Should the first import require a completely empty destination organization/project scope, or support conflict-aware merge immediately?
4. Should historical credential/OAuth authorization events be preserved as non-authorizing audit records, and what redaction/reporting is acceptable?

Until resolved, these are proposed scope and estimates, not approved decisions. MIG-002 remains paused; no production data or infrastructure is part of this workstream.
