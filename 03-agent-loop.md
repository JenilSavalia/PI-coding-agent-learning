# Step 3: the agent loop

Goal: understand every important line of the file that makes pi an agent.

File: [../pi/packages/agent/src/agent-loop.ts](../pi/packages/agent/src/agent-loop.ts) (952 lines). This is the most important file in the repo.

## Map of the file

| Lines | Function | Role | Read on first pass? |
|---|---|---|---|
| 47-160 | `agentLoop`, `runAgentLoop`, `...Continue` | Entry points: set up, then call `runLoop` | Skim `runAgentLoop` |
| 172-330 | `runLoop` | **The loop** | Yes, slowly |
| 342-384 | `declareToolChanges` | Tells the model when the tool set changes | Skip |
| 390-479 | `streamAssistantResponse` | **One LLM request** | Yes |
| 488-513 | `failToolCallsFromTruncatedMessage` | Safety for cut-off replies | Later |
| 518-533 | `executeToolCalls` | Chooses sequential or parallel | Yes |
| 540-590 | `executeToolCallsSequential` | **Runs tools one by one** | Yes |
| 592-660 | `executeToolCallsParallel` | Runs tools at the same time | Later |
| 708-779 | `prepareToolCall` | Find tool, validate args, ask permission hook | Yes |
| 824-860 | `executePreparedToolCall` | Calls `tool.execute` | Yes |
| 862-913 | `finalizeExecutedToolCall` | After-hook can edit the result | Skim |
| 933-947 | `createToolResultMessage` | Wraps output as a `toolResult` message | Yes |

## Part 1: entry (`runAgentLoop`, line 111)

```ts
const currentContext = { ...context, messages: [...context.messages, ...initialMessages] };
await emit({ type: "agent_start" });
await emit({ type: "turn_start" });
...
await runLoop(currentContext, newMessages, config, signal, emit, streamFn);
return newMessages;
```

Three inputs matter:

- `context`: the messages so far and the tools (`AgentContext`).
- `config`: the model plus optional callbacks (`AgentLoopConfig`).
- `emit`: a function the loop calls to announce events.

It adds the new user message to the context, then hands over to `runLoop`.

## Part 2: `runLoop` (line 172)

![Flowchart of runLoop](images/03-loop-flowchart.svg)


Strip away the optional callbacks and it is this:

```ts
while (true) {                                            // outer loop
    let hasMoreToolCalls = true;
    while (hasMoreToolCalls || pendingMessages.length > 0) {   // inner loop: one pass = one turn
        // add any queued user messages to the context
        const message = await streamAssistantResponse(...);     // ask the model
        if (message.stopReason === "error" || "aborted") return;

        const toolCalls = message.content.filter(c => c.type === "toolCall");
        hasMoreToolCalls = false;
        if (toolCalls.length > 0) {
            const batch = await executeToolCalls(...);          // run the tools
            hasMoreToolCalls = !batch.terminate;
            // push each tool result into the context
        }
        pendingMessages = await config.getSteeringMessages();   // did the user type meanwhile?
    }
    const followUps = await config.getFollowUpMessages();       // anything queued for "when done"?
    if (followUps.length > 0) { pendingMessages = followUps; continue; }
    break;
}
await emit({ type: "agent_end", messages: newMessages });
```

Match this against the real code:

| Real line | What it does |
|---|---|
| 188 | outer `while (true)` |
| 192 | inner `while`: continue while there are tool calls or queued messages |
| 220-226 | add queued messages to the context |
| 251 | **call the model** |
| 254-265 | stop on error or abort |
| 268 | pick out tool calls from the reply |
| 276-279 | **run tools** (or fail them all if the reply was cut off by the token limit) |
| 283-286 | append tool results to the context |
| 304 | poll for steering messages |
| 311-317 | poll for follow-up messages |
| 326 | `break`: nothing left to do |

### Why two loops?

A user can type while the agent works. Pi has two queues for that:

- **Steering** message: "inject this as soon as the current turn's tools finish." Checked inside the inner loop (line 304).
- **Follow-up** message: "handle this after the agent is completely done." Checked only when the inner loop exits (line 311).

Without queued messages, the outer loop runs once and the inner loop is the simple loop from the README.

### The exit condition

Line 271 sets `hasMoreToolCalls = false`. It becomes true again only if the reply had tool calls. So: **a reply with no tool calls ends the run.** That is the whole stopping rule.

### The hooks, briefly

`runLoop` calls four optional callbacks on `config`. Ignore them on first pass, but know what they are for, because layer 3 uses them:

| Hook | Called | Used by pi for |
|---|---|---|
| `prepareNextTurn` (195) | between turns | compaction when context is nearly full |
| `prepareRequest` (228) | before every request | swapping model or context |
| `finishTurn` (295) | after a turn's tools finish | forcing the run to end or continue |
| `getSteeringMessages` / `getFollowUpMessages` | see above | the user's queued input |

This is a common design: keep the loop generic, let the application customise it through callbacks.

## Part 3: `streamAssistantResponse` (line 390)

One LLM request. Four steps:

```ts
messages = await config.transformContext(messages);        // 399  optional: edit history
const llmMessages = await config.convertToLlm(messages);   // 404  AgentMessage[] -> Message[]
const response = await streamFunction(model, llmContext, options);   // 412  the HTTP request
for await (const event of response) { ... }                // 424  consume the stream
```

Inside the `for await`:

- `start`: push an empty partial message into the context, emit `message_start`.
- `text_delta`, `toolcall_delta`, and so on: replace the partial with the newer partial, emit `message_update`. This is what makes text appear word by word in the UI.
- `done` / `error`: replace the partial with the final message, emit `message_end`, return it.

Note line 412: the loop does not know which provider it is talking to. `streamFunction` is passed in from outside. Layer 1 hides Anthropic vs OpenAI vs Google behind that one function.

## Part 4: running tools

![What happens to one tool call](images/03-tool-pipeline.svg)


`executeToolCalls` (518) picks sequential or parallel. Read the sequential one (540). For each tool call:

```
emit tool_execution_start
prepareToolCall          -> find tool, validate args, beforeToolCall hook
executePreparedToolCall  -> tool.execute(id, args, signal, onUpdate)
finalizeExecutedToolCall -> afterToolCall hook
emit tool_execution_end
createToolResultMessage  -> { role: "toolResult", ... }
```

### `prepareToolCall` (708)

1. Look up the tool by name (725). Not found? Return an error result: `Tool xyz not found`.
2. Validate the arguments against the tool's schema (736). Invalid? Return an error result.
3. Call `beforeToolCall` if set (737). If it returns `{ block: true }`, return an error result. **This is where a permission system plugs in.**

### `executePreparedToolCall` (824)

```ts
try {
    const result = await prepared.tool.execute(id, args, signal, onUpdate);
    return { result, isError: result.isError === true };
} catch (error) {
    return { result: createErrorToolResult(error.message), isError: true };
}
```

### The most important lesson in this file

Look at what happens on every failure: unknown tool, bad arguments, blocked call, exception inside the tool. In each case the loop does **not** crash. It turns the failure into a `toolResult` message with `isError: true` and gives it to the model.

Errors are information for the model. If `edit` fails because the text was not found, the model reads the error, rereads the file and tries again. This is how agents recover from their own mistakes, and every serious agent works this way.

### Parallel execution (592), for later

When the model asks for several tools at once, pi prepares them one by one (so permission checks happen in order), then runs them together with `Promise.all`. Results are added to the transcript in the model's original order. A tool can opt out with `executionMode: "sequential"`.

## Exercises

1. Put a finger on line 251 and line 279. Say aloud what happens between them.
2. Find the three places an error result is created in `prepareToolCall`.
3. The model replies with `stopReason: "length"` and one tool call. Follow the code. Does the tool run? Why not? (Lines 276-278 and 488.)
4. In `runLoop`, what makes the inner loop run a second time when the model made no tool calls?
5. Write the simplified loop from memory in any language, as pseudocode.

## Check yourself

- What ends a run?
- Where does the loop convert `AgentMessage[]` into messages the model understands?
- What does the model see when a tool throws an exception?
- What is the difference between a steering message and a follow-up message?
