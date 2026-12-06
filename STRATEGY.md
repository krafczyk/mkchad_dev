---
name: mkchad-commander
last_updated: 2026-10-24
---

# mkchad-commander Strategy

## Target problem

Developers working across client machines and HPC systems must manually reconstruct SSH routes, tunnels, tmux sessions, services, and work state when clients or temporary resources disappear. Site variability and short-lived compute make that reconstruction difficult to standardize.

## Our approach

Build `mkchad-commander` as a standalone application through independently useful vertical slices that build on SSH, tmux, and Slurm. Roll out only what proves useful, preserve bounded and safe failure behavior, and let each slice inform the next.

Prioritize SSH connectivity, authentication reuse, service tunnels, and lightweight named-session access. Some target HPC systems require interactive password or MFA authentication rather than SSH keys. Let OpenSSH handle that authentication and reuse a live authenticated connection from a persistent host when available.

Commander orchestrates OpenSSH setup, including control masters and adding or removing connection routes from within Commander. OpenSSH provides authentication and tunnel transport; Commander supplies the connection configuration, coordination, and lifecycle management around it.

Continue Commander design work on `mkchad-v1-2` in the [server and client pseudocode draft](docs/plans/mkchad-commander-server-client-pseudocode.md). The [SSH and named-session connection plan](docs/plans/2026-08-04-001-feat-mkchad-commander-existing-worker-connection-plan.md) describes future increments, not currently implemented capabilities. The development baseline for most other workspace components remains `mkchad-v1`.

## Who it's for

**Primary:** Developers moving among client machines and temporary HPC resources - they use `mkchad-commander` to keep remote work accessible and recoverable without manually reconstructing its topology.

## Tracks

### SSH connectivity, tunnels, and named-session access

Connect through named OpenSSH sites, reuse authenticated connections, and forward selected services. Find and attach to an exact tmux session name, or create the missing session with an initial working directory and optional startup command. Existing sessions retain their state; Commander does not reconstruct their full environment.

Support configurable client → persistent relay → remote host/cluster routes. Client → Schumann → Delta is the first use case, not a host-specific architecture: another computer with control masters can replace Schumann, and another cluster can replace Delta. A persistent upstream SSH connection can survive client detachment.

Treat authentication, persistent terminals, and client-facing forwards as distinct lifetimes. A surviving tmux session does not prove that its SSH connection is alive. Clipboard access should follow the attached client where supported; evaluate OSC 52 through nested tmux before introducing X11-specific machinery. An existing SSH master cannot automatically retarget its X11 display to a newly attached client.

_Why it serves the approach:_ It removes repeated login and tunnel setup while keeping each increment useful on its own.

### Distributed servers and worker discovery

Build a distributed system of `mkchad-server` instances. Each server enumerates workers on its local machine and can connect to other servers to exchange service and inventory information. A server running on the client connects to the longer-lived Schumann server and exposes its view of available workers, their nodes, services, and available resources, including information learned from other servers with its origin and freshness retained.

Servers coordinate discovery and connections; OpenSSH carries terminal and service traffic. Establish this architecture incrementally, without requiring every role in the earliest SSH slice. Session creation supplies an initial directory and command; full workspace snapshots and environment recovery are outside the current direction.

_Why it serves the approach:_ It makes remote work easier to locate and enter without requiring general environment management.

### HPC orchestration and coordination

Build toward Commander detecting existing deployments, deploying missing components, and setting up server connections and SSH routes. Extend this into cluster/resource discovery and later Slurm allocation workflows, compute-node server startup, and worker-initiated expansion.

Once an end-to-end detect/deploy/connect workflow works, refine connection-management logic using that experience. This discovery, deployment, and orchestration work comes before clipboard integration; OSC 52 and any necessary clipboard/X11 bridge remain a later increment.

_Why it serves the approach:_ It establishes a working distributed setup before investing in connection-management refinements and clipboard polish.

## Not working on

- Layered configuration bundles, configuration synchronization, and `mkchad-commander`-managed secret delivery.
- Full tmux topology capture/restore, arbitrary environment reconstruction, process-memory recovery, or editor-session restoration as part of the current roadmap.
- Advanced tmux independent-view or takeover policies as prerequisites for SSH connectivity.
