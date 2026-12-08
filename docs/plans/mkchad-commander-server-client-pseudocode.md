# Commander server and client: working pseudocode

**Working draft on `mkchad-v1-2`.** This follows the [SSH-first connection roadmap](2026-08-04-001-feat-mkchad-commander-existing-worker-connection-plan.md). The routines below are proposed behavior. `mkchad-commander-server` (the roadmap's `mkchad-server`) and `mkchad-commander-client` name roles; how they are packaged is open.

## Processes

### `Server`

Each server listens on a private Unix-domain control socket by default, observes its own node, and communicates with its direct peers. It manages SSH connections originating on its node. The client gathers these local views to build the map and choose a route.

Servers form a distributed mesh. Each server authenticates its caller, then relays authorized requests over its own connection to the next neighbor. Private Unix socket to private Unix socket is the default. Either end of a configured forward can instead be loopback TCP; a control hop with TCP at either end requires a peer-authenticated session. Only the two servers on that hop hold its pairing material, in memory.

*Metadata the server keeps or can query*

* node resources
* slurm environment if it exists
* available tmux sessions
* configured service endpoints on this node
* Effective inbound SSH authentication policy for the relevant account and source, where known
* Usable outbound SSH masters and the number of active Commander paths this node relays
* SSH activity visible under the operator's OS account, including sessions and forwards started outside Commander
* A list of other servers we are currently maintaining a connection to

*Server actions*
* Set up control master settings like a port forward
* Cancel control master settings like port forwards
* Automatically set up port forwards to certain destinations when the server connects to them (saved in a config file, or configured through gui)

### `Client`

The first client is a CLI for listing local SSH activity, inspecting its evidence, and ending explicitly selected SSH processes. Add TUI actions incrementally over the same operations. In terminal listings and diagnostics, visibly escape untrusted control characters and embedded line breaks; dispatch by opaque selection ID, never by displayed text.

* Present a list or graph of known nodes with mkchad-commander-server processes running on them
* Request nested tmux connection to a tmux session on another node
* Run a program with arguments or open an interactive shell on another node
* Inspect a node's SSH activity and explicitly end one or more selected SSH clients, including ones started by hand
* Forward X11 to the requesting client's display by default for shells, commands and tmux attachments. `--no-x11` requests a session with X11 forwarding disabled.
* Build a node map by querying reachable servers, starting with the local server. Compare routes by expected authentication effort, hops, and each relay's active path count and configured cost.
* Request a direct SSH link from one selected endpoint to another, even when automatic routing would choose a relay.
* Request a chain of port forwards between any two known nodes. The listener belongs to the selected source node, which need not be the requesting laptop.

## Local configuration and socket placement

**Proposed layout:** `server.jsonc` and `client.jsonc` (JSON with comments) under `$XDG_CONFIG_HOME/mkchad-commander/` (default `~/.config/mkchad-commander/`). The directory is private to the operator (`0700`); create config files with mode `0600`. A home directory on Lustre can hold both files. Each process reads its role's settings on the machine where it runs and applies that node's profile over the common defaults.

| File | What it tunes |
|---|---|
| `server.jsonc` | `socket_dir`, peers, services and forward rules, wallclock and CPU rotation thresholds |
| `client.jsonc` | Entry server, discovery budget, route costs, X11 preference (on by default); an explicit request such as `--no-x11` wins for that connection |

```text
socket_directory(node, server settings) → private runtime directory or reason:
    use this node's configured absolute socket_dir, else $XDG_RUNTIME_DIR/mkchad-commander
    if neither is available: ask for socket_dir and show a site-local scratch path as an example
    create or verify a user-owned private directory on node-local storage
    if privacy cannot be enforced or a socket pathname cannot be bound: report path and reason
```

The server puts its control socket, helper pairing socket, and Commander-created Unix forward listeners under that directory. The local client and helper resolve the same server endpoint from the node's settings; SSH peers use the endpoint on the destination node. A pathname visible on two nodes through Lustre does **not** make a Unix listener reachable across those nodes. Two headnodes can read one shared `server.jsonc` but each bind `control.sock` in its own node-local runtime directory. Pairing secrets still live only in memory.

## Shared vocabulary

`name(inputs) → outcome` names a routine. Indented lines describe decisions in order; `return` ends that path. Records below name the information that crosses between routines, not its wire format. **Draft choice** marks a policy worth changing in review.

```text
SSHLink     = origin and target endpoint description, direction and other properties
SSHRoute    = name, ordered transport segments (each has an SSH origin, destination and optional transit-only jump hosts)
ServerKey   = reported node name, server's own listening endpoint (socket path or TCP port), reported OS username
ForwardRequest = route ID, source node and listen endpoint, destination node and target endpoint
LinkRecord  = origin, authenticated destination/account, owned or borrowed, local control handle, optional SSH PID,
               supported operations, managed forward specs and their claims
SSHActivityRow = origin ServerKey, process-instance selection ID, session/forward summary,
                 provenance (Commander-started / external / unknown), evidence per fact
Evidence    = fact, status (observed / confirmed / unknown), source, last checked
Connection  = client connection ID, selected route, attachment, owned forward legs
Neighbor    = expected peer identity, SSHLink, saved local control endpoint, last check
LocalFacts  = this node's inventory, locally negotiated SSHLinks, direct peer status
Details     = responding server, observation times, inventory, direct neighbors,
              inbound auth policy, permitted outbound SSH options and master states,
              active managed relay path count and time checked (or unknown)
NodeMap     = client's details by server identity, directed control and SSH edges,
              failed or unfinished queries and their reasons
```

A route describes where to connect. An SSH master is a running transport on the machine that started it. A connection can use that master without owning it. A target port or configured service name is interpreted on the selected destination; it does not change SSH host verification or forward policy.

**SSH compatibility:** Use the installed SSH client's documented interfaces for login, shell/exec, PTY and ordinary TCP local forwarding (`-L`). A jump route can be a chain of those plain forwards; it does not require `ProxyJump` or a private multiplexing protocol. Probe each hop for optional facilities such as ControlMaster operations and Unix-socket forwarding. Without multiplexing, use a separate managed SSH transport where supported; without stream-local forwarding, use TCP only under the authenticated TCP profile. If an action needs an unavailable capability, identify the hop and capability.

## mkchad-commander-server

### S1. Observe this node

**Draft choice:** one server per operator per node. A laptop, relay and headnode run the same loop.

```text
cold_start(node, site profile):
    load server settings for this node; resolve socket_directory(node, settings)
    start with empty in-memory incoming[origin peer] and outgoing[destination peer] maps
    bind the control endpoint and a separate local-only pairing socket in the user's private
        runtime directory; a configured TCP control listener binds only to loopback
    on bind failure report the conflict or error; do not switch transports
    refresh_local(); schedule checks of configured neighbors and process usage (S5)
    handle local changes and peer checks; authenticate and authorize requests before dispatch

refresh_local():
    collect observe_node(), observe_sessions_and_services(), observe_links(), inbound_policy() and relay_load()
    keep these facts locally with their check times for the next details request

observe_node():
    read node capacity, allocation and observed availability separately
    query local Slurm context and SSH listener information; distinguish absent from unknown

observe_sessions_and_services():
    list this operator's tmux sessions and locally configured service endpoints
    distinguish a configured endpoint from one checked to be listening

observe_links():
    refresh the local SSH link table with estimate_ssh_activity(); discovery alone creates no ownership claim
    consider any known ControlMaster this account can access, including masters started outside Commander
    check usability for its authenticated destination and account; report the directed hop and capabilities
    distinguish X11 enabled with a known display context, disabled, and unknown; never publish X11 cookies
    describe our direct neighbors and their last probe results separately from transport health

inbound_policy():
    summarize effective local sshd configuration, including applicable Include and Match rules
    report allowed alternatives and required combinations for known account/source contexts
    if config is unreadable, context is missing, or PAM/site policy determines the challenge:
        mark the unresolved requirement unknown; keyboard-interactive alone does not prove MFA

relay_load():
    count distinct active Commander-managed paths using this node as an intermediate relay
    count two paths sharing one SSH master as two; report unknown if records are incomplete
    return the count and check time; no SSH byte counters or privileged metrics required
```

**Default control access — Unix sockets:** Keep both the server socket and each locally forwarded socket in user-owned, mode `0700` directories on their respective nodes. Local access relies on that directory boundary; remote access also requires SSH login to the authorized account. No Commander password is needed in this mode. OpenSSH supports `-L local_socket:remote_socket` ([ssh(1)](https://man.openbsd.org/ssh.1#L)); the target site must permit local stream-local forwarding. Confirm support with a Commander hello through the forwarded socket. If forwarding is unavailable or denied, report that hop's failure rather than silently opening a TCP port.

**Mixed and TCP control hops:** Select the listen endpoint and target endpoint independently. For Unix → TCP, TCP → Unix or TCP → TCP, use a target control listener that *requires* peer authentication on every new session. In particular, never expose a passwordless Unix listener through a local TCP port. The helper's pairing socket is local-only and is never a forwarding target.

### Pair a single directed hop

The authority to pair is the ability to run the helper as the destination's OS user over authenticated SSH. The origin's `ServerKey` labels the credential; claiming that name on a network listener grants nothing. For Schumann → Delta, Delta keeps `incoming[Schumann]` (a verifier); Schumann keeps `outgoing[Delta]` (the credential). Delta → Schumann would be a separate pairing.

```text
pair_with(destination):                         # runs on the originating server
    run pair-incoming as the destination user via a verified SSH command channel
        reuse the existing SSH master when available; otherwise use normal SSH login
    send our ServerKey; receive the new credential directly into outgoing[destination]

pair-incoming(origin):                          # helper on the destination
    ask the running server to issue_for(origin) through its private local pairing socket
    return the result only on the calling SSH channel; if the server is absent, report failure

issue_for(origin):                              # destination server, local pairing socket only
    generate a fresh random credential and replace only incoming[origin] with its verifier
    return the credential once to the helper

open_peer_session(destination, forward):
    for a private Unix-only hop: check the expected peer through the protected forward
    for a hop requiring credentials: use outgoing[destination] in a mutually authenticated
        exchange with the expected peer; destination checks incoming[our ServerKey]
        if the pairing is missing or stale: pair_with(destination) and try once more
    on identity mismatch or failed authentication: stop before dispatching requests
```

The helper uses a Unix socket **on the destination**; SSH need not support forwarding that socket. Pairing material stays out of files, logs, command arguments, node maps and relayed messages. The runtime socket pathname is not a credential.

### Inspect and manage this account's SSH activity

```text
estimate_ssh_activity() → SSHActivityRows, visibility gaps:
    enumerate this account's visible local SSH client processes; join with LinkRecords by process instance
    identify each row by its origin node and opaque process-instance ID, never by destination or PID alone
    mark Commander-started only for a matching launch record; keep external or unknown provenance otherwise
    record evidence for destination, TTY/session, master and local/remote/dynamic forwards separately
    mark inferences observed, facts verified by a matching live check confirmed, and unresolved facts unknown
    return structured summaries and check times; retain missing observations as stale when a scan is incomplete

request_cancellation(origin, selected IDs):         # client
    send end_ssh_activity(selected IDs) through the authenticated mesh to the server that issued the IDs
    return its outcome per selection; if the reply is lost after dispatch, report unknown and refresh the list

end_ssh_activity(selected IDs) → outcome per ID:
    on the selected node, authorize the operator request; resolve exactly those process instances
    for each selection, verify it is still this account's SSH client using a stable process handle
    if verified: request graceful termination through that handle and check whether it exited
    if identity changed or cannot be confirmed: leave the current process alone
    return ended, already gone, still running, or unverifiable for each; refresh affected links
```

For example, `-L` in an external client's startup arguments is **observed** evidence of a requested forward. A check tying the live listener to that process **confirms the listener**, not end-to-end service reachability. Its provenance stays external. Conversely, a Commander launch record establishes who started a process, not whether it is still alive.

The client offers two distinct actions. **Release forward** drops the selected forward claim via `release_leg`. **End SSH process** shows the origin, selected process instance and known dependents before dispatch; a shared master may have additional sessions or forwards Commander cannot enumerate. Automatic disconnect cleanup only releases Commander's claims; ending an externally started SSH client requires the operator's explicit selection. If a platform cannot bind termination to the listed process instance, that row is inspect-only.

### S2. Establish a direct neighbor and reuse its control endpoint

```text
probe_peer(candidate) → ready neighbor or reason:
    resolve candidate against local peering policy; if unauthorized, keep as learned only
    serialize setup for this neighbor; try its saved endpoint with a bounded authenticated hello
    if identity and protocol match on the expected transport: return the verified neighbor
    if identity differs: report mismatch; do not send commands or adopt the listener
    otherwise: mark the old entry unusable and call connect_neighbor(candidate)

connect_neighbor(candidate):
    borrow an accessible matching outbound master; otherwise open_managed_link(candidate)
    acquire the configured mesh-owned SSH forward (S4)
    open_peer_session(candidate, forward); on failure release the new claim
    save the verified Neighbor locally; reconcile configured on-connect rules
    return the neighbor, reporting any optional rule failures separately

open_managed_link(candidate):
    create a pending LinkRecord in the originating server's memory before launching SSH
    complete host verification and any interactive login; detach the established transport
        from Commander's terminal and process lifetime using the site's supported launcher
    use a dedicated control socket or an independently supervised service handle for cancellation
    verify the handle reaches the expected transport; record its PID if known and mark ready
    if independent lifetime and later cancellation cannot both be provided, report unsupported

send_to_neighbor(peer, request):
    relay the authorized request on our authenticated session; do not attach a password
    on confirmed loss: peer_disconnected(peer connection); schedule a bounded recheck
    if a dispatched action's outcome is unknown: report that rather than repeating it
```

### S3. Answer for this node; relay requests for other nodes

```text
local_details() → Details:
    report ServerKey using this process's OS username and its own listening endpoint, not the
        forwarded endpoint used by the caller; return local inventory and direct peers
    include inbound policy summary, relay load, and permitted outbound options with supported
        actions, master state and expected origin-side interaction; mark unknowns and check times
    keep locally allocated forwarding handles on this node

request_details(target, remaining control path):
    if at target: answer with local_details()
    otherwise relay along the supplied path using handle_path (S4) and return the reply
    if the next peer is no longer connected: return the failed hop
```

A details query uses only maintained control connections. It does not log in to a candidate SSH destination. Each response describes one server, even if that server has many neighbors.

### S4. Carry out a selected path, one owner at a time

```text
handle_path(request, remaining path):
    verify caller authority, intended destination and this node's position on a loop-free path
    if at destination: recheck the requested local target and return its result
    check the next directed hop locally; return failed hop or login required if unusable
    send_to_neighbor(next peer, request with remaining suffix)

acquire_leg(owner, rule) → local endpoint or failure:
    authorize this route and rule locally; recheck the next hop and its endpoint capabilities
    borrow a verified matching transport or open_managed_link for this leg; report any login required
    serialize changes on this local link; reuse a matching managed leg or create one
    bind a private socket for Unix control traffic or loopback for a TCP rule; report conflicts
    record owner's claim and exact installed rule in the LinkRecord; return the local endpoint

release_leg(owner, rule):
    drop this owner's claim; cancel a managed leg only when its last claim is gone
    cancel by exact forward spec, or stop its dedicated managed transport via its verified handle
    preserve operator-owned forwards and borrowed masters; retire an owned link only after last use

peer_disconnected(peer connection):
    mark that connection down; release its claims on forwards originating here
    invalidate dependent path segments and signal their loss to adjacent owners still connected
    each adjacent owner releases its own affected claims on notice or local detection of loss
    ignore duplicate loss events for the old connection; refresh local facts
```

A manual request belongs to its `Connection`; an automatic rule belongs to the configured peer connection. Receiving a listing about Delta does not fire an on-connect rule for Delta. Reconnecting to the same peer reconciles the rule with actual state before adding it again. For an operator-selected service, confirm its declaration at the origin before applying the rule.

### S5. Headnode restart

**Planned rotation:** change the serving PID while keeping the same `ServerKey`, socket pathname, authenticated peer streams and forward claims. A brief pause is acceptable; peers should not observe a disconnect or have to pair again. Enable rotation only where the site supports it. The thresholds below are Commander maintenance settings; an allocation, session or site-wide deadline still applies across generations.

```text
check_process_usage(profile):
    wall_age = monotonic time since this process generation started
    cpu_used = this process's user + system CPU time across its threads (exclude SSH children)
    report both durations; either rotation threshold can be configured independently or left unset
    if either enabled threshold is reached and no rotation is underway: attempt_handoff()

attempt_handoff():
    pause accepting and dispatching; finish in-flight mutations at a bounded safe point
    if a stream, command or runtime thread cannot be safely handed off: resume and defer rotation
    fork at a fork-safe point; parent retains its descriptors but stops reading and writing them
    child inherits listeners, connected streams, protocol buffers, pairing maps and the in-memory
        LinkRecords (SSH PIDs, control handles and forward claims); no disk handoff is needed
    child prepares its event loop and signals READY on a private parent-child channel
    if READY fails or times out: ensure child has stopped, resume parent, report and back off
    on READY: grant the child exclusive service ownership; child starts serving on inherited descriptors
    child answers a fresh health request at the original endpoint identifying its new generation
    once verified: parent closes only its descriptor copies and exits without normal service cleanup
    if verification is ambiguous after ownership transfer: resolve ownership before any retry;
        never resume the parent's stale snapshot or replay requests the child may have served
```

**Socket and SSH ownership:** After `fork`, both processes' descriptors reference the same kernel sockets. Keep the **listener** for new arrivals and the **accepted and outbound streams** for existing peers. The outgoing parent must not unlink the pathname, call `shutdown` on a shared socket, run disconnect handlers or stop an SSH master. Existing OpenSSH forwards can continue if their SSH processes survive parent exit. A child cannot inherit the parent's ability to wait on an SSH subprocess as its own child; any required supervision must survive separately or rotation must be deferred. Likewise, copying memory alone is insufficient for a multithreaded or non-fork-safe protocol runtime.

**Cold recovery:** If the server dies without a fork handoff, its in-memory LinkRecords are lost. Rediscover surviving transports through their control sockets or supervisor. Verify the destination/account, ownership and forward claims before managing them again. If ownership is unknown, leave the transport running. A PID is a lookup hint, never sufficient by itself to cancel a link. Use the SSH helper to re-pair affected peers.

**Acceptance check:** Keep an authenticated peer stream and SSH forward active during rotation. After the old PID exits, the next request on that same stream and a new connection at the same pathname must both succeed, with no new SSH login, pairing or duplicated action. Separately, force a pre-transfer readiness failure and confirm that the parent still serves both paths.

## mkchad-commander-client

### C1. Discover the map, then select a route

```text
discover(entry server) → NodeMap:
    start an empty map and a frontier containing the entry server
    while a frontier node has an untried control path and the query budget remains:
        ask for that node's details via the entry server and the known path (S3)
        on success: verify the responder is the target; record_details(reply)
        on path failure: record the failed hop; try another known live path if available
    return the map, marking nodes without replies as unqueried or unreachable this pass

record_details(reply):
    merge by authenticated responder's ServerKey; retain distinct paths to the same entry
    trust a replacement process with the same tuple for fresh local facts; no PID identity
    mark visited and store its inventory and reported directed edges
    add previously unseen maintained neighbors to the frontier; retain alternate paths
    never expand an already visited identity again this pass, even in a cycle
    keep configured SSH options as route candidates, not as evidence of a control connection

choose_path(map, source, target, action) → proposed route and cost:
    resolve a selected service to its origin node; filter SSH options by direction,
        operator policy, action capability and whether required login interaction is available
    for session actions, filter candidate transports with match_x11 before comparing hop costs
    compare eligible segment layouts for each path (below); choose the lowest total cost
    if none exists: report no eligible route in this map, including discovery gaps
    show the selected hops and cost breakdown: master reuse, estimated login and relay load

segment_layouts(path, action):
    consider direct SSH and, where supported and permitted, ProxyJump across transit-only nodes
    for a jump segment, the originating SSH client authenticates to the segment destination;
        account for the jump logins too, crediting only masters the initiating clients can actually use
    if using a listener or outbound master on a relay, end the incoming segment at that relay:
        target its verified existing listener, or ask its server to open the onward leg locally
    prefer no transit listener; when joining segments needs a new listener, prefer a private Unix socket
    never silently substitute loopback TCP on a transit node; report no usable route if a private join is unavailable
    keep the requested source listener (e.g. browser port on Schumann) distinct from these internal joins
    honor an authorized operator's explicit service-port request; show the node and bind address
        (loopback is host-wide) without requiring a trusted-site flag or checking the application's login policy

match_x11(session request, transport):
    for --no-x11: request no X11 on this session (ssh -x); leave other sessions on the master unchanged
    for default X11: require a usable display on the requesting client and request ordinary X11 forwarding (-X)
    reuse a master for the final session only if its X11 mode and display context are known to match
    otherwise consider a fresh SSH session transport originating at that client; a non-X11 master may carry a jump hop
    if forwarding cannot be established, report why and offer --no-x11 rather than silently downgrading

hop_cost(option, map, policy):
    price one hop and its estimated auth effort; if it uses an intermediate node as a relay,
        add that node's base relay cost + its per-path weight × active path count once per route
    use operator-configured per-node values or common defaults; a faster uplink may merit
        a lower per-path weight. Path count estimates contention, not actual throughput
    use tunable weights; label stale or unavailable inputs and apply the policy's unknown estimate

estimate_auth(origin, destination, action):
    if origin has a verified master to this destination usable for the action: no new login
    otherwise match destination's inbound requirements to origin's usable outbound methods
    all else equal: reuse < fresh key-based login < password < MFA
    prefer non-interactive within those estimates; a key may still need a passphrase or touch
    report expected interaction and uncertainty; OpenSSH determines the actual login outcome

prepare_action(target, action):
    discover the map and compile one instruction per segment origin: reuse its matching master,
        or establish a transport to the segment destination through the selected jump hosts
    send each instruction over the origin's control path; the origin rechecks the transport
        and opens the requested session or forward locally for this Connection
    if a master expired or a hop failed: update its cost/status and reselect before dispatch
    if the chosen route needs login, give OpenSSH the terminal on that hop's origin
        or report login required; confirm the resulting link before continuing
    for requested services, call request_jump with this client's node as source

request_jump(map, ForwardRequest) → route ID and listener on source, or failed hop:
    validate both nodes and endpoint permissions; resolve a named service on the destination
    path = choose_path(map, source node, destination node, port forward)
    next endpoint = target endpoint on destination node
    for each segment A → B in reverse order (stop at a verified existing target listener when selected):
        send acquire_leg(route ID, rule) to A over its authenticated control path
        rule: listen on A and forward over A → B to next endpoint on B; jump-only nodes bind nothing
        use requested listener on source; use a private intermediate listener otherwise
        next endpoint = confirmed listener on A
    return the route ID, source node and its listener after every owner confirms
    on failure or cancellation: ask owners to release this route's acquired claims in reverse acquisition order
        report uncertain legs for reconciliation; leave other routes' claims intact

request_direct(origin, destination, action):
    deliver the request to origin over its existing control path, even if the client is elsewhere
    ask origin to try only the permitted single SSH hop to the verified destination, with no jump
    apply the same X11 requirement for a session; reuse a compatible direct master or establish a fresh link
    return the verified link or the reason (e.g. unreachable from origin or login required)
    never substitute a relay on failure; the override skips scoring, not host or access checks
```

### C2. Request a nested tmux attachment

```text
attach(Connection, session request):
    if nested attachment requested: prepare_outer_session(Connection)
    follow the prepared SSH path from the client's pane
    enter_target_session(session request); OpenSSH and tmux carry the interaction
    on detach or failure: close only this client's attachment, temporary panes and claims

prepare_outer_session(Connection):
    use a Commander-managed containing tmux session dedicated to this client
    set that session's prefix to Ctrl-A and clear any Ctrl-B secondary prefix
    leave Ctrl-B unbound in the outer root key table so it reaches the inner pane
        without changing global bindings or other clients' sessions

enter_target_session(exact name, create if missing?, initial directory and command?):
    look up the exact session on the target tmux server
    if found: attach without detaching others or rerunning its startup command
    if confirmed absent and creation explicitly requested: create once, then attach
    on lookup failure, creation collision or vanished selection: report the outcome
```

With the target's standard tmux bindings, `Ctrl-B` then `d` detaches from the **inner** target session; `Ctrl-A` then `d` detaches from the **outer** containing session. The target keeps its own prefix if customized. An SSH-only hop requires no prefix change.

X11 applies to the new SSH session. Reattaching tmux does not retarget running X applications or rewrite `DISPLAY` in existing pane processes. Discovery, pairing and service-only forwards do not request a display.

### C3. Run a program or open an interactive shell

```text
run(Connection, explicit program and arguments) → output and exit status, or transport error:
    use the prepared path to start one foreground command as the operator on the target
    preserve argument boundaries; do not construct shell code from inventory or UI text
    stream stdout and stderr to the client; report the remote exit status when available
    if contact is lost after dispatch: report outcome unknown; do not replay the command
    release this Connection's claims on completion or failure

open_shell(target, terminal):
    require an interactive terminal; prepare_action(target, interactive shell)
    request a PTY and the operator's default shell over the prepared SSH connection
    relay keystrokes, output and terminal resizes until shell exit or connection loss
    return the exit status or disconnect reason; release this Connection's claims
```

Both actions use SSH directly and work without tmux. Clipboard integration remains later roadmap work.

### C4. Install, add or shut down one node

```text
node_install(explicit SSH destination):
    let OpenSSH authenticate once; publish or verify the calling package in the account's release store
    stage the complete Commander package: launcher, manifest, native x86-64 and ARM64 images
    verify the payloads; atomically expose one managed launcher, advancing only for a newer package version
    on invocation select the native image for the current machine and exec it with the original argv
    close the connection and report the install result; no activation or enrollment

node_add(explicit SSH destination, optional alias):
    establish or reuse one authenticated session to that destination; OpenSSH handles MFA
    use the same installer on this connection for the selected API-compatible or fallback release
    reuse or start one same-account server at its node-local endpoint
    learn its identity over that SSH session; verify it again through the private control forward
    register the edge, retain the contact, and report ready; otherwise report the last known phase

node_shutdown(target alias or exact key):
    resolve one live target and generation; send one shutdown request on its existing protected path
    each relay resolves only its own verified next hop; no new login and no originating-client credential
    target accepts only its own current generation, acknowledges stopping, drains its work and exits
    refresh the graph: report target visibility separately from confirmed process exit
```

Adding is operator-initiated and direct. Shutdown terminates the Commander server, not the host, tmux, or a borrowed SSH transport. See U9–U10 of the [implementation plan](2026-12-06-001-feat-commander-mesh-implementation-plan.md) for failure and retry behavior.

### C5. Use a named entry from a workstation

An entry is the server where client discovery begins. A client on Mahler may use Schumann as its entry without running a mesh server on Mahler. An explicit attended connect learns the selected server's endpoint on that SSH connection, opens a private control forward, verifies the server and records its name. Save a default only when requested. Subsequent CLI processes resolve that name and revalidate the live connection; if offline, show the named reconnect action. Discovery, status and shutdown never open a new login or silently switch entries. Disconnect releases the workstation's entry connection, not the server or its downstream links. See U11–U12 of the [implementation plan](2026-12-06-001-feat-commander-mesh-implementation-plan.md) for distribution, ownership and acceptance tests.

### C6. Resolve SSH settings at the origin of a new login

When an explicit operation needs a fresh connection, start from the initiating account's normal OpenSSH settings for the selected host. Apply that origin's Commander-wide defaults, then its operation settings, then any supported `--ssh-option KEY=VALUE` for this invocation. OpenSSH owns host configuration, disk keys, agent selection, host trust and prompts. Commander validates the effective settings against the operation: refuse a conflict by name before login rather than falling back to a different route or taking ownership of an unrelated master. Verify the actual destination and generation on the resulting stream as before.

A Schumann-issued leg uses Schumann's settings even when requested from Mahler. Reusing a live verified connection does not apply new authentication options. Discovery, shutdown and release do not open SSH connections to apply settings. See U13 of the [implementation plan](2026-12-06-001-feat-commander-mesh-implementation-plan.md) for the option scopes, migration rules and empty-agent acceptance test.

## Walkthrough for review: two laptops, one Delta login

1. A's client asks its local server for details and learns it peers with Schumann. It asks Schumann through that peer connection, learns Schumann peers with Delta, then requests Delta's own details through both maintained connections. A records a back-edge if Delta lists Schumann, without querying Schumann twice.
2. A's direct option to Delta is expected to require MFA. For a `--no-x11` shell, both existing masters via Schumann are eligible. For the default shell, if the Delta master was started without X11 or points at a different laptop's display, A can still use Schumann for transit and open a fresh X11-enabled connection from A to Delta. The route estimate includes the new Delta login.
3. B selects Delta's `analysis` tmux session through an outer layer on Schumann. Separately, A requests a listener **on Schumann** for a port on a compute node reachable via Delta. Delta installs the compute-facing leg first; Schumann forwards to Delta's confirmed listener. A gets the Schumann endpoint; the forwarded bytes never pass through A. Choosing A as the source uses the same routine.
4. A disconnects. B stays attached, and the Schumann–Delta peer's forward remains. If Delta disconnects from Schumann, Schumann closes its Delta-dependent forwards. B's server releases its own dependent legs when it learns of the loss; its healthy peer connection to Schumann remains available for other routes.

**Link ownership check:** Rotate the server that started one of the SSH links, then cancel the route from its successor using the inherited record. Verify the listener carried traffic across rotation, closes on cancellation, and an unrelated forward on a borrowed master still works. After a cold restart, verify that a surviving link of uncertain ownership is left running.
