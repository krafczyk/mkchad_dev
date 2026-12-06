---
title: mkchad-commander SSH and Named-Session Connection Roadmap
type: feat
date: 2026-08-04
last_updated: 2026-10-24
topic: mkchad-commander-existing-worker-connection
artifact_contract: ce-unified-plan/v1
artifact_readiness: requirements-only
product_contract_source: ce-brainstorm
execution: code
---

# mkchad-commander SSH and Named-Session Connection Roadmap

**Initial delivery scope (December 2026):** The [working pseudocode](mkchad-commander-server-client-pseudocode.md) supersedes the worker-based requirements and acceptance examples below for the initial implementation. Plan against clients, servers, named sessions and explicit forwarding endpoints only. The October roadmap is retained as design history; worker discovery, registration and lifecycle are not initial deliverables.

## Direction Update — 2026-10-24

This revision records the eventual target and an incremental delivery order. It
supersedes the original requirement to prove every role in the first slice, the
advanced tmux attachment policies, and the exclusion of relay hosts and
server-to-server discovery. The target architecture is a distributed system of
servers that enumerate local workers and exchange service/inventory information
with other servers. Schumann → Delta is the first relay use case, not a fixed
topology. These are requirements and research notes, not implemented capabilities.

The active direction is SSH connectivity and tunneling, with tmux limited to
finding and attaching to named sessions or creating a missing session with an
initial directory and optional startup command. Full environment management and
session snapshot/restore are outside this roadmap. Continue design work in the
[server and client pseudocode draft](mkchad-commander-server-client-pseudocode.md) on `mkchad-v1-2`.

## Goal Capsule

- **Objective:** Incrementally deliver Commander-managed SSH routes and control masters, service tunnels, lightweight tmux access, and distributed server/worker discovery. Client → Schumann → Delta is the first configurable relay use case.
- **Product authority:** `STRATEGY.md` owns the SSH-first direction; this roadmap records the connection contract and delivery stages.
- **Delivery boundary:** Eventual client support remains Linux x86_64, Linux ARM64, and ARM64 Termux; remote roles target Linux x86_64 and Linux ARM64. Each implementation slice must identify the platforms it actually verifies.
- **Open blockers:** Resolve the relevant interactive defaults, authentication/retry behavior, route/master ownership, peer inventory semantics, and deployment behavior before planning the affected increment. Clipboard questions apply to the later clipboard increment.
- **Stop conditions:** Stop rather than weaken the contract if discovery and attachment cannot be guaranteed to reach the same authenticated node, worker liveness cannot be distinguished from stale state, or lifecycle safety cannot be established under the workspace threat model.
- **Release stop condition:** Do not claim Termux support from Linux ARM64 or cross-build evidence alone; the Android/Bionic client must pass a smoke test under real ARM64 Termux.

---

## Product Contract

### Summary

The user selects a named site or work target and lets Commander arrange OpenSSH
connections, selected service forwards, and access to a named tmux session.
Remote discovery grows into a distributed server network: each server enumerates
local workers and shares its services and inventory with connected servers. A
client-side server connects to a longer-lived server to see available workers,
their nodes, services, and resources. Configurable persistent relay hosts can
retain authenticated cluster connections while client devices disconnect or
change. Commander interacts with OpenSSH to add/remove routes and establish,
inspect, and reuse control masters; OpenSSH performs authentication and carries
the traffic.

### Problem Frame

Developers working across client machines and HPC systems must know which host, tmux session, service ports, and SSH forwarding arguments make up a working remote environment.
Connecting another client device or rebuilding a lost terminal setup requires repeating that knowledge by hand.
Some target HPC systems do not permit key-based SSH authentication, requiring
interactive passwords or MFA. Repeating authentication for every terminal,
discovery command, or tunnel is disruptive. A persistent connection can reduce
those exchanges, but it does not make authentication permanent or automatically
move X11 forwarding to a newly attached client.

### Key Decisions

- **Deliver independently useful SSH increments toward distributed servers and workers.** The server/worker distinction is part of the target architecture; complete deployment is not a prerequisite for the first usable SSH slice.
- **Discover local workers and exchange inventory between servers.** Every server accounts for workers on its own machine, and can learn about other nodes through connected servers. The client also runs a server and can query the longer-lived relay's view.
- **Keep servers out of the terminal/service data path.** Servers exchange control and discovery information and arrange connections; OpenSSH provides terminal transport and service forwarding.
- **Grow manual setup into detection, deployment, and connection setup.** Early components may be preinstalled, but automatic setup is an explicit later milestone. Refine connection-management logic after the end-to-end setup flow works.
- **Provide an interactive CLI and stable JSON control contract.** (session-settled: user-directed — chosen over a presentation-only CLI, immediate TUI, or immediate web UI: future interfaces need a machine-readable product model.)
- **Use minimal tmux operations.** Find an exact session name and attach without detaching existing clients, or create it with an initial directory and optional startup command. Do not reinitialize an existing session.
- **Support configurable persistent SSH relays.** A relay can be any configured computer with usable control masters, and its destination can be any configured remote host or cluster. A named Schumann connection session containing a Delta master is the first validation case. Client attachment and service forwarding are separate from the retained upstream connection.
- **Leave authentication with OpenSSH.** Present password, MFA, and host-verification interaction through a real terminal; Commander does not collect, store, or replay passwords.
- **Manage SSH setup from Commander.** Operators can add/remove routes within Commander. Commander translates these choices into OpenSSH connection, control-master, and forwarding operations rather than requiring the operator to assemble them manually.
- **Separate clipboard research from X11 forwarding.** Evaluate OSC 52 for terminal clipboard writes; remote clipboard reads and graphical X11 applications remain explicit questions.
- **Forward worker-declared services.** (session-settled: user-directed — chosen over user-entered ports, forwarding everything, or a fixed OpenCode service: connection behavior should use named work-set capabilities.)
- **Support x86_64 and ARM64 environments.** (session-settled: user-directed — chosen over x86_64-only delivery: the real environment includes ARM64 Termux clients and ARM64 HPC systems.)

### Actors

- A1. **Operator:** Selects a site or work target and services, answers OpenSSH prompts, and interacts with the terminal and local endpoints.
- A2. **Commander client interface:** Presents interactive or JSON results, manages route definitions, and requests discovery and connection setup through the client-side server as that architecture is introduced.
- A3. **mkchad-server:** Runs on a client, relay, headnode, or other machine; enumerates local workers and resources, connects to peer servers, and exchanges service/inventory information. It retains the origin of information learned from peers.
- A4. **Worker:** A named local work-set with a stable identity, node, tmux session, declared services, and resource information. Each worker is enumerated by a server on its machine; a server may also advertise workers learned from peer servers. Basic named-session access need not initially require a worker daemon.
- A5. **OpenSSH:** Authenticates the remote host, carries the terminal connection, and owns local port forwarding.
- A6. **tmux:** Provides named persistent terminals on configured relay and work nodes.
- A7. **Persistent relay host:** A configurable computer that retains upstream OpenSSH masters and optional connection sessions independently of attached clients; Schumann is the first example.

### Server, Worker, And Route Model

- **Server:** A local inventory and connection-coordination role, referred to as
  `mkchad-server`. This name does not yet settle executable packaging or protocol
  design. The older plan's manager role is replaced by this server role.
- **Worker:** A local work-set, distinct from a server. Worker enumeration includes
  node identity, available resources, liveness, and services. Resource types and
  the distinction between node capacity, allocations, and currently available
  resources must be defined during implementation planning.
- **Peer connection:** A server-to-server control/discovery relationship. A
  server's inventory may include information learned from peers; it must identify
  the originating server/node and distinguish current local observations from
  stale, unknown, or unreachable remote information.
- **Route:** A Commander-managed definition of how to reach a server, node, or
  service through configured SSH connections/relays. Operators can add and remove
  routes through Commander. A route definition, a live control master, and an
  active service forward are related but distinct resources.
- **Control master:** An OpenSSH transport resident on the machine that started
  it. Commander sets up and coordinates its use and lifecycle, including reuse of
  existing masters where supported, while OpenSSH owns authentication and bytes.

In the first distributed discovery flow, the operator starts `mkchad-server` on
the client and connects it to the longer-lived Schumann server. The client then
sees Schumann's enumeration of workers, their nodes, resources, and services,
including information Schumann has learned from other servers. Other machines
and clusters must fit the same roles without host-specific logic.

### First Relay Use Case And Learnings

```text
Client (mkchad-server)
  └─ OpenSSH + server peer connection → Schumann (mkchad-server)
                  └─ tmux: delta_connection
                       └─ OpenSSH ControlMaster → Delta headnode
                                                   └─ mkchad-server
                                                       + local workers/services
                                                       + peer server inventory
```

- On first use, create and attach the missing Schumann connection session so the
  operator can answer Delta's normal OpenSSH authentication prompts.
- The names in this example are configuration values. The same workflow must
  support a different persistent computer and a different destination cluster.
- On later use, attach the existing session and reuse the live master from
  Schumann for additional commands and forwards. The control socket resides on
  Schumann; merely using `ProxyJump` from the client does not reuse that
  authenticated Schumann-to-Delta transport.
- The control socket enables authentication reuse; tmux retains the interactive
  terminal. `ControlPersist` is another OpenSSH mechanism for retaining a master
  without an attached terminal and may inform later implementation choices.
- A live tmux session is not evidence of a live SSH master or a reachable Delta
  service. Expired or broken connections require observable failure and a fresh
  interactive login when needed; persistence does not defeat site time limits.
- Service forwards may require both Client → Schumann and Schumann → Delta
  legs. Define ownership and cleanup per client so disconnecting one client
  neither terminates the shared master nor removes another client's forwards.
- Reattaching tmux does not renegotiate X11. Multiplexed SSH sessions use the
  master's display, and changing `DISPLAY` alone neither repairs the transport
  nor updates existing process environments. Client-following X11 needs a
  separate design and must not be promised by authentication reuse.
- OSC 52 can carry clipboard writes through the attached terminal, including
  nested tmux with appropriate capabilities/settings at each layer. Normal
  terminal paste is distinct from a remote application's on-demand clipboard
  read. Terminal support, multiple attached clients, and read semantics need
  verification before claiming client-following clipboard behavior.

### Incremental Delivery Order

These are proposed implementation boundaries toward the agreed target. Plan and
verify each increment separately; later architecture must not block an earlier
useful slice.

1. **Named SSH and minimal tmux access.** Connect through an OpenSSH site alias,
   pass interactive authentication through the terminal, and attach to or create
   a named session with an initial directory and optional command.
2. **Configurable relay authentication and routes.** Manage routes and control
   masters from Commander, starting with Schumann → Delta but allowing other
   relay hosts and clusters. Distinguish healthy masters from stale tmux sessions
   and support explicit reauthentication after connection loss.
3. **Distributed server discovery and service tunnels.** Start a client-side
   server and connect it to a longer-lived server. Enumerate local workers and
   exchange inventory/services across peer servers so the client sees workers,
   their nodes, and available resources. Expose selected services over the
   configured SSH routes with client-scoped endpoints and cleanup.
4. **Detection, deployment, and broader HPC orchestration.** Detect existing
   Commander components, deploy missing components, and establish server
   connections and SSH routes. Extend into cluster/resource and allocation
   discovery and later lifecycle operations through separately scoped work.
   Once the end-to-end detect/deploy/connect flow works, refine connection
   management using that experience, including master reuse, route changes,
   disconnections, and recovery. Basic route management is already in stage 2.
5. **Clipboard integration.** Verify OSC 52 through the actual terminal and
   nested tmux chain. Resolve remote-read and multi-client expectations; plan a
   clipboard bridge or X11-specific work only if the required workflow needs it.

### Requirements

Requirements apply as their corresponding increment is introduced. Distributed
servers and local workers are the target architecture; basic named-session
access can precede their full implementation. R19-R20 replace the original
independent-view and takeover requirements.

**Product and platform boundary**

- R1. Commander must deliver the incremental stages above as one standalone product with a distributed server/worker target architecture; full role implementation is not required for the earliest SSH stages.
- R2. The client must be available for Linux GNU x86_64, Linux GNU ARM64, and Android/Bionic ARM64 under Termux.
- R3. Remote server and worker components must be available for Linux x86_64 and Linux ARM64; the client-side server must support the eventual client platforms in R2.
- R4. Initial direct connections must operate under the operator's account without privileged installation; relay hosts and destination clusters must be configurable rather than fixed to Schumann and Delta.
- R5. Early components may be manually deployed and started before use; stage 4 must develop detection, deployment, and connection setup. Basic SSH and named-session access must not require a worker daemon.

**Site selection and control interface**

- R6. Commander must support named sites and application-managed SSH routes, including route addition/removal from within Commander. It must configure and invoke OpenSSH for routing and control-master operations while leaving authentication, host verification, and transport with OpenSSH.
- R7. The client must provide an interactive flow for site, named session or discovered work target, and optional service selection.
- R8. Inventory, liveness, service, and resolved connection information must also be available through a stable versioned JSON contract with no prompts, presentation control sequences, or terminal bytes mixed into the output.
- R9. When Commander control exchanges are used, they must detect incompatible peers before the dependent terminal attachment or forwarding begins; plain SSH/named-session access must not require these peers.
- R10. Control and discovery operations must be bounded and identify whether failure came from `mkchad-commander` validation, protocol handling, timeout, or SSH transport.

**Server inventory, worker accounting, and liveness**

- R11. Each discovered worker must have a stable identity, a user-facing name, node identity, resource information, a named tmux session, and declared services. Basic session access may use an explicitly configured name before discovery is available.
- R12. Each server must enumerate workers on its local machine as live, unavailable, or ambiguous and must not infer live authority from persisted process metadata alone.
- R13. A server must refuse usable connection metadata for an unavailable, ambiguous, or incompatible worker; peer-derived inventory must retain its origin and freshness rather than imply local validation.
- R14. A manually restarted server must rediscover and validate a local worker that remained alive without requiring that worker to restart.
- R15. A worker that dies must remain visible as unavailable with its identity and last safe descriptive metadata preserved.
- R16. Multiple clients must be able to inspect and connect to the same live worker without acquiring exclusive worker ownership.

**Terminal attachment**

- R17. Terminal and service connections must reach the selected worker's validated node through a Commander-configured route. Advertised inventory must not silently override the operator's configured SSH destination or host-verification policy.
- R18. Normal attachment must attach another tmux client to the exact named session without detaching existing clients.
- R19. If the exact requested session does not exist, Commander must support creating it with a configured initial working directory and optional startup command; failed or concurrent creation must not replace an existing session.
- R20. Attaching to an existing session must not change its directory, rerun a startup command, or reconstruct its environment. Configured commands are explicit executable configuration and must not be inferred from observed process state.
- R21. Disconnecting or interrupting a client must close only its attachment and client-owned forwards, preserving named sessions, any intentionally retained upstream master, and unrelated clients.
- R22. Discovery-server termination after attachment must not itself terminate the existing client terminal, tmux session, worker, or service forwards carried by OpenSSH.
- R23. Upstream SSH, work-target, or tmux loss must be reported with a bounded, observable failure once detected. A surviving relay session must not be presented as proof of upstream health; no automatic work-target recovery is implied.

**Service forwarding**

- R24. A worker service declaration must provide a stable name and enough credential-free endpoint information for the client to create an SSH local forward; each service remains responsible for its own authentication and authorization.
- R25. The user must be able to select zero, one, or multiple declared services when connecting to a worker.
- R26. The client must bind forwarded services to client loopback addresses only.
- R27. The client must choose an available local port by default, allow an explicit local-port override, and report each resulting local endpoint while it is active.
- R28. An unavailable requested local port must fail that forward clearly without silently substituting another port.
- R29. Independent clients must receive independent local forwards even when they select the same worker service.

**Safety and failure behavior**

- R30. `mkchad-commander` must delegate SSH authentication and host verification to OpenSSH and must not copy SSH credentials into its profiles, output, logs, or state.
- R31. A failed discovery, compatibility check, tmux attachment, or forwarding setup must not stop the server, worker, named tmux session, or unrelated client connections.
- R32. Automatic retries must be bounded and must not hide an unknown attachment or forwarding outcome.
- R33. Human-readable and JSON failures must identify the failed stage without interpreting localized SSH diagnostics as authentication or routing facts.
- R34. Interactive password/MFA authentication must remain in OpenSSH's terminal interaction. Commander must reuse a validated live master when configured, and clearly request interactive reauthentication when reuse is unavailable rather than replaying credentials.
- R35. Relay operation must separate shared-master lifetime from per-client attachments and forwards, track both forwarding legs, and avoid relying on stale process IDs or socket presence alone as proof of live authority.
- R36. Commander must not claim that tmux reattachment or master reuse retargets X11 to the current client. Clipboard integration must state verified write/read capabilities and behavior with multiple attached clients.
- R37. Servers must be able to connect to peer servers and exchange service and worker inventory information. A client-side server connected to a longer-lived server must expose that server's view of workers, their nodes, available resources, and services, including peer-learned information with its origin retained.
- R38. Inventory must distinguish local observations from peer-advertised information and represent unknown, stale, or unreachable resource/liveness information explicitly; it must not present advertised capacity as guaranteed current availability.
- R39. Route addition/removal must report affected connections, masters, and forwards. Removing a route must preserve unrelated resources and masters/forwards still shared by other routes or clients; behavior for active dependent connections must be defined before implementation.
- R40. Commander must interact with OpenSSH to establish, inspect, reuse, and manage the lifecycle of control masters on the appropriate hosts. It must distinguish application-owned resources from existing operator-owned masters before cleanup or termination.
- R41. The deployment increment must detect existing compatible Commander components, deploy missing components, and establish the intended server peer connections and SSH routes, reporting partial setup and failures without claiming end-to-end readiness prematurely.

### Key Flows

```mermaid
flowchart TB
  A[Select named site] --> B[Connect directly or through relay]
  B --> C[Authenticate interactively or reuse live master]
  C --> D[Select configured session or discovered work target]
  D --> F[Select declared services when available]
  F --> G[Prepare loopback forwards]
  G --> H[Attach named tmux session or create if missing]
```

- F1. **Interactive connection:** The operator selects a site, session or work target, and services; OpenSSH handles any authentication, and Commander reports active endpoints and attaches the terminal.
- F2. **Structured discovery:** An automation client requests JSON inventory; Commander returns versioned work-target, liveness, and service data without prompts or terminal control sequences. Required interactive authentication is a separate flow.
- F3. **Named-session setup:** An absent session is created with its initial directory and optional command; an existing session is attached without reinitialization or detaching others.
- F4. **Relay reuse:** A client connects through a configured persistent host and attaches its connection session. The live upstream master is reused for discovery and tunnels; a dead connection is reported and a new interactive login can be requested. Schumann → Delta is the first example.
- F5. **Server restart:** A server dies while a local worker remains alive; after restart, it rediscovers and validates that worker, which becomes connectable without restart.
- F6. **Unavailable worker:** A worker dies; its server retains its identity as unavailable, excludes it from connection choices, and rejects direct connection requests for it. Peer servers must not continue presenting stale advertisements as live authority.
- F7. **Distributed inventory:** The operator starts a client-side server and connects it to Schumann's longer-lived server. The client sees local and peer-learned workers, their originating nodes, resources, and services, with stale/unreachable information identified.
- F8. **Route management:** The operator adds or removes a route inside Commander; Commander applies the appropriate OpenSSH control-master and forwarding operations and reports dependencies and the resulting connection state.
- F9. **Detect/deploy/connect:** Commander detects remote components, deploys those that are missing, and sets up the selected server connections and SSH routes. Once this complete flow works, subsequent work refines connection-management logic before clipboard integration.

### Acceptance Examples

- AE1. **Covers R5-R13, R17-R18, R24-R29.** Given a named site has compatible remote discovery and a live work target, when the operator selects that target and two declared services, then Commander allocates two loopback ports, reports their endpoints, and attaches the named tmux session on the validated node.
- AE2. **Covers R8-R10, R33, R38.** Given a compatible server with live and unavailable workers, when inventory is requested in JSON mode, then the output is one versioned structured result with origin, node/resource information, distinct liveness/freshness states, and no prompts, presentation control sequences, or terminal bytes.
- AE3. **Covers R16, R18, R29.** Given one client is attached with a forwarded service, when a second client attaches to the same named session and selects the same service, then both remain attached and each receives its own loopback endpoint.
- AE4. **Covers R19-R20, R31.** Given the requested session is absent, creation applies the configured initial directory and command once; a concurrent session-name collision or creation failure leaves the existing session untouched and reports the outcome.
- AE5. **Covers R18, R20-R21, R31.** Given the requested session already exists, attachment preserves its processes and directories, does not rerun the startup command, and does not detach other clients.
- AE6. **Covers R14, R22.** Given a worker and attached client remain alive while its discovery server is killed, when the server is restarted, then the existing terminal and forwards remain active and the server rediscovers the local worker.
- AE7. **Covers R12-R15, R38.** Given a known worker has died or its originating server is unreachable, inventory identifies the worker as unavailable or its information as stale/unknown; no new terminal or service route is opened using unvalidated liveness.
- AE8. **Covers R27-R28, R31, R33.** Given an explicit local-port override is already occupied, when connection preparation runs, then `mkchad-commander` reports a local-port conflict without changing the requested port or disturbing the remote worker.
- AE9. **Covers R9-R10, R30-R33.** Given the remote server is incompatible or an SSH operation fails, when the client queries it, then Commander reports the failed stage with bounded diagnostics, performs no dependent tmux attachment, and persists no SSH credential.
- AE10. **Covers R1-R4.** Given the supported client and remote-role distributions, when each runs on its matching platform, then the roles complete a compatible control exchange without a preinstalled language runtime or privileged installation.
- AE11. **Covers R21-R23, R31-R33.** Given an attached client loses its upstream SSH connection, work target, or target tmux server, Commander reports the affected path as unavailable and closes its affected client-owned forwards within the defined failure bound. A surviving relay session is not reported as a healthy Delta connection; unrelated sessions, shared resources, and services remain intact and no worker recovery starts.
- AE12. **Covers R30, R34-R35.** Given no usable Delta master exists on Schumann, the operator answers OpenSSH's password/MFA prompts through the attached connection session. Later commands reuse the live master without storing credentials; a dead master in a surviving tmux session is reported as unavailable and requires a new interactive login when needed.
- AE13. **Covers R21, R26-R29, R35.** Given two clients use the same Schumann-to-Delta master, disconnecting one removes only its owned forwarding resources and attachment; the master, persistent sessions, and other client's endpoints remain usable.
- AE14. **Covers R36.** Given a different client attaches to the persistent connection, Commander makes no X11-retargeting claim. Clipboard verification records whether remote copy reaches the intended attached terminal(s), whether remote reads work, and the required terminal/tmux capabilities.
- AE15. **Covers R4, R6, R34-R35, R40.** Given a different configured relay computer and cluster, the same authentication reuse and connection-session workflow works without Schumann/Delta-specific logic.
- AE16. **Covers R11-R13, R37-R38.** Given a client server connects to Schumann's server, and Schumann knows local workers and workers advertised by another server, the client can enumerate workers, originating servers/nodes, resources, and services. Peer loss or stale data is visible rather than silently reported as current availability.
- AE17. **Covers R6, R39-R40.** Given routes share an upstream master, the operator can add/remove a route within Commander and see its dependencies and outcome; removing one route preserves the master and forwards still used by another route/client, along with existing operator-owned resources outside the operation.
- AE18. **Covers R5, R9-R10, R41.** Given reachable nodes with a mix of existing and missing Commander components, detection/deployment/setup reuses compatible components, installs missing ones, and establishes the intended server connections/routes. Missing prerequisites, incompatibility, or partial deployment produce an actionable stage-specific outcome rather than a false ready result.

### Scope Boundaries

**Later roadmap increments**

- Component detection, remote deployment, and server/SSH connection setup belong to stage 4; manually provisioned components can support earlier stages.
- Cluster/resource and allocation discovery grow from the distributed inventory; Slurm allocation control and broader server/worker lifecycle operations require separately scoped implementation plans.
- Connection-management refinements follow the working end-to-end detect/deploy/connect milestone; clipboard integration follows this orchestration work.

**Deferred interfaces and transports**

- TUI, local web, editor, and native mobile interfaces.
- Mosh, public relays, overlay networks, and non-SSH transports.

**Outside this product increment**

- Proxying terminal or service bytes through Commander servers; peer control/discovery exchanges are part of the roadmap.
- Workspace snapshots, full environment recovery, shell history, scrollback, editor sessions, service-specific checkpoints, or restoring arbitrary process memory, file descriptors, or TTY kernel state.
- A server directly enumerating nonlocal workers as local observations; workers on other nodes are represented through their originating servers.
- Automatically reconnecting or recovering an unavailable worker.
- Independent-view and takeover attachment policies; full tmux topology or environment reconstruction.
- Automatic X11 display migration across clients; full graphical X11 support remains a separate decision after clipboard requirements are resolved.
- Layered configuration bundles, configuration synchronization, and `mkchad-commander`-managed secret delivery are outside the current strategy.

<!-- ce-section: work-relationships -->
### How This Work Fits Together

This roadmap owns SSH/control-master and route management, named-session access,
configurable persistent relays, distributed server/worker discovery, and the
detect/deploy/connect milestone in `STRATEGY.md`. The delivery order above is the
current direction; protocol and implementation details remain for incremental
planning.

- **Remote bootstrap** is part of stage 4 and depends on the server role and compatibility boundaries established in the earlier connection/discovery increments.
- **Worker lifecycle** would extend worker identity and liveness into client-requested creation, stop, and restart operations.
- **Slurm orchestration** builds on remote bootstrap and server/worker discovery to operate inside allocations; allocation control needs its own scoped plan.
- **Workspace recovery** is outside the current direction; named-session creation is not environment or topology restoration.
- **Cross-node discovery** is part of the server architecture, while detailed peer topology, propagation, and route-selection algorithms remain implementation decisions. It does not require full workspace recovery.

### Dependencies And Assumptions

- The client environment provides a supported OpenSSH client and a controlling terminal for interactive connection.
- The selected remote node provides an OpenSSH server, tmux, and a supported Linux x86_64 or ARM64 environment.
- ARM64 Termux provides the process, terminal, filesystem, and OpenSSH behavior needed by the client role.
- A server enumerates workers under the operator's identity on its local node. Connections between servers may span client, persistent host, headnode, and compute-node environments under the operator's configured accounts.
- A discovered work target's named tmux session and declared services already exist when it reports itself live. Creating a configured missing session is a separate setup operation, not adoption of a stale live record.
- Declared service endpoints are reachable from the remote SSH server on the worker's node.
- Commander-managed route definitions may reference existing OpenSSH aliases, jump hosts, identities, and host-verification settings. The storage format and whether any SSH configuration is generated remain implementation decisions; manual SSH command construction is not the intended interface.
- The relay host provides OpenSSH and tmux and remains available while clients detach. Its control socket is authority-bearing state and must be private to the operator under the workspace policy. Site policy and transport failures may still end an authenticated connection.
- On a multi-user client, forwarded applications must provide strong authentication because loopback and SSH forwarding do not authorize application clients.

### Outstanding Questions

**Resolve Before Planning**

- What are the interactive defaults and selection rules when sites, session names, work targets, or services are omitted, empty, unavailable, or refreshed?
- How can operators retrieve active forwarded endpoints after terminal handoff?
- Which setup failures may be retried, which must exit, and how are interruption and unknown outcomes distinguished?
- For the relay increment, how are master ownership, upstream health, client-scoped forwarding resources, and simultaneous login/setup attempts coordinated?
- For distributed discovery, what peer connection, authentication, propagation, deduplication, and freshness rules preserve worker/node identity and prevent loops or stale availability claims? Which resource types and availability semantics are required first?
- For route management, what does route removal do to active dependent connections, and how are existing operator-owned masters distinguished from Commander-owned/shared masters?
- For deployment, how are compatible existing components detected, artifacts selected for each platform, and interrupted/partial setup reported or resumed? What is the minimal first detect/deploy/connect demonstration?
- Is clipboard access remote copy plus normal terminal paste, or must remote Neovim read the client clipboard on demand? Are graphical X11 applications needed? Which client receives clipboard writes when several are attached?

**Deferred To Planning**

- The current executable is Rust; which packaging and release verification extend it to the eventual Linux ARM64 and real-Termux targets?
- Which server/worker protocol, inventory, live-authority, persistence, and process-supervision designs satisfy the liveness and lifecycle requirements?
- Which OpenSSH and tmux capability floors are support requirements, and how will planning verify them?
- How should release evidence establish Linux and real-Termux support without overbuilding the first slice?

### Sources And Research

- `AGENTS.md` defines the supported HPC, shared-filesystem, process-identity, credential, and network threat model.
- `STRATEGY.md` defines Commander as a standalone application and prioritizes SSH connectivity, tunnels, and named-session access.
- The official tmux manual defines exact session targets, session creation with an initial directory/command, and attachment behavior: `https://man.openbsd.org/tmux.1`.
- The OpenSSH manuals define remote commands, forwarding, and host-owned authentication: `https://man.openbsd.org/ssh.1` and `https://man.openbsd.org/ssh_config`.
- OpenSSH's `ControlMaster` and `ControlPersist` documentation establishes connection reuse and the master-owned X11 display limitation: `https://man.openbsd.org/ssh_config#ControlMaster` and `https://man.openbsd.org/ssh_config#ControlPersist`.
- The tmux clipboard guide documents OSC 52 and nested-tmux capability/settings requirements: `https://github.com/tmux/tmux/wiki/Clipboard#terminal-support---tmux-inside-tmux`.
- The Termux execution guide defines its Android/Bionic ABI and private executable-storage constraints: `https://github.com/termux/termux-packages/wiki/Termux-execution-environment`.
