# MAK-0010 Reference assessment | Friday, December 18, 2026
See [updated schedule and writer inventory](SCHEDULE.md) for the revised estimates, completed I3 and independent review gates.

Prepared December 15 for Shivam, owner and Claude. Recommendation for Friday is to settle the six questions below and assign evidence owners. Keep implementation gated until independent review, owner contract acceptance and explicit Reference authorization. No December 31 delivery commitment.

## Evidence and reuse
Talvik Enterprise / MAK4I, active MAK-0010-OD-1 through OD-20 retrieved December 15. Numbers below refer to these records. They supersede conflicting options in the draft. Reference origin/main snapshot 618ae8b, src/mak4i/protocol.py 0.3. Tested at 8bf08c9, whose only additions are docs, helper and tests. The earlier b8dc73d checkout and experimental lab are excluded.

- models/artifact.py and store/{base,local_json,gcs}. Reuse scoped enumeration and version data. Check full lifecycle including withdrawn and superseded, original attribution, release and merge links. Normal create/supersede would allocate or alter history. Whole-install bootstrap restore replaces state and includes secrets.
- identity/{schema,sql_store,control_plane,authz}. Reuse directory, grants and client policy relationships. Project write permission and local shell access cannot establish owner export authority. Exclude credentials, OAuth hashes, sessions, codes, tokens and live authorizations. Never infer identity from a display name.
- resolution/types.py and resolution/records.py. SQL resolution_records.resolution_id is already a global primary key. JSON retains candidate IDs, effects, resulting heads, actor, reason, scope and times. Candidate IDs need joins to immutable version values. Verify all outcomes, including aborted entries, remain traceable after archive. An existing key alone cannot prohibit reuse after deletion.
- identity/admin_events.py exposes a bounded list (default 200). Nullable organization, JSON targets and free text cannot prove project membership. Test >200 entries and mixed targets. changes/feed.py has pending reconciliation, abandoned slots and retention. change_events.event_id is globally unique. Blind replay can collide.
- instance_guard.py excludes a second local server but CLI writers bypass that lock. SQL commits do not cover artifact objects. Inventory API, CLI, recovery, policy, grant and background writers before designing the fence.
- f4ac826 offline lab capture/package/restore and test_native_package.py supply fault patterns only. Stop-the-world locking, existing shells, withheld history and draft schemas do not satisfy OD-2/6/11. Keep MIG-002 deployment filters outside the product.

## Independent work (OD-20)
I1 Done. Baseline inventory and decision trace below. I2 Done. Synthetic source and scenario inputs, with 41 selected checks passing. I3 Done, see SCHEDULE.md. Map each writer to scope and transaction, extend synthetic audit volume and pending-operation traces, record unaffected tenant sentinel counts. I4 Independent review, 1–2 days once revised text appears. Compare every OD to normative text, schema, examples, negative fixtures and conformance checks. Return discrepancies to Claude. No runtime edits.

## Architecture decisions before implementation
Interim Claude snapshot c034704. Correcting the early handoff citation, the feed event appears in §3.11.7 and §6.4. Remove it (11). Replace sequential project fences (6) and §3.1 operator export (12). Reconcile §3.11.6 duplicate rehome with permanent resolution IDs (14). These owner choices are settled.

- A1 Owner and Shivam (7,12,18). How does local CLI prove active owner authority, including suspension/offboarding? Define separate import authority for new organization vs existing parent and a separate audit sink for denied and dry-run attempts. Default deny when authority is unavailable.
- A2 Claude and Reference (2–5,14,19). Specify preserve parent matching and principal mapping. Recommend blocking missing parents and any global resolution collision, even same-instance rehome. Define retry identity separately from duplicate import. Amend MAK-0005 A3.3/A8.1 for restoration. Accept legacy IDs unchanged on restore while enforcing new assignment on fresh writes.
- A3 Governance and owner (8,11). Decide mixed/global and historical authentication field classification, archive access, retention and proof of completeness. Propose immutable scoped archive with original actor/time and reconciliation counts. Block ambiguous disclosure or silent loss. Specify historical feed positions, pruning and client cursor behavior separately from active feed.
- A4 Shivam and Reference (6,15). Choose persistent scope lock ordering for shared project dependencies, stale worker rejection, recovery authority and cutover evidence. Propose distinct snapshot and transfer states. Snapshot release alone never activates destination. Require unchanged source evidence or recapture before transfer. After destination edits keep source disabled until reconciled.
- A5 Owner and Claude (9,10). Specify independent origin proof, authorized accepter and policy precedence. Candidate is a separately authenticated exporter digest bound to source and package. A checksum shipped alongside is insufficient. Define encrypted storage, custody and cleanup evidence without prescribing a vendor.
- A6 Claude and reviewer (13,16,17). Freeze format compatibility table and RFC 8785 input ordering, absent vs null, timestamps and Unicode vectors. Require paired preserve/rehome expected hashes and independent non-knowledge checks. Agree v0.4 conformance gates before tagging.

## Contract-dependent Reference backlog
Engineer-days include unit tests. Each item requires approved contract and implementation permission. Dependencies below are additional. CLI only, interface-independent core, no MCP or public REST changes.

|ID / OD|Depends|Work and exit evidence|Days|
|---|---|---|---|
|B1 / 1,13,17,19|A2,A6|Pin approved v0.4 contract, distinguish package format from exporter release, reject unsupported pairs, test legacy read and fresh IDs|2–3|
|B2 / 3–5,14,16|B1|Plan scope mappings, rederive conflict IDs and slots, retain originals, join participant versions, verify JCS vectors without editing authored data|3–4|
|B3 / 6|A4,B1|Gate all writers, drain and settle pending feed and resolutions, freeze exact project or entire org including shared writes. Test read continuity, retryable operation_pending/scope_fenced, stale recovery and unrelated progress|4–6|
|B4 / 8,11|A3,B1|Classify history and access, immutable audit archive and feed treatment. Optional non-secret registered metadata, CIMD self-map, inert plans and explicit admin activation only. Test omissions, cross-tenant canaries and fail-closed restrictions|4–6|
|B5 / 9,10,13,16|A5,B1|Package reader/writer, integrity and origin policy, encrypted handling and temporary cleanup. Reject invalid signatures, require audited independent approval for unsigned/untrusted where allowed|3–4|
|B6 / 2,7,12,18|A1,B2,B5|Owner export and separate import checks, mandatory read-only preflight for source, destination, dependencies, resources and collisions. Bind plan, recheck before drain and guard creation atomically. Owner sees identity_unavailable, operator detail restricted|3–4|
|B7 / 2–6,11,14,16|B2–B6|Capture and stage new org or new project in authorized parent only. Journal retries, hide partial objects, verify both digests, counts, history, resolutions, governance, access and audit before visibility. Audit failures. No merge or overwrite|4–6|
|B8 / 6,15|B7|Recover across SQL and object failures, transfer single writer. Clean only uncommitted staging, archive committed imports without purge. Log actor, reason, scope, time and outcome, retain later edits|3–5|
|B9 / 1,7,18|B6–B8|Administrative CLI adapter, redacted reports, operator runbook and rehearsal of refusal, retry and rollback|2–3|
|B10 / 11,16,17,19,20|B9|Independent integration and fixes. Cross both scopes × both modes × 0.3→0.4 and 0.4→0.4 on local and GCS test backends with PostgreSQL. Inject interruptions, compare tenant sentinels and run approved protocol and Reference suites|4–6|

## Reproduce from the preparation branch

Use the Reference test environment from the repository root.

```sh
python -B -m pytest -p no:cacheprovider -q tests/test_portability_fixture.py tests/test_change_feed.py tests/test_resolution_crash_recovery.py review/MAK-0010/test_sources.py
```

cases.json contains 11 planning scenarios including a review gate. Coverage checks validate scenario structure and decision references only. No migration, v0.4 runtime, PostgreSQL or GCS integration was exercised. The original 13–21 day offline estimate and draft 24.5 day proposal undercount scoped concurrency, immutable history, dual-version testing and post-commit recovery. See SCHEDULE.md for the breakdown.
