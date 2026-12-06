# OpenCode v2 deployment selection

The candidate manifest selects the combination the operator exercised in the
isolated Schumann host trial. It is an x86_64/CPU writable-prefix selection, not a
new v2 container-image release. Its image digest is
`0443a4be2062ffaf281930edbc6c767a5d01c94094052ee4f3ea56a93407e4a3`;
the base image still embeds its historical v1 runtime. The selected v2 binary is
supplied by the separate configuration-owned npm prefix.
The image's `source_revision` remains
`6fcffc71925143efc3875fea446b325d67c1426e`, independently of the newer launcher
checkout. Image installer actions retain that original build identity.

## Source and artifact identities

`deploy/release.json` is authoritative for the eight component source commits
and the single admitted base image. Schumann source settings are applied
independently from `config_files/mkchad-v1-2`, pinned for the initial preparation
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

The controls archive is prepared from those committed runtime-only files by
`config_files/scripts/prepare_opencode_v2_controls.py`; it is not rebuilt or
fetched through compiled OpenCode's failing Git-preparation path. The archive
receipt binds its actual bytes to the reviewed built entry.

## Evidence and limits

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

## Deployment-preparation checks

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
