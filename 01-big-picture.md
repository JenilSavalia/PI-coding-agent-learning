# Step 1: the big picture

Goal: know which part of the repo does what, and follow one request from keyboard to answer.

## Read first

- [../pi/packages/coding-agent/docs/how-pi-works.md](../pi/packages/coding-agent/docs/how-pi-works.md): one page, written by the authors. Read it twice.

## The four layers

![Pi in four layers](images/01-layers.svg)


```
+--------------------------------------------------------------+
| 4. Modes      interactive TUI | print mode | RPC | SDK         |  how a human or program talks to pi
+--------------------------------------------------------------+
| 3. AgentSession   tools, system prompt, sessions, compaction  |  what makes it a *coding* agent
+--------------------------------------------------------------+
| 2. Agent + agentLoop   call model, run tools, repeat          |  the generic agent
+--------------------------------------------------------------+
| 1. pi-ai      streamSimple(model, context) -> event stream    |  one LLM request
+--------------------------------------------------------------+
                         |
                  Anthropic / OpenAI / Google / ...
```

Each layer only knows about the one below it. Layer 2 does not know what a file is. Layer 1 does not know what a loop is.

| Layer | Package | Key file | Key thing |
|---|---|---|---|
| 1 | `packages/ai` | `src/types.ts` | `Message`, `Tool`, `AssistantMessageEvent` |
| 2 | `packages/agent` | `src/agent-loop.ts` | `runLoop` |
| 2 | `packages/agent` | `src/agent.ts` | `Agent` class: holds state, queues, calls the loop |
| 3 | `packages/coding-agent` | `src/core/tools/*.ts` | read, bash, edit, write, grep, find, ls |
| 3 | `packages/coding-agent` | `src/core/system-prompt.ts` | `buildSystemPromptSections` |
| 3 | `packages/coding-agent` | `src/core/session-manager.ts` | saves the conversation as a JSONL file |
| 3 | `packages/coding-agent` | `src/core/compaction/compaction.ts` | shrinks old history into a summary |
| 3 | `packages/coding-agent` | `src/core/agent-session.ts` | glues all of layer 3 to the `Agent` |
| 4 | `packages/coding-agent` | `src/modes/print-mode.ts` | the smallest front end |

## One request, start to finish

![One request traced through three turns](images/01-request-trace.svg)


You type: `Add a hello function to utils.py`.

1. **Mode** (layer 4) receives the text and calls `session.prompt(text)`.
2. **AgentSession** (layer 3) expands prompt templates, checks whether the context is too full, then calls `agent.prompt(messages)` ([agent-session.ts:1982](../pi/packages/coding-agent/src/core/agent-session.ts)).
3. **Agent** (layer 2) takes a snapshot of its messages and tools and calls `runAgentLoop` ([agent.ts:441](../pi/packages/agent/src/agent.ts)).
4. **Loop, turn 1**: sends system prompt + user message + tool definitions to the model.
5. Model replies: text "I'll read the file first" plus a tool call `read({path: "utils.py"})`.
6. Loop finds the `read` tool, validates the arguments, runs `execute`, gets the file text.
7. Loop appends a `toolResult` message with the file text.
8. **Loop, turn 2**: sends everything again, now including the file content.
9. Model replies with a tool call `edit({path: "utils.py", edits: [...]})`.
10. Loop runs `edit`, appends the result (a short confirmation).
11. **Loop, turn 3**: sends everything again.
12. Model replies with only text: "Added `hello()` to utils.py." No tool calls, so the loop ends.
13. While all this happens, the loop emits **events**. AgentSession listens and saves each finished message to the session file. The mode listens and draws them on screen.

The message list after this run:

```
system      "You are a coding assistant running inside pi..."  + tool declarations
user        "Add a hello function to utils.py"
assistant   [text, toolCall read]
toolResult  <contents of utils.py>
assistant   [toolCall edit]
toolResult  <edit confirmation>
assistant   [text "Added hello() to utils.py."]
```

That list is the agent's entire memory. The model has no other state. Every turn sends the whole list again.

## Three ideas this trace shows

1. **The model never touches your computer.** It only outputs text shaped like "please call `read` with these arguments". The harness (pi) does the work and reports back.
2. **A turn** is one model reply plus the tool results it asked for. A **run** is all the turns for one user message.
3. **The loop stops when the model stops asking for tools.** There is no planner deciding "done". The model decides by replying with plain text.

## Check yourself

- Draw the four layers without looking.
- In the trace above, how many LLM requests were made? (Three.)
- Which layer would you change to add a new tool? To support a new LLM provider? To build a web UI?
