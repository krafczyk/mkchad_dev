---
title: Implement Commander’s per-user SSH manager and server mesh
date: 2026-12-06
updated: 2026-12-07
type: feat
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: commander-pseudocode
origin: docs/plans/mkchad-commander-server-client-pseudocode.md
execution: code
---

# Commander: from local SSH inventory to a routed session

## Goal Capsule

Deliver the [server/client pseudocode](mkchad-commander-server-client-pseudocode.md) as independently usable increments. **First release:** on one machine, list the operator’s SSH activity, explain the evidence for each row, and safely end a selected connection. **Full release:** from a laptop, inspect another node, connect two remote endpoints, or enter a shell or tmux session with the requested display. A site-supported headnode can rotate its serving process without dropping an authenticated stream.

The pseudocode governs behavior; [STRATEGY.md](../../STRATEGY.md) provides context. The [October roadmap](2026-08-04-001-feat-mkchad-commander-existing-worker-connection-plan.md) is history wherever it conflicts. Target repository: `mkchad-commander`. Source, test and packaging paths below are relative to that child. This document lives in the parent on `mkchad-v1-2`.

---

## Product Contract

### Summary and problem frame

A healthy SSH process, a working forward, and a route that will display windows on *this laptop* are three different claims. Today the operator reconciles them by hand. Commander will report what each node knows, let the client choose a path, then have each hop owner check and perform only its part. Facts may be incomplete; actions must remain attributable even when the reply is lost.

### Requirements

| ID | Deliverable | Source anchor |
|---|---|---|
| R1 | Preserve existing tmux CLI, install contract and saved descriptions; private role-specific JSONC, per-node settings and node-local socket placement. | Local configuration, S1 |
| R2 | Per-user SSH table, independent provenance and dated evidence per fact, explicit selection and origin-side process-instance-safe termination, including external clients. | Inspect and manage SSH activity |
| R3 | One server per user/node; local inventory including tmux, configured services, resources, Slurm context, direct links, auth estimates and active relay path count. Private Unix control by default; authorized mixed/TCP hops pair in memory. | S1–S3, Pair a single directed hop |
| R4 | Client builds a bounded directed graph from origin replies, shows gaps and alternate paths, compiles an action-specific route and explains its costs; direct-only override between named endpoints. | C1 |
| R5 | Any known source may host a listener; each origin installs its leg, tracks claims and releases its own resources on cancel or peer loss. Borrow compatible masters; independently manage transports Commander starts. | S2, S4, request_jump |
| R6 | CLI/TUI expose commands, PTY shells, named tmux create/attach and cancellation. X11 to current client by default for sessions; explicit opt-out. Nested outer Ctrl-A leaves inner Ctrl-B alone. | C1–C3 |
| R7 | Site-enabled rotation uses generation wall age or process CPU; preserves identity, streams, secrets and claims. Cold restart does not claim those guarantees. | S5 |
| R8 | `node add` brings one explicitly named SSH destination online: one interactive login covers checking for the release, installing it if missing, starting or reusing the user’s server, and verifying a direct control edge. Repeating the operation is safe. | Operator request after the Mahler → Schumann → Delta walkthrough; C4 |
| R9 | `node shutdown` asks one identified Commander server to exit, locally or through existing mesh links. No PID lookup or separate originating-client enrollment. A fresh graph reflects loss of the live node while unrelated edges remain. | Operator request; C4 |

**Boundaries:** Two roles only. Installation is opt-in for the single destination of `node add` or `node install`. Discovery never installs, starts, upgrades or restarts software. No fleet rollout, worker registry, Slurm allocation management, clipboard bridge or migration of running X applications. Existing tmux snapshot/restore remains supported independently. Deliver static x86_64 GNU/Linux first; portability claims for ARM64 Linux or Termux require native qualification. The named sites are examples, not dependencies for automated tests.

---

## Planning Contract

### Baseline and technical decisions

`src/main.rs` dispatches the existing commands; `src/lib.rs` contains `Commander`, `Runner`, `ProcReader`, bounded subprocess handling, schema checks and fake-backed tests. `Cargo.toml` is Rust 2024 with libc, serde and serde_json. `install.sh` installs one executable. Keep one binary with client, serve and fixed helper entry points. Introduce separate modules behind those entry points rather than turning the tmux capture runner into a network daemon. Reuse its injection pattern, not its finite-output buffering for terminal streams.

- KTD1. **Local facts, client graph** (session-settled: user-directed — chosen over server gossip so each server answers only for itself). Key an authenticated logical server by reported node, actual listening endpoint and OS user; never use the caller’s ephemeral forwarded endpoint. Bind activity tokens separately to a process instance and issuing server lifetime.
- KTD2. **Unix first, explicit TCP pairing** (session-settled: user-approved — chosen over a password file so a fresh authorized SSH helper call can repair a lost hop). Keep a local-only helper socket even at a TCP site. Specify a vetted mutually authenticated secure channel before enabling TCP. Concrete implementation target: ephemeral per-direction client keypair and destination certificate pin provisioned by helper over verified SSH; destination stores public verifier, origin holds private credential and server pin in RAM. This realizes the pseudocode’s random per-peer credential without a bearer password on the wire. No general CA trust, unauthenticated requests, argv secrets or custom cryptography. Prove static-link and fork compatibility of the selected library before advertising the capability.
- KTD3. **Observed is not owned.** A launch record answers provenance; process, socket and authenticated probes prove different facts. Preserve source/time and distinguish external from unknown after cold loss. Selection holds a bounded, expiring opaque reference to a stable handle (Linux pidfd); acquire the handle before verifying the same live client/account. Never fall back to signalling a numeric PID. Inspect-only if the OS cannot bind the instance.
- KTD4. **OpenSSH owns transport and login** (session-settled: user-directed — chosen over private mux APIs for broad compatibility). Use documented client facilities and observed per-hop capabilities. Forward-only work needs ordinary local forwards; multiplexed add/cancel and stream-local features are optional. Correlate a borrowed master with its intended destination/account, not just a live socket. A detached owned master or independent supervisor needs a verifiable handle and exact forward specs. No PID-based cleanup; no disk handoff of authority.
- KTD5. **X11 eligibility precedes cost** (session-settled: user-directed — default current-client X11 with explicit opt-out, rather than silently using a cheap wrong-display connection). A master with unknown display context can carry transit traffic, not a final graphical session. Untrusted forwarding only by default. A typed request frame to a fixed remote helper preserves program arguments: invoking `ssh` with a local argv does not preserve a remote argv.
- KTD6. **One serving generation at a time.** Design a single-threaded, nonblocking server loop from the first listener. Separate blocking subprocesses and interactive I/O from that loop. A forked copy of a multithreaded executor is not a supported implementation. At release time require proof for the actual allocator, crypto provider, RNG reseeding, descriptors and event loop; otherwise report rotation unsupported. Any site/session deadline remains in force.
- KTD7. **Direct install; mesh self-stop.** Add originates only at the operator’s terminal. Shutdown is one typed message for a single target on existing protected control links. **Shutdown trust** (session-settled: user-directed — trust the receiving node’s mesh connection rather than reauthenticating or enrolling the original client). Consequently any participant trusted on that path can request this server’s exit. Bind the target and its current generation to prevent wrong-instance delivery; neither is a client credential. Do not claim to know who originated a relayed request.

### High-level technical design

Directional sketches; names describe boundaries, not mandated Rust signatures.

```mermaid
flowchart TB
  UI[CLI / TUI] --> Graph[Client map and route compiler]
  Graph --> Entry[Entry server]
  Entry --> Relay[Relay server]
  Relay --> Dest[Destination server]
  Relay --> Facts[Local observations / link and claim tables]
  Relay --> SSH[Local OpenSSH transport]
  SSH --> Listener[Forwarded endpoint]
```

**Control request:** versioned, bounded frame → authenticated immediate neighbor → role/operation and local destination checks → loop-free path suffix or local dispatch → result with origin, request ID and per-item outcomes. Same-account peers act for the operator; graph data is not authority. Use deadlines, byte/item/path limits and bounded in-flight requests. Keep terminal bytes off the JSON result stream.

**Discovery and selection:** local details → frontier of maintained control edges → query each verified identity once per pass → annotate failed paths → filter permitted data edges for action, display and available interaction → minimize nonnegative hop, auth and relay costs. Revalidate selected edges before mutation. Discovery never creates a new SSH login.

**Route transaction:** proposed → acquiring (destination back to source) → active → releasing → closed. On failure, unwind confirmed acquisitions in reverse order. After a lost reply, query by route/leg identity before retrying; report unresolved claims. A route between two remote nodes has no client-side data leg.

**Transport segments (U3/U5/U6):** Probe support for OpenSSH `ProxyJump` (`-J`) and forwarding policy; keep ordinary per-leg forwarding as a candidate. Partition a path at nodes that own required resources. Within a segment, jump hosts carry the SSH stream without binding service listeners. Price login to the segment destination from its actual initiator and account for jump-host authentication and load. A laptop-originated SSH session through Schumann to Delta cannot claim Schumann’s authenticated Delta master. To reuse that master, finish the incoming segment at Schumann and have Schumann open the onward leg. To consume an existing service forward on Schumann, finish there and target its verified endpoint; record it as borrowed, not installed by this transaction. Earlier transit hops may still use `-J`. Apply display eligibility to the final session; the direct-only override never accepts a jump.

**Listener placement (U6):** An authorized operator's explicit request is sufficient to expose a service port on the chosen source. Show the node and bind address: other local users can reach a loopback TCP listener there. This is an accepted exposure for the requested endpoint; Commander requires neither a trusted-site flag nor proof that the application authenticates its users. For transit, prefer no listener, then a private Unix socket; never silently substitute a host-wide listener. Commander control connections still require their own authentication.

**Rotation:** serving → quiesced parent → inactive prepared child → exclusive child → verified child → parent exits. Before ownership transfer the parent can resume after proving the child stopped; after transfer it must not replay its old snapshot. Request budgets bound the pause.

**Node lifecycle at the CLI.** Use the noun–verb family: `commander node add mkrafcz2@dtai-login03.delta.ncsa.illinois.edu --alias delta-ai`, then `commander node shutdown delta-ai`. `--alias` is optional; without it use the explicit SSH host label and print the usable selector. Do not infer `delta-ai` from a DNS suffix. `node shutdown --local` is the simple replacement for shell jobs/PIDs. Help says **“Stop the Commander server on the selected node.”** Default to a short human result; `--json` emits one structured result on stdout with phase, resolved identity, outcome, observed cleanup and the next safe action. OpenSSH owns its terminal prompts.

| CLI outcome | Example human result | Exit / next action |
|---|---|---|
| Add verified | `delta-ai ready · binary reused · server started · peer verified` | Zero. The edge is usable after the CLI exits. |
| Add incomplete | `Server started; peer verification failed. Not registered.` | Nonzero. Report assets left behind. A new explicit add inspects existing state before resuming. |
| Stop acknowledged | `Stop accepted by delta-ai; no longer visible; process exit unconfirmed.` | Zero for acknowledged delivery. Report visibility separately, including when a refresh is unavailable. |
| Delivery uncertain | `Shutdown delivery unknown; request was not retried.` | Nonzero. Refresh the graph before deciding whether to issue another request. |
| Refused before delivery | `Ambiguous alias; select an exact server.` | Nonzero. Show the matching identities; no request sent. |

**State and evidence:** add: `selected → SSH authenticated → binary verified → server answering → peer verified/ready`. Shutdown: `resolved → delivered → stopping acknowledged → no longer visible`. An acknowledged stop and graph absence are different observations; a lost connection alone proves neither process exit nor delivery. A later server with the same ServerKey and a different generation is a replacement, not the original pending target.

**Capability matrix:** Unix/Unix private control uses OS account + verified SSH; TCP at either end requires KTD2; local-only pairing listener is never a forwarding target. Session X11-on requires a matching display or a fresh end-to-end transport; X11-off is per session; service-only traffic needs neither PTY nor display. Unavailable capabilities produce specific outcomes, never weaker access.

---

## Implementation Units

File lists name existing entry points or proposed files in the target repo. Each unit updates its public API documentation, README examples and tests with the behavior it adds. Build serially; dependencies below identify independent test boundaries, not concurrent build permission.

### U1. Local server and compatibility boundary — R1, R3

**Depends on:** none. **Files:** `src/main.rs`, `src/lib.rs`, `src/config.rs`, `src/protocol.rs`, `src/server/mod.rs`, `AGENTS.md`, `README.md`, `Cargo.toml`, `Cargo.lock`; tests `tests/local_control.rs` and existing inline CLI tests. Add role dispatch, local hello/details, framed errors and a Unix-only control server. Explicitly extend the child product boundary without relaxing restore rules. Parse bounded JSONC with string-aware comments; defaults → common settings → node profile → explicit request. Never derive a socket listener from a shared Lustre config path. Separate local-only helper endpoint and reject bind conflicts without unlinking a live listener.

**Proof:** (1) legacy commands, saved schema, install path and fake tmux behavior remain compatible; (2) two fake nodes share config but bind independent private sockets; comments inside strings survive; invalid profile/permissions and overlong paths produce actionable errors; (3) incompatible version, oversized/truncated frames, bad role and simultaneous binds produce bounded failures; no TCP downgrade.

### U2. Local SSH activity and safe cancellation — R2, R3; KTD1, KTD3

**Operator entry point:** Ship documented CLI commands in `src/main.rs` for listing local activity, inspecting evidence and ending a selected process. Test those commands through the installed CLI surface in `tests/activity_cli.rs`. Escape control sequences and embedded newlines in inventory and diagnostics before terminal display; keep opaque IDs independent of labels. A fixture name containing CSI, OSC or a newline must remain one inert row and must not change the selected ID.

**Depends on:** U1. **Files:** `src/server/activity.rs`, `src/platform/linux_process.rs`, `src/client/activity.rs`, `tests/activity.rs`. Build rows from a user-scoped process adapter and local master/launch evidence. Emit only allowlisted structured fields; never raw argv, secrets or environment. Propagate visibility gaps and expiration. Show known dependents before explicit selection; an external master is selectable but never an automatic cleanup target. Report ended/already gone/still running/unverifiable for each selection; no escalation or replay on uncertainty.

**Proof:** (1) fake identical destinations with different instances remain distinct; an external `-L` is observed, a tied listener confirmed, service reachability still unknown; (2) partial scan, vanished process, UID mismatch, reused PID or missing pidfd never signal a replacement; (3) multi-select ends only disposable selected fixture clients and returns per-item results; no unrelated master is killed. **First usable milestone:** inspect and explicitly cancel an isolated local SSH activity via the client/server interface.

### U3. SSH transport ownership and node facts — R3, R5; KTD3–4

**Depends on:** U1–U2. **Files:** `src/ssh/transport.rs`, `src/ssh/launcher.rs`, `src/server/facts.rs`, `tests/ssh_transport.rs`. Separate bounded probes from long-lived sessions. Collect local tmux names, services, resource and Slurm observations, active relay path count; label unavailable data unknown. Read effective sshd policy when permitted (including conditional rules); combine with origin capabilities rather than guessing MFA from keyboard-interactive. Verify external masters locally. Launch owned links independently of caller terminal/lifetime; retain pending/ready records, handle, optional PID and scoped claims. Detached plain SSH without safe supervision/cancellation is unsupported.

**Proof:** (1) fake old client without mux can install a dedicated TCP leg, unsupported socket hop fails clearly; (2) stale socket, wrong endpoint and existing master with unknown provenance are not adopted as owned; (3) child terminal exits while test-owned link continues; cancelling one managed leg leaves unrelated borrowed traffic; (4) unknown Slurm/PAM or stale master has an explicit evidence state. No password collection by Commander.

### U4. Direct peers, mixed transports and pairing — R3; KTD1–2, KTD4

**Depends on:** U3. **Files:** `src/server/peer.rs`, `src/server/pairing.rs`, `src/ssh/helper.rs`, `src/protocol.rs`, `tests/peer_pairing.rs`. Serialize pair/connect attempts per neighbor. Acquire forward, validate hello/expected identity, then publish local direct edge. Private socket and peer UID checks apply to local endpoints. For TCP enroll only through the verified SSH command channel to the target account and its local-only helper. Bind direction, both ServerKeys, protocol and endpoint to the secure session. Rotate only the affected pairing; authorize subsequent commands at each hop. Setup refusal or interrupted credential issuance cannot silently enable another transport.

**Proof:** (1) Unix/Unix plus all three explicit TCP-containing combinations; (2) wrong-account caller, wrong peer, substituted TCP listener, old/reversed credentials or issuing through ordinary control rejected; (3) lost pairing repaired once via helper without rerunning login if master survives; (4) setup collision and failed optional auto-forward leave at most one healthy peering. No secrets in config, graph, diagnostics or subprocess arguments.

### U5. Client graph, cost model and direct override — R2–R5; KTD1, KTD4–5

**Depends on:** U2, U4. **Files:** `src/client/discovery.rs`, `src/client/routes.rs`, `src/server/relay.rs`, `tests/mesh_routes.rs`. Query local facts through existing peers only. Track visited identities separately from attempted paths; preserve alternate paths and partial-map reasons. Separate control reachability from permitted directed SSH options. Prefer reuse, then fresh key, password and MFA at equal load; configurable node weights × active path count, plus hop and unknown costs. Return cost breakdown and failed-hop evidence. Origin-bound activity selections travel the same authorized control path. Direct override validates one physical hop, never silently adds a jump.

**Proof:** (1) diamond/cycle and two aliases to one authenticated endpoint give one expansion; alternative path succeeds after edge failure within budget; (2) cheap Schumann master wins, higher relay load reverses choice, wrong X11 display disqualifies a session but not transit; (3) direct-only refused by site does not fall back; (4) two nodes with equal PIDs cannot cancel each other's rows, dropped reply is unknown and list refresh is read-only.

### U6. Any-source forward transactions — R4–R5; KTD1, KTD4

**Depends on:** U5. **Files:** `src/client/forward.rs`, `src/server/claims.rs`, `src/ssh/forward.rs`, `tests/forward_chain.rs`. Carry source and destination explicitly; source defaults to the client’s node only for local requests. Dispatch per-hop acquisitions last hop first. Bind request/route/leg IDs to exact rules, owner and peer generation. Serialize competing adds/cancels per master; inspect rather than assuming an existing identical listener belongs to Commander. Use dedicated transports where the client cannot add/cancel safely. On peer loss release that generation’s claims, signal dependent owners and reconcile auto-rules on reconnect.

**Proof:** (1) laptop requests Schumann listener for compute service via Delta; data reaches test service without flowing through laptop; repeat with laptop as source; (2) source-port conflict after two acquisitions unwinds only new claims; (3) two clients share a managed leg, loss of one leaves it active; (4) lost add/cancel reply, duplicate disconnect, stale disconnect after reconnect never double-apply or remove an unrelated forward. Return the actual listener on the requested source.

**ProxyJump acceptance (`tests/mesh_routes.rs`, `tests/forward_chain.rs`):** Compare laptop → Schumann → Delta with (a) Schumann as pure transit: no listener there, laptop authenticates to Delta; (b) a selected existing Schumann port: SSH terminates at Schumann and targets that port, with no new Delta login or cancellation of the borrowed listener; (c) a request from Schumann’s browser: the returned listener is on Schumann. With `-J` unavailable, compile only policy-compatible ordinary forwarding legs or return the specific missing capability.

### U7. Interactive sessions, program execution and operator UI — R4–R6; KTD4–5

Add TUI actions incrementally over the working CLI operations. In both interfaces, **Release forward** drops a managed claim; **End SSH process** targets the selected process instance. Show the origin, instance, known dependents and possible unknown dependents before ending a shared master. In `tests/operator_ui.rs`, verify that releasing a claim on a borrowed master never dispatches process termination and that TUI listings use the same escaped metadata as the CLI. Interactive PTY streams still carry terminal bytes as intended.

**Depends on:** U5–U6. **Files:** `src/client/session.rs`, `src/client/tui.rs`, `src/ssh/terminal.rs`, `src/ssh/helper.rs`, `tests/sessions.rs`, `tests/operator_ui.rs`. CLI, TUI and JSON call the same control operations; expose graph/list, activity selection, remote-to-remote routes, direct-only requests and cancellation. Hand MFA/host verification to OpenSSH on the actual hop through the operator’s terminal. For remote argv use a fixed helper and bounded framed argv, not a shell-built command. PTY shell uses the target account's shell with resize and detach handling. Keep stdout/stderr/exit status separate for exec. For tmux use exact lookup; separate absent from error; create once with directory and optional startup command. Isolate outer client session and, if needed for root key tables, its tmux server. Ctrl-A outer, Ctrl-B inner. Never type in the shared login pane.

**Proof:** (1) literal argv with spaces, quotes and metacharacters arrives unchanged; no terminal in JSON mode gives login-required; lost exec reply is never retried; (2) PTY resize, shell exit and SSH loss restore local terminal state; (3) two attached clients, creation race and startup interruption neither rerun startup nor change existing pane environments/global mappings; (4) graphical session appears on requesting test display, wrong-display/disabled master used only for transit, no display fails visibly, `--no-x11` opens shell without X11; (5) TUI selection, CLI and JSON identify the same origin and partial cleanup outcomes.

### U8. Planned rotation and crash recovery — R2, R5, R7; KTD3–4, KTD6

**Depends on:** U4, U6–U7; establish the U1 event-loop constraint up front. **Files:** `src/server/rotation.rs`, `src/server/recovery.rs`, `tests/rotation.rs`. Sample monotonic generation age and process user+system CPU (not SSH children). Thresholds independent and disabled by default. Quiesce mutations within a deadline; fork only at a verified safe point. Transfer service ownership by explicit parent/child channel. Child rebuilds polling registrations, retains protocol buffers, secure sessions, selection handles and claims, and serves a generation-specific health request through the original endpoint. Parent closes only its descriptor copies. After uncertain ownership transfer never resume the stale parent; reconcile or report failure. Cold start instead re-pairs and rediscovers, leaving ambiguous links untouched.

**Proof:** (1) independent fake thresholds and stalled work trigger/defer predictably without a fork loop; (2) same authenticated stream, same path/new client, same detached transport and one in-flight mutation outcome across rotation; cancel inherited leg without disturbing a borrowed one; (3) readiness timeout before transfer leaves parent serving; child/parent failure on either side of grant produces at most one serving writer; (4) cold loss invalidates activity IDs and RAM secrets, does not auto-kill surviving processes. Verify Unix and encrypted TCP streams separately. If any runtime path cannot hand off safely, report unsupported for that profile and do not advertise continuity there.

---

### U9. Add one named node in one login — R1, R3, R8; KTD1, KTD4, KTD7

`node install ACCOUNT@HOST` exposes the installation phase independently. It publishes the local package and maintains `~/.local/bin/mkchad-commander`, without activation or registration. `node add` shares the installer on its original connection. Advance managed shell links by package version, independently of API compatibility and running generation; refuse unrelated entries without replacing them.

**Depends on:** U1, U3, U4’s verified Unix path. Can precede further route execution, session UI and rotation. **Files:** `src/main.rs`, proposed `src/client/node.rs`, `src/ssh/bootstrap.rs`, `src/config.rs`, `src/server/{mod,peer}.rs`, `src/protocol.rs`, `README.md`, `AGENTS.md`; tests `tests/node_add.rs` and `tests/peer_pairing.rs`. Reuse `existing_unix` peer verification and the existing `serve`, private config and `hello` contracts. The current client is short-lived and server profiles are loaded at startup: add a local-helper-only, bounded registration operation to the running origin and an atomic private contact store. Do not require hand-editing JSONC or restarting the origin. Start the local entry server if absent using the same single-instance checks as for the remote server.

1. **Authenticate and inspect.** Resolve one explicit SSH destination and show it. Reuse a compatible operator-selected connection or let OpenSSH perform one authentication exchange, including all required password/MFA prompts. Keep binary I/O off the PTY. Bind subsequent phases to that same authenticated connection; ordinary multiplex clients can silently open a new connection when a master disappears. Require a transport mode that can enforce reuse or stop with `login lost`/`unsupported`; never fall back to a second login. No username, host string or path becomes interpolated remote shell code.
2. **Install only if needed.** Use a documented per-user, release-specific location (default under `~/.local/lib/mkchad-commander/releases/`, keyed by platform and artifact digest). Inspect the selected host’s OS/architecture and effective account before transferring. Reuse a verified matching regular executable; do not run an unknown file to learn its version. For an absent artifact, use the trusted local Commander release, stage privately on the target filesystem, verify digest and permissions, then publish atomically without overwriting. A pre-existing mismatch at the expected path is a conflict. Shared homes may share this immutable artifact; they never share runtime sockets. Static linkage alone does not qualify another architecture, NSS configuration or site policy.
3. **Activate and register.** Select a private node-local runtime directory and the site-permitted per-user launch method. A matching live server is reused; a collision, stale socket or mismatched identity is reported without unlinking or killing anything. No autostart at boot or reactivation on discovery. Use the authenticated setup session to learn the actual node/account/control endpoint, which can differ from the SSH alias. Check old pins before publishing. On that connection establish a private stream-local forward, verify the complete peer hello through it, and hand the live edge to the origin server so it survives the short-lived `node add` client. Record contact and alias only after verification. Track owned versus borrowed SSH separately; on interruption clean up only proven-owned attempt resources and report any remaining installed file or running server. On an uncertain reply, inspect current state before a new attempt.
4. **Names beyond the adding client.** Publish the optional display alias in bounded node metadata for other clients to resolve (or use the exact ServerKey). Local contacts can retain it while offline. An alias is never authority: conflicting aliases, changed pin or load-balanced hostname landing on a different node must produce a disambiguation/error before mutation. Keep generated contact state separate from handwritten JSONC and private to the origin, including on shared homes.

**Proof:** (1) Count target SSH authentications across cold install, launch and verified hello: exactly one on a fresh run, zero new authentications when reusing a suitable connection. `node add` with no TTY and required interaction explains how to proceed. (2) Already-installed and already-serving cases transfer zero bytes/start zero additional servers as applicable. Two concurrent adds, interrupted staging, corrupt or incompatible binaries and a no-exec install location leave existing work intact. (3) Revoke the setup connection between phases: no second authentication, plaintext fallback or false ready. (4) Two nodes sharing a home reuse an artifact but report distinct node-local endpoints; changed host key, pin, alias collision or mismatched forwarded hello never publishes the wrong node. (5) A separate client process can see the new edge after `node add` exits. Use disposable accounts/SSH fixtures; separately qualify interactive login, native NSS and process lifetime at a permitted site.

### U10. Stop one Commander server and observe the graph — R3, R4, R9; KTD1, KTD6–7

**Depends on:** U1 and U5’s verified control graph. Local stop can ship first; independent of service forwarding or fork rotation. U9 supplies friendly contacts for the joint walkthrough. **Files:** `src/main.rs`, `src/client/node.rs`, `src/server/{mod,peer,relay}.rs`, `src/protocol.rs`, `src/client/discovery.rs`, `AGENTS.md`, `README.md`; tests `tests/node_shutdown.rs`, `tests/local_control.rs`, `tests/mesh_routes.rs`. Amend the current read-only relay boundary only for this fixed self-stop; do not add generic operation forwarding to `mesh-read`.

- **Resolve and deliver.** First use bounded read-only discovery over existing verified links to resolve one unambiguous live ServerKey, current generation and stop capability; advertise these in hello/bounded metadata. Freeze the key, generation and path before dispatch. Local clients use the same lifecycle handler. For a remote target send one versioned, size-limited `shutdown` message bound to that key, generation and request ID. Relay only along the selected loop-free path via each hop’s existing verified record. The target trusts its normal same-account protected control channel; no original-client credential, second login or additional enrollment. Reject wildcard, ambiguous target, stale generation, unsupported protocol or unprotected transport. A refresh may observe the result, but cannot redispatch, choose an alternate path for a retry or broadcast the mutation.
- **Drain and exit.** The target acknowledges `stopping`, stops accepting new work, suppresses rotation/restart, flushes the acknowledgement with a deadline, releases its own outstanding claims once and exits its own serving loop. Remove only its own unambiguous endpoint paths. Leave tmux, the host, unrelated SSH clients, borrowed/operator forwards and installed binaries alone. Report unresolved cleanup rather than escalating. A repeated request for the same draining generation is already stopping; a request for an old generation must not affect its successor.
- **Observe.** Neighbors withdraw the edge on disconnect or the next bounded failed health check. A new graph pass must not show an unreachable target as live. Keep configured aliases offline and retain unrelated reachable nodes; a refresh must not reactivate the server. If the link drops before acknowledgement, report `delivery unknown`; if acknowledged but not independently seen exiting, report `stop accepted` and separately whether it is still visible. Reserve `stopped` for independently observed exit, e.g. the supervising local process observed its child terminate.

**Proof:** (1) Local `node shutdown --local` exits the selected fixture and its sockets, without requiring a PID. (2) Mahler → Schumann → Delta-AI: Mahler stops the target via Schumann with no originating-client identity at the target and no new SSH login; observe fixture process exit and fresh graph containing Mahler/Schumann only. Verify an existing unrelated service, tmux fixture and borrowed SSH process survive. (3) Concurrent/replayed requests shut down once; a delayed request after restart/rotation is rejected. (4) Unsupported older peer, ambiguous alias, broken intermediate link, alternate path, lost acknowledgement and stale cached graph each yield the appropriate distinct outcome. (5) Retained contact allows a later explicit `node add` to reuse the installed artifact and start a new generation.

## Verification Contract

- **Per increment:** run the focused child test target through the provisioned `container-tools host exec --` toolchain. Use injected time, process tables, socket roots, fake tmux/SSH and sanitized transcripts. Fixture resources are owned by the test; no operator processes, control sockets, credentials or live tmux sessions. One resource-intensive suite at a time.
- **Integrated acceptance:** use disposable unprivileged nodes/accounts or isolated test namespaces with ephemeral SSH configuration, a test echo service and a test X display. Exercise the two-laptop walkthrough plus external-activity selection across a relay. Record actual SSH/tmux/kernel capabilities. Separate opt-in site checks for Schumann/Delta, Lustre homes, MFA and permitted rotation; report any unavailable gate explicitly.
- **Release:** honor `AGENTS.md` and `.cargo/config.toml`: locked Cargo tests and release build with isolated child target directory; inspect the installed release binary with `file` and `ldd` for static CRT. Exercise legacy save/restore against fixtures and staged prefix install. Cross-compilation alone does not qualify another OS/architecture.
- **Lifecycle acceptance:** record authentication count, transfer count, verified peer hello and target generation for cold and warm `node add`. For `node shutdown`, record acknowledgement, independently observed fixture exit and graph convergence as three separate results. Opt-in Delta-AI qualification uses one explicitly selected site-permitted node; automated tests do not require that site or operator credentials.
- **Stop conditions:** cross-user control, wrong-process signalling, reporting an unverified path as active, destructive cleanup of borrowed resources, or two serving generations block the affected release. A missing platform prerequisite is an unsupported capability, not a passing check.

---

## Definition of Done

Each unit’s acceptance cases pass or its explicitly optional capability is withheld with a tested reason. Local inventory/cancel ships independently. The full mesh release additionally demonstrates an authenticated remote selection, an any-source forward with rollback, isolated shells/tmux/X11, and the continuity proof on at least one supported rotation profile. README documents supported profiles, cold vs planned restart and evidence limits. Verify and commit the child changes before a separate coordinating-repo gitlink update. No deployment is implied by completing this plan.

**Engineering references:** [OpenSSH client and forwarding](https://man.openbsd.org/ssh.1), [master-owned display](https://man.openbsd.org/ssh_config.5#ControlMaster), [tmux option scope](https://man.openbsd.org/tmux.1), [pidfd lifecycle](https://man7.org/linux/man-pages/man2/pidfd_open.2.html), [fork semantics](https://man7.org/linux/man-pages/man2/fork.2.html), [Unix socket credentials](https://man7.org/linux/man-pages/man7/unix.7.html). Site capability, crypto-library selection/qualification and route-weight calibration are execution gates; none requires reopening the client/server product scope.

The lifecycle increment is done when one invocation makes a fresh node usable in the graph with one login, a repeat reuses compatible resources, and a different mesh client can stop that exact server. Test the human/JSON outcomes and exit behavior in the CLI table. If the stopped server was the only relay to another node, report the downstream node as unreachable, not stopped; nodes with surviving paths remain visible. See [OpenSSH multiplexing and fallback](https://man.openbsd.org/ssh_config.5#ControlMaster) and [CLI subcommand and output conventions](https://clig.dev/#subcommands).
