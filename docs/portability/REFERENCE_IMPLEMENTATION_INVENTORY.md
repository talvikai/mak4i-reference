# Native export/import: Reference implementation inventory

Status: implementation inventory only. This document does not define a portable package, import policy, or protocol-facing API. Claude owns the portable specification; align those decisions before adding wire fields or finalizing import behavior.

## Existing capabilities

The bootstrap `backup` command captures a complete installation: it stops the application by default, makes a PostgreSQL custom-format dump, copies the complete artifact volume, includes `.env`, and records counts/checksums. Bootstrap `restore` replaces the target database and artifact volume, then migrates/checks the installation. These commands are for whole-install recovery; they are not safe tenant export/import primitives.

The CLI has organization, project, principal, grant, credential, policy, audit, OAuth and conflict administration commands. It has no organization/project export or import command.

The artifact store supports enumeration by organization and project, and artifact serialization retains version, timestamps, status, lineage, supersession links, tags, subject keys, provenance, resolution IDs and merge sources. PostgreSQL separately stores the control plane, resolution history, admin audit events and change-feed state. Existing store abstractions can be reused, but they do not provide a transaction spanning PostgreSQL and the artifact store.

## Data inventory and design questions

| Data | Current storage | Scope evidence | Questions to resolve before package/import contract |
| --- | --- | --- | --- |
| Organization | `organizations` | organization ID | Organization identity preservation and destination collision behavior |
| Principals and agent IDs | `principals` | organization ID | Identity mapping, principal status and owner-role constraints |
| Projects | `projects` | organization ID and project ID | Project selection; stable IDs; archived state |
| Grants and client policies | `grants`, `client_policies` | principal/project references; policy also has organization ID | Permission mapping and handling of unresolved principals/clients |
| Credentials | `credentials` | principal ID; includes reusable token hash | Never make source credentials usable at destination; decide whether history is represented without secret material |
| OAuth clients | `oauth_clients` | some clients have organization ID; CIMD/DCR may be shared/global | Client registration ownership, redirect URI and destination binding |
| Sign-in codes and browser sessions | `oauth_sign_in_codes`, `oauth_browser_sessions` | principal ID or request JSON | Outstanding transient state must not authorize at destination; inclusion/omission semantics |
| OAuth authorizations, codes and tokens | `oauth_authorizations`, `oauth_codes`, `oauth_tokens` | principal/client/authorization links and resource endpoint | Preserve required audit history while revoking/invalidation and reconciling the destination issuer/resource/client |
| Artifacts | artifact store JSON | explicit organization and project on every artifact | Include every lifecycle state and preserve exact version, lineage, provenance and timestamps |
| Conflict resolutions | `resolution_records` | organization/project columns plus JSON record | Preserve exact resolution history and validate references embedded in JSON |
| Administrative audit | `admin_events` | nullable organization ID plus actor, targets and free-text detail | Mixed/global events and embedded cross-tenant references need an explicit disclosure policy |
| Change feed | `change_feed_heads`, `change_events` | organization/project key plus event/verify JSON | Preserve retained sequence history, cursor/pruning state and safe startup recovery semantics |

The list above is an implementation map, not a decision that each table must be exported. A future package contract must state inclusion, transformation, exclusion, validation and reporting rules for every category.

## Capture and restore risks

- Two backing stores create a consistency boundary. A source can change between database capture and artifact enumeration unless writers are fenced or an equivalent snapshot protocol is implemented.
- Import cannot assume a single transaction across PostgreSQL and local/GCS artifact storage. A staged, journaled, idempotent or compensating strategy must prevent a partially restored tenant from being served.
- `token_hash` and `client_secret_hash` values are not plaintext, but remain usable verifiers. Copying them can preserve authentication. Transient OAuth codes/sessions and endpoint-bound authorization records also require deliberate handling.
- Foreign keys alone do not prove tenant safety. JSON, audit details, provenance, redirect URIs, client IDs and endpoint/resource strings may reference another tenant or deployment.
- Change-feed retention (`pruned_through`) defines cursor behavior. Restored services must not advertise a misleading complete history when the source has pruned events.
- Current local test infrastructure already supports temporary SQLite control planes and local JSON artifact stores, suitable for fully synthetic fixtures and negative tests. The preserved MIG-002 suite supplies security/failure-test patterns, but its WD-specific filters, identifiers and policy are not reusable product rules.

## Next implementation gates

1. Receive and attribute Claude's protocol decisions; align package versioning, scope, identity mapping, history, credentials/OAuth, dry-run, conflict/idempotency, and failure-recovery semantics.
2. Turn this inventory into a complete entity-to-contract matrix, then implement synthetic round-trip and negative tests before the CLI.
3. Validate consistent capture and recoverable restore across the database and artifact backends.
4. Run supported-version compatibility and tenant-isolation tests; peer review and owner approval are required before merge or release.
