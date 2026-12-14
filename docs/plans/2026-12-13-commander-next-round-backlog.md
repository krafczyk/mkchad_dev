# Commander: next implementation round

Status: incorporated into the [canonical implementation plan](2026-12-06-001-feat-commander-mesh-implementation-plan.md)
on 2026-12-14. Retained as the historical record of the agreed changes, not a
second implementation specification. This planning update does not start implementation.

| Backlog item | Canonical requirements | Implementation units |
|---|---|---|
| 1. Running-node version | R13 | U14 |
| 2. Test efficiency | R14 | U17 |
| 3. Entry-selection clarity | R15 | U16 |
| 4. Two-way control and permissions | R16–R17 | U18–U19 |
| 5. Canonical managed slot | R18 | U15 |
| 6. Simple shell | R19 | U21, using U20 |
| 7. Owned-master reuse | R20 | U20 |

Unchosen interface spellings below reflect the discussion at capture time.
The canonical plan now proposes additive `--local-entry` selection and
`node add --two-way`; it preserves the existing default-entry policy.

## 1. Query a mesh node's running server version

Proposed interface:

```sh
mkchad-commander node version mahler
mkchad-commander node version mahler --json
```

- Query the selected node through existing verified mesh connections.
- Do not initiate SSH authentication, installation, startup, or reconnection.
- Report the running server's actual release, never an installed CLI version.
- Provide JSON output suitable for scripts, with the queried server's identity.
- Clearly report unreachable nodes, ambiguous aliases, and missing version data.
- Cover direct and relayed queries, failure cases, and absence of side effects.

## 2. Improve test-suite efficiency and runtime

- Establish a measured baseline: compilation, fixture setup, individual tests,
  and total suite duration. Separate cold-build and warm-run costs.
- Investigate slow tests, repeated setup, fixed sleeps, and unnecessarily long
  timeout paths.
- Prefer bounded readiness checks over fixed delays where appropriate.
- Use focused tests during development and one broad closeout run; follow the
  workspace's affected-subsystem recovery policy when failures occur.
- Consider bounded parallelism only where test isolation and host policy permit
  it. Do not run competing resource-intensive suites.
- Record before/after timings under comparable conditions.
- Preserve coverage, failure-path checks, isolation, and safety assertions.
  Do not make the suite appear faster by silently skipping tests or weakening
  verification.

## 3. Make local-versus-named-entry selection understandable

Observed on Mahler: `node add matthew@schumann --alias schumann` successfully
created a verified peer through Mahler's local server. A subsequent
`client mesh graph` instead selected the saved default entry `schumann` and
reported it offline. Explicitly selecting Mahler's local control socket exposed
the working mesh, as confirmed by the operator.

- Treat this as a usability issue, not a failed node add or broken mesh.
- Make it clear which entry/server a command selects, why it selects it, and
  how that differs from the local origin used by `node add`.
- Provide understandable diagnostics and recovery guidance when an offline
  saved entry masks an otherwise healthy local mesh.
- Explore selection visibility, default-selection behavior, and a convenient
  explicit local selection that does not require finding a socket path.
  **The right approach remains undecided; no interface or policy is chosen yet.**
- Cover a healthy local mesh with an offline saved default, both entry paths
  healthy, and fresh-terminal behavior. Verify the reported graph's entry.
- Avoid unannounced target changes, implicit SSH logins, or replayed mutations;
  usability improvements must preserve clear target selection and safe failure.

## 4. Optional two-way control peering over one SSH connection

- Allow an explicit `node add` option to establish both logical control
  directions during the original authenticated SSH setup. The option's spelling
  is not chosen yet.
- Use the same SSH transport for forward and reverse private control paths,
  subject to supported OpenSSH features and site forwarding policy; do not
  require a second SSH authentication merely to establish reverse control.
- Verify both actual server identities and serving generations before publishing
  either direction. Never expose the local-only helper endpoint.
- Track two logical peer directions separately from the single underlying
  transport and its owner. Report shared failure/lifetime dependencies and
  preserve unrelated claims when one direction is released.
- Associate permission information with each logical connection/direction.
  The agreed default is to allow requests from other authorized nodes in the
  mesh, with an option to restrict that network/relayed access per connection.
  This does not authorize arbitrary hosts or remove authentication.
- Distinguish control access, relay permission, and session-execution permission
  in the policy/capability model. A reverse control path is not automatically
  a reverse SSH login or permission to execute a shell.
- Test both-direction discovery and hello, policy refusal, partial setup,
  concurrent setup, connection loss, and scoped teardown without duplicate
  transports or unintended additional authentication.

## 5. Coherent discovery of the unique managed server and its sockets

- Make `node add`, `node start`, local client hello, peer hello, and entry
  location agree on the canonical managed server for an actual OS node/account.
- Reconcile normal configuration, detached-policy runtime, bootstrap-generated
  settings, and locator hints so callers do not need to discover socket paths
  manually or accidentally select a second managed slot.
- Preserve deliberate explicit runtime overrides; do not silently redirect an
  explicit selection or confuse a saved named entry with the local server.
- Keep runtime sockets node-local even with shared homes. An SSH alias, DNS
  destination, forwarded socket, and actual ServerKey are distinct.
- Treat recorded locations as hints: verify the protected live endpoint, full
  ServerKey, and generation. Do not scan arbitrary sockets, adopt stale
  resources, or unlink conflicting endpoints to make discovery succeed.
- Test local and peer access to the same generation across fresh shells,
  policy/XDG differences, generated configurations, shared-home nodes, stale
  hints, and concurrent startup. Coordinate this work with item 3's selection UX.

## 6. Simplified shell interface

Proposed interface:

```sh
mkchad-commander shell mahler
```

- Resolve a node through the selected mesh and present a simple interface over
  the existing session machinery, rather than requiring hand-written target
  configuration or raw socket selection for the normal managed-node case.
- Preserve target/account verification, connection permissions, PTY behavior,
  terminal restoration, resize, exit status, and no replay after uncertain
  execution.
- Prefer eligible existing Commander-owned connections using item 7's reuse
  contract. Clearly explain an unavailable or disallowed session.
- Preserve the requested X11 behavior; do not silently disable forwarding or
  use another requester's/master's display to achieve connection reuse.
- Initial scope is a simple shell interface and direct eligible-master reuse.
  Relayed and reverse shell execution remain separate follow-on work; item 4's
  two-way control alone must not advertise those session capabilities.

## 7. Reuse Commander-owned masters for subsequent sessions

- Make managed connection selection and retention defaults explicit when
  `node add` establishes a connection. Record which session/forwarding
  capabilities that authenticated connection can actually provide.
- Commander session commands should prefer an eligible existing managed
  ControlMaster instead of opening a fresh SSH connection. This does not
  require rewriting global SSH configuration or redirecting unrelated `ssh`
  invocations.
- Bind reuse to the verified owner, actual destination/account, direction,
  connection instance, and relevant server generation and permissions, not
  merely a matching alias or a control-socket pathname.
- An eligible reused shell must perform zero new SSH authentications.
  If the master disappears or becomes unsuitable, report that fact rather
  than silently falling back to a new login. Authentication/reconnection must
  remain an explicit operation.
- Closing one shell must not tear down the shared master or unrelated sessions
  and forwards; connection lifetime and claim ownership remain separate.
- Keep display eligibility separate from transport reuse. OpenSSH multiplexing
  inherits the master's display context, so X11 reuse needs requester-specific
  proof rather than an assumption based on a healthy master.
- Test multiple shells, master loss/replacement, account or permission mismatch,
  unsupported capabilities, terminal loss, and zero-authentication reuse with
  unrelated traffic preserved.
