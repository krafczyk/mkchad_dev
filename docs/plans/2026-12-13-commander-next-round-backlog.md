# Commander: next implementation round

Status: backlog only; implementation has not started. This records the agreed
changes, not an implementation-ready plan.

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
