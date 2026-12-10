# Step 2: messages and events

Goal: know the data shapes before reading the code that moves them around.

There are two kinds of data. **Messages** are the conversation; they are stored and sent to the model. **Events** are notifications about what is happening right now; they are for the UI and are not sent to the model.

## Files

- [../pi/packages/ai/src/types.ts](../pi/packages/ai/src/types.ts): read lines 430-465 (content blocks), 569-667 (messages), 779-784 (`Tool`), 831-848 (stream events). Skip the rest.
- [../pi/packages/agent/src/types.ts](../pi/packages/agent/src/types.ts): read lines 374 (`AgentMessage`), 424-446 (`AgentToolResult`), 478-511 (`AgentTool`), 514-551 (`AgentContext`, `AgentEvent`).

## Messages: four roles

![The transcript: roles and content blocks](images/02-message-anatomy.svg)


`Message = SystemMessage | UserMessage | AssistantMessage | ToolResultMessage` (ai/src/types.ts:667)

| Role | Written by | Contains |
|---|---|---|
| `system` | the harness | instructions, plus which tools exist |
| `user` | the human | text and images |
| `assistant` | the model | a list of content blocks |
| `toolResult` | the harness | output of one tool call |

## Assistant content blocks

An assistant message's `content` is an array. Each item is one of three blocks:

| Block | Meaning |
|---|---|
| `{ type: "text", text }` | what the model says to the user |
| `{ type: "thinking", thinking }` | the model's reasoning, if enabled |
| `{ type: "toolCall", id, name, arguments }` | a request to run a tool |

Example of one assistant message:

```json
{
  "role": "assistant",
  "content": [
    { "type": "text", "text": "I'll read the file first." },
    { "type": "toolCall", "id": "call_1", "name": "read", "arguments": { "path": "utils.py" } }
  ],
  "stopReason": "toolUse"
}
```

And the reply the harness adds:

```json
{
  "role": "toolResult",
  "toolCallId": "call_1",
  "toolName": "read",
  "content": [{ "type": "text", "text": "def add(a, b): ..." }],
  "isError": false
}
```

`toolCallId` links the result to the call. One assistant message can hold several tool calls; each gets its own `toolResult`.

## stopReason

Why the model stopped writing (ai/src/types.ts:497). The loop branches on this.

| Value | Meaning | What the loop does |
|---|---|---|
| `stop` | model finished | end the run (unless messages are queued) |
| `toolUse` | model wants tools run | run them, go again |
| `length` | hit the output token limit | fail any tool calls, since their arguments may be cut off |
| `error`, `aborted` | request failed or user cancelled | end the run |

## AgentMessage: messages the model cannot see

`AgentMessage = Message | custom app messages` (agent/src/types.ts:374)

The coding agent adds its own message types, for example `bashExecution` (when you run `!ls` yourself) and `compactionSummary`. These live in the transcript, but the model only understands the four roles. So before every request, a function called `convertToLlm` turns them into `user` messages or drops them.

See [../pi/packages/coding-agent/src/core/messages.ts:148](../pi/packages/coding-agent/src/core/messages.ts). It is one `switch` statement. Read it.

## Tool: what the model is told

`Tool` (ai/src/types.ts:779) is three fields:

```ts
{ name: "read", description: "Read the contents of a file...", parameters: <JSON Schema> }
```

That is all the model sees about a tool. `AgentTool` (agent/src/types.ts:478) adds what the harness needs: a `label` for the UI and an `execute` function.

## Events: what the UI hears

![Events during one run](images/02-event-timeline.svg)


`AgentEvent` (agent/src/types.ts:528). For the trace in step 1, the event sequence is:

```
agent_start
  turn_start
    message_start / message_end        (user message)
    message_start                      (assistant begins streaming)
    message_update  x many             (each chunk of text or tool-call JSON)
    message_end                        (assistant message complete)
    tool_execution_start               (read)
    tool_execution_end
    message_start / message_end        (toolResult)
  turn_end
  turn_start
    ... turn 2 ...
  turn_end
  ...
agent_end
```

Why events exist: the loop knows nothing about terminals or files. It only announces what happened. The TUI subscribes to draw, the session manager subscribes to save. This separation is why the same loop powers interactive mode, print mode, RPC and the SDK.

## Streaming

The model's reply arrives in small pieces. Layer 1 turns each provider's wire format into one common event list (`AssistantMessageEvent`, ai/src/types.ts:831): `start`, `text_delta`, `toolcall_delta`, ..., `done`. Each event carries `partial`, the message so far. The loop forwards these as `message_update`.

## Check yourself

- What are the four roles? Which two does the harness write?
- A model reply has two `toolCall` blocks. How many `toolResult` messages follow?
- Why does `convertToLlm` exist?
- Is `tool_execution_start` a message or an event? Does the model ever see it?
