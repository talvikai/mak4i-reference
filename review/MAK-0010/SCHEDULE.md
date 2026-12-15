# December 18 architecture review supplement

This revision replaces the schedule and I3 status in the original assessment. All estimates are planning ranges in person-days of human attention, including supervision of AI. A working week has five days. No measured AI productivity data exists for these tasks. No implementation starts before Friday's feedback, independent contract review and explicit owner authorization.

## Effort and elapsed time

|Work|Conventional|Claude + Codex assisted|
|---|---:|---:|
|B1–B9 engineering including unit tests|28–41|19–31|
|B10 integration, security and conformance|4–6|4–6|
|Original comparable scope|32–47|23–37|
|Separate independent human review and testing|3–5|3–5|
|Total including independent human effort|35–52|26–42|

The previous 32–47 was engineering effort. Dividing by three gives an unattainable 11–16 day schedule under the existing dependencies. The earlier 5–7 weeks was elapsed engineering time only. The model assumes three available engineers, one assigned per concurrent lane, and independent reviewer availability. Spare capacity is available for other work. Claude and Codex are tools within the staffed team, not extra full-time engineers. AI-assisted estimates assume generated test scaffolding, mappings and documentation with human inspection, smaller savings for recovery and fencing, and no validation discount. With fewer staff or one shared agent session, re-level the schedule.

|Package|Predecessors after approval|Human|Assisted|Owner of changes|
|---|---|---:|---:|---|
|B1 compatibility|Approval|2–3|1–2|Lead owns shared types, version pins, dependencies and fixture conventions|
|B2 identity and digest|B1|3–4|2–3|A owns pure transformations and golden vectors|
|B3 fencing|B1|4–6|3–5|B owns writer hooks, feed, recovery entry points and concurrency tests|
|B4 governance|B1|4–6|3–4|C owns read-only directory/audit projections and access tests|
|B5 package and trust|B1 plus B2 digest handoff on lane A|3–4|2–3|A owns codec, trust checks and package tests|
|B6 preflight|B2, B5|3–4|2–3|A owns planner and authorization tests|
|B7 staged apply|B2 through B6|4–6|3–5|B owns coordinator, persistence and visibility tests|
|B8 recovery|B7|3–5|2–4|B owns journal transitions, cutover and fault tests|
|B9 administrative CLI|B6–B8|2–3|1–2|C alone edits CLI, reports and runbook|
|B10 validation|B9|4–6|4–6|Lead owns integration suite and evidence|

B5 originally depended only on B1. The previous critical path silently assumed B2 before B5. This schedule explicitly serializes them for one owner and a stable digest interface. After B1 the join waits for max(B2+B5+B6, B3, B4), or 9–12 conventional days and 6–9 assisted. B3 and B4 can each finish before that join. Do not count the same parallel savings twice.

- Conventional path B1 → B2 → B5 → B6 → B7 → B8 → B9 → B10 = 24–35 working days (4.8–7 weeks).
- Assisted path with identical dependencies = 17–28 working days (3.4–5.6 weeks).
- Independent human review adds 1–2 days of architecture and permission review before approval, one day of independent test design alongside B3/B4, and 1–2 days of hands-on acceptance after B10. From approval through acceptance allow 25–37 conventional days or 18–30 assisted days. From review start add the initial 1–2 days plus any wait for contract changes. Architecture review is distinct from Codex's pending 1–2 day draft comparison (I4).
- B10 allows 1–2 days for backend integration and crash reruns, 1–2 for security and tenant isolation, 2 for compatibility, conformance and evidence. Require clean retries, no partial visibility or secret leakage, and both version paths across both modes, scopes and backends. Independent humans should replay adverse cases from raw inputs and sign off on residual risks. Major redesign, environment provisioning, approval delays, holiday closures, deployment and release are excluded.

## Concurrent work without shared edits

After B1, use separate worktrees and test files per lane. Claude can draft governance projections in C while Codex prepares identity vectors and codec in A, with an engineer responsible for B. Require independent human review of both. B alone edits api.py, mcp_server.py, control_plane.py, storage adapters and SQL migrations. C requests changes through B and consumes read interfaces. A consumes the same interfaces without editing shared models. Lead serializes dependency and schema contract changes. At B7, A can prepare black-box failure inputs and C can draft CLI examples against agreed interfaces. Reserve final CLI wiring for B9. Keep shared fixture edits with the lead. Hand off by reviewed commit and rerun cross-lane tests at each join. This is a staffing proposal only.

## I3 completed on the v0.3 baseline

Writer inventory under src/mak4i. Scope below identifies affected data, not an implemented locking policy. SQL operations and artifact mutations have separate completion points.

|Writer or entry point|Affected scope|Persistence boundary and evidence needed|
|---|---|---|
|api.py create_artifact, supersede_artifact, _finish_changes|Project|Feed begin, LocalJSON/GCS put_new or put_if_match, feed commit/abandon. Trace interruptions between each write and include supersession links.|
|api.py resolve_conflict, _reserve, _withdraw, _release, recover_pending_resolutions|Project and global resolution key|resolution/records.py create_pending and update each transact separately from artifact effects. Wait for terminal records and verify reservations and results.|
|mcp_server.py startup and periodic maintenance, api.py reconcile_change_feed|Per project across many tenants|changes/feed.py reconciliation and pruning change slots and retained heads outside request handling. Include stale workers, abandoned slots and startup recovery.|
|identity/control_plane.py onboard, principal lifecycle, organization status, project creation/archive|Organization and project membership|identity/sql_store.py put_organization, put_principal and put_project use separate transactions. Include shared directory changes and new project creation during organization drain.|
|grant, revoke_grant, set/remove_client_policy, set_client_restrictions|Project, principal and shared client restrictions|Grant and policy writes/deletes are separate SQL calls. Test role or policy changes during project precheck. Shared dependency behavior requires A4.|
|issue/revoke_credential and oauth/store.py client, session, code, authorization and token mutations|Principal, organization or global client|Independent SQL operations including rotation, cleanup and revoke_all_active. Exclude authentication material. Test changes to owner authority and registration metadata without freezing other tenants.|
|identity/control_plane.py _audited and record_admin_event, identity/admin_events.py record|Organization, mixed or global|Separate event insertion transaction. Distinguish activity through capture boundary from migration audit itself. Check unbounded counts and embedded targets.|
|cli.py, MCP/API callers, startup schema maintenance and installation restore|Multiple entry points and installation-wide maintenance|CLI can bypass instance_guard.py. Cover service and local writers. Exclude concurrent schema changes and destructive installation recovery from rehearsal assumptions.|

Synthetic SQLite/LocalJSON trace in test_sources.py against 8bf08c9. Inserted 205 audit events and verified all IDs beyond the default 200-row view. A mixed foreign project target survived organization filtering. Foreign audit rows remained unchanged. Pending feed counts went 3 → 1 → 0 across two sibling projects. Settling the later slot left the first project's watermark unchanged until the earlier slot settled. Sibling advanced by one, first project by two. Foreign artifact count stayed one with identical content and feed watermark. Existing crash tests cover pending resolution recovery. These controlled interleavings do not establish concurrent fence correctness.

## Protocol follow-up

At c034704 all three corrections remain open. OD-12 requires owner-only export (§3.1, EX6), OD-6 requires simultaneous organization-wide admission closure and drain including shared writes (§3.14), and OD-11 requires removal of project.imported (§3.11.7, §6.4, EI-O6) with authorized immutable audit by default. Codex posted a request for Claude in the shared project record for a new SHA and check results. Verify text, schemas, examples, criteria and tests together before closing I4.
