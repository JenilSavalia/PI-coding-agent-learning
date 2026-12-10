# Step 15: evals and testing

Goal: understand how you find out whether an agent works, and whether a change made it better or worse.

![Two ways to check an agent: tests and evals](images/15-evals.svg)

## Why agents are hard to check

Ordinary software: same input, same output. Write a test, assert the output.

An agent has a language model in the middle:

- The same prompt can give different replies on different runs.
- There are many correct ways to do a task. One run edits the file with `edit`, another rewrites it with `write`. Both are fine.
- A small change to the system prompt or a tool description can change behaviour everywhere, in ways you cannot predict by reading the diff.

So checking is split in two: the part that is deterministic gets **tests**, and the part that is not gets **evals**.

## Part A: tests with a fake model

Everything except the model is ordinary code: the loop, tool execution, session saving, compaction, retries, queueing. To test it, replace the model with a script.

Pi's fake is the **faux provider**: [ai/src/providers/faux.ts](../pi/packages/ai/src/providers/faux.ts). You register it with a list of replies to return in order (`FauxResponseStep`, line 117). It speaks the same streaming protocol as a real provider, so the rest of the stack cannot tell the difference.

A test then looks like this in outline:

```
script the model:   reply 1 = toolCall read("a.txt")
                    reply 2 = text "done"
run:                session.prompt("read a.txt")
assert:             the read tool ran once with path "a.txt"
                    the events came in the expected order
                    the session file has 4 message entries
```

The rules for pi's suite, from [coding-agent/test/suite/README.md](../pi/packages/coding-agent/test/suite/README.md): use the harness, use the faux provider, no real provider APIs, no API keys, no network, no paid tokens, deterministic.

Browse the test names in [coding-agent/test/suite/](../pi/packages/coding-agent/test/suite/). They map directly to earlier steps:

| Test file | Checks | Step |
|---|---|---|
| `agent-session-tool-orchestration.test.ts` | tool execution order and results | 3 |
| `agent-session-queue.test.ts` | steering and follow-up queues | 3, 7 |
| `agent-session-compaction.test.ts` | compaction triggers and results | 6 |
| `agent-session-retry-events.test.ts` | retry on provider errors | 14 |
| `regressions/` | one test per fixed bug | - |

Reading a test is also a good way to learn a feature: it shows the smallest scenario that exercises it.

What these tests cannot tell you: whether a real model, given your prompt and tools, does the right thing.

## Part B: evals with a real model

An **eval** runs the real agent with a real model on a task, then checks the outcome.

Pi's are in [packages/evals/](../pi/packages/evals/), built on a library called `vitest-evals`. Start with [README.md](../pi/packages/evals/README.md).

### The smallest eval

[evals/smoke.eval.ts](../pi/packages/evals/evals/smoke.eval.ts), complete:

```ts
const harness = createPiCodingAgentHarness({ noTools: "all" });

describeEval("Answer a basic prompt", { harness }, (it) => {
    it("returns the expected answer", async ({ run }) => {
        const result = await run("What's the capital of France? Respond with only the city name.");
        expect(result.output.trim()).toBe("Paris");
        expect(result.errors).toEqual([]);
        expect(result.usage.totalTokens).toBeGreaterThan(0);
    });
});
```

Three parts, present in every eval:

| Part | Here | In general |
|---|---|---|
| **Harness** | `createPiCodingAgentHarness` ([src/harness.ts:471](../pi/packages/evals/src/harness.ts)) creates a real `AgentSession` in a temporary workspace | sets up a clean environment and runs the agent |
| **Case** | the prompt | a task, plus any starting files |
| **Check** | `expect(...)` | decides pass or fail |

### Checking outcomes, not words

A more realistic case: [evals/prompt-templates.docs.eval.ts](../pi/packages/evals/evals/prompt-templates.docs.eval.ts). The task is "add a `/current-time` prompt template to this project". The check does not read the model's reply. It inspects the result:

- Does a template file now exist at the expected path?
- Does pi load it without diagnostics?
- When invoked, does it expand to the right text?
- Did the agent avoid creating things it should not have (extensions, a file in the wrong scope)?

That check is a **judge**. Here it is `StructuredOutputJudge`, which compares a structured summary of the final state with the expected one.

Kinds of judge, from most to least reliable:

| Judge | How it decides | Use for |
|---|---|---|
| Code check | inspect files, run tests, compare values | anything with a verifiable end state. Prefer this. |
| Exact or pattern match on output | string comparison | short factual answers |
| LLM judge | another model grades against a rubric | quality of prose, explanations. Needs its own validation. |

### Variance: one run proves little

Because the model is not deterministic, a case can pass now and fail on the next run. So:

- Run each case several times. Pi: `--runs-per-variant 5`.
- Report a **pass rate**, not pass/fail.
- Compare rates between versions, not single runs.

### Comparing two versions

Pi's "documentation evals" answer one question: **does giving the agent pi's documentation make it better at pi-related tasks?**

The runner ([src/cli.ts](../pi/packages/evals/src/cli.ts), `docker.ts`, `plan.ts`, `report.ts`) does this:

1. Build two environments: `without_docs` and `with_docs`.
2. Find the same cases in both.
3. Plan every `(case, variant, run number)` combination.
4. Run each in a **fresh container**, so runs cannot affect each other.
5. Pair the results and compute the **lift**: how much the pass rate rose.

From the README: repetition order alternates by run number "to reduce order bias", and a failed or missing run is recorded instead of dropped.

This A/B shape works for any change: a new system prompt, a reworded tool description, a different model, a different compaction threshold.

### What to measure

Pass rate first. Then the costs that every run reports for free:

- tokens and dollars (`result.usage`)
- number of turns and tool calls
- wall-clock time
- error and retry counts

A change that keeps the pass rate and halves the tokens is a win. A change that raises the pass rate two points and doubles the cost is a decision.

## Practical rules

1. **Start small.** Ten cases taken from real failures beat a thousand synthetic ones.
2. **Every bug becomes a case.** That is what `regressions/` is.
3. **Isolate runs.** Fresh workspace, no shared state, no leftover files.
4. **Pin what you are not testing.** Same model, same settings, between the two arms.
5. **Read transcripts.** A pass rate tells you that something changed; the transcript tells you what. Pi's harness keeps a session snapshot per run for this.
6. **Check the checker.** A judge that always passes is worse than none. Deliberately break something and confirm the eval fails.

## Other tools in the same family

- **Unit tests for tools**: `truncate`, `edit-diff` and path handling are pure functions and tested as such.
- **JSON mode and RPC mode** (step 7) make the agent scriptable from outside, which is how external benchmarks drive an agent.
- **Telemetry**: usage and timing recorded in real sessions show problems evals did not anticipate.

## Exercises

1. Read `smoke.eval.ts`. Why is `noTools: "all"` used?
2. Read the `output` function in `prompt-templates.docs.eval.ts`. List each fact it collects about the final state.
3. For the mini agent from step 8, write three eval cases: a prompt, the starting files, and a code check on the result. Example: "Create `add.py` with a function `add(a, b)`" checked by importing the file and calling `add(2, 3)`.
4. Run one of your cases ten times. What is the pass rate? Read a failing transcript and say why it failed.
5. You reword the `edit` tool's description. Design the experiment that tells you whether to keep the change.

## Check yourself

- What can a fake-model test verify, and what can it not?
- What are the three parts of an eval?
- Why judge the final state instead of the reply text?
- Why are evals repeated, and what number do you report?
