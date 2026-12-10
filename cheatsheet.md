# Cheat sheet

One page to keep open. Paths are relative to `../pi/packages/`. Line numbers match commit `0859095`.

## The loop, in six lines

```
messages = [system prompt, user message]
repeat:
    reply = call the model with (messages, tool definitions)
    add reply to messages
    if reply has no tool calls: stop
    run each tool call, add each result to messages
```

## The files that matter

| File | What | Step |
|---|---|---|
| `agent/src/agent-loop.ts` | the loop | 3 |
| `agent/src/types.ts` | `AgentTool`, `AgentEvent`, `AgentLoopConfig` | 2 |
| `agent/src/agent.ts` | `Agent`: state and queues | 7 |
| `ai/src/types.ts` | `Message`, content blocks, `Usage`, stream events | 2 |
| `coding-agent/src/core/tools/` | read, bash, edit, write, grep, find, ls | 4 |
| `coding-agent/src/core/system-prompt.ts` | system prompt sections | 5 |
| `coding-agent/src/core/messages.ts` | custom messages, `convertToLlm` | 2 |
| `coding-agent/src/core/session-manager.ts` | session file and tree | 6 |
| `coding-agent/src/core/compaction/compaction.ts` | compaction | 6 |
| `coding-agent/src/core/sdk.ts` | `createAgentSession`: assembly | 7 |
| `coding-agent/src/core/agent-session.ts` | glue, retries, recovery (jump to lines only) | 7, 14 |
| `coding-agent/src/modes/print-mode.ts` | smallest front end | 7 |
| `ai/src/api/anthropic-messages.ts` | one provider adapter, cache breakpoints | 11, 13 |
| `ai/src/cache-warming.ts` | cache warming arithmetic | 11 |
| `ai/src/auth/` | credentials and resolution | 13 |
| `ai/src/utils/retry.ts`, `overflow.ts` | error classification | 14 |
| `ai/src/providers/faux.ts` | fake model for tests | 15 |
| `evals/` | evals | 15 |
| `coding-agent/src/core/extensions/` | extension system | 16 |

## Key functions and lines

| Function | Where | Does |
|---|---|---|
| `runLoop` | agent-loop.ts:172 | the loop |
| `streamAssistantResponse` | agent-loop.ts:390 | one LLM request |
| `executeToolCalls` | agent-loop.ts:518 | sequential or parallel |
| `prepareToolCall` | agent-loop.ts:708 | find, validate, `beforeToolCall` |
| `executePreparedToolCall` | agent-loop.ts:824 | calls `tool.execute` |
| `createLoopConfig` | agent.ts:476 | wires hooks to the Agent |
| `processEvents` | agent.ts:575 | updates state from events |
| `convertToLlm` | messages.ts:148 | custom roles to `user` |
| `buildSystemPromptSections` | system-prompt.ts:128 | assembles the prompt |
| `loadProjectContextFiles` | resource-loader.ts:260 | finds `AGENTS.md` files |
| `createCodingToolDefinitions` | tools/index.ts:164 | the default four tools |
| `truncateHead` / `truncateTail` | tools/truncate.ts:78, 168 | output limits |
| `fuzzyFindText` | tools/edit-diff.ts:250 | edit matching |
| `buildSessionContext` | session-manager.ts:577 | file to messages |
| `shouldCompact` | compaction.ts:267 | trigger test |
| `findCutPoint` | compaction.ts:446 | where to cut |
| `createAgentSession` | sdk.ts:191 | builds everything |
| `resolveProviderAuth` | ai/src/auth/resolve.ts:33 | credential lookup |
| `evaluateCacheWarming` | ai/src/cache-warming.ts:83 | warm or stop |
| `isRetryableAssistantError` | ai/src/utils/retry.ts:281 | retry or not |
| `isContextOverflow` | ai/src/utils/overflow.ts:144 | overflow detection |

## Numbers worth remembering

| Number | What |
|---|---|
| 4 | default tools: read, bash, edit, write |
| 2,000 lines / 50 KB | tool output limit |
| 16,384 | `reserveTokens`: compaction triggers at window minus this |
| 20,000 | `keepRecentTokens`: recent history kept as is |
| 3 | max agent-level retries |
| 2 s, 4 s, 8 s | retry waits (cap 60 s) |
| 5 min | default prompt cache lifetime assumed for Anthropic |
| 5 min | refresh an OAuth token when less than this remains |
| 1 | overflow recovery attempts |

## Message shapes

```
system      { role, content, sections?, toolsAdded?, toolsRemoved? }
user        { role, content }
assistant   { role, content: [text | thinking | toolCall], stopReason, usage }
toolResult  { role, toolCallId, toolName, content, isError }
```

`toolCall`: `{ type: "toolCall", id, name, arguments }`. Each needs exactly one `toolResult` with the same id.

## Event order in one turn

```
turn_start
  message_start, message_update..., message_end     (assistant)
  tool_execution_start, tool_execution_end          (per tool)
  message_start, message_end                        (per toolResult)
turn_end
```

Wrapped by `agent_start` and `agent_end`.

## Loop hooks and who uses them

| Hook | Used for |
|---|---|
| `convertToLlm` | custom messages to model messages |
| `transformContext` | extensions editing context |
| `getApiKey` | fresh credential per request |
| `beforeToolCall` | permissions, blocking |
| `afterToolCall` | editing tool results |
| `prepareNextTurn` | compaction between turns |
| `getSteeringMessages` | input typed mid-run |
| `getFollowUpMessages` | input queued for after the run |

## Where pi keeps things on disk

| Path | What |
|---|---|
| `~/.pi/agent/sessions/` | session files (JSONL) |
| `~/.pi/agent/auth.json` | credentials |
| `~/.pi/agent/settings.json` | global settings |
| `~/.pi/agent/AGENTS.md` | global instructions |
| `~/.pi/agent/trust.json` | project trust decisions |
| `<project>/.pi/` | project settings, extensions, skills, prompts |
| `<project>/AGENTS.md` | project instructions |

## Commands

Run from the `pi` folder. These come from the repo's scripts and docs; they have not been run on this machine.

| Command | Does |
|---|---|
| `npm install --ignore-scripts` | install dependencies |
| `./pi-test.ps1` | run pi from source (PowerShell) |
| `./pi-test.sh` | run pi from source (Git Bash) |
| `./pi-test.ps1 -p "question"` | print mode: one answer, then exit |
| `./pi-test.ps1 --mode json "question"` | every event as a JSON line |
| `./pi-test.ps1 --no-session` | do not save a session file |
| `./pi-test.ps1 --tools read,bash` | choose the tools |

Inside pi: `/login`, `/logout`, `/compact`, `/tree`, `/resume`, `/trust`.

## VS Code keys

| Key | Does |
|---|---|
| `F12` | go to definition |
| `Alt+Left` | go back |
| `Shift+F12` | find all references |
| `Ctrl+P` | open file by name |
| `Ctrl+G` | go to line |
| `Ctrl+Shift+O` | list symbols in this file |
| `Ctrl+Shift+F` | search the whole repo |
| `Ctrl+Shift+V` | Markdown preview |

## Ten questions that test understanding

1. What is sent to the model on every turn?
2. How does the model "run" a command?
3. What ends a run?
4. What happens when a tool fails?
5. Why are tool outputs truncated?
6. What breaks the prompt cache?
7. What happens when the transcript no longer fits?
8. How does the agent know your project's conventions?
9. Which failures does the model handle, and which the harness?
10. How do you know a change made the agent better?

## Template for comparing another agent

Fill this in when you read a second agent's source.

| Question | Pi | Other agent |
|---|---|---|
| Where is the loop? | `agent-loop.ts` `runLoop` | |
| Which tools by default? | read, bash, edit, write | |
| How does it edit files? | exact unique text replacement | |
| How large is the system prompt? | a few hundred words | |
| How are project rules loaded? | `AGENTS.md` / `CLAUDE.md` up the tree | |
| How are sessions stored? | JSONL tree, append-only | |
| How does it handle a full context? | LLM summary, keep recent 20k | |
| Permissions or sandbox? | none built in; extensions | |
| Sub-agents, plan mode? | extensions | |
| How is it extended? | TypeScript extensions, skills, MCP | |
| How is it tested? | faux provider tests, evals | |
