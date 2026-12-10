# OpenCode v2 deployment selection

The manifest selects an x86_64/CPU writable-prefix deployment, not a new v2
container-image release. Current source selections are listed separately from
the historical host trial below. The admitted base image digest remains
`0443a4be2062ffaf281930edbc6c767a5d01c94094052ee4f3ea56a93407e4a3`;
the base image still embeds its historical v1 runtime. The selected v2 binary is
supplied by the separate configuration-owned npm prefix.
The image's `source_revision` remains
`6fcffc71925143efc3875fea446b325d67c1426e`, independently of the newer launcher
checkout. Image installer actions retain that original build identity.

## Current source selection (2026-12-10)

The deployment selection on `mkchad-v1-2` uses the following source pins and
published runtime release. `deploy/release.json`, the parent gitlinks,
`deploy/opencode-runtime.json` and the tracked Schumann controls-preparation
helper agree. The configuration checkout is still applied independently.

| Component | Selected source / version |
| --- | --- |
| OpenCode | `52b6903f6f9fdad824f2ff16c033b2c69051aabf`, published `2.5.1-mkchad.2` from `mkchad-2.5.1` |
| CE | `ecb9aad26917ea62af17c3f4eac81996a214e417`, published `mkchad`, including execution waiting |
| MkChad | `ead3165bf3f2f1d02a324640b487f83acb26251d`, `mkchad-v1-2`; deployment guidance refresh only |
| Container recipes / host launchers | `8270f69ee91e4e342e2384bfcf1431086a13e959`, `mkchad-v1-2` |
| Nested container-tools | `281a1e64e48d656e7c82a6ca0281d4eedba1d16c`, `mkchad-v1`; shared by image recipes and host source |
| Editor | `52d848181a8b1fd9f57500666651b26184250dfc`, `mkchad-v1-2`; also selected in MkChad's Lazy specification |
| Direct TUI controls | `aada22b1e37168895fc004cb789dd1c5ed6caebe`, published `mkchad-v1-2`; CI/bootstrap fix, runtime identity unchanged |
| Usage plugin | npm `opencode-codex-usage@2.2.2`, reviewed exact version; integrity unchanged |
| Database utility | `48fe2862579b95ec4eaabaa3333658bfaec69ac7`, `mkchad-v1-2` |
| Configuration | `a441802a50f2a9248f9b5d2a627a5b5c0009cfd3`, `mkchad-v1-2`; CE pin above, materialization tools `b02a3583fa2804be08970219d5873b91337e2c56` |
| Commander | `b45e7ef5936f641b78f72a2970b7d541b0314c96`, published `mkchad-v1-2` parent gitlink |

Both downloaded release archives matched `SHA256SUMS` and GitHub asset
digests; metadata and contained binary hashes were checked. The x64 executable
reported `opencode v2.5.1-mkchad.2` under isolated HOME/XDG/service/database
roots. Current runtime hashes:

| Artifact | SHA-256 |
| --- | --- |
| x64 tarball | `ada2548a66150ba6f4637b3dde3e325e1eb9987115a3f2d634af9af27e8ee012` |
| x64 binary | `07e0c3f533bc256b60da3985128e960ac3d6cc45f3fbba632235e7fd78f6f9e4` |
| ARM64 tarball | `5cd11caf5eabce03a3c879c9a9b3b4e030849010a7eded88e7b84750e9af1292` |
| ARM64 binary | `42db4c185de53303da8abd625697dcb2a8de2aba34be345a81d111cfc43fb057` |

The refreshed recipes select the same OpenCode release for future x64/ARM64
builds. They do not replace or relabel the admitted base SIF. No new image build,
ARM execution, provider trial or live configuration/deployment was performed
for this pin refresh. The CE source fix already passed 3,205 deterministic tests;
a fresh live CE workflow remains outstanding. The exact child revisions are
published; another host must fetch the updated parent and recursive gitlinks
before using the new selection.

The separate v1 database-tool progress commit `ff01c8e` remains on `mkchad-v1`.
The active child checkout now selects the v2 commit above; no v1 work was
discarded, rewritten or folded into the v2 selection.

The earlier `.1` refresh passed 194 parent Python tests, the real container-tools
builder gate and release source-selection checks, container tooling/candidate
checks, the isolated materialization suite, four source-configuration tests and
four controls preparation tests. Read-only source admission also confirmed all
eight component HEADs, the CE/Lazy pins, controls hashes and runtime selection.

## Published native TUI controls fix

Subsequent qualification found that published `2.5.1-mkchad.1` lacks the
`Context.mkchad.captureSession` interface required by the external
`opencode-project-reload` adapter. OpenCode source fix `52b6903f6f` on
`mkchad-2.5.1` restores it through the shared native plugin host. The adapter's
follow-up source adds the `2.5.1` fixture baseline and checks the actual
neighboring source version before testing.

The parent controls gitlink records plugin commit `aada22b`; its full
qualification evidence is in
[`opencode-project-reload/docs/v251-qualification.md`](../../opencode-project-reload/docs/v251-qualification.md).
All five actions passed against the real compiled x64 candidate with preserved
original history, one expected directory marker, an unchanged unrelated Session,
zero additional provider calls and owned teardown.

The operator subsequently authorized publication of
[`2.5.1-mkchad.2`](https://github.com/krafczyk/opencode/releases/tag/v2.5.1-mkchad.2).
Annotated tag object `89920628b7ca9f252ce1059eccfdf280dd940608` peels to
`52b6903f6f9fdad824f2ff16c033b2c69051aabf`. Release `477059348` is published
with `immutable: true`; the `.1` tag and all three asset digests are unchanged.
[Workflow 48606280100](https://github.com/krafczyk/opencode/actions/runs/48606280100)
passed source validation, both native architecture builds, offline npm installs,
version/updater smoke checks and the complete draft/publication/checksum gates.
The existing environment approval and immutability protections were retained.

Independent downloads confirmed the exact two packages plus `SHA256SUMS`, both
GitHub asset digests, package contents/versions, ELF architectures, manifest
binary digests and pinned Bun 1.4.4 metadata:

| Published `.2` artifact | SHA-256 |
| --- | --- |
| x64 tarball | `ada2548a66150ba6f4637b3dde3e325e1eb9987115a3f2d634af9af27e8ee012` |
| x64 binary | `07e0c3f533bc256b60da3985128e960ac3d6cc45f3fbba632235e7fd78f6f9e4` |
| ARM64 tarball | `5cd11caf5eabce03a3c879c9a9b3b4e030849010a7eded88e7b84750e9af1292` |
| ARM64 binary | `42db4c185de53303da8abd625697dcb2a8de2aba34be345a81d111cfc43fb057` |

The downloaded x64 tarball was then installed offline with lifecycle scripts
disabled in a fresh isolated fixture. Its installed digest and
`opencode v2.5.1-mkchad.2` matched. Four managed-upgrade variants refused;
authenticated embedded HTML and its JavaScript asset returned HTTP 200.
The actual published server and PTY TUI repeated all five controls with the
byte-identical adapter from `46c0664`. Every original message was preserved,
only one expected `location-switched` marker was added, the unrelated Session
was unchanged, the shared server survived and controls added zero provider calls.
Owned teardown completed with no remaining child handles.

Public artifact/workflow receipts are retained under
`/data1/matthew/mkchad-v1-v2/v251/build/published-mkchad2/`; the installed
qualification receipt is `runs/publish2-installed-controls/command.json` in
the v251 task directory. The focused packaging/workflow source group also
passed 21 tests with its historical-version installed opt-in skipped; the
dedicated `.2` installed run above supplies current executable evidence.
No unchanged broad source suite was repeated for this tag-only publication.
Native ARM64 build/version/updater smoke does not establish five-control ARM64
runtime parity; no physical touch or real-provider qualification is claimed.

Publication itself did not select deployment or mutate live state. The
subsequently authorized pin update now selects `.2` and matching
source/archive/binary/controls/helper identities together, removing the earlier
intentional source-admission mismatch. The published `.1` executable remains
incompatible; no metadata change relabels it as fixed.

## Deployment-readiness review

The current x64/CPU source selection is coherent. Real `RuntimePlan` admission
accepts the clean OpenCode, controls and configuration commits; all eight release
component HEADs, helper/component bundle digests, CE configuration pin and
published artifact identities match. The historical SIF identity is unchanged.
Receipts for this update use `v251/runs/pins2-*` beneath the approved task root.
After 19 focused runtime tests passed, final verification passed all 194 parent
Python tests, the real static container-tools builder and release-source gate.
Remote-ref checks confirmed all 11 direct/nested child HEADs are published on
their intended branches.

The review resolved a cold-host availability blocker: the selected CE commit was
absent from GitHub and the controls branch still exposed its older revision.
Impact was failure to load the selected plugins on a fresh host, occurrence was
expected with an empty cache, and confidence was high from the GitHub 422 and
remote-ref observations (P1). Exact CE/controls commits were pushed without
rewriting history; API reads now resolve them and the real cold plugin loader
activated the selected CE revision. The selected Commander source was also
published before the parent handoff; no Commander implementation changed here.

The actual released `.2` executable loaded both current config layers under
fresh HOME/all XDG/cache/service/database roots, with only the auxiliary prefix
remapped to a private fixture. CE, Schumann policy and Codex usage registered as
active. Effective 500K/20K/8K compaction, depth2, ordered permissions and
`high`/`max`/disabled-`none` model policy matched. Its real PTY exposed usage and
inspection commands. No provider prompts or live state were used; both processes
were reaped. Four source-config tests, four helper tests, exact real helper
planning/packaging, container tooling/candidate checks and the isolated
materialization suite passed.

No remaining source/config incompatibility was observed. This is not permission
to bypass the operator cutover gates:

- Preserve the existing authoritative database, password and TLS/proxy settings.
  `.2` builds channel `latest`, defaulting to `opencode.db`; migrated Schumann
  history remains explicitly selected as `opencode-stable.db`. Verify there is
  no unintended `OPENCODE_DB` override. Protected settings were not decrypted
  or inspected, so live values and credential readiness remain operator checks.
- Retain a coherent rollback set, stop the old generation through its owner,
  install the selected runtime group explicitly, and apply source configuration
  through its materialization owner. Do not use native service replacement.
- Confirm selected version, TLS/CA, editor targeting and history on the actual
  host. A fresh authorized provider/CE workflow, model entitlement and the
  previously declared peer-quality checks remain separate live acceptance.

No new SIF, ARM64 control-parity, GPU or physical-touch qualification is claimed.
No production install, migration, configuration application or restart occurred.

### Clean-checkout CI correction

The adapter's first pushed 2.5.1 CI run
[`48608773285`](https://github.com/krafczyk/opencode-project-reload/actions/runs/48608773285)
failed before tests: its legacy workflow never provisioned the neighboring native
host required by `tsconfig.json`, still used Bun 1.2.22 and retained a v1 matrix.
The earlier adapter commit already had the same CI failure. Local qualification
had also reused a prepared adapter dependency tree containing undeclared Solid,
so the prior readiness checks did not establish clean-checkout CI readiness.

Adapter `aada22b` provisions the exact qualified host as a sibling, verifies its
source and Bun 1.4.4 identity, installs both frozen dependency sets without
lifecycle scripts and runs the 2.5.1 fixtures under isolated startup roots.
The fixture's Solid import explicitly resolves the owning TUI dependency rather
than relying on accidental hoisting or an undeclared adapter package.
Fresh typecheck reproductions failed first without the host, then without Solid;
the focused declaration regression fails before the mapping and passes after it.

Independent clean clones passed typecheck, 38 unit/package cases, all 12 native
fixtures, exact-byte reproducibility, package checks and the high-severity audit.
The complete hosted
[`48613805799` CI run](https://github.com/krafczyk/opencode-project-reload/actions/runs/48613805799)
passed every step at `aada22b`, with no skipped steps. The matching helper and
parent source pins were updated; four configuration and four helper tests,
19 focused runtime tests, exact committed package preparation and real
source/artifact admission passed.
Receipts use `runs/reload-ci-*` in the v251 task directory.

All four committed controls runtime-package inputs, including `dist/tui.js`, are
unchanged from qualified `46c0664`; its entry digest remains
`43f637ca62c164c7a26cd7b737e70dd7f1acbe79c2a3a22dfb7debec518d8544`.
No new executable release, installed-control smoke or broad OpenCode/deployment
suite was needed for this CI/path-mapping-only correction; the previously
recorded `.2` runtime and deployment evidence retains its original scope.

## Historical source and artifact identities

The initial host trial used the following runtime identities. These records do
not describe the refreshed package selection above. Schumann source settings
were prepared independently from `config_files/mkchad-v1-2`, initially pinned
at `419b788d267bf58cbc410fcb028b00c35a44c521`.

| Runtime artifact | Selection |
| --- | --- |
| OpenCode source | `c0f406d5532e1751a1becca47389de157c03c2b6` |
| Release | `v2.0.26-mkchad.1`, Linux/glibc x64 |
| Release tarball SHA-256 | `ac61e80974326fe9ec826fbaa531f4b600c864eb3d3aa348b8490f8b3605855b` |
| Installed binary SHA-256 | `1c387d627f5692369b3789a8a1efb5110a60722acf08bc127f2d5af326256721` |
| Controls source | `43eff7221419a8d3549f664263a9e28a922b19c2` |
| Controls built entry SHA-256 | `43fb4a0965f7d7d9c2c16ff33171f26f0951ea3b7292511e1ebfcaecc5ed2414` |
| Usage package | `opencode-codex-usage@2.2.2`, native-v2 server/TUI wrappers |

The historical controls archive was prepared from those committed runtime-only
files by the then-selected `config_files/scripts/prepare_opencode_v2_controls.py`;
it was not rebuilt or fetched through compiled OpenCode's failing Git-preparation
path. Its archive receipt binds its bytes to that reviewed built entry; the
current helper now selects `aada22b` instead.

## Historical evidence and limits

The operator reported successful managed startup/TLS, live OpenAI prompts,
editor-context delivery, session inspection/re-sync, idle project reload with
history retained and a subsequent working prompt. Authenticated reads of all
Location resources also returned HTTP 200. A separate synthetic released-binary
server/real-PTY check loaded the exact built control artifact and usage plugin
without npm-install failures or provider prompts.

The first cold CE install exceeded the native model endpoint activation wait,
which the native TUI reported as unavailable location. The warm restart worked;
this is an upstream transient/resource-error presentation issue, not evidence
that the directory or stored history disappeared. No native timeout/UI policy
change is included in deployment preparation.

Existing source and installed evidence remains applicable to unchanged code.
Fresh candidate-image/SIF helper qualification, native ARM64, GPU profiles and
the final full architecture matrix remain separate work; they are not inferred
from this successful existing-SIF trial. No release tag or live cutover is
authorized by these preparation documents.

## Historical deployment-preparation checks

The final deployment entrypoint passed 156 deterministic Python tests, including
deployment/interlock/dirty-work/result-handoff and migration/restore fixtures.
Its real static container-tools CMake builder and release source-selection gate
also passed. Schumann's four configuration/policy tests and four local-package
preparation tests passed. The controls helper's write-free dry run, exact-pin
preparation and offline Node/npm installation passed; the native server/real-PTY
check loaded both source layers and exposed Reload project and Codex usage.

Deployment execution tests use isolated fixture targets and synthetic image
bytes. They are a deployment rehearsal, not a live-target dry run or a fresh SIF
runtime qualification. The public release command has no `--dry-run` option;
do not invoke it against production merely to check preparation. Its actual
activation still requires a published release tag and the operator steps below.

The preferred developer path instead uses `mkchad_develop.py` and needs no
release tag. Its declared native runtime step stages the public packages,
snapshots the local controls/configuration source, installs through real
Node/npm in `nvim_shell` and probes the selected Node/prefix before reporting
success. It never starts OpenCode or performs migration. See the
[developer sequence](opencode-v2-developer.md).

The developer extension passed 167 deployment/recovery Python tests, including
the native package lifecycle/interlock cases. Its real public archives were
prepared, digest-checked and installed in an isolated Node/npm prefix, then
loaded by the released server/real TUI. The actual Node24/prefix predicate also
passed independently. These checks reuse the unchanged static-builder/source
gate evidence above; they do not claim a new host-container installation or a
migration of private copied history.
