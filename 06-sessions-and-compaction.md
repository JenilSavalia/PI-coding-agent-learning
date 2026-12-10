# Step 6: sessions and compaction

Goal: understand how the conversation is saved, and what happens when it grows too long for the model.

## Read first

- [../pi/packages/coding-agent/docs/session-format.md](../pi/packages/coding-agent/docs/session-format.md)
- [../pi/packages/coding-agent/docs/compaction.md](../pi/packages/coding-agent/docs/compaction.md): the first 100 lines. It has good diagrams.

## Part A: sessions

File: [../pi/packages/coding-agent/src/core/session-manager.ts](../pi/packages/coding-agent/src/core/session-manager.ts). Read only lines 43-197 (the entry types) and `buildSessionContext` (577).

### A session is a JSONL file

JSONL means one JSON object per line. Location: `~/.pi/agent/sessions/--<path>--/<timestamp>_<session-id>.jsonl`.

The first line is a header. Every later line is an **entry**:

```ts
interface SessionEntryBase {     // line 57
    type: string;
    id: string;
    parentId: string | null;
    timestamp: string;
}
```

The most common entry wraps one message:

```json
{"type":"message","id":"a1","parentId":null,"timestamp":"...","message":{"role":"user","content":"Add a hello function"}}
{"type":"message","id":"a2","parentId":"a1","timestamp":"...","message":{"role":"assistant","content":[...]}}
{"type":"message","id":"a3","parentId":"a2","timestamp":"...","message":{"role":"toolResult",...}}
```

Other entry types record a model change, a thinking-level change, a compaction, a label, and so on (the union at line 183).

### Why append-only

New entries are added at the end. Old lines are not rewritten. This is simple, survives a crash halfway through a run, and gives a complete history.

### Why a tree

![Session file and tree](images/06-session-tree.svg)


Each entry has a `parentId`. Usually each entry's parent is the previous one, giving a straight line. But you can go back to an earlier entry and continue from there. The new entry's `parentId` points at the old entry, creating a branch:

```
a1 user -- a2 assistant -- a3 user "try approach A" -- a4 assistant ...
                        \
                         b3 user "try approach B" -- b4 assistant ...
```

Both branches live in the same file. The **active branch** is the path from the root to the current entry. Only that path is sent to the model.

### How saving happens

The loop emits `message_end` for each completed message (step 2). `AgentSession` listens and calls `sessionManager.appendMessage(event.message)` ([agent-session.ts:1232](../pi/packages/coding-agent/src/core/agent-session.ts)). The loop itself never touches the disk.

### How resuming happens

`buildSessionContext` (577) walks the active branch from the current entry back to the root, and turns the entries back into an `AgentMessage[]`. That array becomes the Agent's starting `messages` (see `existingSession.messages` in `sdk.ts`). Resuming a session is rebuilding the message list from the file.

## Part B: compaction

File: [../pi/packages/coding-agent/src/core/compaction/compaction.ts](../pi/packages/coding-agent/src/core/compaction/compaction.ts) (1,104 lines). Read only the parts named below.

### The problem

Every turn sends the whole transcript. The transcript only grows. Every model has a maximum context window. A long session will hit it.

Example: a model with a 200,000-token window. After an hour of reading files and running tests, the transcript is at 185,000 tokens. The next request may fail.

### The solution

Replace the old part of the conversation with a summary written by an LLM. Keep the recent part as it is.

### When (line 267)

```ts
export function shouldCompact(contextTokens, contextWindow, settings) {
    if (!settings.enabled) return false;
    return contextTokens > contextWindow - settings.reserveTokens;
}
```

Defaults (line 126): `reserveTokens: 16384`, `keepRecentTokens: 20000`.

With a 200,000 window, compaction triggers above 183,616 tokens.

How does pi know the token count? The provider reports `usage` on every assistant message. `estimateContextTokens` (196) takes the last reported usage and adds an estimate for messages after it. `estimateTokens` (298) estimates from character counts. No tokenizer is needed.

### How

![Compaction before and after](images/06-compaction.svg)

1. **Find the cut point** (`findCutPoint`, 446). Walk backwards from the newest entry, adding up estimated tokens, until about `keepRecentTokens` is reached. Cut there. It never cuts at a tool result, because a tool result without its tool call would be invalid.
2. **Summarise** everything before the cut (`generateSummary`, 644). The old messages are sent to the LLM with `SUMMARIZATION_PROMPT` (507). Read that prompt: it asks for a structured checkpoint that another LLM can continue from.
3. **Append a `CompactionEntry`** to the session file (session-manager.ts:91), holding `summary` and `firstKeptEntryId`.
4. **Rebuild the context**: summary + entries from `firstKeptEntryId` onward.

```
Before:  [u][a][t][u][a][t][t][a][t][u][a][t]
          \_______ old ______/ \___ recent __/

After:   [summary][a][t][u][a][t]
```

The summary reaches the model as a `user` message with a fixed prefix ([messages.ts:11](../pi/packages/coding-agent/src/core/messages.ts)):

```
The conversation history before this point was compacted into the following summary:

<summary>
...
</summary>
```

Nothing is deleted from the file. The old entries stay; they are just no longer sent.

### Where it plugs into the loop

Remember the `prepareNextTurn` hook in `runLoop` (step 3, line 195). `AgentSession` sets it ([agent-session.ts:967](../pi/packages/coding-agent/src/core/agent-session.ts)). Between turns it checks the threshold, compacts if needed, and returns a new, shorter context for the loop to continue with. The loop does not know compaction exists.

### The cost

Compaction loses detail. After it, the model may no longer know the exact contents of a file it read earlier, and will need to read it again. Pi's summary tracks which files were read and modified (`extractFileOperations`, line 60) to reduce this. Managing this trade-off is a hard problem in every agent.

## Exercises

1. If you ran pi, open a session file under `~/.pi/agent/sessions/` and identify: the header, a user message entry, a tool result entry. Follow three `parentId` links by hand.
2. With `contextWindow = 128000`, at what token count does compaction trigger?
3. Read `SUMMARIZATION_PROMPT`. List the headings it asks for. Why those?
4. Why can't the cut point be placed at a tool result?

## Check yourself

- What is in one line of a session file?
- What makes a session a tree and not a list?
- What are the four steps of compaction?
- Which hook connects compaction to the agent loop?
