# Step 14: reliability

Goal: understand what an agent does when things go wrong, so that a one-hour task survives a ten-second outage.

![What pi does with each kind of model reply](images/14-reliability.svg)

## Why this matters more for agents

A chat app makes one request per user message. An agent makes dozens per task, often for a long time without supervision. If each request has a 1% chance of a transient failure, a 60-request task fails almost half the time unless the agent recovers by itself.

## The design rule from layer 1

Recall the `StreamFn` contract ([agent/src/types.ts:27](../pi/packages/agent/src/types.ts)):

> Must not throw or return a rejected promise for request/model/runtime failures. Failures must be encoded in the returned stream ... and a final AssistantMessage with stopReason "error" or "aborted" and errorMessage.

So a failed request is not an exception flying through the loop. It is an ordinary assistant message with `stopReason: "error"`. The loop ends the run cleanly (step 3, line 254), and the layer above looks at the message and decides what to do. Failures become data.

## Four kinds of failure, four responses

### 1. Tool failures

Covered in step 3. Unknown tool, bad arguments, an exception, a non-zero exit code: all become a `toolResult` with `isError: true`. **The model handles these**, by reading the error and trying something else.

### 2. Transient provider errors

Overloaded servers, rate limits, HTTP 5xx, dropped connections. The right response is to wait and try again.

Classification is by pattern matching on the error text: [retry.ts](../pi/packages/ai/src/utils/retry.ts).

- `RETRYABLE_PROVIDER_ERROR_PATTERN` (line 37): "overloaded", "rate limit", "too many requests", status codes 429/500/502/503/504, and more.
- `NON_RETRYABLE_PROVIDER_LIMIT_ERROR_PATTERN` (line 7): quota exhausted, billing problems, subscription usage limits. These also arrive as HTTP 429, but waiting ten seconds will not help. They are checked first.
- `isRetryableAssistantError` (line 281) combines the two.

Read the comments in those pattern lists. Each line is a real incident with a real provider. This is what production hardening looks like.

Backoff ([retry.ts:157](../pi/packages/ai/src/utils/retry.ts)):

```ts
delay = baseDelayMs * 2 ** (attempt - 1)      // capped at maxAgentDelayMs
```

With the defaults in [settings-defaults.ts:18](../pi/packages/coding-agent/src/core/settings-defaults.ts) (`maxRetries: 3`, `baseDelayMs: 2000`, cap 60 s) the waits are 2 s, 4 s, 8 s. Doubling the wait is called **exponential backoff**: it gives an overloaded service room to recover instead of hammering it.

There are two retry layers:

| Layer | Where | Retries |
|---|---|---|
| HTTP request | `retryProviderRequest`, [provider-retry.ts:107](../pi/packages/ai/src/utils/provider-retry.ts) | one HTTP call, can honour the server's suggested delay |
| Agent turn | `AgentSession._isRetryableError`, [agent-session.ts:3885](../pi/packages/coding-agent/src/core/agent-session.ts) | the whole assistant turn, visible to the user as `auto_retry_start` / `auto_retry_end` events |

How the turn is retried (`_prepareRetry`, line 3938): the failed assistant message stays in the session file but is hidden from the model with a context edit (step 10). Pi waits, then continues the run from the existing messages without adding a new prompt (`agentLoopContinue`, step 3).

### 3. Context overflow

The request was too large. Waiting will not help; the context must shrink.

Detection is harder than it sounds, because every provider words it differently. [overflow.ts](../pi/packages/ai/src/utils/overflow.ts) lines 10-37 list the error messages of more than twenty providers. `isContextOverflow` (line 144) handles three cases:

1. An error whose text matches a known overflow pattern.
2. A "successful" reply whose reported input tokens exceed the context window (some providers truncate silently).
3. A `length` stop with zero output and a full window.

Response ([agent-session.ts](../pi/packages/coding-agent/src/core/agent-session.ts), around line 3171): hide the failed attempt, compact, retry. **Once.** The flag `_overflowRecoveryAttempted` (line 3210) prevents a loop of compact-fail-compact. If the second attempt also overflows, pi stops and tells the user to reduce context or switch to a larger model.

Note line 3887: an overflow error is explicitly excluded from the normal retry path. Retrying the same oversized request three times would only waste time.

### 4. Truncated output

`stopReason: "length"`: the model hit its output token limit mid-reply.

- Any tool calls in that reply are failed, not executed, because their arguments may be cut off (`failToolCallsFromTruncatedMessage`, step 3). The model is told to re-issue them.
- If the reply was cut short below the model's normal limit, context pressure may be the cause, so pi may compact and retry once (`isRecoverableLength`, [overflow.ts:186](../pi/packages/ai/src/utils/overflow.ts)).

## Cancellation

The user must be able to stop the agent at any moment. This is done with an `AbortSignal`, a standard JavaScript object that says "stop now".

One signal is created per run ([agent.ts:517](../pi/packages/agent/src/agent.ts), `runWithLifecycle`) and passed everywhere: into the HTTP request, into every tool's `execute`, into every hook. Pressing Escape calls `agent.abort()`. Each receiver is responsible for honouring it:

- The HTTP stream closes; the reply ends with `stopReason: "aborted"`.
- `bash` kills its child process.
- Tool calls not yet started return "Operation aborted" results, so no tool call is left without a result (`prepareToolCall`, line 718).

The last point matters: the transcript must stay valid. Providers reject a history where a tool call has no matching result.

## Keeping the transcript valid

Several recovery rules exist only to keep the message list well-formed:

- Every `toolCall` gets a `toolResult`, even when aborted or failed.
- Compaction never cuts between a tool call and its result (step 6).
- A run cannot "continue" from an assistant message (`agentLoopContinue` throws, line 90).

When you build your own agent, most mysterious provider errors come from breaking one of these.

## Crash safety

The session file is appended to as each message completes (step 6). If the process dies, everything up to the last complete message is on disk, and the session can be resumed.

## Exercises

1. Read the two pattern lists in [retry.ts](../pi/packages/ai/src/utils/retry.ts). Find one error that looks retryable by status code but is classified as not retryable. Why?
2. With `baseDelayMs: 2000` and a 60 s cap, what is the wait before attempt 7?
3. In `isContextOverflow`, why is case 2 (silent overflow) needed?
4. Add retry to the mini agent from step 8: on HTTP 429 or 5xx, wait 2 s, 4 s, 8 s, then give up. Then add a Ctrl+C handler that stops the current request and leaves the transcript valid.
5. Why does pi retry overflow only once?

## Check yourself

- Why does layer 1 return errors as messages instead of throwing?
- Which failures does the model handle, and which does the harness handle?
- What is exponential backoff?
- What must be true of the transcript after an abort?
