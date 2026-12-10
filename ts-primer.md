# TypeScript reading primer

Enough TypeScript to read pi's source. Every example is real code from the clone, or a shortened version of it. You do not need to be able to write any of this.

TypeScript is JavaScript plus type annotations. The annotations describe the shape of data. They are removed before the code runs, so when a line confuses you, try reading it with the types deleted.

## 1. Variables and functions

```ts
const stream = createAgentStream();     // const: never reassigned
let hasMoreToolCalls = true;            // let: can be reassigned
```

```ts
function shouldCompact(contextTokens: number, contextWindow: number, settings: CompactionSettings): boolean {
    return contextTokens > contextWindow - settings.reserveTokens;
}
```

Read it as: a function taking two numbers and a `CompactionSettings`, returning a `boolean`. `name: Type` is always "this thing has this type".

Arrow functions are the same thing, written shorter:

```ts
const toolCalls = message.content.filter((c) => c.type === "toolCall");
//                                        ^ a function taking c, returning true or false
```

## 2. Objects and interfaces

An `interface` describes what fields an object has.

```ts
export interface AgentContext {
    messages: AgentMessage[];       // an array of AgentMessage
    tools?: AgentTool<any>[];       // ? means the field may be missing
}
```

`export` means other files can import it. `[]` after a type means "array of".

Creating an object that fits:

```ts
const currentContext: AgentContext = {
    ...context,                                        // copy all fields of context
    messages: [...context.messages, ...initialMessages],   // new array: old items, then new items
};
```

`...` is the **spread** operator: "put everything from this here". You will see it constantly.

## 3. Union types: "one of these"

```ts
export type StopReason = "pending" | "stop" | "length" | "toolUse" | "error" | "aborted" | "deferred";
```

A `StopReason` is exactly one of those strings. `|` means "or".

Unions of objects are how pi models "different kinds of the same thing":

```ts
export type Message = SystemMessage | UserMessage | AssistantMessage | ToolResultMessage;
```

Each member has a field that says which kind it is (`role`). Code then branches on it:

```ts
switch (m.role) {
    case "bashExecution": ...
    case "custom": ...
    case "user":
    case "assistant":
        return m;
}
```

Inside each `case`, TypeScript knows which member `m` is. This pattern is called a **tagged union**. `AgentEvent` (tag: `type`), `Message` (tag: `role`) and `SessionEntry` (tag: `type`) all use it. When you see a `switch` on `.type` or `.role`, find the union's definition and you will know every case.

## 4. Optional values

Three small operators handle "might be missing":

```ts
config.getSteeringMessages?.()          // ?.  call it only if it exists; otherwise the result is undefined
(await config.getSteeringMessages?.()) || []    // ||  use the right side if the left is empty/false
nextTurnSnapshot.context ?? currentContext      // ??  use the right side only if the left is null/undefined
```

So this line from `runLoop`:

```ts
let pendingMessages = (await config.getSteeringMessages?.()) || [];
```

reads: "if a `getSteeringMessages` callback was given, call it and wait; if not, or if it returned nothing, use an empty list".

## 5. async and await

Anything slow (a network request, reading a file, running a command) is **asynchronous**. Such a function returns a `Promise`: a value that will arrive later.

```ts
async function streamAssistantResponse(...): Promise<AssistantMessage> {
    const llmMessages = await config.convertToLlm(messages);
    ...
}
```

- `async` marks a function that can wait.
- `await` pauses this function until the promise finishes, then gives you the value.
- `Promise<AssistantMessage>` means "an `AssistantMessage`, later".

Read `await x()` as "do x and wait for the result". For a first reading you can ignore `async` and `await` and read the code top to bottom.

Running several things at once:

```ts
const orderedFinalizedCalls = await Promise.all(finalizedCalls.map((entry) => entry()));
```

"Start all of them, wait until all have finished." This is how parallel tool execution works.

## 6. Streams: `for await`

The model's reply arrives in pieces. This loop handles one piece at a time, waiting for each:

```ts
for await (const event of response) {
    switch (event.type) {
        case "text_delta": ...
        case "done": ...
    }
}
```

## 7. Functions as values (callbacks)

Functions can be passed around like data. Pi's loop is customised this way.

```ts
export interface AgentLoopConfig {
    convertToLlm: (messages: AgentMessage[]) => Message[] | Promise<Message[]>;
    getSteeringMessages?: () => Promise<AgentMessage[]>;
}
```

`(messages: AgentMessage[]) => Message[]` is a type: "a function that takes messages and returns messages". The field holds a function, which the loop calls later. A function passed in to be called later is a **callback**, also called a **hook**.

## 8. Generics: the angle brackets

```ts
EventStream<AgentEvent, AgentMessage[]>
Promise<AssistantMessage>
AgentTool<TParameters, TDetails>
```

`<...>` fills in a type parameter. `Promise<AssistantMessage>` is "a promise of an AssistantMessage". `AgentTool<any>` is "a tool, I don't care about its parameter type".

For reading purposes: look at the name before the brackets, and treat the brackets as detail.

## 9. Classes

```ts
export class Agent {
    private steeringQueue: PendingMessageQueue;       // a field; private = only used inside the class

    steer(message: AgentMessage): void {              // a method
        this.steeringQueue.enqueue(message);          // this = the current object
    }

    get state(): AgentState { ... }                   // a getter: read as agent.state, no ()
}
```

Created with `new Agent({...})`. In pi, names starting with `_` (`_prepareRetry`, `_state`) are internal by convention.

## 10. Imports and exports

```ts
import { type AssistantMessage, EventStream } from "@earendil-works/pi-ai";
import { getDefaultStreamFn } from "./stream-fn.ts";
```

- A path starting with `./` or `../` is a file in the same package.
- `@earendil-works/pi-ai` is another package in this repo: `packages/ai`. Likewise `pi-agent-core` is `packages/agent`.
- `import type` or `type X` brings in a type only.

To find where something comes from, press `F12` on it.

## 11. Error handling

```ts
try {
    const result = await prepared.tool.execute(...);
    return { result, isError: result.isError === true };
} catch (error) {
    return { result: createErrorToolResult(error instanceof Error ? error.message : String(error)), isError: true };
}
```

- `try { } catch (error) { }`: if anything inside `try` fails, run `catch` instead.
- `a ? b : c` is a compact if-else: "if a then b, otherwise c".
- `throw new Error("...")` raises a failure.

## 12. Template strings

```ts
`Tool ${toolCall.name} not found`
```

Backticks make a string; `${...}` inserts a value.

## 13. Array methods you will see

| Code | Meaning |
|---|---|
| `xs.map((x) => f(x))` | new array with `f` applied to each item |
| `xs.filter((x) => test(x))` | new array with only the items that pass |
| `xs.find((x) => test(x))` | the first item that passes, or `undefined` |
| `xs.some((x) => test(x))` | true if any item passes |
| `xs.every((x) => test(x))` | true if all items pass |
| `xs.push(x)` | add to the end |
| `xs.slice()` | a copy |
| `xs.flatMap(...)` | `map`, then merge the resulting arrays into one |

## 14. A few forms that look strange

| Code | Meaning |
|---|---|
| `Record<string, string>` | an object used as a dictionary: string keys, string values |
| `Partial<X>` | `X` with every field optional |
| `Pick<X, "a" \| "b">` | `X` with only fields `a` and `b` |
| `Omit<X, "a">` | `X` without field `a` |
| `x as Y` | "treat x as type Y"; a claim by the programmer, no conversion happens |
| `x!` | "I promise x is not null" |
| `satisfies X` | check that the value fits `X` |
| `void fn()` | call `fn` and deliberately ignore its promise |
| `readonly` | cannot be reassigned |
| `/** ... */` | a doc comment; in pi these are worth reading |

## 15. Reading practice

Read this function from `agent-loop.ts` using the sections above. Then check yourself against the notes below it.

```ts
function shouldTerminateToolBatch(finalizedCalls: FinalizedToolCallOutcome[]): boolean {
    return finalizedCalls.length > 0 && finalizedCalls.every((finalized) => finalized.result.terminate === true);
}
```

- Takes an array of outcomes, returns true or false (section 1).
- True only if the array is not empty **and** every outcome has `result.terminate === true` (section 13).
- So: the loop stops early only when all tools in the batch asked to stop.

And this, from `prepareToolCall`:

```ts
const tool = tools.find((t) => t.name === toolCall.name);
if (!tool) {
    return { kind: "immediate", result: createErrorToolResult(`Tool ${toolCall.name} not found`), isError: true };
}
```

- Look for the tool whose name matches (section 13).
- If none was found, return an object tagged `kind: "immediate"` (section 3) carrying an error result built with a template string (section 12).

If both made sense, you are ready for step 3.
