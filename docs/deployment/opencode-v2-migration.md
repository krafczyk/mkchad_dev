# U28 fixture migration and retained v1 restore

`deploy/opencode_v2_rehearsal.py` rehearses R19/R22 using **generated synthetic
fixtures only**. It is outside the database CLI and accepts no operator database.
It does not authorize private migration, provider execution, publication or live
activation. The host owns authoritative review, final verification and acceptance.

The native preservation prerequisite is committed as
`11078adccd5bb8aacf7017dc357d66504d0cd9ca`. Its supported transformation/refusal
contract is in `opencode/docs/mkchad/v2-port.md`, **U28 native migration-preservation
prerequisite**. This parent driver uses that contract, including readable inert
notices and refusal of unproven permission-coordinate mappings.

## Exact prerequisites

The fixture requires the existing U28 supervisor and these accepted artifacts:

| Artifact | Exact identity |
| --- | --- |
| Installed v2 | `/tmp/mkchad-v1/opencode-v2-port/u28/runs/np-installed-host-acceptance-01/install/node_modules/opencode-ai/bin/opencode` |
| V2 executable SHA256 | `f39f71915310c115fc828dcb3797cf2a28165ea6ea4d545c8bda8178fd8e99ce` |
| V2 package SHA256 | `e3fd906ccf1d3c2ec6bd4254f9e8a919306b4918832c774fcb5a3a260f62262c` |
| Compiled v1 | `/data1/matthew/mkchad-v1-tmp/opencode-v2-port/u28/v1-build/source/packages/opencode/dist/opencode-linux-x64/bin/opencode` |
| V1 executable SHA256 | `5a80386fe99852e8fd1d07f76c77ef4352016c8264d43977e372c3da77d90dad` |
| Frozen v1 source | `6356184ac960c833dab7880edfac73c2d0c59935`, observed version `1.18.35-mkchad.2` |
| Read-only database port | `/tmp/opencode-db-v1/mkchad-v1-2`, HEAD `48fe2862579b95ec4eaabaa3333658bfaec69ac7` |

V1 is a fresh compiled build of the exact frozen source with an official current
models build input and the official web-embedding omission. It is not claimed
byte-identical to a historical release. The data1 exception applies to that
historical build, not to new rehearsal output. The old U22 binary lacks the
preservation prerequisite and must not be substituted. No dependency installation
or native build is part of this parent rehearsal.

## Invocation and evidence

Run commands serially from the parent checkout. Every label and output directory
must be new. The supervisor establishes fresh HOME, all XDG/cache/tmp/service
roots and explicit `OPENCODE_DB` **before** initialization, with finite bounds and
exact-owned teardown. Python bytecode stays outside the checkout. Default tests
use the standard library and require no binaries, credentials or network.

```sh
python3 -B /tmp/mkchad-v1/opencode-v2-port/u28/run.py host-parent-focused-01 \
  /data1/matthew/Projects/mkchad 90 \
  python3 -B -m unittest -v tests.test_opencode_v2_rehearsal

python3 -B /tmp/mkchad-v1/opencode-v2-port/u28/run.py host-parent-compiled-01 \
  /data1/matthew/Projects/mkchad 360 \
  python3 -B deploy/opencode_v2_rehearsal.py --compiled

python3 -B /tmp/mkchad-v1/opencode-v2-port/u28/run.py host-parent-aux-01 \
  /data1/matthew/Projects/mkchad 360 \
  python3 -B deploy/opencode_v2_rehearsal.py --compiled --auxiliary compatible
```

`--compiled` is mandatory for actual native execution. The driver checks both executable
digests before invoking them. The only native operation after migration is one
sanctioned authenticated Session title PATCH; it submits no prompt or provider
work. Explicit foreground servers use the existing trusted-host synthetic-fixture
authenticated loopback profile. This is not hardened-profile transport evidence.
Default warnings remain enabled. The supervisor owns any descendants after a
command dies; serialized old PIDs confer no signaling authority.

Each run retains `command.json`, per-command stdout/stderr, native startup/owned
stop receipts, `rehearsal-result.json`, source/baseline/later inventories, API
observations, ledger, original capture, divergent capture and recovery journal.
Full rows and synthetic auth remain private task artifacts, never tracked logs.
The result stays explicitly incomplete through preparation, migration and restore.
Hard interruption may leave that last incomplete phase instead of a final error;
neither status nor missing final evidence constitutes a successful rehearsal.
`fixture_rehearsal_complete` describes this fixture; `full_U28_acceptance` remains
false pending the host's authoritative acceptance.

## Complete declared capture

The first v1 invocation initializes **fresh generated data**, then stops. The
fixture inserts one session, six legacy messages, nine parts and an old event.
Its Git identity is generated from deterministic fixture objects and detached
HEAD; no repository commit, branch or worktree command is needed. The project
identity matches those objects so native location resolution does not change the
session's Project during the later event.

Before v2 starts, the private retained manifest binds:

- Explicit main database and `-wal`, `-shm`, `-journal`, including absence.
- Data-root `opencode-next.db` and all three sidecars, even with explicit
  `OPENCODE_DB`. Default absence is explicit. The compatible opt-in generates one
  disjoint previous-v2 project/session/message in a separate fixture directory.
- Synthetic config/auth, model catalog, referenced attachment bytes, and every
  file in the declared fresh HOME/config/data/state/config-dirs/data-dirs/runtime/
  service/project roots. Known CLI/TUI config, KV and service file absences are
  named explicitly. Cache and extraction/temp output are not migration inputs.

The manifest records SHA256 or absence per path. Every copied file and the whole
source set are checked again before acceptance. Bounds are 4,096 declared files,
128 MiB per fixture input, 10,000 rows per SQLite table and five-second SQLite
lock timeouts. Sidecar appearance/change is a refusal, not partial success.
Source SQL inventory is read from a **separate copy** of the retained database
set, before native invocation. Reading a WAL copy may rebuild its SHM; retained
originals are not used as SQLite working copies by the compiled rehearsal.

The auxiliary preflight intentionally admits only this generated three-table
profile, with complete required columns and disjoint identities. Incompatible
tables/columns, orphan dependencies, duplicate IDs and overlapping
project/session/message IDs refuse before startup. Equal overlaps also refuse:
this parent does not guess precedence. It does not add a native schema validator
or claim support for arbitrary auxiliary inputs. Auxiliary sidecars without an
auxiliary main file refuse as incomplete input. The entire captured input set is
hash-checked again immediately before the first v2 launch.

**Completeness before capture remains unproven.** This proves the complete
declared generated set, not unknown historical inputs or external file contents
that were never captured. Quiescence remains operator-owned; there is no process
discovery or shutdown coordination.

## Independent preservation ledger

`source-inventory.json` is the source authority, independent of native warnings or
completion status. `ledger.json` names source IDs/parts, output IDs and these
checked preservation rules:

| Rule | Required preservation |
| --- | --- |
| User/reference/synthetic split | Original user ID/text/inline bytes; exact visible external-reference JSON; retained external-byte digest; deterministic extra synthetic ID, text and adjacency |
| Completed assistant | ID, source accounting, agent/model, completed timestamps, visible text, finish, cost and tokens |
| Inert subtask | Original ID/time, readable complete prompt/description/agent/part record; explicitly history-only and unscheduled |
| Unfinished compaction | Original ID/time and full readable request, explicitly not completed; no fabricated checkpoint |
| Completed request/summary merge | Both original IDs/parts/payloads accounted for in one checkpoint; actual completed non-error summary and exact summary text; this fixture has no retained-tail boundary |
| Session/Project | All non-derived source columns equal; supported visible-message revert; ordered universal `read/*/deny` equivalence; explicit agent/model inference and assistant-derived cost/token totals |
| Previous-v2 auxiliary | Disjoint Project/session/message source fields equal in their target tables, with reserved sequence accounting |
| Captured auth file | Verified retained `d/opencode/auth.json` API entry for integration `fixture` maps to one native `Credential.Key` row with label `API key` and exactly `{type: "key", key: <source key>}`; missing/altered payload or integration refuses |
| Other source tables | Every populated row retained exactly, or acceptance fails; empty tables recorded explicitly |

Native source-accounting metadata is checked against original payloads **and**
visible content. Metadata alone, a `transformed` label, warning-free completion,
row counts, a backup, or SQLite integrity do not approve loss. Malformed JSON,
unsupported required parts, ignored required text, unavailable attachment bytes,
part-level/unsupported revert state, unverified permission policy and unmatched
summary/output/source rows block this driver. Its deliberately small rule set is
not a general migration acceptance engine. Scoped permission and other managed
refusal cases retain the accepted native prerequisite's focused evidence; this
parent does not broaden that native conformance matrix.

The credential mapping is derived from the pinned native
`packages/core/src/database/migration/20260805200742_import_legacy_credentials.ts`
and `packages/schema/src/credential.ts`. Native schema bootstrap reads
`Global.data/auth.json`; an API entry becomes a Key value, with a generated row ID
and timestamps. The parent checks the retained file's capture digest before
decoding it and records its file hash, integration and output row ID in the ledger.
SQL-only credential inventory cannot account for this file input. The generated
profile has no existing SQL credential for `fixture`; conflicting precedence is
refused. This does not implement general credential recovery, OAuth mappings or
provider execution. The HTTP fixture password is separate from this API key.

The source old event and old reservation are recorded separately from migrated
projection rows and their new reserved watermark. No replay prefix is invented.
The observed default is projection-only: the later title event advances the
reservation once, with no retained event rows. History, placement, other session
fields and the empty instruction baseline stay equal; restart must preserve the
entire observed SQL state. Nonempty instruction migration and event-archival mode
are not claimed from this fixture.

## Transfer, move and exact rollback

While native servers are stopped, the database port exports from an intact SQLite
backup. Its accepted `prune --project-id <fixture Project> --oldest 1 --yes`
then removes the selected session's transferable closure from that explicit
quiescent synthetic destination. The fixture requires exactly its one selected
session in that Project. Complete pre-import inventory must equal the source
baseline minus that session's current/retained legacy rows, history and Session
watermark/events. Schema, Project/catalog/migration dependencies, credentials,
worktree registration and unrelated auxiliary state remain intact. No empty-schema
destination or live prune is used.

`transfer-before-import.json` proves absence. The first import must reconstruct
the entire source-derived baseline, the second must equal it again, and actual
compiled v2 reopen must preserve that same baseline. Inventories after each import
are retained. An archive omitting the required session therefore cannot pass by
leaving preexisting history untouched. This corrects parent proof fidelity; it is
not evidence of an importer corruption defect.

A copied synthetic Git project supports the tool's **structured sibling move**.
Before invoking it, `move-expected.json` is derived from the source baseline: only
the selected Project worktree and its current session/worktree/project-directory
placement change to the copied sibling path. This generated Project has no
sandboxes or location-control history to remap. Complete Session/Project identity
sets and every non-placement field (including title, policy, revert, Project ID
and timestamps) must match, as must auxiliary rows and all other SQL state.
Both move acceptance and actual native reopen compare to this source-derived
expectation, never to the moved observation as its own authority. History,
instructions, watermark and both checkout byte sets must survive. This makes no
transfer-remapping or unsupported workspace-binding claims. The primary concurrent
`opencode-db` checkout is never imported or invoked.

Before restoring originals, the driver captures the divergent v2 file set
separately, including new paths discovered within the declared roots. Restore
intent binds every original and divergent digest/absence. All donors and targets
are checked before the first replacement. Intent precedes each move; a simulated
interruption after one replacement leaves **incomplete**, even if the main file
already happens to match. Resume/rollback accepts only exact recorded states.
Unknown target edits or changed retained material refuse before further moves.

Preparation is restartable before publication. Each attempt uses a fresh private
`restore-preparation-<unique-id>` directory, captures the entire divergent set and
writes its completed journal there, then atomically renames that directory to
`restore-operation`. An interruption after directory creation, during copying,
during journal writing or before publication leaves the attempt untouched. An
explicit retry captures current still-unmodified targets in a new attempt. A
legacy `restore-operation` directory without `operation.json` is first retained
under a unique preparation name. A **published journal is never replaced** by
preparation: recover from that exact journal instead. Journals found only inside
unpublished preparation directories are evidence, not recovery entrypoints.

Recovery is explicit, using the exact existing journal under a U28 run:

```sh
python3 -B /tmp/mkchad-v1/opencode-v2-port/u28/run.py host-parent-recovery-01 \
  /data1/matthew/Projects/mkchad 60 python3 -B deploy/opencode_v2_rehearsal.py \
  --recover /tmp/mkchad-v1/opencode-v2-port/u28/runs/EXACT-RUN/restore-operation/operation.json \
  --direction resume
```

`resume` installs the original v1 set; `rollback` returns to the separately retained
divergent v2 set. Neither starts a binary. For a failure before journal creation,
use the tracked driver's run selector under a fresh supervisor label:

```sh
python3 -B /tmp/mkchad-v1/opencode-v2-port/u28/run.py parent-fix-host-recovery-01 \
  /data1/matthew/Projects/mkchad 60 \
  python3 -B deploy/opencode_v2_rehearsal.py \
  --recover-run EXACT-RUN --direction resume
```

`EXACT-RUN` is the original failed generated run label (for example
`host-parent-compiled-01` or `host-parent-aux-01`), not the new recovery command's
label. It must match the supervisor grammar `[a-z0-9-]{1,64}`; slashes, traversal
and overlong labels refuse. Selection stays under the fixed U28 `runs` directory.
The tracked `recover_run(label, direction)` API and `--recover-run` CLI require
that run's `rehearsal-result.json` to bind its retained and
source-inventory paths and accepted binary digests, plus the generated Session
identity/directory in its source inventory. Missing/misbound evidence refuses;
this is not arbitrary data recovery. With no published journal it prepares from
the verified retained original manifest and current declared fixture set, retaining
all incomplete attempts. With an existing journal it uses the driver's exact
canonical journal/root binding and digest checks. Replace `resume` with `rollback`
only for an explicit return to the captured divergent set. Neither direction
updates migration acceptance or launches/retries native migration. Do not infer
success from a main file's presence.

`recover_run` returns the canonical `operation.json` path after complete equality;
the CLI prints JSON with `operation`, `status`, and an explicit no-native-reopen
notice. Missing files/invalid JSON propagate as errors; invalid labels, bindings
or recorded states raise `RehearsalError`. This entrypoint needs no disposable
recovery script. The run evidence and U28 supervisor remain required operational
prerequisites. Default tests exercise the tracked API/CLI using generated files
and also run from a minimal tracked-source copy with session-artifact reads denied.

Select exactly one of `--compiled`, `--recover JOURNAL`, or `--recover-run LABEL`.
Both recovery selectors require `--direction resume|rollback`; they cannot be
combined with each other, `--compiled`, or an explicit `--auxiliary` (even
`absent`). `--direction` without recovery refuses. Incompatible combinations
refuse before preparation or native launch. Compiled execution still defaults to
absent auxiliary input and accepts explicit `--auxiliary absent|compatible`.
The existing `--recover` success JSON (`journal`, `status`) is unchanged.

After resume the complete retained set, including config, auth, sidecars and
absences, must equal its manifest **before** starting v1. Only then does the
compiled v1 binary reopen twice. Exact original session identity, Project,
placement, title and every original message/part payload are compared, including
meaningful user and completed-assistant content. Reopening may create ordinary
runtime output; the exact-restore claim is explicitly at the pre-start boundary.

## Verification boundary and host gates

Default tests cover parent capture, real WAL input, independent loss detection,
malformed data, unavailable references, auxiliary refusal, interrupted migration
boundary, resume/rollback, unknown target edits and missing retained material.
They also cover preparation interruption/retry, published-journal refusal,
documented host labels and fixture binding, captured-auth omission/alteration,
transfer reconstruction/idempotence and source-derived move loss detection.
The migration-boundary interruption test replaces only the external native-start
boundary; it is not an actual native process-death demonstration. Existing native
preservation/refusal/restart tests remain prerequisite evidence.

The U28 tests are narrowly registered in `tests/run_deployment_tests.sh`. Existing
test roots under `/tmp/mkchad-v1`, including
`/tmp/mkchad-v1/container-tools-runtime-boundary`, are already permitted by
workspace policy, as recorded in U28 `host-execution-scope.json`. No new approval
or source relocation is required. The host owns the final full deployment gate
and final absent-plus-compatible compiled acceptance; the bounded fix worker runs
focused/affected tests and one changed-integration trial only. No full-gate pass
is inferred from those tests or prior fixture receipts.

The unchanged full-gate host recipe is (choose fresh labels/output paths):

```sh
python3 -B /tmp/mkchad-v1/opencode-v2-port/u28/run.py host-parent-full-01 \
  /data1/matthew/Projects/mkchad 1800 \
  env PYTHONPYCACHEPREFIX=/tmp/mkchad-v1/opencode-v2-port/u28/runs/host-parent-full-01/cache/python \
  bash tests/run_deployment_tests.sh \
  /tmp/mkchad-v1/opencode-v2-port/u28/host-parent-full-output-01
```

Actual receipts, failed attempts, warnings, remaining limitations and host recipes
are recorded in the task's historical `rehearsal-parent-result.md`,
`parent-fix-result.md` and `parent-portability-result.md`. The original leaf's
output-approval blocker is superseded. The driver does not self-approve U28 or
authorize private/live migration; host acceptance is recorded separately below.

## Authoritative U28 fixture acceptance

The coordinator accepted this bounded fixture rehearsal after **38 focused
tests**, the full deployment gate's **152 tests**, the real static container-tools
builder gate and release source-selection self-test all passed. Both final
compiled flows (absent and compatible-disjoint auxiliary input) passed against the
exact prerequisites above. Default warnings remained enabled. Every final
supervisor receipt records exit zero, no timeout and no remaining owned child
handles. Python bytecode was directed outside the checkout.

Each actual flow independently checked source history, source accounting,
captured auth-to-credential mapping, references, Project/session state, the
reserved watermark's `5 -> 6` native title event and restart stability. Exported
history was reconstructed in a destination missing the selected closure, imported
again for idempotence and reopened natively. Structured move and native reopen
matched the complete source-derived placement-only expectation. Full-set recovery
retained divergent v2 separately, resumed an interrupted restore across every
declared file/absence, and only then reopened the exact v1 binary twice against
all nine original joined message/part rows.

The review's five validated parent recovery/acceptance findings were fixed with
proof-first evidence. Closeout also removed a disposable-helper dependency from
the default tests: tracked `--recover-run` now owns the recovery logic, and a
clean tracked-source-copy test denies session-artifact reads. Tests and actual
SQLite CLI recovery cover pre-journal preparation, resume, rollback and the
existing `--recover` entrypoint. A behavior-preserving pass reused `deepcopy`,
avoided duplicate whole-database reads and removed a redundant baseline rewrite.
Cross-model attestation was unavailable; local adversarial review completed.

Final receipts under `/tmp/mkchad-v1/opencode-v2-port/u28/runs/` are
`host-parent-focused-closeout`, `host-parent-compiled-closeout`,
`host-parent-aux-closeout` and `host-parent-full-closeout`. The earlier full gate
also passed, but was repeated after the material portability fix; failed and
superseded iterations remain preserved. Per-run `full_U28_acceptance=false`
deliberately prevents self-approval and is not an unsuccessful fixture result.
The host integration record is the unit acceptance authority.

This accepts only the generated fixture boundary described here. It does not
establish historical completeness, private-data migration, actual process death
inside native migration, nonempty instruction migration, event-archival mode,
installed web/TUI rendering, architecture/release qualification or live adoption.
Those boundaries are not silently converted into passing observations.
