# Step 7: wiring it together

Goal: trace how the pieces from steps 2-6 are connected, from the command line down to `runLoop`.

You now know the loop, tools, prompt, sessions and compaction separately. This step shows the three objects that join them.

## The three objects

| Object | File | Holds | Size |
|---|---|---|---|
| `Agent` | [agent.ts](../pi/packages/agent/src/agent.ts) | messages, tools, model, the two queues | 623 lines |
| `AgentSession` | [agent-session.ts](../pi/packages/coding-agent/src/core/agent-session.ts) | an `Agent` + session file + settings + extensions | very large |
| a mode | [print-mode.ts](../pi/packages/coding-agent/src/modes/print-mode.ts) | an `AgentSession` + input/output | 182 lines |

## 1. `Agent`: state around the loop

`runLoop` is a function. It keeps nothing between calls. `Agent` is the class that remembers.

Read these parts of [agent.ts](../pi/packages/agent/src/agent.ts):

| Lines | What |
|---|---|
| 149-180 | `PendingMessageQueue`: the steering and follow-up queues |
| 308-316 | `steer()` and `followUp()`: put a message in a queue |
| 382 | `prompt()`: start a run |
| 441-455 | `runPromptMessages`: calls `runAgentLoop` |
| 469-474 | `createContextSnapshot`: copies messages and tools for the loop |
| 476-514 | `createLoopConfig`: builds the `AgentLoopConfig` |
| 575-622 | `processEvents`: updates state from events, then notifies listeners |

Two things to see:

**`createLoopConfig` (476)** is where the hooks from step 3 get their values. For example:

```ts
getSteeringMessages: async () => this.steeringQueue.drain(),
getFollowUpMessages: async () => this.followUpQueue.drain(),
```

So when you type while pi is working, the UI calls `agent.steer(message)`, the message sits in the queue, and the loop picks it up at its next poll.

**`processEvents` (575)** is how the Agent's own message list grows:

```ts
case "message_end":
    this._state.messages.push(event.message);
```

The loop works on a snapshot copy. The Agent rebuilds its real state by listening to the loop's events, like every other listener. Then it forwards each event to its subscribers.

## 2. `createAgentSession`: the assembly point

File: [sdk.ts](../pi/packages/coding-agent/src/core/sdk.ts). Read from line 403 (`new Agent`) to the end.

```ts
const agent = new Agent({
    initialState: { systemPrompt: "", model, thinkingLevel, tools: [], messages: existingSession.messages },
    convertToLlm: convertToLlmWithBlockImages,
    streamFn: async (model, context, options) => modelRuntime.streamSimple(model, context, requestOptions),
    transformContext: async (messages) => runner.emitContext(messages),
    steeringMode: ..., followUpMode: ...,
});

const session = new AgentSession({ agent, sessionManager, settingsManager, cwd, ... });
```

Connect each line to an earlier step:

| Line in `sdk.ts` | Earlier step |
|---|---|
| `messages: existingSession.messages` | step 6: resume = rebuild messages from the file |
| `convertToLlm` | step 2: custom messages become `user` messages |
| `streamFn` | step 3: the function `streamAssistantResponse` calls |
| `transformContext` | step 5: extensions may edit the context |

The lines above line 403 deal with settings, auth, model selection and cache warming. Skip them.

A complete working example is 25 lines: [../pi/packages/coding-agent/examples/sdk/01-minimal.ts](../pi/packages/coding-agent/examples/sdk/01-minimal.ts).

## 3. `AgentSession`: the coding agent's brain

Do not read [agent-session.ts](../pi/packages/coding-agent/src/core/agent-session.ts) top to bottom. Jump to these lines with `Ctrl+G`:

| Line | What | Earlier step |
|---|---|---|
| 716-717 | installs `beforeToolCall` / `afterToolCall` on the agent, forwarding to extensions | step 3 hooks |
| 967 | installs `prepareNextTurnWithContext`: compact if needed, refresh system prompt | step 6 |
| 1232 | on `message_end`, `sessionManager.appendMessage(...)` | step 6 saving |
| 1982 | `await this.agent.prompt(messages)` | start of a run |
| 2175 | `prompt(text)`: the public entry point | - |
| 2936 | `compact()`: manual compaction | step 6 |

The rest of the file handles retries, model switching, extensions, slash commands, bash-from-the-user, tree navigation and many edge cases. Real products spend most of their code there. It is not needed to understand how agents work.

## 4. Modes: who calls `session.prompt`

[main.ts](../pi/packages/coding-agent/src/main.ts) parses arguments, builds the session, then picks a mode (lines 1015-1052):

| Mode | How to start | What it does |
|---|---|---|
| interactive | `pi` | full terminal UI in `modes/interactive/` |
| print | `pi -p "question"` | run one prompt, print the final text, exit |
| JSON | `pi --mode json "question"` | print every event as one JSON line |
| RPC | `pi --mode rpc` | another program sends commands over stdin |

Read [print-mode.ts](../pi/packages/coding-agent/src/modes/print-mode.ts) lines 115-165. It is the whole front end in miniature:

```ts
session.subscribe((event) => {
    if (mode === "json") writeRawStdout(JSON.stringify(toJsonEvent(event)) + "\n");
});
await session.prompt(initialMessage);
// text mode: print the text blocks of the last assistant message
```

Subscribe to events, send a prompt, show the result. The interactive TUI does the same thing with 66 files of drawing code.

## The full call chain

![How the objects are connected](images/07-wiring.svg)


```
cli.ts            main(process.argv)
main.ts           createAgentSessionRuntime(...)  ->  runPrintMode(runtime)
print-mode.ts     session.prompt("hello")
agent-session.ts  this.agent.prompt(messages)                      line 1982
agent.ts          runPromptMessages -> runAgentLoop(...)           line 441
agent-loop.ts     runLoop                                          line 172
agent-loop.ts       streamAssistantResponse -> streamFunction      line 412
sdk.ts                modelRuntime.streamSimple(model, context)    (the streamFn)
packages/ai             HTTP request to the provider
agent-loop.ts       executeToolCalls -> tool.execute               line 835
tools/read.ts         reads the file
```

Events flow the other way: `runLoop` emits, `Agent.processEvents` updates state and forwards, `AgentSession` saves to disk and forwards, the mode displays.

## Watch it live

If you have pi running, JSON mode shows the event stream from step 2 for real:

```powershell
./pi-test.ps1 --mode json --no-session "List the files in this folder"
```

Each output line is one event. Find `agent_start`, a `tool_execution_start`, the `toolResult` message, and `agent_end`. Then match each to the line of `agent-loop.ts` that emitted it. I have not run this command on your machine.

## Exercises

1. Set breakpoints or add `console.log` at agent-loop.ts lines 251 and 835. Run a prompt that needs one tool. Count how many times each line is hit.
2. In `createLoopConfig`, find where `beforeToolCall` comes from. Follow it to `AgentSession` line 716. What does it forward to?
3. Read `01-minimal.ts`. Name the layer of each identifier it uses.
4. Without looking, write the call chain from `session.prompt` to `tool.execute`.

## Check yourself

- Why does `Agent` exist if `runLoop` already does the work?
- How does a message typed mid-run reach the model?
- Where is a finished message written to disk, and what triggers it?
- What are the three things print mode does?
