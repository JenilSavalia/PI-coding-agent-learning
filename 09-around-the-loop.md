# Step 9: what a complete agent needs around the loop

Goal: see the whole product, so the next seven steps have a place to land.

Steps 1-8 taught the loop. A loop alone is a demo. A product that people use daily for hours needs answers to eight more questions.

![A complete agent: the loop and everything around it](images/09-agent-map.svg)

## The eight questions

| Question | Topic | Step | Main pi files |
|---|---|---|---|
| What goes into each request? | Context engineering | [10](10-context-engineering.md) | `system-prompt.ts`, `tools/truncate.ts`, `skills.ts` |
| How do we avoid paying for the same tokens twice? | Prompt caching | [11](11-caching.md) | `ai/src/api/anthropic-messages.ts`, `cache-warming.ts`, `cache-stats.ts` |
| What survives between sessions? | Memory | [12](12-memory.md) | `resource-loader.ts`, `skills.ts` |
| How is history stored, and shrunk when too long? | Sessions, compaction | [6](06-sessions-and-compaction.md) | `session-manager.ts`, `compaction/compaction.ts` |
| Who is calling, and with what key? | Auth, providers | [13](13-auth-and-providers.md) | `ai/src/auth/`, `auth-storage.ts` |
| What if a request fails? | Reliability | [14](14-reliability.md) | `ai/src/utils/retry.ts`, `overflow.ts` |
| Did a change make the agent better or worse? | Evals, tests | [15](15-evals-and-testing.md) | `packages/evals/`, `ai/src/providers/faux.ts` |
| What may it do, and how do others extend it? | Safety, extensions | [16](16-safety-and-extensions.md) | `core/extensions/`, `project-trust.ts` |

"Compression" in your list is covered in two places: tool-output truncation and compaction. Step 10 puts both in one picture, and step 6 has the compaction details.

## Why each one exists

Each topic is a response to a concrete failure. Read these as "what goes wrong without it".

| Without | What happens |
|---|---|
| Context engineering | One large file read fills the window. The model loses the task. |
| Caching | A 100,000-token transcript is billed at full price on every turn. Sessions cost many times more and respond slower. |
| Memory | Every session starts from zero. You repeat "we use pnpm, not npm" each time. |
| Sessions | Closing the terminal loses the work. No resume, no branching. |
| Compaction | Long tasks die when the window fills. |
| Auth | Keys in plain environment variables only. No subscription login, no token refresh mid-session. |
| Reliability | One overloaded-server error at minute 40 ends the run. |
| Evals | You change the system prompt and hope. Regressions are found by users. |
| Safety | A cloned repo can run code on your machine the moment you start the agent in it. |
| Extensions | Every team forks the agent to add its own tool. |

## How they attach to the loop

Recall from step 3 that the loop is generic and takes callbacks. Almost everything in this part plugs into one of those:

| Loop hook (step 3) | Used by |
|---|---|
| `transformContext`, `convertToLlm` | context engineering |
| `prepareNextTurn` | compaction |
| `getApiKey`, `streamFn` | auth, caching, provider retries |
| `beforeToolCall`, `afterToolCall` | permissions, extensions |
| emitted events | sessions, the UI, extensions |
| the returned `stopReason` | reliability |

Evals are the exception. They sit outside the agent and run it as a whole.

## Where the code volume is

Rough sizes in the clone, to calibrate expectations:

| Part | Size |
|---|---|
| The loop (`agent-loop.ts`) | 30 KB |
| Built-in tools (`core/tools/`) | about 235 KB |
| Session manager | 65 KB |
| Compaction (`core/compaction/`) | about 55 KB |
| `agent-session.ts` (retries, recovery, queueing, extensions glue) | 170 KB |
| One provider adapter (`anthropic-messages.ts`) | 70 KB |
| Settings manager | 47 KB |

The loop is under 5% of what you would call "the agent". This is normal for every production agent.

## How to study part 2

The order below goes from "closest to the loop" to "furthest from it":

1. Step 10, context engineering: builds directly on steps 4-6.
2. Step 11, caching: explains why context is built append-only.
3. Step 12, memory: short, mostly concepts.
4. Step 13, auth: self-contained, can be skipped on first pass.
5. Step 14, reliability: what `agent-session.ts` spends most of its lines on.
6. Step 15, evals: how to know anything you changed worked.
7. Step 16, safety and extensions: how pi stays small.

## Check yourself

- Name the eight concerns around the loop.
- For each, say what breaks without it.
- Which loop hook does compaction use? Which does a permission check use?
