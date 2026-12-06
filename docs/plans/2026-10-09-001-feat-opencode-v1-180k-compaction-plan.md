---
title: OpenCode V1 180K Compaction - Plan
type: feat
date: 2026-10-09
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
origin: docs/plans/opencode_v1_180k_compaction_changeset.md
---

# OpenCode V1 180K Compaction - Plan

## Goal Capsule

- **Objective:** Cap OpenCode V1 automatic compaction at 180,000 accounted tokens while preserving every lower model-specific threshold.
- **Authority:** `docs/plans/opencode_v1_180k_compaction_changeset.md` supplies product behavior; this plan supplies current implementation boundaries and verification. Parent and nearest child instructions govern execution.
- **Target:** Current patched `opencode/` checkout, inspected at `637c03f6464fb524821c70d33343519d051177a2` (`v1.18.29-mkchad.1`, package version `1.18.29`). Upstream `v1.18.35` is a reference, not a required checkout upgrade.
- **Execution profile:** Serial work across `opencode/`, `mkchad/`, and `config_files/`; one resource-intensive suite or build at a time. Disposable work belongs beneath the environment's `/tmp/mkchad-v1` root.
- **Stop conditions:** Re-scope if the V1 calculation seam changes or implementation requires production edits outside `overflow.ts`. Do not substitute toolchains, touch live state, or incur provider costs without authorization.
- **Tail ownership:** The coordinator owns final verification and any requested child/parent integration. Existing parent gitlink drift and unrelated work are not part of this changeset. Publication, deployment, configuration application, and provider smoke require separate authorization.

---

## Product Contract

### Summary

Clamp the existing V1 usable threshold to 180,000 tokens without changing its calculation, token accounting, or lower-limit precedence.
Update both approved tracked configurations and prove automatic/manual continuity with deterministic tests and isolated artifact verification.

### Problem Frame

V1's `compaction.reserved` expresses model-relative headroom rather than an absolute trigger.
Large-context models can accumulate repeated input well beyond the desired operating ceiling during long agent runs.
This is a policy experiment, not an exact next-request token limit, retained-history size, summary-quality guarantee, or billing guarantee.

### Requirements

**Threshold Policy**

- R1. For nonzero reported context, `usable()` returns `min(existing natural threshold, 180000)`.
- R2. Preserve the truthy-input branch `max(0, input limit - reserved)` and fallback branch `max(0, context - maxOutputTokens)` before clamping; no model receives a higher threshold.
- R3. Preserve `context === 0`, `auto === false`, explicit/default `reserved`, `outputTokenMax`, and current token accounting, including truthy `total` preference and zero-total component fallback.
- R4. Only `opencode/packages/opencode/src/session/overflow.ts` changes production behavior; no V2, schema, routing, reasoning-effort, plugin, pruning, retention, processor, or prompt-generation changes.

**Tracked Configuration**

- R5. Both `mkchad/opencode.jsonc` and `config_files/.config/opencode/opencode.jsonc` resolve `auto: true`, `prune: true`, `reserved: 20000`, and `preserve_recent_tokens: 8000`.
- R6. Merge the block without changing existing plugin pins, models, agents, variants, permissions, or unrelated settings; no live configuration is inspected or applied automatically.
- R7. Validate the exact tracked files with the current JSONC parsing, compatibility lowering, and V1 schema decoding path, without plugin initialization, dependency installation, or network access.

**Proof And Adoption**

- R8. Tests cover both threshold branches, lower limits, exact boundary, disabled/unknown-context cases, provider accounting, and the explicit 8K retained-history budget.
- R9. Deterministic tests prove automatic compaction resumes the originating agent/model with summary and retained task context; manual compaction still works with `auto: false` and resumes only on a later explicit prompt.
- R10. Preserve existing compaction failure, interruption, manual recovery, and message-filtering coverage rather than introduce new lifecycle behavior.
- R11. Document the V1 compile-time ceiling and affected public API behavior, including limitations, configuration, and the difference between trigger and retention budgets.
- R12. Build an isolated native artifact from the tested source state and identify it by source revision/diff, explicit binary path, checksum, and reported version; version alone does not prove inclusion of the patch.
- R13. Full operational acceptance requires an authorized representative real-provider smoke of the patched artifact and applied settings, covering large and lower-context models, `auto: false`, continuity, and non-sensitive usage observations.

### Scope Boundaries

- The one-file constraint applies to production runtime behavior, not tests, API documentation, README, or the two approved configuration files.
- No V2 migration, per-agent/model policy, new `compaction.max_tokens` schema field, billing change, summary redesign, or pruning fix.
- No automatic package publication, SIF rebuild/deployment, managed-service restart, host configuration application, or live-state change.
- A paid provider run is opt-in. Deterministic implementation completion is distinct from full origin smoke acceptance.
- A turn may overshoot 180K because checks use provider-reported usage at processing boundaries. Compaction cost and cache disruption can offset savings.
- The source's single-turn pruning issue remains a separate limitation, not a problem fixed by this changeset.

### Acceptance Examples

| Example | Given | Expected |
|---|---|---|
| AE1 | Context 1M, input 900K, reserved 20K | Natural 880K becomes 180K. |
| AE2 | Context 1M, no input limit, effective output budget 32K | Natural 968K becomes 180K. |
| AE3 | Context 128K, input 112K, reserved 20K | Lower natural 92K remains 92K. |
| AE4 | Large model at 179,999 / 180,000 accounted tokens | No overflow / overflow. |
| AE5 | Usage above 180K with `auto: false` or context zero | No automatic overflow. |
| AE6 | Total zero, input/output/cache read/cache write sum to 180K | Overflow; reasoning is not counted again. |
| AE7 | Recent history sized to distinguish 8K from default 15K | Explicit 8K governs the selected tail and resumed context. |
| AE8 | Manual summary with automatic compaction disabled | No automatic synthetic continuation; next explicit prompt receives compacted history. |

---

## Planning Contract

**Product Contract preservation:** Origin unchanged. This plan carries its policy and acceptance forward, expands tracked configuration scope as approved, and corrects current-checkout/version, test invocation, loader, and retention-default facts.

### Key Technical Decisions

- KTD1. **Separate canonical implementation artifact.** Preserve the original changeset and link it through `origin` rather than rewrite it. (session-settled: user-directed - chosen over in-place enrichment: retain the source specification separately.)
- KTD2. **Both tracked configuration owners.** Update MkChad and standalone host policy together, without applying either to live state. (session-settled: user-directed - chosen over a single-config or instructions-only plan: both entry points should use the approved settings.)
- KTD3. **Clamp once at the shared seam.** Add a module-level 180K policy constant beside `COMPACTION_BUFFER`, name the unchanged natural result, and clamp it in `usable()`. Automatic checks in `prompt.ts:1185-1192` and `processor.ts:491-496` already converge through this function.
- KTD4. **Extend existing tests.** Use `compaction.test.ts` for threshold/service/retention proof, `prompt.test.ts` for complete continuation, and `v2-compat.test.ts` for existing V1-setting decoding. Testing the V1 compatibility path does not authorize changing V2 behavior.
- KTD5. **Parse exact configs without bootstrapping the application.** Reuse `ConfigParse.jsonc`, `ConfigV2Compat.lower`, and `ConfigParse.schema(ConfigV1.Info, ...)` for exact-file verification. `Config.Service` can start background dependency installation, so a bare `debug config` invocation is not an offline-proof substitute. Permanent OpenCode tests use representative fixtures, not imports from sibling repositories.
- KTD6. **Explicit 8K is intentional retention policy.** `compaction.ts:115-119` defaults to a maximum 15K recent budget; a 180K usable limit still reaches that maximum. The clamp does not reduce that large-model default. Configure 8K because the origin requests it, not to claim an otherwise nonexistent default-budget regression.
- KTD7. **Isolated build and opt-in adoption.** Native build proof belongs in a disposable copy because the build deletes `dist`, imports generation code, and may install dependencies. Stage a full models.dev snapshot with recorded source and SHA-256, then set `MODELS_DEV_API_JSON` for the build, following `opencode/nix/opencode.nix:47`. Without that input, `script/generate.ts` fetches an unpinned external snapshot even when dependency installation and web UI generation are disabled. Local proof is not deployment proof. Authorized provider smoke and applied artifact/config identity remain a separate acceptance gate.

### Existing-Test Reconciliation

`compaction.test.ts:431-438` currently expects no overflow at 230K with a large explicit input limit.
Move that fixture below 180K to retain its non-overflow purpose and add a cap-crossing case; do not merely delete it or loosen lower-limit assertions.
Nearby `BUG` comments describe missing reserved headroom that current production code already subtracts.
Correct the touched descriptions and the 181K sum mislabeled as 170K, without introducing a different headroom formula or erasing regression evidence.

### Sequencing And Risks

U1 establishes tested source and generic configuration decoding. U2 and U3 serially merge and validate their exact tracked files. U4 builds and closes out deterministic verification. U5 is an opt-in operational acceptance gate, not a prerequisite for starting implementation.

- Confirm the current V1 seam at implementation start; do not upgrade the fork to match the upstream reference tag.
- Tests prove controlled summary/context propagation, not the semantic quality of a real model's summary.
- Exact tracked config parse/decode establishes supported fields, not that a running service selected that file. Verify effective selection during authorized adoption.
- The build requires a full models.dev snapshot. Prefer an available provenance-bearing local input; otherwise explicitly acquire and record the public snapshot before building. If unavailable, report the prerequisite rather than silently fetch during the build or substitute incomplete synthetic model data.
- Model metadata and provider accounting remain existing trust assumptions; do not add unrelated malformed-number or overflow recovery policy.
- Preserve unrelated parent/submodule changes. Integration must not accidentally adopt earlier unrequested gitlink drift.

### Sources And Research

- Origin: `docs/plans/opencode_v1_180k_compaction_changeset.md`, including its cautions, smoke criteria, and deferred optional field.
- Current seam: `opencode/packages/opencode/src/session/overflow.ts:8-33`; wrapper and retention: `opencode/packages/opencode/src/session/compaction.ts:115-119,203-213`.
- Current decoder: `opencode/packages/opencode/src/config/config.ts:188-199`; offline test pattern: `opencode/packages/opencode/test/config/v2-compat.test.ts:24-25,49-57`.
- Existing continuity/failure patterns: `opencode/packages/opencode/test/session/compaction.test.ts:880-987,1202-1297`; `opencode/packages/opencode/test/session/prompt.test.ts` and `opencode/packages/opencode/test/lib/llm-server.ts`.
- Build and model-data input: `opencode/packages/opencode/script/build.ts`; `opencode/packages/opencode/script/generate.ts:10-13`; existing offline input precedent: `opencode/nix/opencode.nix:47-48`. Policy documentation: `opencode/README.md`, MkChad fork section.
- Deployment/config ownership: `docs/deployment/configuration-contract-v1.md`; artifact distribution precedent: `docs/plans/2026-07-28-002-feat-mkchad-opencode-release-packages-plan.md`.
- [Upstream V1.18.35 overflow source](https://github.com/anomalyco/opencode/blob/v1.18.35/packages/opencode/src/session/overflow.ts), directly checked against the local calculation. No broader external research is needed or load-bearing.
- [Origin-cited single-turn pruning issue](https://github.com/anomalyco/opencode/issues/47485), retained as a separate reported limitation, not independently reproduced here.

---

## Implementation Units

### U1. V1 Ceiling And Deterministic Regression Coverage

- **Goal:** Implement the shared 180K policy and prove safety, retention, configuration decoding, and continuation.
- **Requirements:** R1-R4, R8-R11; AE1-AE8; KTD3-KTD6.
- **Dependencies:** None.
- **Files:** `opencode/packages/opencode/src/session/overflow.ts`; `opencode/packages/opencode/test/session/compaction.test.ts`; `opencode/packages/opencode/test/session/prompt.test.ts`; `opencode/packages/opencode/test/config/v2-compat.test.ts`; `opencode/README.md`.
- **Approach:** Keep the natural calculation and guards unchanged, add the final clamp, and document affected `usable()` inputs, threshold return, zero-context handling, failure assumptions, and lack of side effects. Keep `isOverflow()` unchanged. Extend existing fixtures and update only affected stale comments/above-cap test input. README describes compile-time V1 policy, existing config keys, approximate boundaries, lower-limit precedence, retention distinction, cost caveats, and separate adoption proof.
- **Patterns to follow:** Existing `createModel`, `testEffect`, temporary-instance fixtures, fake LLM capture, and observable readiness signals. Use the pure compatibility `lower` pattern for representative V1 config coverage. No new framework, cross-repository fixture import, global monkeypatch, or wall-clock synchronization sleep.
- **Execution note:** Establish focused threshold and continuation assertions before changing behavior; keep existing safety assertions rather than accepting failures as a new policy.
- **Test scenarios:** Both large branches clamp to 180K; smaller input branch remains 92K; smaller context/output branch remains its natural limit; natural thresholds equal to 180K and zero-saturated thresholds remain unchanged.
- **Test scenarios:** Explicit/default reserved and effective `outputTokenMax` behavior are characterized below the cap. The fallback branch still ignores `reserved`. Use a model/output override whose effective budget really is 32K for AE2.
- **Test scenarios:** Accounted usage 179,999 is false and 180,000 is true; 230K is true for the former above-cap fixture's model. Disabled auto and context-zero guards remain false at high usage.
- **Test scenarios:** Truthy total wins even when component sums disagree; zero/absent total uses input/output/cache read/cache write, and reasoning is not added twice.
- **Test scenarios:** Explicit 8K retains a tail distinguishable from default 15K, persists the expected `tail_start_id`, and supplies retained messages after filtering. Do not duplicate the selection algorithm in tests.
- **Test scenarios:** A large synthetic model with a non-default originating agent reaches 180K, requests summary, and resumes the same agent/model. An older plan marker reaches summary input; a controlled summary includes that marker; the recent task marker remains in retained context and both reach the resumed request.
- **Test scenarios:** With global `auto: false`, explicit manual compaction below the threshold still completes without synthetic automatic continuation; the next explicit prompt consumes summary and retained task context.
- **Test scenarios:** Existing summary-too-large failure, retry-backoff interruption, preprocessor interruption, manual recovery, and compacted-message filtering continue to pass. Representative V1 config with plugin/agent siblings and all four compaction values survives lowering/decoding without diagnostics.
- **Verification:** Focused compaction, prompt, compatibility, and affected message-filtering tests, then package typecheck. Reserve the full package suite for final closeout.

### U2. MkChad Tracked Policy

- **Goal:** Merge the approved policy into MkChad's tracked configuration.
- **Requirements:** R5-R7; KTD2, KTD5.
- **Dependencies:** U1.
- **Files:** `mkchad/opencode.jsonc`. Shared permanent decode coverage lives in `opencode/packages/opencode/test/config/v2-compat.test.ts` from U1; no MkChad test framework is added.
- **Approach:** Retain `auto: true` and merge `prune: true`, `reserved: 20000`, and `preserve_recent_tokens: 8000`. Preserve schema and `opencode-codex-usage@latest` plugin.
- **Patterns to follow:** Existing JSONC structure and independent configuration ownership; no ignored server config, lock file, or live-path changes.
- **Test scenarios:** Exact edited file parses and lowers/decodes to all four values, produces no compaction compatibility diagnostic, and preserves its plugin/schema. Compare unrelated parsed values before and after the merge.
- **Verification:** Run the exact-file offline decoder gate with the U1 source, without bootstrapping plugins or services. This gate does not depend on U4's later binary build.

### U3. Standalone Host Tracked Policy

- **Goal:** Apply the same policy to the independently managed host config.
- **Requirements:** R5-R7; KTD2, KTD5.
- **Dependencies:** U2.
- **Files:** `config_files/.config/opencode/opencode.jsonc`. Shared permanent decode coverage remains `opencode/packages/opencode/test/config/v2-compat.test.ts`.
- **Approach:** Add the compaction block only. Preserve model, autoupdate, subagent depth, Compound Engineering plugin pin, permissions, agents, and variants.
- **Patterns to follow:** `docs/deployment/configuration-contract-v1.md` keeps host config application separate from deployment. Do not copy this config to a live home path.
- **Test scenarios:** Exact file parses and lowers/decodes to all four values without compaction diagnostics; plugin/model/permission/agent/variant values are unchanged. Validation performs no plugin resolution/download.
- **Verification:** Offline exact-file decoder gate independent of U2's file; inspect only non-sensitive tracked configuration evidence.

### U4. Isolated Artifact And Final Verification

- **Goal:** Bind tested source/configuration to a buildable, identifiable local artifact.
- **Requirements:** R7-R12; KTD7.
- **Dependencies:** U1-U3.
- **Files:** No tracked source changes. Isolated source copy, build outputs, and non-sensitive verification evidence remain beneath the environment disposable root in a task-specific directory. Existing tests: `opencode/packages/opencode/test/session/compaction.test.ts`, `opencode/packages/opencode/test/session/prompt.test.ts`, and `opencode/packages/opencode/test/config/v2-compat.test.ts`.
- **Approach:** Copy the intended final OpenCode source and required workspace dependencies into an isolated task tree, excluding unrelated dirty work and secrets. Stage a full models.dev snapshot in the task directory and record its provenance and SHA-256; set `MODELS_DEV_API_JSON` to that file for the existing build entry point. Reproduce focused tests there, build a single native artifact with optional dependency installation and embedded web UI build disabled, and identify the emitted binary by exact path/checksum/version, source revision/diff, and snapshot identity. Resolve the actual host target rather than assume architecture. No shared-worktree `dist` cleanup, generation, dependency mutation, or reinstall.
- **Patterns to follow:** Existing build entry point and flags; provisioned Bun only; one resource-intensive operation at a time. This is local CLI/runtime proof, not a release-package equivalence claim when the embedded web UI is skipped.
- **Test scenarios:** Isolated source passes both calculation branches and boundary tests; the build consumes the staged full snapshot through `MODELS_DEV_API_JSON` without a models.dev fetch; native binary starts and reports the expected generated fork version; checksummed output is the one selected for later smoke. Repeat both exact tracked config decoder gates against the final isolated source state.
- **Verification:** Affected session/config subsystem, typecheck, one final package suite, isolated focused reproduction, native build/version/checksum gates. Record missing dependencies or unrelated baseline failures accurately rather than claim a successful artifact.

### U5. Authorized Operational Acceptance

- **Goal:** Satisfy the origin's real-provider smoke acceptance without silently deploying or spending.
- **Requirements:** R13; R5-R6, R12 as adoption prerequisites.
- **Dependencies:** U4 and explicit operator approval of the artifact, provider/model, bounded workload/cost, and any credential/live-state access.
- **Files:** No tracked private data or new automation. Aggregate observations can remain in disposable task evidence; deterministic continuity proof remains in `opencode/packages/opencode/test/session/prompt.test.ts` and `opencode/packages/opencode/test/session/compaction.test.ts`.
- **Approach:** Use a disposable noncritical project and isolated HOME/XDG/config state with an authorized credential transport. Confirm executable identity and loaded effective compaction values before the run. For managed/container adoption, separately confirm the chosen SIF embeds the intended patched build and configuration has been applied through its normal owner; that deployment work is not authorized by this plan.
- **Patterns to follow:** Opt-in credentialed tests, explicit binary selection, bounded work, no private transcript/credential collection, no fallback to protected live paths.
- **Test scenarios:** Representative large-context workload compacts approximately at 180K and resumes essential plan/task state; smallest supported context model retains its lower threshold; throwaway `auto: false` disables automatic triggering; manual summary remains usable on the next prompt.
- **Test scenarios:** Record timing, compaction count, input/cache/output usage, unexpected rereads, continuity, and a comparable baseline when available. Distinguish synthetic test proof from empirical summary quality and successful-task cost.
- **Verification:** Full operational acceptance only after authorized observations pass. If authorization/resources are unavailable, report this gate as not run and operational acceptance pending; deterministic implementation can still complete.

---

## Verification Contract

Use the provisioned Bun through `PATH` beginning with `/tmp/mkchad-v1/tools/bun-runtime/node_modules/.bin`; if unavailable, check `bun` on `PATH` once. If neither exists, report the prerequisite instead of downloading or substituting a runtime.
All tests/typechecks below run from `opencode/packages/opencode`, never the OpenCode root.
Isolate HOME, XDG configuration/data/state/cache, TMPDIR, generated output, and fixture artifacts beneath the environment task root; clear ambient provider/config overrides and do not copy live credentials or state.

| Gate | Scope / Entry Point | Pass Evidence |
|---|---|---|
| Focused behavior | `bun test test/session/compaction.test.ts test/session/prompt.test.ts test/config/v2-compat.test.ts test/session/message-v2.test.ts` | Threshold, compatibility, retention, manual/automatic continuity, and filtering assertions pass. |
| Exact tracked configs | JSONC parse, compatibility lower, V1 schema decode using current source APIs for each selected tracked file | Approved values and unchanged unrelated values, no compaction diagnostics, no service/plugin bootstrap or network. |
| Affected subsystem | `bun test test/session test/config` | Existing session/config behavior, failure, interruption, and recovery remain green. |
| Package types | `bun typecheck` | Current package typecheck passes; do not invoke `tsc` directly. |
| Final broad gate | `bun run test` once after focused integration | Package's configured test suite passes; unrelated baseline failures are identified, not hidden. |
| Isolated source reproduction | Focused gate from the disposable copy's corresponding package directory | Tested source revision plus intended diff matches build input. |
| Model snapshot input | Stage a full models.dev snapshot in disposable storage; record source and `sha256sum`; set `MODELS_DEV_API_JSON` to its path | Identified model-data input available before build; no hidden build-time models.dev fetch. |
| Native local build | `bun run script/build.ts --single --skip-install --skip-embed-web-ui`, isolated package directory only, with the staged `MODELS_DEV_API_JSON` input | Host-native `dist/opencode-<target>/bin/opencode` artifact emitted without shared-worktree writes or models.dev fetch. |
| Artifact identity | Explicit built executable with `--version`; `sha256sum` of that same output | Exact path, generated version, binary checksum, source identity, snapshot provenance/checksum, and threshold proof recorded together. |
| Authorized smoke | U5, opt-in only | Near-cap trigger, lower-limit precedence, loaded settings, coherent resume, and aggregate observations. |

The exact-file decoder gate may use a disposable one-off invocation of the existing APIs; do not introduce a permanent sibling-repository dependency or a new verification framework.
The source's root-level illustrative test command is not applicable here.
`release:validate` is absent from the current OpenCode root/package scripts: record that gate as unavailable in this checkout, do not invent or silently claim it.
No new behavioral skill evaluation is required because Compound Engineering behavior is unchanged.

---

## Definition of Done

- U1: The clamp follows unchanged natural-limit formulas and guards; affected public API and user documentation explain the policy accurately. Focused tests prove every R8-R10 scenario without weakening lower-limit protection.
- U2: MkChad tracked config resolves all four approved values and preserves unrelated settings under the offline decoder gate.
- U3: Host tracked config resolves the same policy and preserves routing/plugin/permission/agent values under an independent offline decoder gate.
- U4: Supported focused/subsystem/type/broad gates pass and an isolated native artifact is identified by source state, models.dev snapshot provenance/checksum, path, binary checksum, version, and synthetic threshold proof. Unavailable gates and unrelated baseline failures are reported explicitly, not treated as passes.
- Production edits remain confined to `overflow.ts`; no V2/schema/routing/pruning/prompt changes or new infrastructure appear in the diff.
- Abandoned-attempt code and disposable tracked artifacts are removed from the intended changeset; unrelated work, live state, private data, and preexisting gitlink drift remain preserved.
- Deterministic implementation completion is reported separately from U5. Full origin operational acceptance remains pending until authorized real-provider evidence and selected artifact/config identity satisfy R13.
