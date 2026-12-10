# Step 11: prompt caching

Goal: understand why a long agent session is affordable, and how the harness has to behave to keep it that way.

![Prompt caching: pay full price for a prefix once](images/11-caching.svg)

## The problem

An agent sends the whole transcript on every turn (step 1). Turn 30 of a session re-sends everything from turns 1-29, plus a little new content. Without caching, you pay full input price for the same tokens thirty times.

## The mechanism

Providers offer **prompt caching**: if the beginning of a request is identical to the beginning of a recent request, the provider reuses its earlier processing of that part.

- It matches a **prefix**. The request must be the same from the first byte up to some point. A change at position N invalidates everything after N.
- Cached input is billed at a much lower rate than normal input. Writing to the cache can cost a little more than normal input, depending on the provider.
- Entries expire. Pi's code assumes a 5-minute default for Anthropic ([cache-stats.ts:8](../pi/packages/coding-agent/src/core/cache-stats.ts)), with a longer 1-hour option. Each cache hit refreshes the timer.

An agent transcript is a perfect fit: each request is the previous request plus something appended.

## How you see it: the `usage` fields

Every assistant message carries `usage` ([ai/src/types.ts:467](../pi/packages/ai/src/types.ts)):

| Field | Meaning |
|---|---|
| `input` | prompt tokens billed at the normal rate |
| `cacheRead` | prompt tokens read from the cache (cheap) |
| `cacheWrite` | prompt tokens written to the cache |
| `output` | tokens the model generated |

On a healthy turn, `cacheRead` is large and `input` is small. A turn where `cacheRead` drops to zero is a cache miss.

## Where the harness marks the cache: breakpoints

With Anthropic's API the client marks points up to which the request may be cached, using a `cache_control` field. Pi's Anthropic adapter does this in [anthropic-messages.ts](../pi/packages/ai/src/api/anthropic-messages.ts):

| Breakpoint | Line | Effect |
|---|---|---|
| on the system prompt block | about 1494-1510 | caches the system prompt |
| on the last tool definition | 1936 | caches all tool definitions |
| on the last user or tool-result block | 1795 | caches the whole conversation so far |

`getCacheControl` (line 92) builds the marker and picks the lifetime: short by default, 1 hour when long retention is requested and the model supports it.

Other providers work differently. OpenAI caches automatically; pi sends a `prompt_cache_key` set to the session id so that requests from one session are routed together ([openai-responses.ts:369](../pi/packages/ai/src/api/openai-responses.ts)). This is one reason layer 1 exists: the loop does not know these details.

## What breaks the cache

Anything that changes the prefix:

| Action | Why it misses |
|---|---|
| Editing the system prompt mid-session | first bytes change, everything after is invalid |
| Adding or removing a tool | tool definitions sit near the start |
| Putting a timestamp or random id near the top | differs on every request |
| Hiding or rewriting an old message | changes the middle |
| Compaction | replaces the old history |
| Switching model | caches are per model |
| Waiting longer than the lifetime | the entry expired |

This explains several pi design choices you have already seen:

- The system prompt changes by **appending a new system message** with a section patch, not by rewriting the first one (`diffSystemPromptSections`, step 5).
- Tool changes are announced with `toolsAdded` / `toolsRemoved` on a later system message, leaving the original list untouched (`declareToolChanges`, step 3).
- The session is append-only (step 6).

## Measuring misses

[cache-stats.ts](../pi/packages/coding-agent/src/core/cache-stats.ts) computes how much a miss cost. `detectMiss` (line 56) compares each reply with the previous request:

```ts
const missedTokens = Math.min(prev.promptTokens, promptTokens) - usage.cacheRead;
if (missedTokens <= NOISE_FLOOR_TOKENS) return undefined;   // 1024
```

Everything that was in the previous prompt should have been read from the cache. Whatever was not is a miss. It also records the idle time and whether the model changed, which are the two usual causes. A setting, `showCacheMissNotices`, shows these to the user.

## Cache warming

If you stop to think for six minutes, the cache expires, and your next message pays full price for the whole transcript. With a 150,000-token context that is a real cost.

Pi can prevent this: shortly before expiry it re-sends the last request with a 1-token output limit, which refreshes the entry. This is `CacheWarmer` ([cache-warmer.ts:89](../pi/packages/coding-agent/src/core/cache-warmer.ts)).

Warming costs money too, so pi decides with arithmetic ([cache-warming.ts:83](../pi/packages/ai/src/cache-warming.ts)):

```ts
warmCost        = price(cacheRead: promptTokens, output: 1)
missCost        = price of a miss - price of a hit
expectedSavings = continuationProbability * missCost - warmCost
action          = expectedSavings >= 0.05 ? "warm" : "stop"     // dollars
```

- While a run is active, `continuationProbability` is 1: the next request is certain.
- While idle it is 0.15, a constant the authors measured from their own usage.
- Refreshes happen at 90% of the lifetime (`getCacheWarmingDelayMs`, line 46).
- Warming stops 60 minutes after the last real request, or 30 minutes when the agent is idle.

Read this file. It is 120 lines and a good example of an engineering decision made with numbers.

## Other caches in an agent

"Caching" in agent discussions usually means prompt caching, but you will meet others:

- **Credential cache**: a key produced by a command is kept for the process lifetime (step 13).
- **Model catalog and settings**: loaded once at startup.
- **Tool-level caches**: some agents cache file reads or search results.

## Exercises

1. In [cache-warming.ts](../pi/packages/ai/src/cache-warming.ts), work through `evaluateCacheWarming` by hand for a 100,000-token prompt. Pick prices of $3 per million input tokens, $0.30 per million cached, $3.75 per million for a cache write. Is warming worth it while idle?
2. Find the three places `cache_control` is attached in `anthropic-messages.ts`.
3. Your agent puts "Current time: 14:03:22" as the first line of the system prompt. What happens to the cost of a 50-turn session? Where should the time go instead?
4. Why does compaction cause a cache miss, and why is it still worth doing?

## Check yourself

- What must be true of two requests for the second to hit the cache?
- Which `usage` field tells you a hit happened?
- Name four things that break the cache.
- What does cache warming do, and when does pi decide not to do it?
