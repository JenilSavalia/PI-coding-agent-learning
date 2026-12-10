# Step 10: context engineering and compression

Goal: understand the context window as a budget, and the five techniques pi uses to stay inside it.

**Context engineering** means deciding what the model sees on each request. The model is fixed. The context is the only thing the harness controls, so agent quality is mostly context quality.

![The context window is a budget](images/10-context-budget.svg)

## The problem in numbers

Suppose a 200,000-token window and a task that takes 40 turns.

- System prompt and tool definitions: about 3,000 tokens, sent 40 times.
- Each turn adds a tool result. Reading one 2,000-line file can be 25,000 tokens.
- Eight such reads and the window is full, at turn 8 of 40.

Also, more context is not better context. Models attend less reliably to details buried in a very long transcript. A smaller, relevant context gives better answers and costs less.

## Technique 1: limit at the source

Stop large content from entering at all.

- **Truncation**: every tool caps its output at 2,000 lines or 50 KB ([truncate.ts:11](../pi/packages/coding-agent/src/core/tools/truncate.ts), step 4).
- **Paging**: `read` takes `offset` and `limit`, so the model can fetch only the part it needs.
- **Tail for commands**: `bash` keeps the end of the output and saves the rest to a temp file.
- **Short confirmations**: `write` returns "Successfully wrote to X", not the file content.

This is the cheapest technique, because the tokens never exist.

## Technique 2: load on demand

Do not put something in the context until the model needs it. Give the model a short pointer instead.

- **Skills**: the prompt holds each skill's name, description and file path. The body is read with the `read` tool when a task matches ([skills.ts:358](../pi/packages/coding-agent/src/core/skills.ts), step 5).
- **`tool_search`**: tools can be registered as "deferred". They are not declared to the model until it searches for them ([extensions/tool-search/](../pi/packages/coding-agent/src/extensions/tool-search/)). Useful with MCP servers that expose hundreds of tools, each costing tokens for its schema.
- **The file system itself**: the agent does not load the repository. It uses `grep`, `find` and `read` to pull in what the task needs. This is why coding agents work on codebases far larger than any context window.

The general name for this is **progressive disclosure**.

## Technique 3: edit afterwards

Remove or replace something that is already in the transcript.

Pi has a session entry type for this: `ContextEditEntry` ([session-manager.ts:175](../pi/packages/coding-agent/src/core/session-manager.ts)).

```ts
interface ContextEditEntry {
    type: "context_edit";
    targetId: string;                       // which earlier entry
    replacement: { content } | null;        // null = hide it from the model
}
```

The original entry stays in the file. When the context is rebuilt, the edit is applied on top. Pi uses this to hide a failed attempt before retrying, and extensions can use it to prune old tool results.

Note the trade-off: editing the middle of the transcript changes the prefix, which breaks the prompt cache from that point on (step 11).

## Technique 4: summarise

Replace many old messages with one short summary. This is compaction, covered in [step 6](06-sessions-and-compaction.md).

- Triggers when `contextTokens > contextWindow - reserveTokens`.
- Keeps about 20,000 recent tokens as they are.
- An LLM writes a structured summary of the rest.

It is the most powerful technique and the most lossy. Use the first three so that compaction is needed rarely.

## Technique 5: keep the prefix stable

Not a size reduction, but a cost reduction. If the start of each request is byte-for-byte the same as last time, the provider can reuse its work. Step 11 explains how. The rule it imposes on everything above: append, and avoid rewriting what is already there.

## The compression ladder

"Compression" in an agent is three different things at three levels:

| Level | What is compressed | How | Loss |
|---|---|---|---|
| One tool result | a long output | truncate head or tail, announce the cut | recoverable: the model can ask for the rest |
| One entry | a message that is no longer useful | `context_edit`: hide or replace | recoverable from the file, not by the model |
| The history | everything old | compaction summary | detail is gone from the model's view |

Each level is tried before the next.

## What else is in the context

Beyond messages, three things take space and need the same care:

- **Tool definitions.** Every tool's name, description and JSON Schema is sent on every request. Four tools is cheap. Fifty MCP tools is not. Pi's default is four.
- **Project instructions.** `AGENTS.md` is pasted into the system prompt in full. A long one is paid for on every turn.
- **The system prompt itself.** Pi's is a few hundred words (step 5).

## Emergency path: overflow

Estimates can be wrong, and a single huge tool result can push the request over the limit. Then the provider rejects it. Pi detects this from the error text, compacts, and retries once. See [step 14](14-reliability.md).

## Exercises

1. In a session of your own, estimate what share of the context is tool results. If you ran pi in JSON mode, add up the sizes of `toolResult` messages.
2. Open [truncate.ts](../pi/packages/coding-agent/src/core/tools/truncate.ts). Why is there both a line limit and a byte limit? Think of a file with one enormous line.
3. You connect an MCP server with 80 tools. Which technique from this page keeps the context small? What does the model have to do differently?
4. Why does hiding an old tool result with `context_edit` cost money on the next request, even though the request is now smaller?

## Check yourself

- Name the five techniques and one pi example of each.
- What are the three levels of compression?
- What is progressive disclosure?
- Why is a smaller context often better, apart from cost?
