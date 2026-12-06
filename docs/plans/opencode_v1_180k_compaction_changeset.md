# OpenCode V1: Global 180K-token Auto-Compaction Ceiling

**Status:** Implementation specification  
**Target:** Patched OpenCode 1.x checkout, using upstream `v1.18.35` as the source reference  
**Scope:** One-file source patch; retain existing global compaction settings  
**Requested policy:** Automatically compact near 180,000 accounted tokens regardless of the selected agent/model, unless OpenCode's existing model-specific safe threshold is lower.  
**Not in scope:** OpenCode 2.x migration, per-agent thresholds, billing logic, redesign of pruning/summary retention.

## 1. Background and objective

The current workflow uses patched OpenCode with Compound Engineering and different models for implementation, planning, and review. OpenCode V1's stock `compaction.reserved` option expresses **headroom below a model-dependent limit**, not an absolute token trigger. Agents with a very large context window can therefore keep accumulating conversation history, raising repeated-input costs during long runs. A global cap is desirable because the V1 configuration applies globally, and migration to V2 is planned separately.

**Desired behavior:** for each model, compute its existing OpenCode V1 compaction threshold exactly as before, then clamp that number to **180,000 tokens**:

```text
natural_threshold = existing_usable(model, config, outputTokenMax)
effective_threshold = min(natural_threshold, 180_000)
```

This is a trigger threshold, **not** the number of tokens retained after compaction. A 180K threshold is a starting policy choice rather than an experimentally optimized value or a hard billing guarantee.

## 2. Existing V1 behavior (verified against upstream v1.18.35)

Source: [`packages/opencode/src/session/overflow.ts`](https://github.com/anomalyco/opencode/blob/v1.18.35/packages/opencode/src/session/overflow.ts).

The `usable()` function currently:

1. Returns `0` for models with `model.limit.context === 0`.
2. Computes `reserved` from `cfg.compaction.reserved` or the built-in default.
3. If `model.limit.input` is truthy, returns `max(0, input_limit - reserved)`.
4. Otherwise returns `max(0, context_limit - maxOutputTokens(...))`. **In this fallback branch, `reserved` does not affect the threshold.**

`isOverflow()` does nothing when `compaction.auto === false` or the model's reported context limit is zero. Otherwise it compares the most recent reported token count with `usable()`:

```ts
const count =
  input.tokens.total ||
  input.tokens.input + input.tokens.output +
  input.tokens.cache.read + input.tokens.cache.write
return count >= usable(input)
```

Thus, the comparison is based on **accounted tokens** from the provider, rather than a guaranteed exact token count for the next request. Compaction is checked at processing boundaries, not on every incremental token.

## 3. Required code change (minimal patch)

**File:** `packages/opencode/src/session/overflow.ts`  
**Function:** `usable(...)`

Replace only the final conditional `return` expression with a named intermediate and a clamp:

```diff
 export function usable(input: { cfg: ConfigV1.Info; model: Provider.Model; outputTokenMax?: number }) {
   const context = input.model.limit.context
   if (context === 0) return 0
   const reserved =
     input.cfg.compaction?.reserved ??
     Math.min(COMPACTION_BUFFER, ProviderTransform.maxOutputTokens(input.model, input.outputTokenMax))
-  return input.model.limit.input
+  const naturalLimit = input.model.limit.input
     ? Math.max(0, input.model.limit.input - reserved)
     : Math.max(0, context - ProviderTransform.maxOutputTokens(input.model, input.outputTokenMax))
+  return Math.min(naturalLimit, 180_000)
 }
```

**Preserve these invariants:**

- Do not change the existing formulas for `naturalLimit` or the meaning of `reserved`.
- Never enlarge a model's original usable limit: effective threshold must be the smaller of the natural limit and 180K.
- Preserve `context === 0` handling, `auto: false` behavior, and current token accounting.
- Do not modify `isOverflow()`, `compaction.ts`, model routing, reasoning effort, plugin loading, or compaction prompt generation for this changeset.
- Keep the constant global, not per agent/model. A named module-level constant (e.g., `const MAX_COMPACTION_TOKENS = 180_000`) may be preferable to the literal if matching local style.

**Why this location?** `usable()` is reused by the overflow check and by compaction's default preserved-recent budget. The proposed runtime configuration explicitly specifies `preserve_recent_tokens`, avoiding an unintended change to that default budget.

## 4. Runtime configuration

Retain the existing `opencode.jsonc` configuration, especially the custom OpenCode/Compound Engineering plugin and agent settings. Merge the following into its `compaction` block (do not replace the entire file):

```jsonc
{
  "compaction": {
    "auto": true,
    "prune": true,
    "reserved": 20000,
    "preserve_recent_tokens": 8000
  }
}
```

**Meaning of the keys:**

| Key | Effect |
|---|---|
| `auto` | Enables automatic compaction when overflow logic is triggered. |
| `prune` | Enables V1's separate, opportunistic removal of older tool outputs; not a guarantee it runs during a long single-turn invocation. |
| `reserved` | Existing model-relative headroom where `model.limit.input` is defined; otherwise the V1 fallback ignores it. |
| `preserve_recent_tokens` | Target budget for recent conversation that can remain verbatim after compaction; it does **not** trigger compaction. |

No `max_tokens` or absolute-threshold key exists in stock V1: **180K is enforced by the source patch above.** Merely adding a new JSON property to unmodified V1 does not implement this behavior.

## 5. Test requirements

Add a focused unit test near `packages/opencode/test/session/compaction.test.ts`, or a dedicated `packages/opencode/test/session/overflow.test.ts`, following the repository's Bun test conventions. Exercise `usable()` and `isOverflow()` with synthetic model metadata and token accounting. At a minimum:

| Test | Model / setting | Expected effective threshold or result |
|---|---|---|
| Large context, explicit input limit | `context=1,000,000`, `input=900,000`, `reserved=20,000` | **180,000** (natural 880K clamped) |
| Large context, no explicit input limit | `context=1,000,000`, `output budget=32,000` | **180,000** (natural 968K clamped) |
| Small input limit | `context=128,000`, `input=112,000`, `reserved=20,000` | **92,000** (existing safety limit retained) |
| Boundary just below | Large model, `tokens.total=179,999`, auto enabled | `isOverflow(...) === false` |
| Boundary at trigger | Large model, `tokens.total=180,000`, auto enabled | `isOverflow(...) === true` |
| Automatic compaction disabled | Large model, `tokens.total=200,000`, `auto=false` | `false` |
| Unknown model context | `context=0`, high token usage | `false` |
| Token count fallback | `tokens.total=0`, fields sum to 180,000 | `true` |
| Preserved recent budget | `preserve_recent_tokens=8000` | Retention logic continues to use configured ~8K budget (test existing behavior, if practical) |

Also run existing compaction tests so that ordinary overflow recovery and manual compaction still work. Illustrative invocation from the repository root (adapt to checkout):

```bash
bun test packages/opencode/test/session/compaction.test.ts
# Also run any new overflow test file and the local typecheck / lint targets.
```

### Manual smoke test

1. Make a backup or branch of the currently functioning patched checkout. Record the current OpenCode binary version and configuration.
2. Apply the source patch and rebuild/reinstall **that checkout**; verify that the running binary actually contains the patch (avoid accidentally launching a globally installed unpatched binary).
3. Run a long, noncritical agent session with a large-context model. Confirm that automated compaction is initiated when reported context usage reaches approximately 180K, rather than approaching the model's natural limit.
4. Confirm the agent resumes coherently after summary generation, including access to needed task/plan context.
5. Test the smallest-context model in use: its original lower natural threshold should still take precedence.
6. Test `auto: false` in a throwaway config/session: no automatic trigger should be introduced.
7. Record timing, compaction count, input/cache/output token usage, and any unexpected repeated file reads. Compare against an otherwise similar baseline task.

## 6. Cautions and known limitations

- **Approximate trigger:** OpenCode checks provider-reported usage at processing boundaries. A single step can overshoot 180K. This is not an exact request preflight limit.
- **Costs are not guaranteed to fall:** compaction itself consumes tokens and can disrupt prompt-prefix cache reuse. Measure successful-task cost, not merely maximum context size.
- **Pruning on headless runs:** V1 pruning skips recent turns (`turns < 2`) and is not guaranteed to execute within one extended `opencode run`. A reported upstream issue documents excessive compaction and rereads in that case. This is a **separate problem**, not solved by the threshold change: [issue #47485](https://github.com/anomalyco/opencode/issues/47485).
- **History quality:** `preserve_recent_tokens=8000` is a retention budget, not a precise fixed-length tail; summaries can miss details, so review continuity and recovery behavior on real workflows.
- **Model metadata:** if a model advertises a natural threshold below 180K, retain that lower threshold. No claim is made that the 180K trigger is always safe for an unusually large single tool output or prompt.
- **V2 migration:** This patch targets V1 only. Do not copy it blindly into V2: its schema and compaction implementation differ.
- **Configuration compatibility:** In this V1 tag, configs containing only a `compaction` key can be misidentified by the V1/V2 config-migration detector. Merge into the user's existing V1 config, which normally already has V1-specific entries such as `plugin`, and verify that settings are actually loaded. Source: [`migrate.ts`](https://github.com/anomalyco/opencode/blob/v1.18.35/packages/core/src/v1/config/migrate.ts).

## 7. Acceptance criteria

- [ ] The effective automatic threshold is `min(existing_natural_limit, 180_000)` for models reporting a usable context.
- [ ] No model ever receives a higher threshold than in unpatched V1.
- [ ] Existing `auto=false` and unknown-context handling remain unchanged.
- [ ] The existing compaction settings are loaded from the user's unchanged V1 config and preserve-recent budget remains 8K.
- [ ] Unit tests cover both limit-calculation branches, below/at boundary, `auto=false`, and fallback token accounting.
- [ ] At least one representative long-running agent smoke test compacts near the desired threshold and resumes without loss of essential task state.
- [ ] The changeset has no modifications to Compound Engineering, model routing, or OpenCode V2 behavior.

## 8. Optional future enhancement — not part of this changeset

If changing the threshold frequently becomes useful, introduce a **global** optional positive-integer config field such as `compaction.max_tokens` (default undefined). Extend the V1 config schema, check whether config migration preserves it, and change the clamp to use `input.cfg.compaction?.max_tokens` when supplied. Include schema/validation tests. For the present single-number experiment, the one-file patch minimizes surface area and migration risk.

## Reference source locations

- [OpenCode V1.18.35 `overflow.ts`](https://github.com/anomalyco/opencode/blob/v1.18.35/packages/opencode/src/session/overflow.ts) — `usable()` / `isOverflow()`
- [OpenCode V1.18.35 `compaction.ts`](https://github.com/anomalyco/opencode/blob/v1.18.35/packages/opencode/src/session/compaction.ts) — recent-turn selection, preserve budget, pruning, compaction process
- [OpenCode V1.18.35 config schema](https://github.com/anomalyco/opencode/blob/v1.18.35/packages/core/src/v1/config/config.ts) — `compaction` keys
- [OpenCode V1.18.35 compaction tests](https://github.com/anomalyco/opencode/blob/v1.18.35/packages/opencode/test/session/compaction.test.ts)
- [Known single-turn pruning limitation](https://github.com/anomalyco/opencode/issues/47485)
