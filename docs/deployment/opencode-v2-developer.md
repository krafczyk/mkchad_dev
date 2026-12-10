# Install v2 through the developer workflow

The parent repository and configuration source both use `mkchad-v1-2`.
No release tag or `mkchad-release` invocation is needed. By default this workflow
installs the selected checkouts, image and host tools while preserving installed
OpenCode runtime packages. Native npm package installation requires selecting
`opencode-runtime` or using `--install-runtime`. Source configuration application
and service activation remain the operator's responsibility.
Use Python 3.11 or newer, consistent with the installed database utility.

## Prepare a clean checkout

Update the parent branch and initialize the recorded component revisions:

```sh
git switch mkchad-v1-2
git pull --ff-only origin mkchad-v1-2
git submodule update --init --recursive
```

The developer command accepts clean committed child HEADs, including detached
submodule HEADs. It does not require a release tag or published local child
commits. By default it does not read `deploy/opencode-runtime.json` or require
OpenCode source to match that file's artifact selection. With `opencode-runtime`
selected (or `--install-runtime`), it also records `opencode` source identity and
snapshots the needed `opencode-project-reload` and `config_files` public inputs.
Only that explicit
package-install mode requires their selected artifacts to correspond to those
source revisions; update the matching artifact selection before using it.

The current source selection is OpenCode `2.5.1-mkchad.2` at
`52b6903f6f9fdad824f2ff16c033b2c69051aabf`, paired with CE `ecb9aad2`
and direct controls `aada22b` (CI/bootstrap correction; runtime bytes unchanged).
Runtime archive/binary hashes and the controls
preparation helper select the same qualified artifacts.
The parent remains on `mkchad-v1-2`; OpenCode's branch hint intentionally follows
the published `mkchad-2.5.1` release branch, CE follows `mkchad`, and Commander
follows `mkchad-v1-2`. Recursive submodule update uses exact parent gitlinks,
not branch-tip inference. The source/artifact inventory and verification limits
are in [qualification](opencode-v2-qualification.md#current-source-selection-2026-12-10).

Unselected children may be dirty or uninitialized. If a selected child contains
unrelated work, use a fresh clone rather than copying that dirty tree or resetting
it. A recursive clone of this parent branch obtains the recorded v2 database-tool
revision independently of any
concurrent v1 checkout:

```sh
git clone --branch mkchad-v1-2 --recurse-submodules \
  git@github.com:krafczyk/mkchad_dev.git /your/chosen/mkchad-v2-deploy
```

## Rehearse migration before changing production

A repository copy contains source code, not the production session database.
For a real-data rehearsal, stop the original service with its lifecycle owner,
then retain a coherent copy of the declared v1 main/auxiliary databases,
sidecars/absences, credentials, configuration and referenced files. Preserve
that retained set unchanged and make a separate working copy for migration.
Use separate HOME/all XDG/cache/runtime/service roots and an explicit database
path so the copy cannot fall back to production state.

The existing `deploy/opencode_v2_rehearsal.py --compiled` driver exercises
generated fixtures only; it does not accept an arbitrary production-copy path.
Its successful source-to-output accounting and exact rollback are described in
[migration](opencode-v2-migration.md). Running it from a copied checkout does not
turn it into a test of the operator's actual history. A copied-data migration
run needs its explicit copy location, declared inputs and authorization before
native migration, preservation comparison and reopen checks. It is a separate
step; the installer below never opens or migrates a session database.

A copied database can still refer to original project/attachment paths. Keep the
initial migration check free of prompts/tools, account for those references and
confirm the session's location before using a copy interactively. Do not bulk
replace stored paths or project IDs as a substitute for supported placement.

If production resumes writing after the rehearsal snapshot, that snapshot is
not the final cutover database. Retain a fresh quiescent cutover set and migrate
its working copy so newer sessions/messages are not left behind.

## Install the developer components

From the clean parent checkout on the host, using the tested CPU profile:

```sh
MKCHAD_GPU=none ./deploy/mkchad_develop.py \
  --image "$(realpath "$HOME/containers/neovim.sif")"
```

Use the actual tested SIF. An identical active image is reused without image
mutation. Ordinary dirty-work, lifecycle and build locks remain in effect.
The default command stages selected clean local checkouts and installs/verifies
component checkouts, the image when needed and host tools. It preserves installed
OpenCode, controls and usage packages, even when the runtime selection file is
stale or malformed. It does not build or install the local OpenCode source.

### Select particular components

Use `--install-component NAME[,NAME...]` to replace the default selection with
only the named install groups. Names are case-sensitive; spaces around names
are ignored. The option can be repeated, and duplicate names are installed once.
Unknown names and empty entries are rejected before deployment starts.

| Name | Installed scope |
| --- | --- |
| `mkchad` | MkChad configuration checkout; preserves server settings and lazy-lock files. |
| `msk_containers` | Container checkout, host launchers and supplied image; also selects its required `container_tools`. Requires `--image`. |
| `container_tools` | Nested tools checkout and compiled host executable. Standalone updates require an already-installed `msk_containers` checkout. |
| `opencode-db` | Database-tool checkout and host launcher; does not open session databases. |
| `opencode-runtime` | The existing OpenCode, project-reload and usage package group from `deploy/opencode-runtime.json`. Standalone installation requires installed launchers and an active image. |

For example, update only MkChad and the database utility, without an image or
runtime package update:

```sh
./deploy/mkchad_develop.py --install-component mkchad,opencode-db
```

Or update only the runtime package group on an existing installation:

```sh
MKCHAD_GPU=none ./deploy/mkchad_develop.py --install-component opencode-runtime
```

Unselected checkouts and host tools are not validated or installed; unrelated
local work in those components is left untouched. Deployment locks and dirty-work
protection still apply. Configuration, `msk_containers` launchers, image and runtime
package changes require an inactive managed service. `opencode-db` and
`container_tools` can be installed or updated while the service is running,
individually or together:

```sh
./deploy/mkchad_develop.py --install-component opencode-db
./deploy/mkchad_develop.py --install-component container_tools,opencode-db
```

These utility/tool-only selections skip lifecycle status and missing-lifecycle
partial-target checks; `--replace-partial` is not required. In mixed selections,
only runtime-affecting changes require inactivity: updating these tools alongside
already-compliant runtime components is allowed, but selecting a runtime update
with them does not bypass the stop requirement. Standalone `container_tools` still
requires an installed `msk_containers` checkout. The result
lists effective `selected_components`, including automatic dependencies.
`--image` is accepted only with `msk_containers`; omit it for other selections.
Configuration-owned components such as `opencode.nvim` and `compound-engineering`
are not install groups here and continue to use their own installation procedure.

Without `--install-component`, the default remains all four checkout groups
(`msk_containers`, `container_tools`, `mkchad`, `opencode-db`), with `--image`
required and runtime packages preserved. `--install-runtime` adds
`opencode-runtime` to either that default or an explicit selection.

### Explicitly install selected runtime packages

For a first runtime installation or an intentional package update, retain the
current writable npm prefix/configuration/data for rollback and stop the
production generation before changing its packages. Then add the explicit flag:

```sh
MKCHAD_GPU=none ./deploy/mkchad_develop.py \
  --image "$(realpath "$HOME/containers/neovim.sif")" --install-runtime
```

This mode requires `deploy/opencode-runtime.json` and uses exactly its selected
artifacts, not an inferred version from the checkout or installed binary. The
checked-in selection may be older than your installed runtime; review it before
opting in to avoid a downgrade. Source/artifact correspondence and integrity
checks remain enforced. With the flag, the command:

1. Stages selected clean local checkouts and public runtime sources.
2. Prepares digest-checked OpenCode/usage archives and the controls tarball.
3. Installs/verifies component checkouts, the image when needed and host tools.
4. Uses the normal `nvim_shell` bootstrap and real Node/npm to install the three
   local archives in `linux-x64-node24`, with lifecycle scripts disabled.
5. Verifies the selected prefix bytes and records package/source evidence in the
   developer result. A compliant prefix skips package download/installation.

Network access is needed for public package preparation and npm dependencies on
the first package update. Neither mode starts a server, submits a prompt or
performs migration. Failures retain the existing developer log/result and earlier
successful work; repair the reported step and rerun. There is no deployment
`--dry-run` flag: an isolated target rehearsal is distinct from installation.

## Apply configuration and activate

Independently update the main configuration checkout:

```sh
git -C "$HOME/config_files" fetch origin
git -C "$HOME/config_files" switch mkchad-v1-2
git -C "$HOME/config_files" pull --ff-only origin mkchad-v1-2
```

Use its existing installation/materialization procedure to apply host settings.
Preserve the managed password/TLS configuration and existing lazy-lock entries;
update only the declared editor plugin with `:Lazy update opencode.nvim`. Do not copy trial paths, trial password
or trial session/credential database into production.
Quit the old Neovim/TUI and restart them after configuration/plugin updates;
already-loaded clients retain their startup configuration.

### Pin the authoritative database

The migrated Schumann installation treats `opencode-stable.db` as authoritative
history, retained from its earlier `stable`-channel installation. The selected
`.2` release workflow builds the `latest` channel, whose native default is
`opencode.db`. The earlier release-policy mismatch is tracked in
[krafczyk/opencode#1](https://github.com/krafczyk/opencode/issues/1).
Retain explicit database selection; do not rename history or fall back to an
older `opencode.db` when changing package/channel identity.

With the updated MkChad lifecycle and host launchers, add the following setting
to the existing protected mode-0600
`~/.config/mkchad/opencode-server.json`, retaining its password, port and TLS
settings:

```json
{
  "password": "your-existing-password",
  "database": "opencode-stable.db",
  "tls_proxy": true
}
```

This is the managed server settings file, not native `opencode.jsonc`. A nonempty
`OPENCODE_DB` environment variable overrides `database`; unset that override to
use the file. Relative filenames resolve inside OpenCode's XDG data directory,
while absolute paths are used unchanged. Startup never renames or migrates a
database. Restart clients to load changed settings and stop the old backend
before intentionally activating a different database. No live settings file is
modified by these source changes.

After any separately authorized copied-data migration has been accepted, activate
through the lifecycle owner and repeat the already successful host checks:
TLS/version, provider prompt, editor context, inspection/re-sync and idle reload
with retained history. Keep the coherent original until rollback retention is
decided. Rollback restores that original runtime/config/data set together, not
v1 on a migrated database. See [adoption](opencode-v2-adoption.md) for retention
and recovery details; its release-tag instructions apply only to tagged release
deployment, not this developer path.
