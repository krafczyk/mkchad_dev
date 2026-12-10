# Adopt the tested Schumann v2 writable-prefix selection

These instructions prepare a later explicitly authorized production cutover.
They do not apply host configuration, migrate private data or activate services
automatically. Scope: Schumann, x86_64, Node24, CPU profile, existing qualified
base SIF plus the selected writable-prefix packages. Use the exact image/package
identities in [qualification](opencode-v2-qualification.md).

For the normal local installation path, use the
[developer workflow](opencode-v2-developer.md). It requires no release tag and
installs selected native runtime packages only with an explicit
`--install-component opencode-runtime` selection or `--install-runtime`; the
default preserves them. Standalone runtime updates use the existing image and
launchers, without requiring `--image`.
The tagged release path below remains an optional alternative with its separate
handoff.

## 1. Retain the coherent original

Before changing the production generation, use its existing lifecycle owner to
stop it and confirm inactivity. Closing a TUI is insufficient. Retain the v1
main database, any prior-v2 auxiliary database, all declared sidecars/explicit
absences, legacy credentials, global/project configuration, service settings,
client/plugin selections, the writable npm prefix and the previous launcher.
Keep the original image selection and its bytes available. Protect retained
credential material as private; do not put it in Git or diagnostic reports.

The declared migration/rollback input set and the synthetic actual-binary
capture/migration/reopen/restore rehearsal are documented in
[migration](opencode-v2-migration.md). Do not run v1 on the migrated v2 working
database. A successful synthetic rehearsal is not approval to migrate private
sessions; obtain the operator's explicit authorization and retention decision.

## 2. Prepare public packages and deployment inputs

Use the committed configuration branch's preparation helper to create the local
controls tarball. Follow `config_files/docs/opencode-v2.md` for its write-free
`--dry-run`, actual preparation, release download/hash check and usage selection.
Keep this staging directory visible in the target container. Preparation reads
only pinned Git files and public packages, never production credentials/data.

The candidate manifest already selects exact deployed checkouts and the tested
base SIF digest. Use an external staged copy of that SIF as deployment input and
retain the original. Do not replace its digest with an unqualified new image.
The manifest intentionally lists only the tested x86_64 image.

Retain the previous installed release launcher, then install the updated
`deploy/mkchad_release.py` as `~/.local/bin/mkchad-release` using the existing
documented provisioning step. The updated validator accepts both retained
embedded-runtime results and the new four-component runtime/configuration
handoff. For this optional tagged-release path, the release must be committed,
published and tagged before invoking the public release command. Developer
deployment instead uses clean local component commits and needs no release tag.

For the migrated Schumann installation, retain `opencode-stable.db` as the
authoritative history. Updated managed launchers forward `OPENCODE_DB`, and
updated MkChad accepts `database` beside `password` in `opencode-server.json`.
See [database selection](opencode-v2-developer.md#pin-the-authoritative-database)
before changing settings; do not infer the active filename from `opencode.db`
examples or silently switch history after a release-channel correction.

## 3. Deploy components, then apply host configuration

After the separately authorized release is available, use the existing command:

```sh
mkchad-release --release TAG --image /absolute/staged/nvim_container_x86.sif
```

The deployer retains its ordinary locks, inactive-service requirements, exact
checkout admission and dirty-work protection. Success is still
`configuration-pending`: it does not mean the native prefix or Schumann source
configuration has been applied. OpenCode is configuration-owned here; no claim
is made that this base SIF embeds v2.

In the selected x64/Node24 `nvim_shell`, check the writable prefix and install the
verified OpenCode tarball, locally prepared controls tarball and usage package
using the exact commands in `config_files/docs/opencode-v2.md`. This replaces
packages in that selected prefix, so retain its coherent original first.
Apply Schumann's source settings through its existing independent configuration
procedure and preserve its encrypted/materialized server settings. Do not copy
the trial password, OAuth database or trial paths into production. Update only
the declared editor plugin through Lazy; retain the existing lazy-lock file.

## 4. Activate and accept the selected generation

Start through the managed lifecycle owner, not native daemon discovery or
replacement. Check the selected full `2.5.1-mkchad.2` version, TLS/CA and paired editor/TUI
identity. Allow the first CE package preparation to settle; if the native TUI
shows its transient unavailable-location warning, restart the client after
resources are ready rather than moving/resetting the session.

Repeat the already successful host checks on the selected production copy:
small authorized provider prompt, editor delivery, inspection/re-sync, idle
reload with retained history and a subsequent prompt. Confirm controls and usage
load from the installed native entries. Provider traffic requires the user's
authorization; no preparation check submits a prompt.

## 5. If acceptance fails

Stop the candidate with its lifecycle owner. Retain divergent v2 history and
diagnostics. Restore the coherent retained v1 runtime prefix, configuration,
client selections and full original database/sidecar/credential set together;
validate v1 reopen before resuming work. Do not downgrade the migrated database
in place, merge partial restores or guess missing retained material. Keep both
histories until the operator chooses their retention/disposition.

These are tested preparation boundaries and an explicit operator procedure,
not an autonomous production migration or rollback command.
