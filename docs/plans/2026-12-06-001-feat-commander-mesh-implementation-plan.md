---
title: Implement Commander’s per-user SSH manager and server mesh
date: 2026-12-06
updated: 2026-12-14
deepened: 2026-12-14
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

**Next-round execution scope:** U14–U21 against Commander 0.7.0. Do not restart U1–U13: they retain the full-release roadmap and constraints. The [seven-item backlog](2026-12-13-commander-next-round-backlog.md) authorizes the additions below, not removal of earlier commitments.

This round delivers running-node version queries, clearer entry selection, canonical managed-slot discovery, measured test efficiency, directional permissions, optional two-way control, and simple shells through eligible requester-local owned masters. New TCP pairing, rotation, reverse/relayed shells, ProxyJump execution and arbitrary command relay remain outside this round.

Execution and resource-intensive verification remain serial in the child repository. Wrong-target execution, unintended authentication, bypassed restrictions, unrelated-resource cleanup or an unverified reused channel blocks the affected capability. No deployment, push or PR is implied.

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
| R10 | From a workstation with Commander installed, connect once to a running entry server by account/host and name. A fresh terminal can use that name or the saved default for graph and node operations. No local mesh server, SSH options, socket lookup, binary copying or shell-to-shell state required. | Mahler operator walkthrough; C5 |
| R11 | Distribute Commander for Linux as **one package** containing same-release x86-64 and AArch64 executables and one architecture-selecting launch script. A shared-home install exposes the same command on both hosts. | Operator clarification; C4–C5 |
| R12 | A new SSH login uses the initiating user's normal OpenSSH host, identity, agent and host-key settings. Allow Commander-wide defaults, per-operation settings and repeatable one-invocation overrides on that origin. Explain incompatible settings before login. | Schumann ↔ Mahler disk-key walkthrough; C6 |

#### Observation and operator selection

| ID | Deliverable | Source anchor |
|---|---|---|
| R13 | `node version NODE [--json]` reports the running target's release and identity through existing verified direct or relayed links, without login, activation or CLI-version fallback. | [Backlog §1](2026-12-13-commander-next-round-backlog.md#1-query-a-mesh-nodes-running-server-version) |
| R14 | Reduce measured suite runtime beyond observed measurement noise while preserving coverage, failure assertions and isolation. | [Backlog §2](2026-12-13-commander-next-round-backlog.md#2-improve-test-suite-efficiency-and-runtime) |
| R15 | Explain entry selection and provide convenient explicit local selection without changing saved-default precedence or silently failing over. | [Backlog §3](2026-12-13-commander-next-round-backlog.md#3-make-local-versus-named-entry-selection-understandable) |

#### Managed connections and sessions

| ID | Deliverable | Source anchor |
|---|---|---|
| R16 | Optional `node add` mode establishes two independently verified logical control directions over one owned SSH transport and one authentication exchange. | [Backlog §4](2026-12-13-commander-next-round-backlog.md#4-optional-two-way-control-peering-over-one-ssh-connection) |
| R17 | Each direction carries enforceable control, network/onward-relay and session permissions. Other authorized mesh nodes are allowed by default; control reachability alone never grants shell execution. | [Backlog §4](2026-12-13-commander-next-round-backlog.md#4-optional-two-way-control-peering-over-one-ssh-connection) |
| R18 | Startup, add, local/peer hello and entry location agree on one canonical node/account managed slot while preserving explicit overrides and identity pins. | [Backlog §5](2026-12-13-commander-next-round-backlog.md#5-coherent-discovery-of-the-unique-managed-server-and-its-sockets) |
| R19 | `shell NODE` opens a verified direct managed shell without handwritten session-target configuration; unavailable transport or authority produces explicit refusal. | [Backlog §6](2026-12-13-commander-next-round-backlog.md#6-simplified-shell-interface) |
| R20 | Managed sessions prefer eligible Commander-owned direct masters, use zero new authentications and retain separate session/control lifetimes. Failed reuse never triggers fresh login or a display downgrade. | [Backlog §7](2026-12-13-commander-next-round-backlog.md#7-reuse-commander-owned-masters-for-subsequent-sessions) |

**Product Contract preservation:** R1–R12 unchanged; R13–R20 added from the agreed backlog. Preserve independent install/start, one static Linux archive with both payloads, and Python 3.6 compatibility.

**Boundaries:** Two roles only. Installation is opt-in for the single destination of `node add` or `node install`. Discovery never installs, starts, upgrades or restarts software. No fleet rollout, worker registry, Slurm allocation management, clipboard bridge or migration of running X applications. Existing tmux snapshot/restore remains supported independently. Both Linux architectures are required for a Commander distribution; native qualification is distinct from cross-compilation. The editor/container distribution and Termux are outside this change. The named sites are examples, not dependencies for automated tests.

---

## Planning Contract

### Baseline and technical decisions

The next-round baseline is Commander 0.7.0: protected Unix peers, typed discovery/mutations, attended add, detached installed-only start, named entries, normal origin SSH settings and fresh pinned-helper sessions. These seams do not establish completion of every historical U1–U13 goal. In particular, encrypted TCP pairing, general computed-route execution/automatic reconnect, relayed sessions/X11 and rotation remain unfinished full-release work.

`src/main.rs` dispatches commands, `src/config.rs` resolves settings, and `src/server/mod.rs` owns the single-threaded bounded control loop. Keep Rust 2024 with the existing libc/serde stack and one binary with client, serve and fixed-helper entry points. Reuse `src/lib.rs` injection patterns, not finite-output buffering for terminal streams. Distribution now uses the two-payload package and launcher described by U11.

- KTD1. **Local facts, client graph** (session-settled: user-directed — chosen over server gossip so each server answers only for itself). Key an authenticated logical server by reported node, actual listening endpoint and OS user; never use the caller’s ephemeral forwarded endpoint. Bind activity tokens separately to a process instance and issuing server lifetime.
- KTD2. **Unix first, explicit TCP pairing** (session-settled: user-approved — chosen over a password file so a fresh authorized SSH helper call can repair a lost hop). Keep a local-only helper socket even at a TCP site. Specify a vetted mutually authenticated secure channel before enabling TCP. Concrete implementation target: ephemeral per-direction client keypair and destination certificate pin provisioned by helper over verified SSH; destination stores public verifier, origin holds private credential and server pin in RAM. This realizes the pseudocode’s random per-peer credential without a bearer password on the wire. No general CA trust, unauthenticated requests, argv secrets or custom cryptography. Prove static-link and fork compatibility of the selected library before advertising the capability.
- KTD3. **Observed is not owned.** A launch record answers provenance; process, socket and authenticated probes prove different facts. Preserve source/time and distinguish external from unknown after cold loss. Selection holds a bounded, expiring opaque reference to a stable handle (Linux pidfd); acquire the handle before verifying the same live client/account. Never fall back to signalling a numeric PID. Inspect-only if the OS cannot bind the instance.
- KTD4. **OpenSSH owns transport and login** (session-settled: user-directed — chosen over private mux APIs for broad compatibility). Use documented client facilities and observed per-hop capabilities. Forward-only work needs ordinary local forwards; multiplexed add/cancel and stream-local features are optional. Correlate a borrowed master with its intended destination/account, not just a live socket. A detached owned master or independent supervisor needs a verifiable handle and exact forward specs. No PID-based cleanup; no disk handoff of authority.
- KTD5. **X11 eligibility precedes cost** (session-settled: user-directed — default current-client X11 with explicit opt-out, rather than silently using a cheap wrong-display connection). A master with unknown display context can carry transit traffic, not a final graphical session. Untrusted forwarding only by default. A typed request frame to a fixed remote helper preserves program arguments: invoking `ssh` with a local argv does not preserve a remote argv.
- KTD6. **One serving generation at a time.** Design a single-threaded, nonblocking server loop from the first listener. Separate blocking subprocesses and interactive I/O from that loop. A forked copy of a multithreaded executor is not a supported implementation. At release time require proof for the actual allocator, crypto provider, RNG reseeding, descriptors and event loop; otherwise report rotation unsupported. Any site/session deadline remains in force.
- KTD7. **Direct install; mesh self-stop.** Add originates only at the operator’s terminal. Shutdown is one typed message for a single target on existing protected control links. **Shutdown trust** (session-settled: user-directed — trust the receiving node’s mesh connection rather than reauthenticating or enrolling the original client). Consequently any participant trusted on that path can request this server’s exit. Bind the target and its current generation to prevent wrong-instance delivery; neither is a client credential. Do not claim to know who originated a relayed request.

### High-level technical design

**KTD8. OpenSSH settings belong to the origin that opens the connection** (session-settled: user-approved — use the operator's working SSH setup instead of requiring an agent preloaded just for Commander). Commander owns what it asks the connection to do; OpenSSH locates identities, verifies hosts and handles authentication. A saved entry name, an SSH `Host` alias, an effective network endpoint and a verified Commander ServerKey are different things. U13 defines the settings boundary for all fresh launches.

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

### Next-round decisions

- KTD9. **Authorized mesh access defaults to allowed, with directional opt-out** (session-settled: user-directed — chosen over always direct-neighbor-only access: other authorized nodes should normally be able to use a connection, with a per-connection restriction). Keep control, onward use and session execution separate.
- KTD10. **Two-way control now; direct owned-master sessions only** (session-settled: user-approved — chosen over reverse/relayed shells this round: reverse control creates neither reverse SSH authentication nor a requester-local session transport). Optional two-way setup uses the original authentication; fresh sessions remain explicitly separate.
- KTD11. **One canonical managed slot, not socket search.** Reconcile Rust resolution, bootstrap and read-only location so differing detached/login environments do not create another server. Explicit selections stay authoritative; hints never repin a ServerKey.
- KTD12. **Add explicit local selection without changing defaults.** Use `--local-entry` on entry-aware operations, avoiding collision with shutdown's `--local` target selector. This spelling is a planning choice, not user-settled policy.
- KTD13. **Qualify the actual reused channel.** A pathname, alias, process match or successful mux check is insufficient. Prove session-channel binding and no fallback with documented OpenSSH interfaces before enabling reuse; no private mux protocol.
- KTD14. **Measure before optimizing fixtures.** Prefer efficient setup and bounded readiness over shortened safety budgets or omitted cases. Require a repeatable gain larger than measurement noise.

### Entry selection and canonical location

Directional sketches below describe boundaries, not mandated implementation signatures.

```text
explicit local OR explicit named entry OR saved default OR local default
  → locate selected endpoint → protected identity/generation proof → operation
  → failure stays with that selection; no alternate-entry fallback
```

| Selector state | Selection and behavior |
|---|---|
| `--entry NAME` | That saved entry; offline remains offline. |
| `--local-entry` | Requester-local canonical managed slot; ignore saved defaults. |
| Existing explicit socket/config/profile | Preserve explicit local semantics; compatible with `--local-entry`. |
| No selector, saved default exists | Saved default, never a healthy-local fallback. |
| No selector or saved default | Existing local default. |
| Named plus local selectors, or contradictory local selectors | Refuse before discovery/mutation. |

`node add`, install/start and local helpers retain local-origin selection. Existing configured fresh-session operations retain requester-local authority. `node shutdown --local` still targets the selected entry itself; combine with `--local-entry` to target the requester-local server. `node version` and new `shell` use the entry-aware resolver.

Human diagnostics state the selection source and selected entry, distinguishing them from the target node. JSON carries bounded selection metadata without prose on stdout. Do not expose selected socket/mux/ingress lookup paths; preserve canonical ServerKey fields in established schemas. On offline defaults, offer explicit local selection or explicit `entry connect NAME`, never perform either automatically.

Canonical managed-slot precedence: deliberate explicit endpoint/runtime/profile → applicable normal server settings → detached-policy runtime → XDG runtime. At the selected runtime, recognize only the sole supported generated managed configuration when no applicable normal server configuration governs it. Node-scoped locator hints may locate a nondefault running slot but cannot override explicit selection or resolve conflicting live slots by guessing.

Apply this contract in `src/config.rs`, `src/server/start.rs`, `src/ssh/bootstrap_target.py` and `src/ssh/entry_locator.py`, with a shared Rust/Python fixture corpus. Location remains read-only; activation remains explicit. Stale hints, ambiguity and conflicts produce bounded diagnostics, not socket scans, unlinking or another server. Actual OS node, canonical endpoint, UID and username define ServerKey—not alias, forwarded endpoint or PID. Explicit alternate slots remain possible, and endpoint changes never rewrite contact pins.

### Directional admission and policy

The existing relay drops the traversed path prefix. Neither request JSON nor Unix peer credentials authenticate the original mesh requester.

```text
protected local admission ────────────┐
private direction-specific ingress ──┴→ server-owned ingress context
  → operation-class check → local handler OR outgoing-edge check
  → exact verified next-hop record
```

For new managed restricted/two-way directions, bind private ingress listeners to the verified neighbor, attempt and both generations. An ingress is an admission label under trusted same-account/cooperative-neighbor assumptions, not a cryptographic original-requester credential. Never forward the helper or local session-admission endpoint.

Before onward dispatch, distinguish locally admitted work from peer-admitted work. A network-disabled outgoing edge rejects peer-admitted use even when wire fields claim local origin or shorten the path. Check corresponding receiving policy too; discovery filtering is not enforcement.

Shared/legacy `control.sock` traffic is not automatically local: same UID is insufficient. Require positive same-stream requester-locality proof for local exemptions; forwarded or unknown admission cannot use that exemption on a restricted edge. Preserve ordinary legacy behavior only where it cannot bypass a new restriction.

| Operation class | Required checks |
|---|---|
| Hello/capability negotiation | Minimal bounded negotiation only; no unrestricted operational facts. |
| Version/details/activity reads | Direction control-read grant plus existing origin/evidence checks. |
| Activity end/shutdown | Control-mutation grant plus exact generation/selection/replay rules. |
| Onward control relay | Operation grant and network/onward permission at each affected direction. |
| Forward prepare/open/join | Control admission, applicable onward permission and existing named-service/data-rule authorization. |
| Exact existing claim status/release | Bounded attributable cleanup remains possible; no new acquisition. |
| Managed session admission | Requester-local proof, direct session grant, exact owner/channel/helper proof; no peer/reverse session dispatch. |

Control read, mutation, network/onward use and session execution are independent dimensions. Network access defaults to allow for authorized peers; preserve existing grants for other classes rather than enabling arbitrary execution. New attended managed add may establish a local direct-session grant only with a verified fixed-helper receipt. Legacy configuration-only/advisory records do not gain executable authority.

Policy is generation-fixed in this increment. File edits are pending until an explicit generation change; no dynamic reload RPC. Lost/withdrawn/expired directions admit no new work or renewals. Effective revocation blocks new admissions and uncommitted execution; recheck policy before commit. Exact cleanup cannot affect successor generations. Tightening policy does not retroactively undo a delivered mutation or kill/replay a committed shell; explicit lifecycle operations and transport loss have their own effects.

**Trust limit:** enforce supported cooperative ingress/edge behavior, not authenticated end-to-end requester identity. A trusted neighbor can reoriginate a request as its own; this plan does not claim to prevent that. Strong origin-specific restrictions would require a separate delegation/authentication design.

### Two-way setup, ownership and partial failure

```text
A physical SSH owner ═════ one authenticated transport ═════ B
  local Unix forward → B private direction ingress
  reverse Unix forward → A private direction ingress
  A→B claim and policy                 B→A claim and policy
```

Prepare both ingresses, forward rules and registrations on the original attended setup. Verify full ServerKey/generation through both paths before publishing either. Reverse-forward/site refusal fails the requested two-way operation; never return hidden one-way success.

```text
selected → prepared → both directions proved → commit requested
  → ready (both observed) OR partial/unknown OR failed/expired
```

Distributed publication cannot be atomic after a lost acknowledgement. Bind an idempotent commit to the attempt and both generations; use bounded provisional leases, owner-bound renewals and bounded read-only reconciliation. A lost commit reply may leave asymmetric visibility: report it, do not authenticate or acquire again. Expiry withdraws only attempt-owned claims.

Provisional setup has a fixed terminal deadline: status, repeated commit and renewal cannot extend it indefinitely or resurrect expiry. Established direction lifetimes begin only after bilateral readiness; releasing one preserves the other's retention/renewal. Peer-health failure releases the affected logical claim rather than directly terminating a transport retained by other claims.

Separate one physical owner from both logical directions and session/forward claims. Only that owner cancels exact attributable rules or cleans its owned process. The remote peer cannot signal the origin's SSH process. Release of one direction preserves the other and unrelated traffic. An independently healthy reverse edge is a conflict, not permission to replace it or call two transports one. Repeat setup is idempotent only for the same verified transaction. Uncertain cancellation retains unresolved state and blocks conflicting acquisition; no repeated cancellation or process escalation.

### Direct session reuse and retention

```text
mesh target resolution → eligible requester-local owned direct record
  → grant + exact live connection proof → qualified no-fallback channel
  → digest-pinned helper identity/generation proof → explicit pre-exec commit
  → PTY stream with per-session claim → claim/channel release
```

Bind admission to owner, destination/account, direction, live connection instance, relevant server generations and immutable helper digest. Retain a verified helper receipt from attended setup; aliases, cached versions and graph labels cannot provide authority. A remote named entry supplies visibility, never its master to the local terminal.

Initial positive qualification is direct **`--no-x11`** reuse. X11 remains requested by default: plain shell refuses unless the selected channel proves requester-specific display continuity. Do not silently disable forwarding, use another display or call the explicit fresh-session API as fallback. Existing configured fresh sessions remain independently available.

Control claims retain idle masters; each shell holds a separate session claim/channel. Closing one shell never sends master-wide exit or cancels another claim. If the last control claim ends while sessions remain, defer physical cleanup until their claims end without recreating the control edge. Cancellation before commit starts no user program; possible commit followed by loss reports unknown execution and is never replayed.

### Compatibility, risks and deferred qualification

Negotiate a fixed typed extension for version/policy/capability data. Preserve unsolicited legacy `Details`/relay shapes: existing decoders reject unknown fields. Required support must exist on intermediates as well as the target. Missing/unknown capability is unsupported, not permission; do not use version-string comparison as negotiation.

Existing healthy legacy edges retain their documented legacy profile. Do not silently migrate endpoints, pins, permissions or master authority. Requested restrictions/two-way/reuse require new support end to end; never fall back to the shared unrestricted endpoint. Graphs distinguish denied, unsupported and unreachable without exposing private ingress or process authority.

Execution-time gates:

- **Actual reused-channel binding:** qualify documented OpenSSH session launch through master death/replacement races. A successful `-O check`, `ControlMaster=no` or `BatchMode=yes` does not prove zero authentication. The existing `tests/fixtures/u5_x11.py` no-fallback guard is a starting pattern, not full instance proof. Withhold execution if binding cannot be demonstrated; do not invent private mux APIs.
- **Reverse forwards:** qualify scoped add/cancel and both endpoint hellos against the documented OpenSSH 10.0p2 origin/10.6p1 target profile and site policy. `ExitOnForwardFailure` proves setup, not destination readiness.
- **Platform/runtime:** static cross-builds and older native evidence do not qualify new Python 3.6 paths, native ARM execution, MFA/NSS, cgroup lifetime or network-home behavior.
- **Reused X11:** unknown master display context remains ineligible; graphical qualification needs active requester-specific selected-channel proof.

These gates do not block independent version, selection, slot or timing work. Unsupported outcomes cannot satisfy the positive two-way/session goals. No blocking product question remains under the immediate-neighbor trust model; changing default entry precedence, terminating shells on policy change or adding remote-entry-owned execution is separate product work.

Research grounding: reuse `src/server/version.rs` release validation, `src/server/relay.rs` typed queries/path suffixes, `src/client/discovery.rs` strict metadata, `src/client/entry.rs` selection, `src/server/peer.rs` ownership, and `src/client/session.rs`/`src/ssh/terminal.rs` framed pre-exec proof. The named-entry offline-default regression is intentional. No relevant `docs/solutions/` corpus exists. Official [OpenSSH client interfaces for OpenBSD 7.7 / OpenSSH 10.0](https://man.openbsd.org/OpenBSD-7.7/ssh.1), [ControlMaster display/fallback semantics](https://man.openbsd.org/ssh_config#ControlMaster), [stream-local server policy](https://man.openbsd.org/sshd_config#AllowStreamLocalForwarding), [SSH channel multiplexing](https://www.rfc-editor.org/rfc/rfc4254) and [Unix credentials](https://man7.org/linux/man-pages/man7/unix.7.html) establish limits, not runtime qualification.

---

## Implementation Units

File lists name existing entry points or proposed files in the target repo. Each unit updates its public API documentation, README examples and tests with the behavior it adds. Build serially; dependencies below identify independent test boundaries, not concurrent build permission.

| Unit | Title | Primary files | Dependencies |
|---|---|---|---|
| U1 | Local server/compatibility | `src/config.rs`, `src/protocol.rs`, `src/server/mod.rs` | None |
| U2 | Activity/cancellation | `src/server/activity.rs`, `src/platform/linux_process.rs` | U1 |
| U3 | Ownership/node facts | `src/ssh/transport.rs`, `src/server/facts.rs` | U1–U2 |
| U4 | Peers/pairing | `src/server/peer.rs`, `src/server/pairing.rs` | U3 |
| U5 | Graph/routes | `src/client/discovery.rs`, `src/client/routes.rs` | U2, U4 |
| U6 | Forward transactions | `src/client/forward.rs`, `src/server/claims.rs` | U5 |
| U7 | Sessions/UI | `src/client/session.rs`, `src/ssh/terminal.rs` | U5–U6 |
| U8 | Rotation/recovery | `src/server/rotation.rs`, `src/server/recovery.rs` | U4, U6–U7 |
| U9 | Attended add | `src/client/add.rs`, `src/ssh/bootstrap.rs` | U1, U3, Unix U4 |
| U10 | Shutdown | `src/client/node.rs`, `src/server/shutdown.rs` | U1, control U5 |
| U11 | Package/launcher | `install.sh`, `src/ssh/package.rs` | U9 |
| U12 | Named entries | `src/client/entry.rs`, `src/ssh/entry_locator.py` | U4, U5, U9–U10 |
| U13 | Origin SSH settings | `src/ssh/options.rs`, launch sites | Applicable earlier launch profiles |
| U14 | Running-node version | `src/server/version.rs`, `src/server/relay.rs` | U15–U16 |
| U15 | Canonical slot | `src/config.rs`, bootstrap/locator helpers | Existing add/start/entry |
| U16 | Entry clarity | `src/client/entry.rs`, `src/client/node.rs` | U15 |
| U17 | Test efficiency | Proposed `scripts/test_timing.py`, measured fixtures | Baseline first |
| U18 | Directional policy | `src/server/mod.rs`, `src/server/peer.rs` | U15, U14 extension |
| U19 | Two-way control | `src/client/add.rs`, `src/ssh/attended.rs` | U15, U18 |
| U20 | Owned-master sessions | `src/client/session.rs`, `src/ssh/reuse.rs` | U15, U18 |
| U21 | `shell NODE` | `src/main.rs`, `src/client/session.rs` | U16, U20 |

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

`node install ACCOUNT@HOST` exposes the installation phase independently. It publishes the calling release and maintains the managed shell command without activation or registration. `node add` shares the installer on its original connection. Advance the managed command by package version, independently of API compatibility and running generation; refuse unrelated entries without replacing them. U11 extends the publication unit from a native executable to a complete two-architecture package.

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

### U11. One Commander package and one launch command — R1, R8, R11

**Depends on:** U9 publication and version receipts. **Files (child):** `build.rs`, `.cargo/config.toml`, `install.sh`, `src/ssh/{bootstrap.rs,bootstrap_target.py,session_loader.py}`, `src/client/add.rs`, `README.md`, `AGENTS.md`; extend `tests/node_add.rs`, `tests/local_control.rs`, `tests/fixtures/u9_ssh.py`; add `tests/distribution.rs` for packaged-command behavior.

**Baseline and decision.** Release 0.3.2 could embed ARM bytes in an x86 executable. The Delta-AI walkthrough qualified native ARM startup and one-login add with Python 3.6.15, but needed an architecture-specific command path. Build both **unbundled** static images from the same revision/version first. Assemble one relocatable Commander archive with a fixed layout, a release manifest (version, target triples, sizes and SHA-256), and a small POSIX launch script. Neither image embeds the other. On each invocation the script checks the executing machine's OS and architecture, maps Linux `x86_64` or `aarch64` to a fixed sibling payload, and `exec`s it with literal arguments. Resolve the package from its managed entry or extracted location, not the working directory or an executable found on `PATH`. Unsupported OS/CPU or an incomplete installation produces an actionable error, never an attempted foreign executable.

**Install and upgrade.** Local install and attended `node install` publish the same package; Commander running on either architecture can provision either destination from that package. Give the native client a verified way to locate the complete calling release after launcher `exec`, including when invoked via the installed link. Verify both images, ELF machines and manifest against the trusted release before exposing the launcher. Reuse verified content by digest; atomically switch one managed command to the complete release under the existing install lock. A half-transferred release never becomes current. Keep `node add`'s one-login budget, warm zero-login path, compatible running generation and helper digest pins. A warm add need not upgrade the shell package. Preserve the 0.3.2 ARM-specific entry for existing callers; migrate a provably managed x86 direct link to the common launcher on an explicit eligible upgrade. Leave unrelated files/links, newer or unorderable installations and running processes alone. Never rewrite shell startup files. An extracted package is usable directly; a normal user-bin install needs at most one architecture-independent `PATH` entry.

**Proof:** (1) Unpack the **same archive** on native Linux x86-64 and ARM64: the same launcher selects the expected image and reports the same package version; verify argument boundaries, stdin/stdout/stderr, exit status and signals from a different working directory and through the installed link. (2) Exercise all four origin/target combinations for explicit install; verify target selection and a second install with no image transfer, including provisioning onward from an installed ARM package. (3) Two architectures share one home and invoke one public command before and after upgrade; mixed-version/missing/wrong-machine/corrupt payload, interruption and concurrent installation do not move the current entry to a partial release. Test legacy managed-link migration and unrelated-link refusal. (4) Unsupported architecture fails before launch; cold add still takes one authentication and warm add none. Static linkage and emulated smoke are preliminary evidence; both native runs are release gates.

### U12. Connect to a named entry from a fresh workstation shell — R3, R4, R9, R10

**Depends on:** U4 verified Unix path, U5 graph, U9 attended transport and U10 shutdown. Can develop against an installed native CLI independently of U11; the integrated walkthrough uses U11. **Files (child):** `src/main.rs`, `src/config.rs`, proposed `src/client/entry.rs`, `src/client/{mesh,node}.rs`, `src/ssh/attended.rs`, `src/protocol.rs`, `src/server/contacts.rs`, `README.md`; add `tests/named_entry.rs`, extend `tests/{mesh_config,node_shutdown}.rs` and the disposable SSH fixture.

**Operator contract (proposed CLI):** `mkchad-commander entry connect matthew@schumann --alias schumann --default` attaches to **the already running Schumann origin**, including its existing Delta-AI edge. Accept plain host/account and an optional numeric port; use OpenSSH's terminal prompts. `entry status` shows the selected name, actual server and live/offline evidence. In a new terminal `client mesh graph` and `node shutdown delta-ai` use that default. `--entry NAME` selects another saved entry for one operation. `entry connect schumann` explicitly reconnects; `entry disconnect schumann` releases only this workstation's managed entry transport. No hand-written JSONC, environment export, helper-shell copy, PID, socket argument, raw SSH option or second terminal in the normal path. Keep explicit socket/profile selection for troubleshooting: explicit socket overrides the saved default; refuse conflicting explicit selectors. With no named selection preserve today's local default. Local-only helper, install/add and requester-local session operations do not inherit remote entry authority.

**Locate, verify, remember.** Use a fixed read-only locator on the original authenticated SSH stream to resolve the target account's configured/default private node-local control endpoint. Reuse the serving config resolution order; for non-default launches allow the server to publish a private, node-scoped locator after binding. Treat a locator as a hint, not proof: require the same account, actual ServerKey, serving generation and a matching hello through the private control forward before saving or changing a default. No socket scans, helper forwarding, launch/installation as a side effect of connect, or takeover of a conflicting endpoint. Absent server, ambiguous locator, changed host key/pin or unsupported peer gets a named, explicit recovery action. An ordinary connection to Schumann must not start a second Schumann server or disturb its existing peers.

**Lifetime and recovery.** Keep the name, destination, pin and default in private workstation-scoped state (including across shared homes). A private node-local client-side owner retains just this connection's live handle and listener across short-lived CLI processes; it is not a Mahler mesh node. Use U3/U9 supervision and bounded mandatory mux operations; serialize concurrent connects for one entry. No persisted PID, socket path or alias grants cleanup authority. A fresh CLI revalidates the entry before discovery or mutation; if unavailable, report `entry offline; run … entry connect NAME`. Never log in implicitly, change the default, fall back to another entry, or replay a pending mutation. An explicit reconnect permits **at most one** authentication to the selected entry and revalidates its pin. Disconnecting, terminal loss and failed setup must preserve borrowed transports and remote servers.

**Proof:** (1) Clean fixture Mahler starts with only the distributed Commander command, no server or profile. Connect to an existing Schumann generation with one attended login. Close the creating terminal. A new terminal sees Schumann and Delta-AI by name, with zero new SSH connections; Mahler is the client, not a graph node. (2) Stop Delta-AI by alias from Mahler with zero new logins. Assert one dispatch, exact target generation, separate acknowledgement/graph disappearance/independent fixture exit, and Schumann and an unrelated forward survive. (3) Concurrent setup, deliberate disconnect, stale local socket, owner crash, wrong account, changed relay/pin, and lost stop reply produce bounded outcomes; status/graph never reconnect or replay. Reconnect by name restores only the selected entry. (4) Test two saved entries and default/override conflicts, an offline default with a live local server, cold shared-home access from another workstation, and non-interactive authentication refusal. Provide human and `--json` outcomes. User-facing examples must pass without `ssh -L`, `scp`, `--socket`, host-specific paths or manual `ps`.

### U13. Use normal SSH settings with operation-specific overrides — R1, R3, R5–R6, R8, R10, R12; KTD1, KTD3–5, KTD8

**First proof:** On Schumann, stock `ssh mahler` works against a public-key-only server with a disk key and an empty agent. `node install matthew@mahler` must work in that same environment without `ssh-add`, copied keys, a duplicate known-hosts file, or any Commander SSH option. Repeat `entry connect` in the reverse direction. Commander 0.4.0's attended launch sites force `-F /dev/null` and `IdentityFile=none`; its successful agent-based walkthrough does not satisfy this requirement.

**Operator interface.** For overridable scalar options, strongest first: repeatable `--ssh-option KEY=VALUE` on this invocation → `ssh.operations.<operation>` → `ssh.defaults` → the origin's normal OpenSSH resolution (command destination, user config, system config and built-ins). Within each Commander scope, overlay `nodes.<profile>` on `common` by key. Keys are case-insensitive; reject unknown keys, malformed values, duplicate scalar keys in the same layer and incompatible explicit selectors before connecting. Distinguish an unspecified port from an explicit `22`: `Host mahler` may supply `HostName` and `Port`. An explicit account, port or origin rule is binding; do not let a second explicit spelling silently retarget it. Keep the original SSH host token for `Host` matching. For ordered additive directives such as `IdentityFile`/`CertificateFile`, keep OpenSSH's ordered-list semantics; allow an ordered list in JSONC or repeated CLI entries, try higher-priority entries first, and document that specifying one is **not** an exclusive identity list. Never read the keys themselves.

For example, a private `client.jsonc` can contain:

```jsonc
{"common":{"ssh":{
  "defaults":{"ConnectTimeout":15},
  "operations":{"entry.connect":{"ServerAliveInterval":30},"node.install":{"ConnectTimeout":45}}
}}}
```

`mkchad-commander node install matthew@mahler --ssh-option ConnectTimeout=90` changes only this install. `--ssh-option` accepts one typed option per argument, not a shell command or unrestricted `ssh` argv. On session `exec`, tokens after `--` remain literal program arguments.

| Origin / operation | When these settings apply |
|---|---|
| Local attended CLI (`client.jsonc`): `node.install`, `node.add`, `entry.connect`, `session` (exec/shell/tmux) | On a fresh SSH launch, including explicit reconnect by saved entry name. Preserve TTY/one-login and session-display contracts. Do not save invocation overrides as the new default. |
| Server launching an authorized leg (`server.jsonc`): `peer.connect`, `forward.open` | Use **that server account's** SSH configuration and operation defaults, with noninteractive BatchMode and exact local endpoint/rule policy. A CLI override may reach a locally initiated leg only via a validated, operation-specific local interface; reject it for remote-owned legs rather than sending option strings, paths, agent sockets or credentials across the mesh. |
| Existing connection or read-only/mutation dispatch without login | Discovery, status, shutdown, release and mandatory mux control calls never re-evaluate ambient SSH config or initiate a login. A warm add/connect reports reuse and that any fresh-login override was not applied. Reject overrides for commands that never launch SSH; don't silently reconnect to make a setting take effect. |

**Implementation and sequencing.** Depends on the U3/U4/U6 launch profiles and U7/U9/U12 attended clients. Start with a shared resolver (proposed `src/ssh/options.rs`, `src/config.rs`) and the two Mahler acceptance cases in `src/client/{add,entry}.rs` and `src/ssh/attended.rs`; then integrate `src/client/{session,forward}.rs`, `src/ssh/{terminal,transport,service,reuse,launcher}.rs`, CLI parsing/help, `README.md` and child `AGENTS.md`. Replace only the blanket isolation rules this requirement supersedes. Retain isolated, mandatory operations on an already verified mux and existing narrow borrowed-master proof; do not claim new reuse from matching option text.

- Let OpenSSH evaluate its own `Host`, `Match` and `Include` rules on the initiating machine. Use bounded effective-config inspection for the **actual** host/account/operation before a deliberate launch, not a homemade SSH-config parser. `ssh -G` is not an inert discovery probe: trusted local `Match exec` may run. Never evaluate it from untrusted discovery data or in the single-threaded serving loop. Qualify a launch from the validated settings without rereading changed config into an unchecked connection. Prove equivalence for supported versions/options before enabling each launch profile.
- Apply typed, bounded `-o` arguments for supported settings (e.g. identity/agent selection, authentication preferences, known-hosts files, timeout and keepalives). Follow [OpenSSH precedence and list semantics](https://man.openbsd.org/ssh_config.5#DESCRIPTION); concatenating lower-priority scalars first gives the wrong result. No general-purpose command, alternate config file, unknown SSH flag or secret value channel via CLI/config/mesh. Redact option values in logs/JSON and identify conflicts by operation, option name and source layer.
- Reserve mux path/ownership, fixed remote command, requested listener rules, PTY/streams, no agent forwarding, session X11 mode, retry budget and host-key verification floor. Refuse incompatible **effective** options (e.g. required `ProxyJump`/`ProxyCommand`, extra forwards or `RemoteCommand`) before login, naming the conflict; never connect directly as a substitute. Distinguish explicit conflicts from harmless OpenSSH built-ins. Do not assume `ClearAllForwardings` preserves Commander-supplied `-L` rules; prove exact listener behavior for each profile. Existing U6 same-stream proof, U12 entry pins, and single-attempt cleanup remain release gates.
- Use the user's normal known-hosts trust on fresh connections; a known good key should not prompt again. Never accept a changed key or weaken a stricter system/user policy. Treat existing Commander-private trust stores as migration input, not an unconditional second source of accepted keys: preserve existing pins, detect conflicts, explain explicit re-verification where equivalence cannot be established, and never overwrite or silently merge the user's SSH files. Changes to SSH alias resolution cannot authorize a different pinned server.

**Acceptance:** Use disposable NSS homes, SSH config/Includes, known-hosts, keys and sshd fixtures, never operator credentials. Add `tests/ssh_options.rs`; extend `tests/{node_add,named_entry,sessions,ssh_transport,forward_chain,peer_pairing}.rs` and their native SSH fixtures. (1) Compare an ordinary fresh `ssh` login and Commander using the same alias, nonstandard port, disk key, empty agent and established host trust; also exercise a configured agent and ordered identities. Count exactly one cold authentication and zero on warm reuse. (2) Assert per-key precedence with 15/45/90-second timeouts, node profiles, another operation unaffected, repeated additive options, malformed/reserved options and literal session argv. (3) Unknown host prompts only where allowed; changed keys, legacy-store disagreement and changed ServerKey fail closed. (4) Required unsupported jumps, ambient forwards and conflicting mux options yield a named diagnostic, no fallback and zero unintended connections/listeners; retain exact process/peer proof on supported paths. (5) Distinct Schumann/Mahler settings apply only at their actual origin. Graph/status/shutdown perform zero config evaluations and zero SSH logins. Repeat the new named-entry walkthrough with **no preloaded agent** as the usability gate.

### U14. Query a running mesh node's version — R13

**Goal / requirements:** report the actual running target release through existing links (R13; backlog §1), preserving R4/R10 bounded discovery and entry selection.

**Dependencies:** U15–U16; existing U5/U10 node resolution, not unfinished general route execution.

**Files:** `src/main.rs`, `src/help.rs`, `src/client/node.rs`, `src/client/entry.rs`, `src/client/discovery.rs`, `src/server/version.rs`, `src/server/relay.rs`, `src/server/mod.rs`, `src/protocol.rs`; proposed `tests/node_version.rs`; extend `tests/local_control.rs`, `tests/mesh_routes.rs`, `tests/named_entry.rs`; `README.md`, `AGENTS.md`.

**Approach / patterns:** add `node version NODE [--json]` with the shared entry resolver. Freeze an unambiguous target's ServerKey/generation and send a fixed read-only typed query. Reuse `server::version` release validation and `relay::Query`/`Metadata`, not generic operation forwarding. Return target identity, observed generation, running release and bounded selection metadata. Separate ambiguity, unreachable, unsupported, missing/invalid version and replacement outcomes.

Introduce the negotiated typed extension without unsolicited changes to strict legacy response shapes. Check intermediate support too. No CLI/package-version substitution, ambient SSH config evaluation, login, start, install or reconnect.

**Test scenarios:**
1. **Happy:** direct and two-hop targets report deliberately different running/CLI versions; JSON identifies the queried server/generation.
2. **Edge:** exact keys, duplicate aliases, offline contacts, oversized/terminal-unsafe release strings and generation changes return distinct bounded outcomes.
3. **Failure:** old target/intermediate, missing version, truncated reply and failed route never activate or reconnect.
4. **Integration:** explicit named entry, saved default and `--local-entry` select the expected graph. Fixture markers prove zero SSH/config evaluation/mutation; existing `server version` retains its selected-local-endpoint contract.

**Verification:** focused `node_version` plus affected local/mesh/entry tests pass. A disposable relayed query reports the actual target release with zero new authentications. Human output is inert; JSON stdout is one parseable result.

### U15. Reconcile canonical managed-slot discovery — R18

**Goal / requirements:** all managed callers locate the same actual node/account slot (R18; backlog §5), preserving R1/R3/R8/R10 and KTD11.

**Dependencies:** existing add/start/entry; capture U17 baseline before changing shared fixtures.

**Files:** `src/config.rs`, `src/server/start.rs`, `src/server/locator.rs`, `src/client/start.rs`, `src/client/add.rs`, `src/client/entry.rs`, `src/ssh/bootstrap_target.py`, `src/ssh/node_start.py`, `src/ssh/entry_locator.py`; proposed `tests/managed_slot.rs`; extend `tests/node_start.rs`, `tests/node_add.rs`, `tests/local_control.rs`, `tests/named_entry.rs`, `tests/peer_pairing.rs`, `tests/fixtures/bootstrap_config.py`, `tests/fixtures/u9_ssh.py`, `tests/fixtures/u12_entry.py`; `README.md`, `AGENTS.md`.

**Approach / patterns:** characterize Rust/bootstrap/locator precedence before changing it. Use one shared corpus to implement the Planning Contract's explicit/config/policy/XDG and sole-generated-config rules. Keep location separate from activation and named-entry selection. Verify live protected endpoints, full identity, generation and applicable API after location. Reuse `config::resolve`, detached runtime, selected-runtime startup lock, no-clobber inspection and post-bind locator publication.

Stale/conflicting hints or configs produce diagnostics, not scanning, takeover, deletion or implicit startup. Explicit separate slots remain selected; changed endpoints never repin contacts.

**Test scenarios:**
1. **Happy:** add/start/local hello/peer hello/entry connect reach one generation across fresh login and detached shells with differing XDG values.
2. **Edge:** settings, node overlays, generated config and explicit overrides follow the same precedence; shared-home nodes keep node-local endpoints.
3. **Failure:** ambiguous generated configs, stale/future hints, absent endpoint, unsafe permissions, full-identity mismatch and changed pins refuse without unlinking or starting another slot.
4. **Integration:** concurrent add/start reuse one generation; Rust/Python location agrees on the corpus. Explicit alternate slots remain isolated and unchanged.

**Verification:** `managed_slot` characterization then affected startup/add/entry/peer targets pass. Native fixtures record matching hello identities and one generation without extra authentication. Report new Python 3.6/native ARM paths unqualified until actually exercised.

### U16. Explain and explicitly select the entry — R15

**Goal / requirements:** distinguish local origin from saved graph entry (R15; backlog §3), preserving R9/R10 offline-default refusal and KTD12.

**Dependencies:** U15.

**Files:** `src/main.rs`, `src/help.rs`, `src/client/entry.rs`, `src/client/mesh.rs`, `src/client/node.rs`; extend `tests/named_entry.rs`, `tests/node_shutdown.rs`, `tests/mesh_config.rs`, `tests/help.rs`; `README.md`, `AGENTS.md`.

**Approach / patterns:** centralize `--local-entry` and structured selection description in `entry::options`, retaining `Live` guards and exact mutation target freezing. Preserve saved-default precedence and the regression `offline_default_never_falls_back_to_live_local_and_socket_overrides_it`. Add bounded selection JSON and escaped human guidance, never prose in JSON stdout.

An offline default names its selection source and offers explicit local selection or explicit reconnect. Do not probe local health as fallback. Add output/help explains its local origin can differ from a later graph entry. Preserve shutdown's target-selector meaning and document `node shutdown --local --local-entry`.

**Test scenarios:**
1. **Happy:** both entries healthy, no saved default and fresh-terminal saved default show the actual entry and source.
2. **Edge:** healthy local mesh/offline saved default fails visibly; `--local-entry` reaches local without changing the default.
3. **Failure:** conflicting selectors, unknown names and changed owner/pin/generation refuse before mutation, login or retry.
4. **Integration:** local add followed by remote-default failure explains the difference. Shutdown selector combinations dispatch once to the intended target. Selection metadata leaks no socket/mux/ingress lookup path.

**Verification:** focused named-entry/shutdown/mesh-config/help tests pass, asserting selection source and graph entry, with zero unexpected login/reconnect/replay markers.

### U17. Measure and improve suite efficiency — R14

**Goal / requirements:** repeatable runtime improvement with unchanged coverage and safety checks (R14; backlog §2; KTD14).

**Dependencies:** baseline capture precedes changes to shared fixtures; measured optimization can proceed independently afterward. One resource-intensive run at a time.

**Files:** proposed `scripts/test_timing.py`, `tests/suite_timing.rs`; measured hotspots only in existing test targets/fixtures; `README.md`, `AGENTS.md`. Candidates include `tests/fixtures/u9_ssh.py`, `tests/fixtures/u6_ssh.py`, `tests/fixtures/u7_ssh.py`, `tests/fixtures/u12_entry.py`, `tests/fixtures/operator_terminal.rs`; change only demonstrated hotspots.

**Approach / patterns:** produce bounded harness-owned records for compilation, fixture setup, individual cases and total wall time under the governed disposable root. Use stable Cargo machine-readable artifact discovery, not unstable libtest JSON or presentation parsing for executable selection. Preserve an explicit default/opt-in test inventory.

Capture at least three comparable paired warm runs before/after, holding profile, test list, toolchain and host conditions constant. Separate cold build/recompilation/setup costs. Retain a compact sanitized evidence summary; invent no absolute duration target.

Optimize measured repeated setup, fixed delays and polling using monotonic bounded readiness. Shared immutable setup is allowed only with isolated mutable state/cleanup. Host-permitted bounded lightweight concurrency must not overlap heavyweight suites or share SSH/NSS/PTY resources. Characterize timeout, interruption and cleanup before changing fragile fixtures.

**Test scenarios:**
1. **Happy:** timing records distinguish build/setup/case/total and select actual Cargo-produced artifacts.
2. **Edge:** cached builds, empty profiles and unavailable optional prerequisites are recorded, not counted as speedups.
3. **Failure:** failed/interrupted setup, readiness timeout and test failures remain nonzero with unchanged assertions and cleanup.
4. **Integration:** identical before/after default and declared opt-in inventories retain all eight existing native U6 lifetime cases and authentication/replacement/no-replay checks.

**Verification:** timing-harness tests pass; paired warm medians improve by more than the larger observed within-profile run range. Report medians/ranges and cold-build/setup separately. A noise-masked gain does not demonstrate R14. Bounded performance repetitions are deliberate experiments, not permission to repeat broad suites after every unit.

### U18. Enforce directional policy at ingress and dispatch — R17

**Goal / requirements:** connection restrictions affect actual handlers, not just graph filtering (R17; backlog §4; KTD9 and KTD7 immediate-neighbor trust).

**Dependencies:** U15 and U14 negotiated metadata extension; independent of reverse forwarding in U19.

**Files:** `src/config.rs`, `src/protocol.rs`, `src/server/mod.rs`, `src/server/peer.rs`, `src/server/relay.rs`, `src/server/shutdown.rs`, `src/server/activity_end.rs`, `src/server/forward.rs`, `src/server/claims.rs`, `src/server/contacts.rs`, `src/client/discovery.rs`, `src/client/routes.rs`; proposed `src/server/policy.rs`, `tests/connection_policy.rs`; extend `tests/peer_pairing.rs`, `tests/mesh_routes.rs`, `tests/node_shutdown.rs`, `tests/activity_cli.rs`, `tests/forward_chain.rs`; `README.md`, `AGENTS.md`.

**Approach / patterns:** characterize existing control/mutation dispatch branches first. Add generation-fixed typed direction policies and server-owned ingress contexts. Bind private ingresses to verified registrations; enforce the operation matrix before local work/onward forwarding. Outgoing owners distinguish peer-admitted use from local use. Keep helper/local session admission inaccessible through peer ingress.

Follow `server::Connection` protected admission, strict typed frames, verified-record-only next hops and U6 exact claim checks. Advertise bounded effective grants and denied/unsupported/unreachable gaps, never ingress/mux paths or process handles. Preserve legacy profiles but refuse unsupported requested restrictions without shared-endpoint downgrade. Exact-claim cleanup exceptions grant no new acquisition; document pending settings versus effective generation policy.

**Test scenarios:**
1. **Happy:** authorized network use defaults to allow; independent read/mutation/onward/session grants affect their own classes only.
2. **Edge:** local use succeeds while peer-admitted onward use is denied; differing direction policies do not change each other.
3. **Failure:** forged origin/permission fields, shortened paths, unknown capabilities and shared-endpoint shortcuts cannot bypass a restricted supported path. Assert actual dispatch refusal.
   Include legacy C → A's shared endpoint → restricted A→B; lacking positive local proof must not grant A's local-use exemption.
4. **Integration:** three-node version/details/activity/shutdown/forward requests cross allowed/denied edges. Exact status/release works after admission withdrawal; stale selectors cannot alter successors.
5. **Trust boundary:** peer ingress cannot reach local helper/session admission; do not claim detection of a trusted neighbor reoriginating requests.

**Verification:** focused policy/typed-handler targets pass before mesh integration. Refusals precede scans, mutations, SSH launch and onward dispatch. JSON/graphs distinguish policy denial, unsupported capability and unreachability without exposing authority.

### U19. Add optional two-way control over one transport — R16, R17

**Goal / requirements:** two verified control directions during one attended authentication (R16/R17; backlog §4; KTD9–KTD10), preserving R8.

**Dependencies:** U15, U18; one-way add remains independently usable.

**Files:** `src/main.rs`, `src/help.rs`, `src/client/add.rs`, `src/ssh/bootstrap.rs`, `src/ssh/bootstrap_target.py`, `src/ssh/attended.rs`, `src/ssh/forward.rs`, `src/server/peer.rs`, `src/server/contacts.rs`, `src/server/mod.rs`, `src/protocol.rs`; proposed `tests/two_way_control.rs`; extend `tests/node_add.rs`, `tests/peer_pairing.rs`, `tests/connection_policy.rs`, `tests/fixtures/u9_ssh.py`; `README.md`, `AGENTS.md`.

**Approach / patterns:** use explicit `node add --two-way` (planning spelling), with independent policies carried through the original fixed bootstrap stream. Separate physical transport ownership from logical claims. Prepare private ingresses and exact local/reverse Unix rules, prove both identities/generations, then use the bounded provisional commit protocol.

Follow U9 attended handoff/no-fallback, `Peers` serialization and U6 claim/reconciliation patterns. Publish neither direction before both proofs. Report pending/partial/ready/expired, never claim atomic visibility across lost acknowledgements. Reconcile read-only; cancel only attempt-owned rules once. Healthy independent reverse edges conflict. Nonowners never signal the transport owner.

**Test scenarios:**
1. **Happy:** one cold authentication yields both hello/discovery directions on the same physical owner; warm inspection authenticates zero times.
2. **Edge:** asymmetric policies, release of either direction and multiple claims preserve other directions/sessions/forwards. Reverse control advertises no reverse session.
3. **Failure:** reverse-forward denial, wrong identity/generation, interruption and lost commit/cancel acknowledgements produce bounded non-ready/partial states, not hidden one-way success. With owner alive but setup client exited, delayed status/commit/renewal cannot indefinitely retain provisional claims or resurrect expired attempts.
4. **Integration:** concurrent same/opposite setup, healthy reverse-edge conflict, provisional expiry, owner death and transport loss avoid duplicate transports and unrelated cleanup. Verify nonowner release never kills origin processes.

**Verification:** focused two-way/add/peer/policy targets and disposable native SSH pass. Record actual authentications, one physical owner, both generation proofs, observed publication and scoped cleanup. Unsupported versions/site policy remain unavailable with tested reasons.

### U20. Qualify direct owned-master session reuse — R20, R17

**Goal / requirements:** direct shell execution on the selected owned connection with zero new authentication (R20/R17; backlog §7; KTD4–KTD5, KTD9–KTD10, KTD13), preserving R6.

**Dependencies:** U15, U18; U19 is not required—one-way owned add is enough.

**Files:** `src/client/session.rs`, `src/client/add.rs`, `src/server/mod.rs`, `src/server/peer.rs`, `src/server/contacts.rs`, `src/ssh/bootstrap.rs`, `src/ssh/bootstrap_target.py`, `src/ssh/attended.rs`, `src/ssh/reuse.rs`, `src/ssh/terminal.rs`, `src/ssh/session_loader.py`, `src/protocol.rs`; proposed `tests/session_reuse.rs`, `tests/fixtures/u20_reuse.py`; extend `tests/sessions.rs`, `tests/node_add.rs`, `tests/connection_policy.rs`, `tests/fixtures/u5_x11.py`, shared `tests/fixtures/u7_ssh.py` only as needed; `README.md`, `AGENTS.md`.

**Approach / patterns:** first qualify actual-channel binding/no-fallback with documented OpenSSH in an isolated native fixture. Replace the master between selection, channel creation, helper readiness and commit. Do not invent a descriptor/mux mechanism or promote advisory observations into execution authority.

Add a narrow requester-local admission/claim path for exact owned direct records. Revalidate account/destination, direction/session policy, owner/connection instance, relevant generations and trusted helper receipt through commit. Use existing U7 digest-pinned helper, framed proof/pre-exec commit, literal arguments and terminal handling—not mesh exec RPC or another session implementation.

U20 owns receipt production in one-way attended add/bootstrap/handoff, independently of U19. Bind the fixed-helper capability receipt to the selected immutable digest and live admission context. Existing artifact/API compatibility receipts do not by themselves grant session execution.

First positive profile is explicit `--no-x11`; default graphical reuse refuses without requester-specific selected-channel proof. Keep explicit fresh sessions separate. Control/session claims retain their own lifetimes; closing a shell never exits the master. Do not reevaluate ambient SSH settings, adopt borrowed/cold records, choose another route or authenticate on refusal.

**Test scenarios:**
1. **Happy:** two direct no-X11 shells share one eligible master, authenticate zero times and independently report exit status.
2. **Edge:** close either first; other shells, both control directions and unrelated forwards survive. Last control release defers cleanup while a shell remains without recreating the edge.
3. **Failure:** death/replacement, wrong account/key/generation, revoked grants, absent helper receipt and unsupported layout refuse before commit. Include replacement by another master reaching the same account/ServerKey/generation: helper hello alone cannot distinguish it, so the actual-channel oracle must. Possible commit followed by loss is unknown, never replayed.
4. **Display:** unknown/wrong requester proof refuses default X11; no silent no-X11, trusted-X11 widening or fresh login.
5. **Integration:** native replacement/no-fallback tests count authentications and bind the actual executing channel. EOF/signals/resize/loss restore PTY state; remote named entries cannot donate masters. Pre-commit cancellation starts no program and releases only its claim.

**Verification:** focused reuse/session/policy tests pass, plus positive native actual-channel evidence—not argv/mux-check assertions alone. If binding cannot be qualified, withhold executable reuse and record R20 unmet; refusal coverage does not complete the positive goal.

### U21. Add `shell NODE` convenience — R19, R20, R15

**Goal / requirements:** simple managed-node shells without handwritten target config (R19/R20/R15; backlog §6–§7; KTD5, KTD10, KTD12–KTD13).

**Dependencies:** U16, U20.

**Files:** `src/main.rs`, `src/help.rs`, `src/client/session.rs`, `src/client/entry.rs`, `src/client/node.rs`, `src/server/peer.rs`; proposed `tests/shell_cli.rs`; extend `tests/help.rs`, `tests/named_entry.rs`, `tests/sessions.rs`, `tests/session_reuse.rs`, `tests/fixtures/u20_reuse.py`; `README.md`, `AGENTS.md`.

**Approach / patterns:** resolve NODE by shared alias/exact-key and entry selection, then independently require a requester-local eligible direct record for that exact target/generation. Obtain account/destination/helper trust from verified managed setup, not graph labels or manual `session_targets`. Delegate admission/channel/commit/PTY/claim handling to U20/U7.

A remote entry may identify a node but cannot lend its master. Plain `shell NODE` preserves requested X11 and explains missing reuse proof; document initial successful `shell NODE --no-x11`. Reconnection/authentication remains a separate explicit operation. Reverse-only/relayed control does not become shell execution.

**Test scenarios:**
1. **Happy:** managed add → fresh terminal → alias/exact-key no-X11 shell needs no handwritten session config and zero new authentications.
2. **Edge:** explicit local, saved entry and fresh-terminal selection agree; remote graph visibility alone cannot authorize local execution.
3. **Failure:** ambiguity, offline/unsupported target, denied grant, reverse-only/relayed reachability or absent local master gives actionable refusal without login/alternate execution.
4. **Integration:** two shells, resize/exit/terminal restoration, lost commit reply and one-shell closure preserve U20 semantics and unrelated traffic. Default X11 never silently downgrades.
5. **Compatibility:** legacy tmux/configured fresh-session APIs retain behavior; selector conflicts fail before admission.

**Verification:** shell/help/entry/reuse tests pass and disposable managed walkthrough records exact identity/generation, zero new authentications and a surviving master/forward after exit.

---

## Verification Contract

- **Per increment:** run the focused child test target through the provisioned `container-tools host exec --` toolchain. Use injected time, process tables, socket roots, fake tmux/SSH and sanitized transcripts. Fixture resources are owned by the test; no operator processes, control sockets, credentials or live tmux sessions. One resource-intensive suite at a time.
- **Integrated acceptance:** use disposable unprivileged nodes/accounts or isolated test namespaces with ephemeral SSH configuration, a test echo service and a test X display. Exercise the two-laptop walkthrough plus external-activity selection across a relay. Record actual SSH/tmux/kernel capabilities. Separate opt-in site checks for Schumann/Delta, Lustre homes, MFA and permitted rotation; report any unavailable gate explicitly.
- **Release:** honor `AGENTS.md` and `.cargo/config.toml`: locked Cargo tests and release build with isolated child target directory; inspect the installed release binary with `file` and `ldd` for static CRT. Exercise legacy save/restore against fixtures and staged prefix install. Cross-compilation alone does not qualify another OS/architecture.
- **Lifecycle acceptance:** record authentication count, transfer count, verified peer hello and target generation for cold and warm `node add`. For `node shutdown`, record acknowledgement, independently observed fixture exit and graph convergence as three separate results. Opt-in Delta-AI qualification uses one explicitly selected site-permitted node; automated tests do not require that site or operator credentials.
- **SSH configuration acceptance:** compare the installed CLI to ordinary OpenSSH in the same disposable home with an empty agent and password authentication disabled. Check the actual selected account, host-key decision and login count, not just generated argv. Run discovery with a fixture marker for config evaluation and require it to remain untouched. Qualify both architectures against the same configuration contract.
- **Next-round sequencing:** capture U17 baseline first, then U15 → U16 → U14. U18 precedes independent U19/U20; U21 follows U16/U20. Dependencies are not permission for concurrent heavyweight verification.
- **Focused next-round verification:** use the governed child toolchain/target directory for proposed `managed_slot`, `node_version`, `suite_timing`, `connection_policy`, `two_way_control`, `session_reuse`, `shell_cli` targets and named affected tests. Native SSH/PTY/X11 remains opt-in using disposable NSS homes/keys/endpoints. Do not use operator state.
- **Policy and two-way acceptance:** exercise real three-node ingress/dispatch across operation classes, default allow and directional opt-out. Record denied/unsupported/unreachable separately. Prove one authentication/physical owner, both generation proofs and scoped release; lost acknowledgements expose bounded partial/unknown states.
- **Reuse acceptance:** prove zero new authentications and selected executing-channel binding through helper commit, including master replacement/loss, wrong account/grants/generation, concurrent shells and unrelated forwards. Default X11 refusal is not graphical qualification.
- **Performance acceptance:** at least three comparable paired warm runs with unchanged test inventories; report median/range plus separate cold-build/setup costs. Gain must exceed the larger observed within-profile run range. Skipped/weakened cases are not improvement.
- **Evidence boundaries:** report deterministic tests, native x86 runtime, cross-builds, native ARM, Python 3.6 and site/MFA/cgroup/network-home checks separately. Earlier-release evidence cannot qualify new behavior by inference. Run focused/subsystem verification before one broad closeout, except the bounded performance experiment.
- **Stop conditions:** cross-user control, wrong-process signalling, reporting an unverified path as active, destructive cleanup of borrowed resources, or two serving generations block the affected release. A missing platform prerequisite is an unsupported capability, not a passing check.

---

## Definition of Done

**Next-round completion means U14–U21, not reimplementation of U1–U13.** Version/selection/location pass direct, relayed and fresh-terminal cases without implicit login/activation. Timing demonstrates a gain beyond noise with unchanged coverage. Directional policy is enforced at real dispatch. At least one documented native profile demonstrates two-way control with one authentication and direct no-X11 shells with zero new authentications.

Tested unsupported outcomes let unaffected increments ship but do not satisfy positive two-way/reuse goals. Failed actual-channel qualification leaves U20/U21 and next-round completion unmet for that profile. Default requested X11 is unchanged; initial graphical reuse may be visibly refused and is not claimed qualified.

README/child instructions cover selection, canonical slots, immediate-neighbor trust, policy/mixed versions, partial publication, ownership/claim lifetimes and qualification limits. Verify and commit coherent child changes before the separate parent gitlink update. All original full-release commitments below remain.

For the workstation usability milestone, a new shell on either supported Linux architecture runs the same Commander launcher from the same release package. After one explicit entry setup, the operator can inspect the mesh and stop a named downstream server by name alone. Qualify U11 and U12 together using the client-only Mahler topology; retain U10's separate three-server relay test. The earlier manual tunnel and independent PID observation are qualification evidence, not required operator steps.

The SSH settings milestone is done when the Mahler walkthrough works with the same disk identity and established host trust as ordinary SSH, per-operation and CLI settings affect only the intended fresh launch, and a conflicting option yields an actionable refusal without a different connection attempt.

Each unit’s acceptance cases pass or its explicitly optional capability is withheld with a tested reason. Local inventory/cancel ships independently. The full mesh release additionally demonstrates an authenticated remote selection, an any-source forward with rollback, isolated shells/tmux/X11, and the continuity proof on at least one supported rotation profile. README documents supported profiles, cold vs planned restart and evidence limits. Verify and commit the child changes before a separate coordinating-repo gitlink update. No deployment is implied by completing this plan.

**Engineering references:** [OpenSSH client and forwarding](https://man.openbsd.org/ssh.1), [master-owned display](https://man.openbsd.org/ssh_config.5#ControlMaster), [tmux option scope](https://man.openbsd.org/tmux.1), [pidfd lifecycle](https://man7.org/linux/man-pages/man2/pidfd_open.2.html), [fork semantics](https://man7.org/linux/man-pages/man2/fork.2.html), [Unix socket credentials](https://man7.org/linux/man-pages/man7/unix.7.html). Site capability, crypto-library selection/qualification and route-weight calibration are execution gates; none requires reopening the client/server product scope.

The lifecycle increment is done when one invocation makes a fresh node usable in the graph with one login, a repeat reuses compatible resources, and a different mesh client can stop that exact server. Test the human/JSON outcomes and exit behavior in the CLI table. If the stopped server was the only relay to another node, report the downstream node as unreachable, not stopped; nodes with surviving paths remain visible. See [OpenSSH multiplexing and fallback](https://man.openbsd.org/ssh_config.5#ControlMaster) and [CLI subcommand and output conventions](https://clig.dev/#subcommands).
