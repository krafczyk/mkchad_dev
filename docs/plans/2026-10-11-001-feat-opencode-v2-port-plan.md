---
title: OpenCode v2 Staged Port - Plan
type: feat
date: 2026-10-11
deepened: 2026-10-11
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: ce-plan-bootstrap
execution: code
branch: mkchad-v1-2
upstream_review_commit: 4617210822bdbb31e5749751afbfb4584ccedac8
---

# OpenCode v2 Staged Port - Plan

## Goal Capsule

- **Objective:** Port the MkChad OpenCode environment to the pinned OpenCode v2 architecture while preserving CE routing, editor interaction, managed lifecycle guarantees, session controls, compaction policy, and standalone database tooling.
- **Authority:** Product Contract governs behavior; Planning Contract governs implementation. Parent and nearest child instructions govern execution, temporary storage, toolchains, threat-model calibration, and verification.
- **Execution profile:** S1-S7 implement and qualify the candidate. S8 implements a fixture-tested adoption and rollback runbook. Actual publication, private-data migration, paid-provider checks, and live activation require their applicable explicit authorization.
- **Baseline:** S0 branch setup already established nine local `mkchad-v1-2` branches and eight parent branch hints. Preserve their recorded starting identities and patched v1 history.
- **Implementation boundary:** Implement and test MkChad functionality only. Treat unchanged pinned OpenCode-native behavior as the inherited baseline; do not add native checks, hardening, upstream bug fixes, or qualification machinery as incidental migration requirements. The **MkChad-Only Implementation Boundary** below governs every unit and supersedes broader readings of earlier qualification notes.
- **Stop conditions:** Stop at a directly conflicting concurrent edit, unavailable required prerequisite, unproven authority or terminality for an affected managed operation, unexplained migration loss, or inability to preserve bounded recovery. Apply parent execution-safety rules to actual unresolved resources; a missing disposable-preparation receipt does not itself create a native product gate. Never substitute live state for a failed isolated fixture.
- **Tail ownership:** The coordinator owns serial child integration, authoritative verification, and exact parent gitlinks. Plan readiness describes document completeness, not implementation progress or deployment permission.

---

## Product Contract

### Summary

Deliver a coherent OpenCode v2 candidate with the existing MkChad user experience and operational guarantees.
Use native v2 behavior where equivalence is demonstrated.
Retain narrow fork capabilities where native behavior does not satisfy the preserved contract.

### Problem Frame

OpenCode v2 changes plugin registration, tool execution, durable prompt admission, session placement, protocol responses, events, CLI packaging, and database migration.
Mechanical API replacement would lose routing authority, confuse admission with completion, misdirect editor actions, weaken scoped controls, and discard effective compaction settings.
The shared default database location also makes unisolated evaluation capable of migrating persistent history before compatibility is established.

### Actors

- A1. **MkChad user:** Uses Neovim, TUI, and web clients to submit work, navigate routed children, inspect sessions, and invoke direct controls.
- A2. **CE coordinator and worker:** Prepare and execute authorized role/instance dispatches with frozen settings and verifiable serving receipts.
- A3. **Managed integration:** MkChad lifecycle, TLS broker, container wrappers, and client adapters maintain one verified endpoint and exact action targets.
- A4. **Database operator:** Independently inspects, transfers, moves, prunes, cleans, migrates, and restores explicitly selected data.
- A5. **Release/adoption operator:** Selects and authorizes exact packages, images, host profiles, private migration inputs, provider checks, and live cutover.

### Requirements

**Managed runtime and compatibility**

- R1. Preserve the existing fork capability set on a coherent, explicitly identified v2 component set; unsupported mixed v1/v2 combinations must fail clearly.
- R2. Managed clients share one MkChad-owned backend with verified process identity, TLS-first transport, supported authentication, and credential-private launch and diagnostics.
- R3. Startup, stop, recovery, and status retain bounded concurrency and failure behavior; status is observational, unrelated processes are never signalled, and restart does not silently resume ambiguous provider or tool work.

**CE routing**

- R4. Preserve `ce_task_prepare` and `ce_task`, frozen role/instance/candidate bindings, effective permissions, selected model/variant behavior, and ordered fallback without reconstructing authority from model-visible data.
- R5. Routing authority follows delivered direct-user intent; queued, rejected, cancelled, synthetic, and child inputs cannot replace active authority or mint a new direct-user origin.
- R6. A routed result and actual-serving receipt become final only after correlated terminal execution; uncertain work blocks fallback and retains recovery evidence.
- R7. Preserve routed prompt references and attachments, child cwd and session-aware scratch, awaited progress, cancellation, and exact cleanup after terminal settlement.
- R8. Native CE installation registers skills, commands, and callable routing tools on v2 while preserving the v1 entrypoint and evidence-scoped converted-bundle claims.

**Editor and client interaction**

- R9. Preserve editor prompt editing, submit, command execution, session selection, context injection, permissions/forms, edit review, completion, and status through the intended managed TUI/session.
- R10. Events and actions cannot cross project, location, client, tab, or session targets; lost event streams recover current state without duplicate prompt submission.
- R11. Inspection, re-sync, context reload, directory change, and guarded project reload remain distinct direct actions with no user prompt, model-visible tool call, or provider request.
- R12. Inspection reports authoritative durable location, project and worktree classification, separate visible-user and completed-assistant counts, activity, pending-interaction categories, and available project directories.
- R13. Directory change preserves session identity/history and both working trees while atomically updating only eligible same-project placement, required registration, and location-derived context; stale expected sources and active or pending work are refused.
- R14. Selected-session context reload fences new work, interrupts and awaits existing work, installs a fresh instruction baseline, and restores admission on every confirmed terminal outcome.
- R15. Guarded project reload derives the exact location from the selected session, refuses active work or pending interactions, preserves persisted history, and leaves unrelated locations and the shared server running.
- R16. Web/TUI controls preserve loaded history, optimistic state, reading position, and selected-session identity; feedback distinguishes refusal, precommit failure, completion, reconciliation failure, and uncertainty without automatic mutation retry. CE child cards retain role labels and running/completed navigation.

**Configuration, data, and distribution**

- R17. Preserve the positive-integer automatic-compaction ceiling with default `180000` and Schumann override `500000`; it only reduces usable native thresholds and preserves disabled-auto, headroom, retained-history, manual, overflow, and continuation semantics.
- R18. The standalone database CLI preserves supported v1 use and provides explicit v2 dispositions for inspection, estimates, transfer, moves, repair-move, pruning, vacuum, and cleanup/recovery without acquiring service-management responsibilities.
- R19. Migration and rollback preserve required history, identity, placement, and referenced state across the complete declared migration input set through retained snapshots and source-derived transformation accounting; failed or unexplained loss blocks adoption.
- R20. Preserve compiled-Bun distribution, direct glibc Linux x64/ARM64 tarballs, the `opencode` executable, embedded web assets, full managed identity, immutable artifact provenance, and refusal of upstream replacement.
- R21. Preserve persistent-container profiles, caller-directory restoration, XDG/npm binds, architecture/Node-major prefix selection, GPU behavior, and reviewed source configuration/plugin selections.
- R22. Qualification requires installed-package and isolated integration evidence, synchronized public documentation, and recoverable adoption instructions; source success does not authorize publication or establish live adoption.

### Flows

| ID | Actors and trigger | Required outcome | Covers |
|---|---|---|---|
| F1 | A1/A3 start or attach managed clients | One authenticated, verified backend; bounded failure and observational status | R1-R3, R20-R21 |
| F2 | A2 prepares and dispatches a worker from delivered input | Frozen authority, correlated execution, truthful receipt, safe fallback and cleanup | R4-R8 |
| F3 | A1 sends editor context or selects a TUI session | Intended client/tab/session receives the acknowledged action; prompt editing is preserved | R9-R10 |
| F4 | A1 repairs or controls a selected session/location | Direct scoped action with authoritative policy, preserved state, and truthful reconciliation | R11-R16 |
| F5 | A1 continues a long session under configured policy | Effective compaction ceiling and native accounting preserve usable capacity and continuation | R17 |
| F6 | A4 inspects, transforms, migrates, or restores selected data | Complete ownership-aware operations and verified retained recovery | R18-R19 |
| F7 | A5 qualifies and later authorizes adoption | Exact compatible artifacts, isolated evidence, and separately authorized recoverable cutover | R1, R20-R22 |

### Acceptance Examples

| ID | Given / when | Then | Covers |
|---|---|---|---|
| AE1 | Two clients start concurrently; backend or broker later dies | One verified backend is shared; selective recovery is bounded and never signals a reused PID or silently resumes work | R2-R3 |
| AE2 | An installed component lacks required capabilities or has an incompatible version family | Attachment/action fails clearly without service replacement, stock-binary fallback, or a misleading compatibility claim | R1, R8, R20 |
| AE3 | A new carrier is queued during an active routing wave, or incompatible carriers are delivered together | Pending capture leaves active authority unchanged; ambiguous delivery refuses preparation; existing dispatches stay frozen | R4-R5 |
| AE4 | A worker backgrounds, cancellation is acknowledged before settlement, or a response/event is lost | No premature success, fallback, receipt, or scratch deletion occurs; exact later terminal reconciliation can retire resources | R6-R7 |
| AE5 | Two projects, same-directory TUIs, or multiple tabs are open | Editor actions reach only their captured target; stale/closed/ambiguous targets fail within a bound; append creates no provider request | R9-R10 |
| AE6 | A client misses events while reading older history and requests re-sync | Exact reads recover current state without page/client restart, duplicate prompts, lost older history, or viewport movement | R10-R11, R16 |
| AE7 | Web/TUI inspect a session in another worktree with pending inbox items | Both report the same location and counts; pending input is separate from visible user messages; no provider work occurs | R11-R12 |
| AE8 | An idle session moves to a valid same-origin checkout, or destination validation/registration fails | Successful registration, placement, and context reset commit together; refusal changes nothing; both worktrees remain intact | R13, R16 |
| AE9 | Instructions change during active execution and context reload is requested | Old work quiesces before reset, admission reopens before confirmed return, and the next turn has a fresh baseline | R14 |
| AE10 | One location is busy, another is idle, or a mutation response is lost | Reload checks only the selected exact location; unrelated work continues; lost-response outcomes are uncertain and not retried | R15-R16 |
| AE11 | The cap exceeds natural model capacity, auto is disabled, or compaction completes near the threshold | Capacity is not enlarged, disabled auto stays disabled, and continuation avoids a repeated-compaction loop | R17 |
| AE12 | Migration/restore is interrupted, blobs are shared, or project export sees global credentials | Recovery remains explicit; surviving references and required history persist; project operations exclude credentials; unexplained loss blocks adoption | R18-R19 |
| AE13 | Packages/images and the runbook pass fixtures but no live authorization exists | Candidate qualification is accurately scoped; no publication, private migration, or live activation is implied | R20-R22 |

### Success Criteria and Scope Boundaries

Checkpoint A establishes an isolated editor/CE development pilot with its reduced capability set named.
Checkpoint B establishes a reproducible qualified candidate with feature parity, database support, architecture-scoped evidence, and tested recovery.
Checkpoint C requires separately authorized, observed adoption on the selected deployment.

This port does not adopt upstream daemon ownership or automatic execution recovery, add autonomous lifecycle/database tools, build a general editor/web extension platform, redesign cross-node WAL ownership, or introduce distributed execution.
`mkchad-commander/` has no implementation unit.
`msk_containers/container_tools/` remains unchanged unless a demonstrated requirement needs a separately scoped child change.
Existing `lazy-lock.json`, unrelated plans/logs, private data, and live MkChad state retain their governing protection.

The behavior of `docs/plans/2026-08-15-001-feat-opencode-project-session-controls-plan.md` is preserved.
Its v1 API and execution architecture are superseded only where this plan defines the v2 implementation.
The current `opencode-db/README.md`, tests, and guide govern its expanded CLI; the superseded NFS runtime-policy design is not revived.

### MkChad-Only Implementation Boundary

This is the user's adopted scope correction: the deliverable is the MkChad port,
not improvement or comprehensive requalification of OpenCode v2 itself.

- **Inherited native baseline:** Reuse the pinned upstream implementation, supported disposition, ordinary validation, and existing tests for native sessions, tools, PTYs, permissions/forms, keymaps, rendering, compaction, and storage. Do not add new tests, runtime checks, validators, or acceptance gates whose subject is unchanged native behavior. A file being inside `opencode/` does not determine ownership; the behavior being changed does.
- **Allowed fork work:** Implement the traced MkChad capabilities: managed lifecycle/TLS and packaging, CE routing/receipts/scratch, editor targeting and context, direct scoped controls, compaction ceiling, database tooling/migration, and their consumers. Narrow native hooks are allowed only where a concrete gap prevents those capabilities; keep ordinary native callers unchanged outside the explicit MkChad operation or metadata.
- **Tests follow our changes:** New or extended tests must identify the traced requirement and the MkChad behavior or integration regression they protect. Existing native tests may run unchanged as regression checks. Do not strengthen native assertions or modify native fixtures merely to make a port qualification harness clean.
- **Independent upstream defects:** Record the evidence and affected MkChad flow, then leave the native fix and its new regression tests outside this changeset. A reproducible upstream bug does not automatically become a port prerequisite. If it genuinely prevents a required MkChad capability and no narrow integration is possible, report that specific requirement as blocked for an explicit scope decision; do not quietly change native policy.
- **Fixture problems:** Prefer existing repository fixtures and small task-local drivers. Repair the minimum needed to observe our functionality, or replace an unsuitable observation with an existing supported tool. Do not build a general fault-injection, terminal-emulation, process-audit, or repeated source-sealing framework as a deliverable or completion gate. A failed fixture is not evidence of a native defect or permission to expand product code.
- **Preserve the safety boundary:** Isolation from live data, credential privacy, owned-resource cleanup, no unrelated signaling, and no blind mutation replay still apply. Confirmed cleanup may use the task's existing captured handles; natural exit of every intentionally persistent native test helper is not an additional product requirement. Preserve failed/unproven attempts honestly and do not reuse them as authority or donors. An incomplete source-copy record is an execution limitation, not a new native validation feature or automatic reason to repeat product diagnostics.
- **Stable acceptance:** Use focused fork tests for edge/failure cases and a representative installed flow for the changed integration. Do not require every focused counterfactual to be repeated through the full installed stack, add a Cartesian fault matrix, or invent new gates after each discovery. Record fixture and independent upstream limitations separately; a demonstrated failure of our required functionality remains unresolved until fixed or explicitly dispositioned.

This boundary narrows implementation and verification scope; it does not silently
drop R1–R22, relax the parent threat model, turn failed checks into passes, or
authorize publication or live adoption. Stable unit IDs and dependency order remain.

---

## Planning Contract

### Product Contract Preservation

The first draft's goal, migration decisions, fork dispositions, S1-S8 grouping, and adoption boundaries are preserved and normalized into R/F/AE traceability.
No intentional user-visible data loss or weaker control behavior is accepted.
Technical resolutions add delivery-generation binding, execution-owned retirement, automatic editor-owned TUI pairing, and an early compatibility matrix.
S8's implementation deliverable is clarified as a fixture-tested runbook; live Checkpoint C remains an operator action.
There is no launch-blocking product question; bounded implementation proofs and external qualification prerequisites have explicit defaults and failure gates below.

### Key Technical Decisions

- KTD1. **Keep one canonical grouped unified plan.** (session-settled: user-directed — chosen over a separate roadmap-plus-plan pair: the user selected updating the original plan in place with S milestones above U units.) The canonical artifact remains `docs/plans/2026-10-11-001-feat-opencode-v2-port-plan.md`.
- KTD2. **Preserve the requested migration branch identities and integrate the pinned v2 source without rewriting v1 history.** The reviewed pin is the default source; a newer source requires deliberate selection and re-review. Keep compiled Bun because the pinned V1 transcript migration has a Bun implementation and maps to a no-op under Node.
- KTD3. **Retain MkChad lifecycle/TLS ownership and use explicit `serve` plus `--server`.** This avoids upstream PID-only stop and managed recovery semantics. Authenticated `/api/info` readiness is separate from the broker's credential-free backend proof. Raw upstream service commands remain a different operating mode.
- KTD4. **Begin with constrained native-subagent wrapping behind the CE interface.** Select a dedicated v2 adapter if installed proof cannot preserve authorization, permissions, identity, cancellation, references, or receipts. Keep the Promise API unless a demonstrated gap requires an Effect adapter or narrow host extension; do not broadly recreate v1 APIs.
- KTD5. **Bind CE authority to delivered input generations.** Pending capture does not advance authority. Accepted delivery advances preparation generation and invalidates unused stale handles; dispatched attempts stay frozen. Incompatible carriers in one generation refuse preparation until fresh unambiguous direct input. Command expansion propagates direct origin once; synthetic/child input cannot mint it. Core must enforce strict CE retry equivalence before native inbox reconciliation, because existing identities bypass prompt hooks. Delivery evidence must precede the next tool invocation rather than depend on asynchronous event arrival.
- KTD6. **Let native execution owners publish cleanup-authoritative settlement.** Correlate parent session, delivered input/generation, frozen role/instance/candidate, child session, and execution/job generation. A completed/cancelled job status is insufficient: the host boundary waits for execution and resource finalizers, then retains exact-generation settlement evidence until acknowledged retirement. Listener unload invalidates handles but neither proves settlement nor transfers dispatch authority. Unknown settlement retains scratch and blocks fallback. Reconciliation only observes and retires resources; it cannot wake or resume work, and cannot depend solely on bounded job history or consumable notifications.
- KTD7. **Automatically pair the editor with the managed TUI it launches.** Pass an opaque launch-correlation value into the owned TUI and wait within a bound for its authenticated registration. Bind each closed-set bridge action to registered client/tab/session identity, validate again at TUI execution, and bound queued-action lifetime. Identity is targeting, not a new authorization principal. Independently launched ambiguous TUIs require an existing explicit selection or an actionable target-required failure.
- KTD8. **Port server-owned scoped controls to v2 domains.** Retain service-level session/exact-location admission, aggregate inspection, replay-consistent directory updates, quiescent instruction reset, and exact-location reload. Directory preflight must not persist destination registration; source and destination location ownership participate before the atomic mutation. Core owns exact-location invalidation and blocker policy; Server maps transport outcomes. Native global reload, queued moves, and chronological instruction refresh are not equivalent by assertion. Mutations use at-most-once client dispatch without automatic retry after loss.
- KTD9. **Implement the compaction ceiling in schema, normalization, and native policy.** Retain default `180000` and Schumann `500000`; normalize `reserved` to `buffer` and `preserve_recent_tokens` to `keep.tokens`. Remove unsupported `prune` rather than retaining a no-op. Never fake model capacity.
- KTD10. **Isolate all execution and keep migration operator-owned.** Require isolated HOME/XDG/cache/temp/service roots and explicit `OPENCODE_DB` before v2 invocation. Inventory every pinned-startup migration input, including the data-root `opencode-next.db` and applicable config/credential sources; record absence or capture each supported input and its sidecars, refusing unsupported inputs before startup. Synthetic credentials and deterministic provider transport are defaults. Complete rollback material belongs to the operator; the database tool never starts or manages OpenCode.
- KTD11. **Preserve the external package contract while adapting internals.** Map the packer to `packages/cli`, `dist/cli-linux-*`, and `@opencode/cli-*` metadata. Managed update refusal covers background, CLI, and TUI paths. Local candidate tarballs are separate from remote immutable publication. Early S2-S4 proof uses a reviewed base SIF with the isolated U3 package in its supported writable bind, or an early disposable candidate image if that base cannot run it; U30 qualifies the finished image matrix.
- KTD12. **Integrate serially and separate code completion from live adoption.** Give each unit one repository owner. Complete and verify each child slice before changing another child; parent gitlinks follow completed child revisions. S8 code completion is a rehearsed runbook, not live authorization.
- KTD13. **Establish compatibility before the early pilot.** S1 uses minimal native-v2 fixture configuration. S7 converts production source configuration. Capability identity is independent of version strings; generated-client changes require affected CE/editor/reload consumers to be requalified.
- KTD14. **Keep implementation and new checks specific to MkChad functionality.** (session-settled: user-directed — focus on our functionality, not additional checks or improvements to OpenCode-native components.) Apply the MkChad-Only Implementation Boundary to every unit. A native hook must close a traced fork gap; unrelated native bug fixes, stronger validation, native-test cleanup changes, and expanded private qualification frameworks are separate work. KTD4 is not open-ended authority to add native prerequisites. Requalify only consumers actually affected by a changed contract.

### Repository and Source Boundary

All listed repositories already have local `mkchad-v1-2` branches from these identities.
OpenCode begins from preserved patched v1 history; v2 integration is U1 work.

| Repository | Previous branch | Starting commit | Owner scope |
|---|---|---|---|
| Workspace root | `mkchad-v1` | `3492c960dc1f3a51254950f7d85f84719c6e6d5e` | Integration, deployment, rehearsal, plan, gitlinks |
| `opencode/` | `mkchad-1.18.35` | `6356184ac960c833dab7880edfac73c2d0c59935` | V2 host, protocol, clients, packages |
| `compound-engineering/` | `gpt6-role-routing` | `e38bcd7c674de8953c47d0f0a60af79f12f4cab4` | Registration, routing, receipts, guidance |
| `mkchad/` | `mkchad-v1` | `66606525dd6b3a26af0a13726988747ffbc06284` | Lifecycle, broker, editor orchestration |
| `opencode.nvim/` | `mkchad-v1` | `37033dc157ac4c05c1e1525fe2fc9e87ae83e2ac` | Lua protocol, events, editor actions |
| `opencode-project-reload/` | `mkchad-v1` | `eab3ae6b70fdb10a110824f7c0bf1d008945e355` | Direct TUI controls |
| `opencode-db/` | `mkchad-v1` | `9b8b3ad85e87c47764fde40c03aa2d2bcc740125` | Standalone database operations |
| `msk_containers/` | `mkchad-v1` | `6fcffc71925143efc3875fea446b325d67c1426e` | Wrappers, images, persistent runtime |
| `config_files/` | `schumann` | `0f8dcb496ef52536b873552335212c2615475ccd` | Schumann source configuration and pins |

`msk_containers/container_tools/` remains at `54599d8852362ce83e061b56beaeb5dc78fe83f3`.
Parent `.gitmodules` hints select child branches; gitlinks select exact commits.
Local branch existence does not establish remote publication.

Upstream review pin `4617210822bdbb31e5749751afbfb4584ccedac8` is dated 2026-10-10 and reports manifest version `2.0.26`.
The reviewed npm latest also reported `2.0.26`; equal version strings do not prove equal source/package provenance.
The v1 behavioral reference is `1.18.35-mkchad.2`.
CE upstream `f794948b1838eb38f1f47e83176b85e2c9cb3873` supplies dual registration, not the custom routing port.

### High-Level Technical Design and Constraints

Managed clients connect through the MkChad TLS broker to one explicit authenticated v2 backend in the persistent container.
The backend owns durable session placement, execution, admission, and scoped controls.
CE consumes a narrow host execution/context boundary.
Neovim consumes a versioned Lua protocol boundary and a targeted TUI action bridge.
Web and the reload plugin consume generated v2 capabilities rather than duplicating control policy.

This topology names responsibility and trust boundaries; it is directional design rather than an implementation wiring specification.

```mermaid
flowchart TB
  Editor[Neovim and owned TUI] --> Broker[MkChad TLS broker]
  Web[Web client] --> Broker
  Manager[MkChad lifecycle owner] --> Broker
  Manager --> Container[Persistent container]
  Container --> Server[Explicit v2 server]
  Broker --> Server
  Server --> Core[Core admission and execution owners]
  Core --> CE[CE prepared dispatch adapter]
  Core --> State[Session projections and execution state]
  Operator[Database operator] --> Copies[Declared input snapshots and offline copies]
  Copies --> Tool[Standalone database tool]
```

CE completion distinguishes observable status from cleanup authority:

```mermaid
stateDiagram-v2
  [*] --> Prepared
  Prepared --> Admitted
  Admitted --> Delivered
  Delivered --> Running
  Running --> ReportedTerminal
  ReportedTerminal --> Settled: execution and resource finalizers finish
  Settled --> Retired: verify correlation and acknowledge exact cleanup
  Running --> Uncertain: response loss or listener unload
  ReportedTerminal --> Uncertain: settlement not proven
  Uncertain --> Settled: observation only, no wake or retry
```

Maintain dependency direction Schema -> Core/Protocol -> Server.
Client may use Schema/Protocol, never Core/Server.
Regenerate client outputs after public Protocol/Server changes; do not hand-edit them.

Work-admission claims must bridge durable side effects into blocker-visible execution ownership.
Session fences conflict with their exact location fence; other worktrees of the same project remain independent.
Interruption and interaction replies needed to drain work remain available.
Confirmed returns require admission restoration; unconfirmed restoration is recovery uncertainty.

Use the `mkchad-v1` environment and the temporary-root/toolchain policies in `AGENTS.md`, including the exception in `opencode-db/AGENTS.md` and native image storage exceptions.
The branch name does not rename the environment or select the separate v2 workspace.
Preserve HPC/NFS/Lustre/GPFS support and accepted WAL/shared-filesystem residuals without importing local-filesystem-only hardening assumptions.

Changed public exports, schemas, tools, commands, and configuration need documentation comments covering responsibility, inputs, outputs, failure, and side effects, plus owning-repository user documentation.
Canonical CE routing assets live in `compound-engineering/scripts/routing/`; synchronize generated consumers.
Installed native support and converted bundles carry different claims.
Directly selected container package changes update `msk_containers/docs/adr/002-package-selections.md`.

### Sequencing and Milestones

The default order is U1-U21, U35, U22-U26, U36-U37, then U27-U34.
U35-U37 preserve stable existing IDs while separating distinct control and database mutation domains.
Dependencies state technical prerequisites, not permission for concurrent child implementation.
Each boundary is verified for its changed MkChad functionality before the next child slice; reuse valid earlier evidence for unchanged native and integration behavior. Final broad verification runs serially.

| Milestone | Units | Dependencies | Completion boundary |
|---|---|---|---|
| S1. Source and isolated baseline | U1-U3 | Recorded S0 baseline | Installed native candidate, minimal v2 config, authenticated explicit server/TUI, plugin smoke, managed refusal |
| S2. Lifecycle and transport | U4-U7 | S1 and reviewed early SIF/candidate package | Shared container-backed TLS backend with identity, auth, selective death/recovery, bounded stop |
| S3. CE routing | U8-U13 | S1-S2 | Installed v1/v2 registration and correlated routed-worker lifecycle |
| S4. Neovim and TUI targeting | U14-U17 | S2-S3 | Real editor/server/TUI flows with exact targeting and stream recovery |
| Checkpoint A | Through U17 | S1-S4 | Disposable editor/CE pilot; controls, final config, DB, and release qualification remain outside its claim |
| S5. Retained fork and controls | U18-U24, U35 | S1-S4 | Compaction, scoped controls, generated clients, web/TUI cards and reconciliation |
| S6. Database and migration | U25-U28, U36-U37 | S1, S5 | Explicit schema/command support plus actual-binary migration and coherent restore |
| S7. Packaging and deployment readiness | U29-U33 | S2-S6 | Native architecture qualification, real pins, source config, isolated deployment integration |
| Checkpoint B | Through U33 plus U34 rehearsal | S1-S8 | Reproducible candidate and tested adoption/rollback runbook; unavailable gates remain unclaimed |
| S8. Adoption runbook | U34 | S7 | Fixture-tested operator procedure and acceptance/rollback gates |
| Checkpoint C | External operator action | Checkpoint B and applicable authorization | Observed selected deployment with retained recovery path |

### Material Risks and Evidence

These are version-specific source findings and retained operating limits, not completed runtime demonstrations.
Parent audit policy governs priority and completion.

| Alias | Violated contract / reachable impact | Likelihood and confidence | Disposition and required proof |
|---|---|---|---|
| G1 | Native PID-only stop can signal an unrelated reused PID; R2-R3 | Credible stale-state scenario; high source confidence | P0 blocker for adopting native ownership; retain KTD3 and prove bypass exclusion in U6/U7 |
| G2 | Admission/background/interrupt acknowledgments can be mistaken for terminal completion, duplicating work or deleting active scratch; R6-R7 | Expected under a mechanical port; high source confidence | P1 port blocker; U8/U11/U12 prove correlated settlement |
| G3 | Global events and directory-based action targeting can cross projects/clients; R9-R10 | Expected without adapters; bridge feasibility needs installed proof | P1 port blocker; U14-U17 prove exact targeting and reconnect |
| G4 | Unisolated startup can migrate persistent history at the shared DB default; R19 | Ordinary reachable startup; high source confidence | High-impact isolation gate; U2 rejects leakage and U28 rehearses actual migration/restore |
| G5 | Upstream normalization omits the fork ceiling; R17 | Expected with unchanged source config; high confidence | Required parity gate; U18/U31 prove effective policy |
| G6 | Native global reload and queued move differ from scoped atomic controls; R13-R15 | Source-confirmed semantic mismatch | Required parity gate; U19-U24 prove preserved behavior |
| G7 | WAL/shared-filesystem and cross-node limitations remain; R18-R19 | Existing documented residual | Retain supported operator/storage boundary; U27/U34 document it without claiming a fix |
| G8 | Undeclared auxiliary migration inputs or warning-free omissions can yield mixed provenance or unexplained history loss; R19 | Pinned migrator imports `opencode-next.db` and can omit records without warnings; high source confidence | P1 adoption blocker until U28 reconciles an independent source inventory and complete input set; U34 preserves that evidence for restore |

Native wrapping failure selects the dedicated adapter under KTD4; it does not authorize dropping requirements.
Missing architecture hosts, container runtimes, pinned validators, immutable release assets, or provider authorization are unavailable evidence.
Final qualification cannot count them as passed or fabricate future URLs/digests.
Private-data transformation acceptance is deferred to the operator after authorized evidence; no intentional loss is preapproved.

---

## Implementation Units

### Unit Index

Key files are navigation anchors; unit bodies define ownership, path provenance, scope, and acceptance.

| ID | Title | Key files | Dependencies |
|---|---|---|---|
| U1 | Integrate pinned v2 and compatibility baseline | `opencode/package.json`, `opencode/docs/mkchad/v2-port.md` | S0 baseline |
| U2 | Establish isolated deterministic execution | `opencode/script/mkchad/fixture.ts` | U1 |
| U3 | Adapt managed local packaging | `opencode/packages/cli/script/package-mkchad-release.ts` | U2 |
| U4 | Port managed launch and readiness | `mkchad/lua/configs/opencode.lua` | U3 |
| U5 | Preserve broker proof and credential transport | `mkchad/java/MkChadTlsProxy.java` | U4 |
| U6 | Qualify bounded lifecycle recovery | `mkchad/lua/mkchad/opencode/lifecycle.lua` | U5 |
| U7 | Port container server wrappers | `msk_containers/nvim/bin/mkchad-opencode-server` | U6 |
| U8 | Prove native execution and narrow host seams | `opencode/packages/core/src/tool/plugin/subagent.ts` | U3, U7 |
| U9 | Add isolated dual CE registration | `compound-engineering/.opencode/plugins/compound-engineering.js` | U8 |
| U10 | Bind routing to delivered authority | `compound-engineering/.opencode/plugins/ce-routing-adapter-v2.js` | U9 |
| U11 | Correlate execution, fallback, and receipts | `compound-engineering/.opencode/plugins/ce-routing-adapter-v2.js` | U10 |
| U12 | Bind scratch and retirement to execution | `compound-engineering/.opencode/plugins/ce-routing-host.py` | U11 |
| U13 | Synchronize routing guidance and distribution | `compound-engineering/scripts/routing/execution-routing.md` | U12 |
| U14 | Add bounded exact TUI target bridge | `opencode/packages/protocol/src/groups/mkchad-editor.ts` | U8, U13 |
| U15 | Port Lua protocol and event recovery | `opencode.nvim/lua/opencode/server/init.lua` | U14 |
| U16 | Restore editor features through exact targets | `opencode.nvim/lua/opencode/api/prompt.lua` | U15 |
| U17 | Pair managed editor/TUI and qualify pilot | `mkchad/lua/configs/opencode.lua` | U16, U7 |
| U18 | Restore compaction ceiling and accounting | `opencode/packages/core/src/session/compaction.ts` | U17 |
| U19 | Establish v2 control admission and inspection | `opencode/packages/core/src/session/mkchad-admission.ts` | U18 |
| U20 | Implement atomic same-project directory control | `opencode/packages/core/src/session/mkchad-directory.ts` | U19 |
| U21 | Implement quiescent context reload | `opencode/packages/core/src/session/mkchad-context-reload.ts` | U20 |
| U35 | Implement guarded exact-location reload | `opencode/packages/core/src/mkchad-location-reload.ts` | U19-U21 |
| U22 | Restore client controls, re-sync, and child cards | `opencode/packages/client/src/solid/data.ts`, `opencode/packages/app/src/session/mkchad-controls.tsx` | U21, U35, U11 |
| U23 | Port direct TUI control plugin | `opencode-project-reload/src/reload.ts`, `opencode-project-reload/src/tui.ts` | U22 |
| U24 | Requalify MkChad direct controls | `mkchad/lua/mkchad/opencode/contracts.lua` | U23 |
| U25 | Detect schemas and port inspection/estimates | `opencode-db/src/opencode_db/inspect.py` | U24 |
| U26 | Port ownership-aware export and import | `opencode-db/src/opencode_db/transfer.py` | U25 |
| U36 | Port project move and repair-move | `opencode-db/src/opencode_db/move.py`, `opencode-db/src/opencode_db/move_repair.py` | U25 |
| U37 | Port pruning and post-commit vacuum recovery | `opencode-db/src/opencode_db/prune.py` | U25-U26 |
| U27 | Preserve copy-first cleanup and recovery | `opencode-db/src/opencode_db/cleanup.py` | U26, U36-U37 |
| U28 | Rehearse actual-binary migration and restore | `deploy/opencode_v2_rehearsal.py` | U27, U3 |
| U29 | Qualify native release packages | `opencode/packages/cli/script/package-mkchad-release.ts` | U28, U22 |
| U30 | Qualify images and persistent profiles | `msk_containers/nvim/x86/nvim_container_x86.dockerfile` | U29, U7 |
| U31 | Convert Schumann source configuration and pins | `config_files/.config/opencode/opencode.jsonc` | U30, U13, U23 |
| U32 | Finalize MkChad component admission | `mkchad/lua/mkchad/opencode/contracts.lua` | U31, U24 |
| U33 | Integrate deployer and candidate evidence | `deploy/mkchad_deploy.py`, `tests/run_deployment_tests.sh` | U32, U28 |
| U34 | Author and fixture-test adoption/rollback runbook | `docs/deployment/opencode-v2-adoption.md` | U33 |

**S1. Establish the v2 source and isolated build baseline**

### U1. Integrate pinned v2 and establish compatibility provenance

- **Goal:** Establish the preserved-history v2 source baseline and its testable component boundary.
- **Trace:** R1, R8, R20, R22; F1, F7; AE2, AE13; KTD2, KTD11-KTD13.
- **Owner / Dependencies:** `opencode/`; recorded S0 baseline.
- **Files:** Current-v1 `opencode/package.json`, `opencode/AGENTS.md`; target-v2 `opencode/packages/cli/package.json`, `opencode/packages/core/package.json`, `opencode/packages/client/package.json`; new `opencode/docs/mkchad/v2-port.md`, `opencode/packages/cli/test/mkchad-provenance.test.ts`.
- **Approach / Patterns:** Integrate the frozen pin without resetting patched history. Resolve toward v2 architecture, then track retained capabilities at their new owners. Capture package scripts, generated-client commands, toolchain and distribution identities; define coherent v1/v2 and explicitly unsupported mixed sets.
- **Test Scenarios:** 1. Selected source/package identities agree -> provenance is explicit, not inferred from `2.0.26`. 2. Missing capability or mixed client/server family -> bounded compatibility refusal. 3. Preserved v1 references -> each fork disposition has an owning later unit.
- **Verification:** Package-local provenance checks and affected typechecks; reconcile release notes and the disposition table below before integration is accepted.

### U2. Establish isolated deterministic execution

- **Goal:** Make every candidate invocation reproducible and unable to initialize protected live state.
- **Trace:** R1-R3, R19, R22; F1, F6-F7; AE1, AE12-AE13; KTD3, KTD10, KTD13.
- **Owner / Dependencies:** `opencode/`; U1.
- **Files:** New `opencode/script/mkchad/fixture.ts`, `opencode/packages/cli/test/mkchad-fixture.test.ts`, `opencode/packages/cli/test/fixtures/mkchad-v2/opencode.json`; existing target-v2 auth/service-status tests are read-only regression references unless our integration changes their public contract.
- **Approach / Patterns:** Isolate HOME, every XDG root, temp paths, package caches, service state, and explicit `OPENCODE_DB` before executable initialization. Reuse existing fixture/process tools for minimal native-v2 config, synthetic credentials, deterministic provider transport, owned-resource tracking, and bounded teardown. Do not redesign native service/PTY fixtures or require a new process-audit framework.
- **Test Scenarios:** 1. Missing isolation field or inherited live default -> refusal before startup. 2. Start failure, timeout, or interrupted teardown -> only owned resources are handled and partial evidence survives. 3. Explicit server/TUI fixture -> authenticated info succeeds without native service-registry use.
- **Verification:** Fixture tests plus installed executable smoke; prove isolation independently of release channel and record no runtime parity claim beyond exercised paths.

### U3. Adapt managed local packaging and update refusal

- **Goal:** Produce one installed native candidate retaining the direct tarball and managed-binary contract.
- **Trace:** R1, R20, R22; F1, F7; AE2, AE13; KTD2, KTD11.
- **Owner / Dependencies:** `opencode/`; U2.
- **Files:** Migrate current-v1 `opencode/packages/opencode/script/package-mkchad-release.ts` and `opencode/packages/opencode/test/script/package-mkchad-release.test.ts` to new `opencode/packages/cli/script/package-mkchad-release.ts`, `opencode/packages/cli/test/package-mkchad-release.test.ts`; target-v2 `opencode/packages/cli/script/build.ts`, `opencode/packages/cli/src/services/updater.ts`, `opencode/packages/cli/src/commands/handlers/upgrade.ts`; new `opencode/packages/cli/test/mkchad-update-refusal.test.ts`.
- **Approach / Patterns:** Adapt inner CLI manifests/build outputs while retaining outer asset names and `opencode`. Preserve embedded web archive, full managed version, and refusal before background/CLI/TUI replacement. Reassess managed-suffix plugin admission using installed loader evidence.
- **Test Scenarios:** 1. Valid selected tarball -> isolated npm install starts server/TUI and loads a small plugin. 2. Wrong inner name/version/architecture or missing web asset -> packaging fails. 3. Every update surface -> no upstream replacement or stock shadowing.
- **Verification:** Packer/refusal tests, owning-package checks, and one native installed candidate through U2; the second architecture remains U29 qualification.

**S2. Adapt managed lifecycle and transport**

### U4. Port managed launch and authenticated readiness

- **Goal:** Launch and attach v2 through a narrow lifecycle protocol adapter.
- **Trace:** R1-R3, R21; F1; AE1-AE2; KTD3, KTD13.
- **Owner / Dependencies:** `mkchad/`; U3.
- **Files:** Current-v1 `mkchad/lua/configs/opencode.lua`, `mkchad/lua/mkchad/opencode/contracts.lua`, `mkchad/lua/mkchad/opencode/command.lua`, `mkchad/tests/opencode_server_config_spec.lua`, `mkchad/tests/opencode_command_adapter_spec.lua`; new `mkchad/lua/mkchad/opencode/protocol.lua`, `mkchad/tests/opencode_v2_readiness_spec.lua`.
- **Approach / Patterns:** Centralize launch/version/health interpretation. Managed TUI uses the selected binary, directory, and explicit `--server`; readiness uses authenticated `/api/info`, not v1 `healthy: true`. Preserve fixed v2 username `opencode` and explicit password-name mapping.
- **Test Scenarios:** 1. Starting/failed/stopping/unauthorized/timeout info -> distinct bounded outcomes. 2. Incompatible configured username or binary -> actionable refusal, no replacement. 3. Two attachments -> same selected endpoint with no daemon/private-server fallback.
- **Verification:** Lua adapter/config specs and U2 installed authenticated startup/attach smoke.

### U5. Preserve broker proof, TLS, and credential transport

- **Goal:** Adapt backend proof without conflating an unauthenticated probe with application readiness.
- **Trace:** R2-R3; F1; AE1-AE2; KTD3.
- **Owner / Dependencies:** `mkchad/`; U4.
- **Files:** Current-v1 `mkchad/java/MkChadTlsProxy.java`, `mkchad/lua/configs/opencode.lua`, `mkchad/tests/opencode_broker_response_spec.lua`, `mkchad/tests/opencode_auth_disclosure_spec.lua`, `mkchad/tests/MkChadTlsProxyTupleTest.java`, `mkchad/tests/tls_proxy_integration.py`.
- **Approach / Patterns:** Update the fixed credential-free probe while preserving exact process/connection proof and CA verification. Keep application auth separate; secrets remain outside argv/logs. Preserve TLS default and the explicitly trusted-host HTTP profile.
- **Test Scenarios:** 1. Proven backend returns 401 -> proof may succeed, authenticated readiness does not. 2. Wrong tuple/process/certificate or rejected password -> no trusted attachment. 3. Generated/configured passwords and diagnostics -> synthetic secret never appears in argv, logs, or failure text.
- **Verification:** Broker response/disclosure specs, Java tuple/control suites, isolated TLS integration.

### U6. Qualify bounded lifecycle and selective recovery

- **Goal:** Preserve lifecycle authority across v2 process topology and failures.
- **Trace:** R2-R3, R21; F1; AE1; KTD3, KTD10.
- **Owner / Dependencies:** `mkchad/`; U5.
- **Files:** Current-v1 `mkchad/lua/mkchad/opencode/lifecycle.lua`, `mkchad/lua/configs/opencode.lua`, `mkchad/tests/opencode_lifecycle_spec.lua`, `mkchad/tests/opencode_startup_race_spec.lua`, `mkchad/tests/opencode_partial_stop_spec.lua`, `mkchad/tests/opencode_state_validation_spec.lua`, `mkchad/tests/opencode_executable_identity_spec.lua`; new `mkchad/tests/opencode_v2_process_tree_spec.lua`.
- **Approach / Patterns:** Preserve host-scoped locks, interlocks, observational status, identity checks, broker-only restart, and exact cleanup. Characterize PTYs/background jobs and encode the supported stop boundary without broad signalling. Exclude native service replacement and automatic recovery.
- **Test Scenarios:** 1. Concurrent start, occupied port, stale/future state, PID reuse -> bounded correct refusal/recovery without unrelated signalling. 2. Backend-only/broker-only death and partial stop -> selective ownership-preserving outcome. 3. Interrupted provider/tool work then restart -> no hidden replay; status creates no service.
- **Verification:** Lifecycle/race/state/identity subsystem plus isolated selective-death process integration.

### U7. Port container server wrappers

- **Goal:** Keep explicit managed v2 launch inside the established persistent profile.
- **Trace:** R2-R3, R20-R21; F1; AE1-AE2; KTD3, KTD11-KTD12.
- **Owner / Dependencies:** `msk_containers/`; U6.
- **Files:** Current-v1 `msk_containers/nvim/bin/mkchad-opencode-server`, `msk_containers/nvim/bin/mkchad-opencode-server-image`, `msk_containers/nvim/bin/mkchad-persistent-launcher.sh`, `msk_containers/tests/opencode_server_wrapper_test.sh`, `msk_containers/tests/opencode_server_runtime_test.sh`, `msk_containers/docs/host-installation.md`.
- **Approach / Patterns:** Preserve wrapper/profile ownership and caller cwd while forwarding the selected explicit serve configuration. Use a reviewed base SIF and U3's isolated candidate installation through the existing writable package bind; if incompatible, construct an early disposable candidate image. Record exact package/image identities. Adapt obsolete test-root and unauthenticated-fixture assumptions; do not expand helper ownership.
- **Test Scenarios:** 1. Wrapper launch -> selected image/binary and explicit backend, no native registry. 2. Cwd/XDG/npm binds and profile reuse -> preserved identities. 3. Unsupported root, missing image, auth failure -> bounded failure, no live fallback.
- **Verification:** Wrapper tests plus opt-in real-runtime proof on one native architecture, including authenticated TLS attachment and persistence after launcher exit. Missing early image/runtime blocks S2 completion and U8's managed integration proof; U30 owns the finished image and complete architecture matrix, not a substitute for this gate.

**S3. Port Compound Engineering routing**

### U8. Prove native execution and implement narrow host seams

- **Goal:** Establish an installed host boundary satisfying CE before modifying CE consumers.
- **Trace:** R4-R7; F2; AE3-AE4; KTD4-KTD6.
- **Owner / Dependencies:** `opencode/`; U3, U7.
- **Files:** Target-v2 `opencode/packages/core/src/tool/plugin/subagent.ts`, `opencode/packages/plugin/src/promise/adapter.ts`, `opencode/packages/core/src/session/environment.ts`, `opencode/packages/core/src/session/subagent-job.ts`, `opencode/packages/core/src/session/session.ts`, `opencode/packages/core/src/session/inbox.ts`, `opencode/packages/core/src/job.ts`; new `opencode/packages/plugin/src/promise/mkchad.ts`, `opencode/packages/core/src/plugin/mkchad.ts`, `opencode/packages/core/test/plugin/mkchad-routing.test.ts`; target-v2 `opencode/packages/core/test/tool-subagent.test.ts`, `opencode/packages/core/test/subagent-lifetime.test.ts`.
- **Approach / Patterns:** Capture the underlying executor without recursive interception. Own strict CE retry validation before native reconciliation and trusted delivery evidence before the next tool invocation; prompt hooks and delayed events are insufficient. Publish exact-generation retirement evidence only after native execution/resource finalizers settle, retaining it across listener unload until acknowledged cleanup. Add session-aware environment access preserving inherited values. U9-U12's v2 adapter and installed tests are the fallback implementation boundary if native wrapping fails any preserved requirement.
- **Test Scenarios:** 1. CE-exercised default/explicit selectors, permission/depth translation and file/directory/agent references -> preserve CE's effective request using native behavior. 2. Conflicting CE same-ID retries before/after promotion and batched steers -> CE validation before native reconciliation and correctly ordered delivery authority. 3. Hold resource finalizers after visible cancelled/completed status, unload the plugin or evict native job history -> no premature CE receipt/fallback/scratch cleanup; later exact observation retires resources without wake or provider work. Do not introduce general native permission, executor, or resource-lifetime assurance tests.
- **Verification:** Focused MkChad host-seam tests, existing affected plugin/subagent/environment/progress/wait checks, and one representative installed CE flow through managed TLS; record the selected mechanism before U9. Focused edge cases need not all be repeated installed.

### U9. Add isolated dual CE registration

- **Goal:** Load native CE on v2 while protecting its v1 entrypoint.
- **Trace:** R4, R8; F2; AE2; KTD4, KTD13.
- **Owner / Dependencies:** `compound-engineering/`; U8.
- **Files:** Current-v1 `compound-engineering/.opencode/plugins/compound-engineering.js`, `compound-engineering/.opencode/plugins/ce-routing-adapter.js`, `compound-engineering/.opencode/package.json`, `compound-engineering/package.json`, `compound-engineering/bun.lock`, `compound-engineering/tests/opencode-plugin-commands.test.ts`; new `compound-engineering/.opencode/plugins/ce-routing-adapter-v2.js`, `compound-engineering/tests/opencode-v2-registration.test.ts`.
- **Approach / Patterns:** Adopt relevant dual `server()`/`setup()` registration from the pinned CE upstream change. Keep v1/v2 imports and implementations isolated so eager legacy imports cannot break v2. Register skills, commands, `ce_task_prepare`, and `ce_task` through native domains.
- **Test Scenarios:** 1. Root-package and `.opencode` installation resolution on v1 and v2 -> declared dependencies load only the supported branch. 2. Code mode enabled -> direct callable CE tool names remain available. 3. Missing U8 capability -> clear refusal without partial authority registration.
- **Verification:** Registration/command tests and installed v1/v2 loader smoke; retain native-install learning cited in the Appendix.

### U10. Bind routing to delivered input authority

- **Goal:** Make preparation generation reflect accepted direct-user delivery rather than latest capture.
- **Trace:** R4-R5; F2; AE3; KTD5.
- **Owner / Dependencies:** `compound-engineering/`; U9.
- **Files:** New U9 adapter `compound-engineering/.opencode/plugins/ce-routing-adapter-v2.js`; current-v1 `compound-engineering/.opencode/plugins/ce-routing-host.py`, `compound-engineering/tests/skills/opencode-routing-adapter.test.ts`; new `compound-engineering/tests/opencode-v2-intent.test.ts`.
- **Approach / Patterns:** Track capture, admission, delivery generation, frozen dispatches, and unused handles separately. Compare exact retry identity/payload across admission and promotion; unknown/conflicting reuse fails closed. Propagate command direct origin once and forbid authority from synthetic/child/model-visible carriers.
- **Test Scenarios:** 1. Queued carrier during active wave -> active authority unchanged; delivery invalidates unused stale handles only. 2. Multi-steer incompatible delivery -> preparation refused until fresh unambiguous input. 3. Cancelled/rejected input, command expansion, response-loss retry, conflicting promoted retry -> no forged authority or duplicate expansion.
- **Verification:** Adapter/intent tests against U8 installed delivery seam, including first-admission-wins behavior of the pinned host.

### U11. Correlate execution, ordered fallback, and serving receipts

- **Goal:** Finalize routed output only from the frozen attempt's settled child execution.
- **Trace:** R4, R6-R7; F2; AE3-AE4; KTD4-KTD6.
- **Owner / Dependencies:** `compound-engineering/`; U10.
- **Files:** New U9 adapter `compound-engineering/.opencode/plugins/ce-routing-adapter-v2.js`; current-v1 `compound-engineering/.opencode/plugins/ce-routing-host.py`, `compound-engineering/tests/opencode-native-routing-integration.test.ts`; new `compound-engineering/tests/opencode-v2-execution.test.ts`.
- **Approach / Patterns:** Bind attempt correlation through parent/input/generation/candidate/child/execution identity. Translate catalog filtering, `{action,resource,effect}` permissions, recursion, general-agent defaults, and native `subagent`/`agent`/`sessionID` arguments. Use awaited progress and completed assistant model evidence, not requested selectors or worker text.
- **Test Scenarios:** 1. Ordered candidate failure -> fallback only after confirmed failed/absent execution. 2. Duplicate/in-flight claim, child/role/session substitution, forged or earlier serving evidence -> refusal. 3. Provider completion before tool settlement, background return, lost response/event -> no premature final receipt; actual model/variant binds only to accepted output.
- **Verification:** Execution/native-routing suites with deterministic installed host/provider, cancellation, and managed transport; real-provider receipts remain opt-in.

### U12. Bind scratch and retirement to execution lifetime

- **Goal:** Preserve child environment and safe cleanup after plugin authority disappears.
- **Trace:** R6-R7; F2; AE4; KTD6, KTD10.
- **Owner / Dependencies:** `compound-engineering/`; U11.
- **Files:** Current-v1 `compound-engineering/.opencode/plugins/ce-routing-host.py`; new U9 adapter `compound-engineering/.opencode/plugins/ce-routing-adapter-v2.js`; new `compound-engineering/tests/opencode-v2-retirement.test.ts`.
- **Approach / Patterns:** Consume U8's session-aware environment and retirement mechanism. Scope subscriptions/subprocesses to plugin lifetime; invalidate handles on reload, location reload, deletion, and restart. Transfer only exact cleanup/reconciliation ownership, never dispatch authority.
- **Test Scenarios:** 1. Moved session and concurrent children -> correct cwd, inherited env, isolated private roots. 2. Unload/cancellation with unknown settlement -> scratch retained and fallback blocked. 3. Later correlated terminal fact -> exact cleanup once; restart never recreates lost handles or executes provider work.
- **Verification:** Retirement/environment tests plus installed reload/deletion/restart scenarios; resource evidence survives interruption without private content in committed outputs.

### U13. Synchronize routing guidance, conversion, and distribution claims

- **Goal:** Ship canonical guidance and metadata matching the proven v1/v2 surfaces.
- **Trace:** R4-R8, R22; F2, F7; AE2-AE4; KTD4-KTD6, KTD13.
- **Owner / Dependencies:** `compound-engineering/`; U12.
- **Files:** Current-v1 `compound-engineering/scripts/routing/execution-routing.md`, `compound-engineering/scripts/routing/protocol-schema.json`, `compound-engineering/scripts/routing/sync-assets.ts`, `compound-engineering/src/converters/claude-to-opencode.ts`, `compound-engineering/package.json`, `compound-engineering/.opencode/package.json`, `compound-engineering/bun.lock`, `compound-engineering/component.json`, `compound-engineering/scripts/release/validate.ts`, `compound-engineering/tests/release-metadata.test.ts`, `compound-engineering/tests/converter.test.ts`, `compound-engineering/tests/opencode-writer.test.ts`, `compound-engineering/tests/real-plugin-conversion.test.ts`; new `compound-engineering/docs/integrations/opencode-v2.md`.
- **Approach / Patterns:** Synchronize generated routing assets, dependency locks, and component baseline metadata. Adapt converter hooks/imports/permission names only where v2 support is claimed; converted skills must not claim the native adapter exists. Preserve unrelated resolver targets and install content.
- **Test Scenarios:** 1. Generated consumers and reinstall -> parity outside checkout, unrelated user assets survive. 2. Converted tree -> correct v2 mappings and truthful native-adapter absence. 3. Installed v1/v2 entrypoints -> load the CE tools and preserve previously qualified routing contracts; unsupported combinations refuse. Reuse U9–U12 evidence unless this unit changes that behavior.
- **Verification:** Existing CE mechanical gates, affected CE integration/resolver checks, and separate behavioral evaluation for meaningful skill prose changes; no new native-host qualification program for guidance or metadata changes.

**S4. Restore Neovim and targeted TUI interaction**

### U14. Add a bounded exact TUI target bridge

- **Goal:** Support editor actions against one acknowledged client/tab/session over v2 transport.
- **Trace:** R9-R10; F3; AE5; KTD7.
- **Owner / Dependencies:** `opencode/`; U8, U13.
- **Files:** New `opencode/packages/schema/src/mkchad-editor.ts`, `opencode/packages/protocol/src/groups/mkchad-editor.ts`, `opencode/packages/server/src/handlers/mkchad-editor.ts`, `opencode/packages/tui/src/mkchad-editor.ts`, `opencode/packages/server/test/mkchad-editor.test.ts`, `opencode/packages/tui/test/mkchad-editor.test.ts`.
- **Approach / Patterns:** First use a supported extension seam; use the listed narrow modules only for the remaining gap. Match opaque launch correlation to authenticated client registration; wait within a bound before actions are enabled. Validate captured client/tab/session again at action execution and expire queued actions. Support a closed append/submit/command/selection set without broadcast or recreating v1 HTTP. Generate client contracts. Optional editor placement metadata may fence our actions at native admission; omission preserves ordinary native behavior. Commands delegate to the existing native keymap and acknowledge dispatch, not completion or a newly guaranteed choice of native handler. Native form/keymap priority and persistent-PTY behavior are not U14 implementation targets.
- **Test Scenarios:** 1. Two projects/same-directory clients/multiple tabs, reversed registration order -> only the launch-correlated target acts. 2. Target closes before registration, switches/reuses tabs after server acceptance, moves, or loses acknowledgment -> bounded stale/uncertain outcome with no blind resend. 3. Append vs submit -> prompt editing vs explicit submission remain distinct; delayed actions expire rather than affecting a later target.
- **Verification:** Focused bridge schema/handler/production-TUI tests for the three scenarios above; existing affected package checks; generated-client consistency; one bounded installed smoke over the managed endpoint with competing clients/Projects, exact pairing, editable append, one explicit submit, a native command and selection. Use focused tests for stale/ambiguous/expired targets and response-loss behavior; do not require an installed permutation matrix, native form-cancellation proof after arbitrary refreshes, or a custom terminal projector/fault-proxy framework. U15–U17 own actual editor event/reply/pairing integration; U14 does not requalify native permissions/forms themselves.

### U15. Port Lua protocol and scoped event recovery

- **Goal:** Centralize v2 HTTP/SSE shapes and recover state after stream loss.
- **Trace:** R1, R9-R10; F1, F3; AE2, AE5-AE6; KTD7, KTD13.
- **Owner / Dependencies:** `opencode.nvim/`; U14.
- **Files:** Current-v1 `opencode.nvim/lua/opencode/server/init.lua`, `opencode.nvim/lua/opencode/events/init.lua`, `opencode.nvim/lua/opencode/health.lua`, `opencode.nvim/tests/compatibility_spec.lua`, `opencode.nvim/tests/curl_security_spec.lua`, `opencode.nvim/tests/sse_connect_spec.lua`, `opencode.nvim/tests/curl_tls_spec.lua`; new `opencode.nvim/lua/opencode/server/protocol.lua`, `opencode.nvim/tests/v2_events_spec.lua`.
- **Approach / Patterns:** Map info, locations, agents, sessions, permissions/forms, and `data` event payloads through one versioned adapter. Filter canonical location/session identity and use exact reads after reconnect; live SSE is not replay proof. Preserve explicit endpoint, CA, and credential transport.
- **Test Scenarios:** 1. Foreign-location or malformed event -> ignored/refused without cross-project state. 2. Lost stream and missed updates -> current state re-read without prompt resubmission. 3. Auth/TLS failure vs unavailable endpoint -> distinct actionable outcome.
- **Verification:** Existing compatibility/curl/SSE/TLS specs plus focused tests of our v2 adapter/filter/reconnect behavior, Lua formatting/typechecks, and a representative two-client/two-project installed reconnect flow. Reuse U14 targeting and U4–U6 transport/lifecycle evidence; do not retest native event infrastructure independently.

### U16. Restore editor features through exact targets

- **Goal:** Preserve the Lua user API and editor features on the v2 action boundary.
- **Trace:** R9-R10; F3; AE5-AE6; KTD7.
- **Owner / Dependencies:** `opencode.nvim/`; U15.
- **Files:** Current-v1 `opencode.nvim/lua/opencode.lua`, `opencode.nvim/lua/opencode/api/prompt.lua`, `opencode.nvim/lua/opencode/api/command.lua`, `opencode.nvim/lua/opencode/events/permissions/init.lua`, `opencode.nvim/README.md`; new `opencode.nvim/tests/v2_editor_spec.lua`.
- **Approach / Patterns:** Preserve captured buffer/window/selection context before UI opens. Restore picker, append/submit, commands, permissions/forms, edit review, reload/status events, and completion through U15/U14. Keep normal prompt editing and distinguish direct controls from prompt commands.
- **Test Scenarios:** 1. Context injection and picker selection -> intended tab/session updates. 2. Permission/form reply, edit accept/reject, completion -> v2 state maps correctly without cross-target effects. 3. No/ambiguous/stale client -> target-required failure, never successful no-op or immediate substitute prompt.
- **Verification:** Focused editor specs, affected existing compatibility checks, and real Neovim/TUI smoke of our context/actions/replies; document affected public API failure behavior. Native form/permission rendering and keymap semantics remain the inherited baseline, not a new conformance suite.

### U17. Pair managed editor/TUI and qualify Checkpoint A

- **Goal:** Preserve managed launch UX with automatic target pairing and a truthful early-pilot boundary.
- **Trace:** R1-R3, R9-R10, R22; F1-F3; AE1-AE2, AE5-AE6; KTD7, KTD12-KTD13.
- **Owner / Dependencies:** `mkchad/`; U16, U7.
- **Files:** Current-v1 `mkchad/lua/configs/opencode.lua`, `mkchad/lua/mkchad/opencode/command.lua`, `mkchad/tests/opencode_command_adapter_spec.lua`, `mkchad/tests/opencode_server_config_spec.lua`; new `mkchad/tests/opencode_v2_pairing_spec.lua`, `mkchad/docs/opencode-v2.md`.
- **Approach / Patterns:** Associate the launched managed TUI with its opaque registration and keep pairing lifetime distinct from backend lifetime. Capture client/tab/session for each action. Document minimal native-v2 fixture config and compatibility matrix; exclude unfinished S5-S7 capabilities from pilot claims.
- **Test Scenarios:** 1. Launch, close, relaunch -> fresh target identity, stale registration rejected. 2. External ambiguous TUI -> actionable explicit-target requirement. 3. Integrated editor + CE fixture -> same verified TLS backend; incompatible components refuse before action.
- **Verification:** Pairing/config specs and installed Checkpoint A smoke across lifecycle, CE, editor, and real TUI.

**S5. Restore retained fork behavior and client controls**

### U18. Restore compaction ceiling and native accounting

- **Goal:** Preserve effective compaction policy in v2 without enlarging model capacity.
- **Trace:** R17; F5; AE11; KTD9.
- **Owner / Dependencies:** `opencode/`; U17.
- **Files:** Target-v2 `opencode/packages/schema/src/config.ts`, `opencode/packages/schema/src/config/compaction.ts`, `opencode/packages/core/src/config/normalize.ts`, `opencode/packages/core/src/session/compaction.ts`, `opencode/packages/core/test/config/compaction.test.ts`, `opencode/packages/core/test/session-compaction.test.ts`, `opencode/packages/core/test/session-native-compaction.test.ts`; new `opencode/packages/core/test/mkchad-compaction.test.ts`.
- **Approach / Patterns:** Add positive-integer `max_tokens` to schema/normalization/native usable threshold and generated consumers. Preserve default `180000`, override `500000`, separate `buffer`/`keep.tokens`, and unsupported-`prune` diagnostics. Document accounting differences. Limit new validation and tests to the fork ceiling/configuration and its interaction with the existing threshold; do not add native compaction, provider-accounting, or continuation policy checks unrelated to that change.
- **Test Scenarios:** 1. Defaults, 500K, other positive values, invalid values and old/new conflicts -> correct effective policy/refusal. 2. Lower natural/unknown limits or disabled auto -> cap never expands capacity or enables compaction. 3. Headroom, retention, measured/estimated/native-provider accounting, manual/overflow continuation -> preserved behavior without immediate compaction loop.
- **Verification:** Config/compaction/transport suites, generated-client checks and deterministic continuation fixture.

### U19. Establish v2 control admission and aggregate inspection

- **Goal:** Make scoped control policy authoritative below routes and expose coherent read-only inspection.
- **Trace:** R11-R15; F4; AE7-AE10; KTD8.
- **Owner / Dependencies:** `opencode/`; U18.
- **Files:** New `opencode/packages/core/src/session/mkchad-admission.ts`, `opencode/packages/core/src/session/mkchad-inspect.ts`, `opencode/packages/schema/src/mkchad-controls.ts`, `opencode/packages/core/test/mkchad-admission.test.ts`, `opencode/packages/core/test/mkchad-inspect.test.ts`; target-v2 `opencode/packages/core/src/session/inbox.ts`, `opencode/packages/core/src/session/execution.ts`, `opencode/packages/core/src/session/session.ts`.
- **Approach / Patterns:** Port the current admission design to v2 ownership transitions, not just handlers. Cover enqueue/delivery/resume/subagent/shell/continuation/move/deletion only as needed to honor an active MkChad control fence; ordinary native admission outside that fence remains unchanged. Exact-location leases conflict with located sessions and inbound placement changes, not whole projects. Keep the admission primitive independent of execution services to avoid a dependency cycle. Aggregate safe counts/classification without loading transcript or interaction bodies.
- **Test Scenarios:** 1. Work/control race or overlapping controls -> typed refusal before side effects; other location proceeds. 2. Pending/steered inputs, jobs, permissions/forms -> correct blockers and observed activity. 3. Projected users/completed assistants plus pending inbox -> separate counts with no double counting/provider work.
- **Verification:** Admission/inspection concurrency tests using explicit latches, affected session execution/prompt suites, and no-provider sentinel.

### U20. Implement atomic same-project directory control

- **Goal:** Change selected placement and context without touching worktrees or treating a queued move as completion.
- **Trace:** R11, R13, R16; F4; AE8, AE10; KTD8.
- **Owner / Dependencies:** `opencode/`; U19.
- **Files:** New `opencode/packages/core/src/session/mkchad-directory.ts`, `opencode/packages/core/test/mkchad-directory.test.ts`; target-v2 `opencode/packages/core/src/session/move.ts`, `opencode/packages/core/src/session/projector.ts`, `opencode/packages/protocol/src/groups/session.ts`; new `opencode/packages/server/src/handlers/mkchad-controls.ts`, `opencode/packages/server/test/mkchad-controls.test.ts`.
- **Approach / Patterns:** Under a session lease, check expected source and same-directory no-op before blocker/destination validation. Discover and validate destinations without persistence; native `Project.resolve` is not a read-only preflight. Acquire compatible source/destination location ownership, then atomically persist required registration, placement, and context reset through replay-consistent events. Return confirmed disposition and updated session.
- **Test Scenarios:** 1. Valid registered/independent worktree -> same identity/history and untouched dirty source/destination. 2. Missing/non-Git/origin-less/mismatched destination, failure after discovery, or registration/projector failure -> no partial registration or placement. 3. Inbound move racing destination reload, stale source, delayed request, or response loss after commit -> one ordered outcome without mutation retry; replay reproduces registration and baseline state.
- **Verification:** Core transaction/replay and authenticated handler tests; regenerate client outputs and verify no provider work.

### U21. Implement quiescent selected-session context reload

- **Goal:** Guarantee a fresh next-turn baseline without disposing the session's location.
- **Trace:** R11, R14, R16; F4; AE9-AE10; KTD6, KTD8.
- **Owner / Dependencies:** `opencode/`; U20.
- **Files:** New `opencode/packages/core/src/session/mkchad-context-reload.ts`, `opencode/packages/core/test/mkchad-context-reload.test.ts`; target-v2 `opencode/packages/core/src/session/instruction-state.ts`, `opencode/packages/core/src/session/execution.ts`, `opencode/packages/protocol/src/groups/session.ts`; U20's `opencode/packages/server/src/handlers/mkchad-controls.ts` and `opencode/packages/server/test/mkchad-controls.test.ts`.
- **Approach / Patterns:** Use U19 admission and U8 settlement rather than visible cancelled status. Fence new session work, await execution/jobs/interaction finalizers, reset only its instruction baseline, and restore admission. Carry the current-v1 session-control characterization into the v2 domain and generated outcomes.
- **Test Scenarios:** 1. Idle/active instruction edit -> fresh next-turn baseline with unchanged identity/history/location. 2. Delayed finalizer or quiescence/reset failure -> no early baseline claim; restored admission or explicit recovery uncertainty. 3. Concurrent move/control or lost response -> one disposition, no automatic retry and no provider request created by the control.
- **Verification:** Context/admission and authenticated handler tests, deterministic next-turn instruction proof, generated-client checks and no-provider sentinel.

### U35. Implement guarded exact-location reload

- **Goal:** Rebuild only the selected session's exact location after authoritative blocker checks.
- **Trace:** R11, R15-R16; F4; AE10; KTD3, KTD8.
- **Owner / Dependencies:** `opencode/`; U19-U21.
- **Files:** New `opencode/packages/core/src/mkchad-location-reload.ts`, `opencode/packages/core/test/mkchad-location-reload.test.ts`, `opencode/packages/server/src/handlers/mkchad-location-reload.ts`, `opencode/packages/server/test/mkchad-location-reload.test.ts`; target-v2 `opencode/packages/protocol/src/groups/location.ts`, `opencode/packages/core/test/config/reload.test.ts`; current-v1 characterization `opencode/packages/opencode/test/project/project-control.test.ts`.
- **Approach / Patterns:** Core derives the durable selected location, fences resident sessions and inbound moves, refuses blockers, invalidates only that location, and confirms replacement readiness before restoring admission. Server translates typed outcomes. Keep upstream all-location reload separately named and avoid project-wide fencing across worktrees.
- **Test Scenarios:** 1. Busy/retrying/pending-interaction or stale target -> refusal before disposal. 2. Reload idle target while another same-project worktree runs -> only target rebuilt and history preserved. 3. Replacement bootstrap, admission restoration, interruption or response failure -> explicit failed/uncertain state; racing context reload/inbound move is serialized without reviving work.
- **Verification:** Focused MkChad exact-location reload and authenticated handler suites, generated clients, existing affected native global-reload regressions unchanged, and no-provider sentinel. Do not strengthen or redesign native global reload.

### U22. Restore web/TUI reconciliation, controls, and CE child cards

- **Goal:** Present retained capabilities through native client state without losing navigation or timeline ownership.
- **Trace:** R11-R16; F2, F4; AE4, AE6-AE10; KTD6, KTD8.
- **Owner / Dependencies:** `opencode/`; U21, U35, U11.
- **Files:** Target-v2 `opencode/packages/client/src/solid/data.ts`, `opencode/packages/client/src/solid/connection.ts`, `opencode/packages/client/test/solid-refresh.test.ts`, `opencode/packages/client/test/solid-data.test.ts`, `opencode/packages/client/test/solid-inbox-race.test.ts`, `opencode/packages/app/src/session/header/`, `opencode/packages/app/src/session/timeline/`, `opencode/packages/tui/src/routes/session/index.tsx`; current-v1 behavior references `opencode/packages/app/src/context/server-session.ts` and its test; proposed new gap locations `opencode/packages/app/src/session/mkchad-controls.tsx`, `opencode/packages/app/src/session/timeline/mkchad-child-card.tsx`, `opencode/packages/tui/src/mkchad-reconcile.ts`, `opencode/packages/app/e2e/user-story/mkchad-controls.spec.ts`, `opencode/packages/tui/test/mkchad-reconcile.test.ts`.
- **Approach / Patterns:** Use v2 Client's shared data/connection owner for session/message synchronization, invalidation and optimistic state; do not add parallel App/TUI caches. Adapt the proposed gap filenames to existing native rendering seams. Web re-sync stays in status controls; forced reads cannot collapse into weaker fills. TUI exposes narrow host reconciliation, not arbitrary cache mutation. Render `ce_task` role labels/cards, not only native subagents.
- **Test Scenarios:** 1. Missed events, reading older history, optimistic input, failed refresh -> preserved timeline/viewport and trailing forced repair. 2. Move outside list scope -> selected ID hydrated/pinned; committed mutation with failed refresh is reconciliation failure. 3. Running/failed/cancelled/completed/migrated CE cards -> truthful labels and navigable child.
- **Verification:** Focused MkChad control/re-sync/card tests, existing affected Client/TUI checks, changed browser/TUI flows, locale parity and generated consumers. Use an existing timeline benchmark only if our change affects its hot path; do not add a new native timeline, rendering, or performance gate.

### U23. Port the direct TUI control plugin

- **Goal:** Keep the reload package a direct adapter over the new authoritative capabilities.
- **Trace:** R1, R11-R16; F4; AE2, AE7-AE10; KTD8, KTD13.
- **Owner / Dependencies:** `opencode-project-reload/`; U22.
- **Files:** Current-v1 `opencode-project-reload/src/reload.ts`, `opencode-project-reload/src/tui.ts`, `opencode-project-reload/src/version.ts`, `opencode-project-reload/package.json`, `opencode-project-reload/opencode-component.json`, `opencode-project-reload/test/adapter.test.ts`, `opencode-project-reload/test/lifecycle.test.ts`, `opencode-project-reload/test/tui-plugin.test.ts`, `opencode-project-reload/test/package.test.ts`, `opencode-project-reload/test/compat.ts`.
- **Approach / Patterns:** Port imports, keymaps/direct registration, generated client calls, host reconciliation, built artifact, and tested package identity. Retain distinct inspect/re-sync/context/directory/project actions; remove obsolete client-side blocker/disposal policy. Preserve package name unless separately justified.
- **Test Scenarios:** 1. Direct palette/slash/keymap action -> no prompt/provider request. 2. Stock/incompatible host -> clear capability refusal. 3. Cancellation, server uncertainty, confirmed mutation/local repair failure -> correct bounded feedback and no retry.
- **Verification:** Plugin unit, typecheck, build, artifact/package and adapted compatibility gates against installed managed v2 and graceful stock refusal.

### U24. Requalify MkChad direct controls and capability reporting

- **Goal:** Keep host command contracts and diagnostics aligned with completed v2 controls.
- **Trace:** R1, R11-R16, R22; F4, F7; AE2, AE7-AE10; KTD8, KTD13.
- **Owner / Dependencies:** `mkchad/`; U23.
- **Files:** Current-v1 `mkchad/lua/mkchad/opencode/contracts.lua`, `mkchad/lua/mkchad/opencode/command.lua`, `mkchad/lua/configs/opencode.lua`, `mkchad/tests/opencode_contracts_spec.lua`, `mkchad/tests/opencode_reload_spec.lua`, `mkchad/tests/opencode_command_adapter_spec.lua`; new `mkchad/tests/opencode_v2_controls_spec.lua`.
- **Approach / Patterns:** Consume capability identity separately from version, preserve direct lifecycle/control command distinctions, and target durable selected session/location. Requalify pairing and CE/editor/reload consumers after generated interfaces change.
- **Test Scenarios:** 1. Selected session differs from editor cwd -> correct durable target. 2. Missing/stale capability -> refusal before action, no prompt replacement. 3. Model-free controls and uncertain mutation -> truthful diagnostics and no replay.
- **Verification:** Contracts/reload/command specs and installed cross-client control smoke through TLS; complete S5 fork dispositions with evidence.

**S6. Port database tooling and rehearse migration**

### U25. Detect schemas and port inspection and estimates

- **Goal:** Recognize actual v1/transitional/v2 layouts without misclassification or omitted state.
- **Trace:** R18-R19; F6; AE7, AE12; KTD10.
- **Owner / Dependencies:** `opencode-db/`; U24.
- **Files:** Current-v1 `opencode-db/src/opencode_db/inspect.py`, `opencode-db/src/opencode_db/move_schema.py`, `opencode-db/src/opencode_db/target.py`, `opencode-db/src/opencode_db/prune.py`, `opencode-db/src/opencode_db/transfer.py`, `opencode-db/src/opencode_db/cli.py`, `opencode-db/tests/test_inspect.py`, `opencode-db/tests/test_target.py`, `opencode-db/tests/sqlite_fixtures.py`; new `opencode-db/src/opencode_db/schema.py`, `opencode-db/tests/test_v2_schema.py`.
- **Approach / Patterns:** Establish shared schema-family/ownership and read-only estimate primitives before mutations, removing inspection's dependency on mutation-specific internals where needed. Inventory SQL and non-FK references: parent/fork boundaries and instruction hashes in current state, baselines and retained events. Distinguish migrated projection baseline, reserved sequence watermark, and optional persisted event tail; legacy rows do not override v2 identity. Preserve metadata privacy and complete logical estimates.
- **Test Scenarios:** 1. V1/transitional/migrated-with-legacy rows -> correct family and visible/pending counts without duplication. 2. Unknown schema/event version, mixed layout, linked table/trigger or missing non-FK dependency -> explicit refusal. 3. Selected transcript and complete estimates -> documented privacy, including blobs referenced only by retained history.
- **Verification:** Inspection/target/schema fixtures, standard-library subsystem tests and current README/API updates.

### U26. Port ownership-aware export and import

- **Goal:** Transfer complete selected-session dependencies without exporting unrelated or global credential state.
- **Trace:** R18-R19; F6; AE12; KTD10.
- **Owner / Dependencies:** `opencode-db/`; U25.
- **Files:** Current-v1 `opencode-db/src/opencode_db/transfer.py`, `opencode-db/src/opencode_db/cli.py`, `opencode-db/tests/test_transfer.py`, `opencode-db/tests/test_cli.py`; U25's `opencode-db/src/opencode_db/schema.py`.
- **Approach / Patterns:** Define archive closure over SQL and supported non-FK references, including parent/fork boundaries and instruction blobs needed by current or retained history. Preserve ID/parent and idempotent import semantics. Refuse missing dependencies and identical blob keys with differing payloads before mutation. Preserve migrated projection baseline/watermark and supported event-tail coherence.
- **Test Scenarios:** 1. Repeated import and shared instruction references -> idempotent complete history, with unrelated projects and synthetic credential sentinels untouched. 2. History-only blob, cross-boundary parent/fork, absent blob or conflicting key -> complete supported closure or atomic refusal. 3. Post-import deterministic event tail -> stable baseline and each event projected once under the supported persistence mode.
- **Verification:** Transfer and CLI suites on both families, archive privacy assertions, schema/reference validation and documented supported/refused boundaries.

### U36. Port structured project move and repair-move

- **Goal:** Preserve location-metadata correction without modifying either checkout or unrelated history.
- **Trace:** R18-R19; F6; AE8, AE12; KTD10.
- **Owner / Dependencies:** `opencode-db/`; U25.
- **Files:** Current-v1 `opencode-db/src/opencode_db/move.py`, `opencode-db/src/opencode_db/move_repair.py`, `opencode-db/src/opencode_db/move_schema.py`, `opencode-db/src/opencode_db/cli.py`, `opencode-db/tests/test_move.py`, `opencode-db/tests/test_move_repair.py`, `opencode-db/tests/test_move_cli.py`, `opencode-db/tests/test_move_repair_cli.py`.
- **Approach / Patterns:** Reuse captured-state and Git-evidence models through the shared schema description. Preserve previews, confirmation, operation bounds, freshness checks and structured-only rewrites. Account for migrated baseline plus supported later events without rewriting historical prompt text or claiming nonexistent event replay.
- **Test Scenarios:** 1. Dirty copied sibling checkouts -> only intended durable location metadata changes; all checkout bytes survive. 2. Invalid/ambiguous mapping or changed source after preview -> refusal before mutation. 3. Interrupted transaction, repair, and subsequent supported event tail -> coherent placement and history, no unrelated project changes.
- **Verification:** Move/repair and public CLI suites on v1/v2 fixtures, rollback and non-FK-reference validation.

### U37. Port pruning and post-commit vacuum recovery

- **Goal:** Delete only selected session-owned state and retain truthful recovery after committed deletion.
- **Trace:** R18-R19; F6; AE12; KTD10.
- **Owner / Dependencies:** `opencode-db/`; U25-U26.
- **Files:** Current-v1 `opencode-db/src/opencode_db/prune.py`, `opencode-db/src/opencode_db/cli.py`, `opencode-db/tests/test_prune.py`, `opencode-db/tests/test_cli.py`; U25's `opencode-db/src/opencode_db/schema.py`.
- **Approach / Patterns:** Reuse shared ownership/estimate primitives for count/time/size selection, preserving preview/confirmation/bounds. Determine survivor references across supported current and historical holders before blob deletion. Keep global credentials outside selection. Preserve committed-delete versus failed-vacuum distinctions and existing vacuum-only retry behavior.
- **Test Scenarios:** 1. Zero selection, selector boundaries and unknown ownership/event version -> no unintended deletion. 2. Blobs shared across projects or referenced only by survivor history -> retained usable content; unrelated credentials unchanged. 3. Vacuum fails after commit -> report deletion as committed and retry only vacuum, never repeat selection/deletion.
- **Verification:** Prune/CLI suites on both families, shared-reference tests and interruption/post-commit recovery evidence.

### U27. Preserve copy-first cleanup and interruption recovery

- **Goal:** Extend cleanup recognition without weakening complete source-set capture or explicit recovery.
- **Trace:** R18-R19; F6; AE12; KTD10.
- **Owner / Dependencies:** `opencode-db/`; U26, U36-U37.
- **Files:** Current-v1 `opencode-db/src/opencode_db/cleanup.py`, `opencode-db/src/opencode_db/artifacts.py`, `opencode-db/src/opencode_db/install.py`, `opencode-db/src/opencode_db/model.py`, `opencode-db/tests/test_cleanup.py`, `opencode-db/tests/test_install.py`, `opencode-db/docs/protocol.md`.
- **Approach / Patterns:** Preserve main/sidecar manifests, private snapshots, copy-only normal SQLite recovery, checkpoint/backup validation, report classifications, intent logs, and exact recovery/pruning. Quiescence remains operator-owned; no process inspection or OpenCode startup.
- **Test Scenarios:** 1. WAL commits absent from main, sidecar appearance/disappearance/change -> complete source accounting or refusal/uncertainty. 2. Busy/incomplete/error checkpoint or validation failure -> no false complete candidate. 3. Interruption between file moves -> resume/rollback accepts only recorded exact states; incomplete restore is explicit, never main-only success.
- **Verification:** Cleanup/install/recovery suites on recognized v1/v2 copies; standard-library full gate and installed CLI smoke.

### U28. Rehearse actual-binary migration and coherent v1 restore

- **Goal:** Demonstrate visible migration behavior and rollback using exact compiled artifacts.
- **Trace:** R19, R22; F6-F7; AE12-AE13; KTD2, KTD10, KTD12.
- **Owner / Dependencies:** Workspace root; U27, U3.
- **Files:** New `deploy/opencode_v2_rehearsal.py`, `tests/test_opencode_v2_rehearsal.py`, `tests/fixtures/opencode_v2_migration.json`, `docs/deployment/opencode-v2-migration.md`.
- **Approach / Patterns:** Keep the rehearsal driver fixture-only and outside the database CLI. Bind capture to every declared migration input, including auxiliary `opencode-next.db` presence/absence and per-database sidecars; refuse unsupported inputs before invocation. Generate a source-derived inventory independent of migration warnings, then reconcile visible outputs through explicit one-to-many/many-to-one mappings and explained omissions. Named transformation rules specify preservation conditions; `transformed` is not approval and unmatched required elements block adoption. Restore the complete retained v1 input/config set; preserve divergent v2 history separately.
- **Test Scenarios:** 1. Absent/compatible/incompatible auxiliary DB, overlapping IDs with differing content, and sidecar change -> declared provenance or refusal, never unexplained source precedence. 2. Warning-free omitted subtask/compaction rows, malformed entries, synthetic splitting, revert clearing, attachment placeholders and permission changes -> independently reconciled ledger with no implicit loss acceptance. 3. Interrupted migration/restore -> exact retained recovery or explicit incomplete state; after restart/transfer/move, baseline history/instructions stay stable and a deterministic post-migration event tail projects once under the recorded persistence mode.
- **Verification:** Actual compiled-Bun migration/restore plus driver tests compare the declared source inventory, projection baseline, watermark and supported event tail. Old event-row removal is accounted for; log completeness, warnings, row counts, backup or integrity success alone cannot prove preservation. Historical completeness before capture remains unproven.

**S7. Integrate packages, containers, configuration, and deployment**

### U29. Qualify native release packages and installed capabilities

- **Goal:** Complete the x64/ARM64 package contract against the finished host.
- **Trace:** R1, R20, R22; F7; AE2, AE13; KTD11-KTD13.
- **Owner / Dependencies:** `opencode/`; U28, U22.
- **Files:** U3 packer and tests `opencode/packages/cli/script/package-mkchad-release.ts`, `opencode/packages/cli/test/package-mkchad-release.test.ts`; target-v2 `opencode/packages/cli/script/build.ts`; current-v1 `opencode/.github/workflows/mkchad-release.yml`; new `opencode/packages/cli/test/mkchad-package-smoke.test.ts`, `opencode/docs/mkchad/v2-release.md`.
- **Approach / Patterns:** Qualify actual native tarballs, embedded web/PTY helper execution, version/capability identity and all update-refusal surfaces. Map the workflow's working directory, packer and inner artifact layout to U3 outputs, and update source branch admission for `mkchad-v1-2`. Preserve rehearsal non-publication and immutable-release verification; remote protection/tag/publication remain separate actions. Record exact source/package identities and checksums.
- **Test Scenarios:** 1. Native x64/ARM64 installed candidate -> expected executable/client/web/capabilities. 2. Writable prefix with old/stock binary -> selected identity cannot be silently shadowed. 3. Wrong digest/architecture or absent native host -> failed/unavailable gate, never inferred qualification.
- **Verification:** Serial native build/install smoke, final affected package checks and managed-refusal tests; remove abandoned packaging attempts.

### U30. Qualify images and persistent runtime profiles

- **Goal:** Integrate exact candidate packages into the supported container architecture/profile matrix.
- **Trace:** R2-R3, R20-R21; F1, F7; AE1-AE2, AE13; KTD3, KTD11.
- **Owner / Dependencies:** `msk_containers/`; U29, U7.
- **Files:** Current-v1 `msk_containers/nvim/x86/nvim_container_x86.dockerfile`, `msk_containers/nvim/aarch64/nvim_container_aarch64.dockerfile`, `msk_containers/nvim/component-manifest.json`, `msk_containers/nvim/bin/nvim_library.sh`, `msk_containers/tests/opencode_server_runtime_test.sh`, `msk_containers/tests/nvim_shell_wrapper_test.sh`, `msk_containers/tests/nvim_container_tooling_test.sh`, `msk_containers/docs/adr/002-package-selections.md`.
- **Approach / Patterns:** Build test images from exact locally identified candidates; final release pins use only available immutable assets. Preserve profile reuse, directory restoration, XDG/npm binds, architecture/Node-major prefixes and GPU behavior. Qualify native libraries/PTY helpers on each claimed architecture.
- **Test Scenarios:** 1. Shared persistent profile and caller cwd -> unchanged behavior across server/editor/shell. 2. Prefix/architecture/Node-major mismatch or old binary -> explicit refusal. 3. Candidate SIF, TLS backend and helper execution -> real runtime evidence; absent image/runtime remains unavailable.
- **Verification:** Wrapper/install/prefix/tooling tests, serial native image/runtime qualification, ADR selection parity and exact image digests.

### U31. Convert Schumann source configuration and reviewed plugin pins

- **Goal:** Preserve effective production-source policy under native v2 configuration.
- **Trace:** R1, R8, R17, R20-R21; F2, F5, F7; AE2, AE11, AE13; KTD9, KTD13.
- **Owner / Dependencies:** `config_files/`; U30, U13, U23.
- **Files:** Current-v1 `config_files/.config/opencode/opencode.jsonc`, `config_files/docs/opencode-routing.md`; new `config_files/tests/opencode_v2_config.test.ts`, `config_files/docs/opencode-v2.md`.
- **Approach / Patterns:** Convert source only, preserving 500K ceiling, 20K headroom, 8K retention, intended agent variants and depth 2. Review provider options, permissions, CLI/TUI config placement, CE/reload/auxiliary pins and `opencode-codex-usage` compatibility. Unsupported auxiliary behavior needs an approved replacement/disposition. Keep application independent of release deployment.
- **Test Scenarios:** 1. Loaded normalized fixture -> expected effective values, not merely accepted JSON. 2. Old/new conflicts, unsupported `prune`, variant/permission mismatch -> actionable diagnostics. 3. Reviewed plugin set -> installed load proof or explicit unavailable/refused compatibility.
- **Verification:** Source-config tests against isolated pinned host/client; no live config application or existing lazy-lock mutation.

### U32. Finalize MkChad component admission and host reporting

- **Goal:** Report only a coherent verified v2 component set.
- **Trace:** R1-R3, R20-R22; F1, F7; AE1-AE2, AE13; KTD12-KTD13.
- **Owner / Dependencies:** `mkchad/`; U31, U24.
- **Files:** Current-v1 `mkchad/lua/configs/opencode.lua`, `mkchad/lua/plugins/init.lua`, `mkchad/lua/mkchad/opencode/contracts.lua`, `mkchad/lua/mkchad/opencode/inventory.lua`, `mkchad/lua/mkchad/opencode/inventory_evidence.lua`, `mkchad/tests/opencode_contracts_spec.lua`, `mkchad/tests/opencode_inventory_spec.lua`, `mkchad/tests/opencode_deployment_interlock_spec.lua`.
- **Approach / Patterns:** Align source selections, component manifests/tested baselines, full managed version, capability reporting and image/binary identity. Preserve inactive-service preconditions, deployment locks and dirty-work protection; retain existing lazy-lock.
- **Test Scenarios:** 1. V1 tool/config or missing v2 capability in claimed set -> unverified/refused, never verified v2. 2. Correct source/package/image/plugin identities -> consistent privacy-safe reporting. 3. Active service, deployment conflict or dirty protected work -> unchanged interlock/refusal.
- **Verification:** Contract/inventory/interlock suites and installed host diagnostics against U30/U31 candidates.

### U33. Integrate deployer compatibility and final candidate evidence

- **Goal:** Qualify an isolated deployable set with exact identities and complete cross-repository evidence.
- **Trace:** R1, R18-R22; F7; AE2, AE12-AE13; KTD10-KTD13.
- **Owner / Dependencies:** Workspace root; U32, U28.
- **Files:** Current-v1 `deploy/mkchad_release.py`, `deploy/mkchad_deploy.py`, `deploy/mkchad_develop.py`, `deploy/release.json`, `tests/test_mkchad_release.py`, `tests/test_mkchad_deploy.py`, `tests/test_mkchad_develop.py`, `tests/run_deployment_tests.sh`; new `docs/deployment/opencode-v2-qualification.md`.
- **Approach / Patterns:** Extend existing compatibility admission for v2 components and explicit images. Preserve trusted-operator deployment semantics, locks, inactive-service checks and dirty-work protection. Record source/package/image/client/capability identities, fork dispositions and unavailable gates in qualification evidence. Parent gitlinks select only completed child revisions; release pins reference existing artifacts.
- **Test Scenarios:** 1. Exact isolated candidate -> deploy/start/attach/control/database rehearsal coherent. 2. Mixed components, nonexistent asset or incorrect digest -> no verified deployment claim. 3. Interruption/interlock/dirty work -> preserved recoverable state and truthful outcome.
- **Verification:** Deployment suite, final child broad gates and integrated container/editor/CE/web/TUI scenarios serially; Checkpoint B requires all evidence for its claimed scope.

**S8. Implement the adoption and retained-rollback runbook**

### U34. Author and fixture-test the adoption and rollback runbook

- **Goal:** Make later authorized pilot/cutover executable and recoverable without implying live authorization.
- **Trace:** R19, R22; F6-F7; AE12-AE13; KTD10, KTD12.
- **Owner / Dependencies:** Workspace root; U33.
- **Files:** New `docs/deployment/opencode-v2-adoption.md`, `tests/test_opencode_v2_adoption.py`; U28 driver `deploy/opencode_v2_rehearsal.py` and fixture `tests/fixtures/opencode_v2_migration.json`.
- **Approach / Patterns:** Specify operator/host/profile and exact artifact selection, authorization checks, lifecycle-owned shutdown, and the complete declared migration input set with auxiliary databases, sidecars and config/credential rollback material. Require U28's independent source-to-output ledger: unexplained/failed/unavailable required content blocks adoption, and named transformations are accepted only under their preservation conditions. Rehearse identity/TLS/history/editor/CE/control/compaction acceptance and rollback; add no autonomous live migration command.
- **Test Scenarios:** 1. No live authorization -> procedure remains at fixture qualification. 2. Failed adoption gate -> stop candidate, retain divergent v2 history/diagnostics, restore coherent prior runtime/config/data, then validate v1 reopen. 3. Interrupted restore or missing retained material -> incomplete recovery, never guessed downgrade or false success.
- **Verification:** Fixture adoption/rollback tests and runbook-to-rehearsal review. U34 completes at tested instructions; Checkpoint C requires separate operator observation, provider authorization, supported-scope acceptance and backup-retention decisions.

---

## Verification Contract

### Execution and Evidence Rules

Activate the provisioned Bun according to `AGENTS.md` for JS/TS work.
If unavailable, check the allowed PATH fallback once; report missing prerequisites rather than substituting a runtime or downloading one to bypass policy.
Run owning-child/package commands with the isolation established in U2 whenever they can initialize OpenCode or clients.

Start with named focused scenarios, then affected subsystem checks at each child boundary.
Run required broad gates once after integration; repeat only for material changes or unresolved failures.
Only one resource-intensive build/test suite runs at a time.
Use deterministic provider fixtures, synthetic credentials, explicit synchronization, and bounded subprocesses.
Real network/provider/private-data checks remain opt-in and separately authorized.

Every new test or check must protect an implemented MkChad requirement or a
regression caused by our integration. Run existing native tests as regression
checks, without adding native assertions, hardening, or fixture cleanup requirements.
Full upstream suites are not repeated as a gate for every unit; use the owning
repository's required final checks and the affected subsystem during implementation.
Preserve existing native checks rather than weakening them to obtain green results.

Classify a failing check before changing code: **our regression**, **independent
native issue**, **fixture defect**, or **unavailable evidence**. Fix our regression;
record independent native issues outside the port unless an explicit scope decision
changes that boundary; minimally repair or replace the fixture. Report actual
failed/skipped/unavailable results. An unmodified native test's intentionally
persistent helper may be stopped by the existing exact-owned fixture teardown;
requiring natural exit, native daemon protocol additions, or a new cleanup
certificate is not an extra acceptance condition.

Reuse earlier evidence when the exercised implementation is unchanged. Installed
smoke proves our integration reaches the real selected binary; focused tests prove
its edge cases. Do not multiply installed runs to repeat every source-level test,
rebuild for documentation-only changes, or make a private harness's full matrix
part of the product contract. Ordinary task-local preparation uses the existing
execution policy, not a newly invented product-verification gate.

Source review establishes constraints, not installed behavior.
The planning evidence contains no completed runtime, build, migration, or architecture proof.
Maintain qualification evidence in owning documentation and task artifacts; do not add mutable execution logs to this plan.
Private transcripts, database copies, secrets and credential state never enter committed evidence.

### Repository Entrypoints and Gates

Paths below are workspace-relative; commands run from the owning repository/package.
U1 confirms target-v2 scripts against the integrated pin before treating them as gates.

| Owner / units | Focused proof | Required boundary/final entrypoints |
|---|---|---|
| `opencode/` U1-U3, U8, U14, U18-U22, U29, U35 | Focused MkChad tests and existing affected CLI/Core/Server/plugin/TUI regressions; representative installed integration | Affected package `bun typecheck` and package `bun run test`, including Core's custom runner; root `bun run check` at integration. No new checks of unchanged native behavior or full native-suite gate per unit. Never root `bun test` |
| `opencode/packages/client` public contracts | Generated capability/editor/control consumers | `bun run generate`, then `bun run check:generated`; no hand-edited generated files |
| `opencode/packages/app` U22 | MkChad sync/control/card units and changed user stories | Existing affected `bun run test:unit`, `bun run test:browser` and Playwright flows; existing timeline benchmark only for a changed hot path; affected TUI checks and representative real TUI smoke |
| `compound-engineering/` U9-U13 | Routing adapter, commands, intent/execution/retirement, converter and resolver tests | `bun test`, `bun run release:validate`, repository-pinned `bun run plugin:validate`, installed v1/v2 smoke; missing pinned Claude validator is unavailable |
| CE meaningful skill prose U13 | Fresh-context routing judgment and restraint | Repository `skill-creator` behavioral evaluation under its authoring guide, separate from mechanical gates; record host/model/receipt posture and unavailable evidence |
| `opencode-project-reload/` U23 | Adapter/lifecycle/direct-command/package cases | `bun test`, `bun run typecheck`, `bun run build`, `bun run test:build`, `bun run test:package`, adapted `bun run test:compat` |
| `opencode.nvim/` U15-U16 | Compatibility, curl-security, SSE, v2 events/editor and HTTPS+CA specs | `stylua --check .`, LuaLS through `.luarc.ci.json` with declared Neovim/snacks/blink fixtures, executable headless Lua specs, real editor/TUI smoke |
| `mkchad/` U4-U6, U17, U24, U32 | Named lifecycle/config/contracts/pairing/control/inventory specs | Owning Lua/Python suites, Java broker tests, isolated TLS/broker and selective-death integration, auth-disclosure and deployment-interlock cases |
| `msk_containers/` U7, U30 | Wrapper/install/prefix/tooling scripts | Named existing test entrypoints, opt-in `tests/opencode_server_runtime_test.sh` using declared task roots and exact candidate SIF; native x64/ARM64 runs serially |
| `opencode-db/` U25-U27, U36-U37 | Named schema/inspection/transfer/move/prune/cleanup/install cases | `python3 -m unittest discover -s tests -v`, compile checks with external bytecode output, installed-package smoke; private copied-data acceptance only when authorized |
| `config_files/` U31 | New isolated effective-config/plugin-loading test | Owning source-config check using provisioned Bun and pinned candidate; no source application to live paths |
| Workspace U28, U33-U34 | Named Python rehearsal/adoption/deployment cases | `tests/run_deployment_tests.sh` with a fresh directory under the parent-declared build root, actual-binary migration/restore, isolated end-to-end candidate deployment |

For MkChad operations whose correctness depends on them, distinguish preparation, durable admission, delivery, provider completion, tool completion, execution settlement, and client reconciliation. This does not require a new general native lifecycle conformance suite.
No skip, mock-only seam, readable database, package version string, or source grep substitutes for the representative installed/runtime proof explicitly required by a unit; it need not reproduce every focused counterfactual.

### U14 Scope Review and Pending Changeset Cleanup

This is an adopted scope disposition, not an execution log or completed acceptance.
The reviewed boundary is the uncommitted U14 overlay on native fork baseline
`1d55aef29bd189f70cdbc4dce8741c326187d899`; it does not reopen accepted U1–U13.
The same ownership rules apply to all remaining units, even inside native files.

| Reviewed work | Scope disposition |
|---|---|
| MkChad editor Schema/Protocol/handler/client contracts, launch correlation, exact TUI owner, append/submit/command/selection integration | Retain the minimum implementation and focused R9–R10 tests. No general native command/form semantics guarantee. |
| Optional `expectedPlacement` and editor invocation guards in Session admission | Retain only the narrow R10 fence for editor-supplied metadata; ordinary native callers and validation remain unchanged. Keep direct regression coverage for our misplaced-action risk. |
| Effect optional-input encoding, thin Promise import boundary, generated SDK/editor method expectations | Retain fixes and focused tests for regressions caused by adding our contracts. Regenerate rather than hand-edit generated outputs. |
| New daemon-control cleanup helper in `packages/server/test/persistent-pty.test.ts` | Exclude from the U14 changeset. It changes an existing native fixture for our harness's natural-exit requirement, not MkChad functionality. Preserve its evidence separately without requiring an upstream fixture fix. |
| Native `FormPrompt` command-priority change in `packages/tui/src/routes/session/form.tsx` | Exclude from the U14 changeset; record as an independent upstream behavior issue. Its reproduction does not authorize a native keymap-policy fix in this port. |
| Added form-cancellation/global-exit regression extension in `packages/tui/test/mkchad-editor-prompt.test.ts` | Exclude the independent native-priority assertions with that fix; retain the original MkChad stale-selection/lifetime tests and other direct bridge coverage. |
| Private TLS fault proxy, multi-PTY matrix, terminal projector/calibration, repeated seals and receipts | Retain historical artifacts privately. Reuse only what is needed for the representative MkChad installed smoke; no new framework, full matrix, or calibration program is a shipping deliverable or completion gate. |
| Disposable source-copy timeout or missing preparation receipt | Record and isolate the incomplete attempt; never claim it clean, reuse it as authority, or signal historical PIDs. Apply existing execution safety to actual remaining resources rather than add native product checks or require a reconstructed historical receipt. |

Implementation must make these changeset exclusions before U14 integration; this
planning edit itself does not revert source/tests or claim the bridge complete.
Earlier qualification notes describing the native form-priority fix or native PTY
cleanup as mandatory prerequisites are superseded by this disposition. Keep their
observations as historical evidence, not additional requirements. Reuse valid
existing source/installed observations, finish the bounded U14 smoke above, then
continue U15–U17 rather than expanding native verification.

### Fork Disposition Coverage

Qualification assigns each retained customization `ported`, `native-equivalent` with evidence, or an explicitly approved `deferred` disposition.
Deleting a patch is not parity evidence.
Required functionality cannot be deferred silently.

| Customization | Verification owners |
|---|---|
| Managed version, tarballs, embedded web and update refusal | U3, U29-U33 |
| Managed-suffix plugin admission | U3, U9, U29 |
| Metadata execution bridge replaced by awaited progress | U8, U11-U12 |
| Native prompt references and attachment exposure | U8, U11, U28 |
| CE child cards and role labels | U11, U22 |
| Admission, inspection, context/directory/project controls | U19-U24, U35 |
| Exact client synchronization and recovery | U14-U17, U22-U24 |
| Automatic-compaction ceiling and configuration semantics | U18, U31 |
| V1/transitional/v2 database compatibility | U25-U28, U36-U37 |

---

## Definition of Done

### Per-Unit Completion

Each unit has:

- Implemented its traced requirements through the owning repository's declared boundary.
- Passed its concrete ordinary, malformed-input, failure, interruption, recovery, and relevant concurrency scenarios for the changed MkChad behavior; reused unchanged native behavior and existing checks rather than adding native conformance requirements.
- Preserved public API documentation and owning user documentation.
- Recorded exact source/artifact/capability identities where required and distinguished deterministic, installed, native-runtime, and authorized live evidence.
- Left no abandoned probe implementation, dead compatibility path, experimental fallback, private fixture, or unrelated formatting/generated churn in the completed changeset.
- Excluded independent upstream fixes and native-test/harness improvements; every new runtime check and test maps to our implemented requirement. Unrelated failures and fixture limitations are reported honestly and do not silently expand acceptance.
- Produced a verified coherent child boundary before parent integration; unavailable evidence is named rather than counted as success.

### Candidate Completion

Checkpoint B requires:

1. Every retained fork behavior is ported or demonstrated native-equivalent, with any deferral explicitly approved.
2. Installed CE preserves delivered authority, frozen bindings, ordered fallback, actual-serving receipts, references, cancellation, and terminal resource retirement.
3. Managed lifecycle preserves process identity, TLS/authentication, credential privacy, bounded recovery, and one-backend ownership without native replacement or automatic work replay.
4. Real editor/TUI targeting and scoped event recovery pass multi-project, same-directory-client, tab, stale-target and lost-stream cases.
5. Compaction and model-free controls preserve effective policy, exact-location isolation, atomic placement, fresh-baseline quiescence, no-provider behavior, and truthful mutation/reconciliation outcomes.
6. Database commands have explicit supported/refused v2 dispositions and retained v1 support; actual Bun migration reconciles every required element of the declared main/auxiliary source set, and complete v1 restore passes. Warning-free omissions, non-FK reference closure, projection baseline/watermark and supported event-tail behavior have independent acceptance evidence.
7. Packages, images, configuration and component selections are real and consistent, with native evidence for every claimed architecture and isolated deployment proof.
8. Required broad gates pass, generated contracts and documentation match behavior, and exact parent gitlinks identify completed child integration.
9. U34's adoption/rollback runbook passes fixture rehearsal. Required unavailable gates prevent claiming Checkpoint B for the affected scope.

### Adoption Completion

Checkpoint C is separate from autonomous code completion.
It requires explicit operator authorization for the selected live host/data/artifact set, observed functional acceptance, separately authorized serving evidence where needed, and a retained coherent recovery path.
Failed adoption retains divergent candidate history before restore.
The prior v1 binary is never pointed at a migrated database as a rollback guess.
Private backup retention remains an explicit operator decision.

---

## Appendix

### Pinned Sources and Research Breadcrumbs

- V1 fork behavior: `opencode/docs/releases/1.18.35-mkchad.1.md` and `opencode/docs/releases/1.18.35-mkchad.2.md` at the recorded starting commit.
- [V2 plugin migration](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/services/www/src/docs/content/build/plugins/migrate-v1.mdx): native `setup`, registration domains and pre-admission hooks; compatibility still requires installed proof.
- [Promise executor adapter](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/plugin/src/promise/adapter.ts) and [native subagent tool](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/tool/plugin/subagent.ts): U8 wrapping/progress/reference starting points.
- [Session inbox](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/session/inbox.ts) and [Session admission](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/session/session.ts): existing identities reconcile before prompt hooks, so U8 must expose pre-reconciliation equivalence enforcement for U10's stricter retry contract.
- [Native job lifetime](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/job.ts): visible terminal status can precede scope finalization; U8/U12 settlement evidence must survive listener loss without invoking restart recovery.
- [Session protocol](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/protocol/src/groups/session.ts) and [location protocol](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/protocol/src/groups/location.ts): durable admission and all-location reload are not terminal execution or guarded exact-location controls.
- [Explicit-server connection](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/cli/src/services/server-connection.ts), [native service lifecycle](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/client/src/effect/service.ts), and [restart continuity](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/session/execution/restart.ts): evidence for KTD3 and managed-mode exclusion tests.
- [V1 Bun migration](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/database/v1-migration.bun.ts) and [normalization](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/config/normalize.ts): actual migration/diagnostic behavior for U18/U28/U31.
- [Session storage](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/session/sql.ts), [instruction dereferencing](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/session/instruction-state.ts), and [event persistence](https://github.com/anomalyco/opencode/blob/4617210822bdbb31e5749751afbfb4584ccedac8/packages/core/src/bus.ts): non-FK blob/fork references and optional retained events shape U25-U28/U36-U37 acceptance.
- [CE dual-entrypoint change](https://github.com/EveryInc/compound-engineering-plugin/commit/f794948b1838eb38f1f47e83176b85e2c9cb3873): registration input, not custom-routing parity.
- `compound-engineering/CONCEPTS.md`: dispatch role, frozen settings snapshot, routing attempt/receipt, configuration authority, native plugin surface and converted bundle.
- `compound-engineering/docs/solutions/integrations/native-plugin-install-strategy.md`: native installed-package acceptance precedes rollout; U9/U13.
- `compound-engineering/docs/solutions/best-practices/preserve-user-content-across-all-destructive-paths.md`: exercise actual destructive siblings while proving unrelated content survives; U13/U26-U28.
- `compound-engineering/docs/solutions/skill-design/portable-agent-skill-authoring.md`: separate fresh-context behavioral evaluation from mechanical parity; U13.
- [SQLite WAL](https://www.sqlite.org/wal.html), [SQLite backup](https://www.sqlite.org/backup.html), `opencode-db/docs/protocol.md`, and `opencode-db/README.md`: complete captured source sets, bounded recovery and standalone operator ownership.
- Existing deployment contract: `docs/deployment/`, `deploy/release.json`, and `docs/plans/2026-08-03-001-feat-developer-tree-deployment-plan.md`.

### Path Provenance

“Current-v1” identifies files present in the recorded starting worktree, including transitional architecture; it does not assert their names or internals survive upstream integration.
“Target-v2” identifies pinned upstream paths, not a claim that the initial worktree already contains that implementation.
“New” identifies proposed production, tooling, documentation, or test files introduced by the owning unit.

In particular, pinned v2 Promise plugin sources are under `opencode/packages/plugin/src/promise/`, not the transitional worktree's `src/v2/promise/`.
Compaction configuration belongs to pinned Schema/Core normalization surfaces, not an assumed `opencode/packages/core/src/config/compaction.ts`.
`opencode-db/src/opencode_db/inspect.py` already exists.
Implementers adapt wiring to the integrated architecture while retaining these concrete ownership and verification boundaries.
