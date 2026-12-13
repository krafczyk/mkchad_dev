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
