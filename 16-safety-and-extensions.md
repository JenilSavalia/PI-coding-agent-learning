# Step 16: safety and extensions

Goal: understand what limits an agent's actions, and how an agent is extended without changing its core.

These belong together in pi, because pi's answer to most safety features is "write an extension".

## Part A: safety

### The threat

An agent runs commands and edits files with your permissions. Two things can make it do something harmful:

1. **The model is wrong.** It misreads the task and deletes the wrong directory.
2. **Prompt injection.** Text the agent reads contains instructions: a web page, a code comment, a file in a cloned repo, command output. The model cannot reliably tell "content to analyse" from "instructions to follow".

### Pi's position

Read the first screen of [docs/security.md](../pi/packages/coding-agent/docs/security.md). It is unusually direct:

- Pi does not ask for approval before every tool call.
- Tools run with the operating-system permissions of the pi process.
- Watching the transcript, project trust and reviewing changes "do not create a security boundary".
- Real safety comes from limiting what the process can reach: run it in a container, a VM or a sandbox, and give it only the files and credentials the task needs.

### The four layers of defence, in any agent

| Layer | What it does | In pi |
|---|---|---|
| **Isolation** | limits what any action can reach | you provide it: container, VM, separate user ([containerization.md](../pi/packages/coding-agent/docs/containerization.md)) |
| **Permissions** | asks or blocks before a risky tool call | not built in; add with a `tool_call` handler |
| **Trust** | controls what code and config load at startup | built in: project trust |
| **Review and recovery** | lets you see and undo | diffs in the UI, git, the session file |

Other agents make different choices on the second row. Some ask before every write or command by default; some run commands in a built-in sandbox. Pi chose a small core and leaves it to you.

### Project trust

The risk it addresses: you clone a repository and start the agent in it. If the repo contains agent configuration that runs code, such as an extension, that code would execute before you typed anything.

So pi asks first. It needs a trust decision when the folder contains `.pi/settings.json`, `.pi/mcp.json`, or `.pi/extensions`, `.pi/skills`, `.pi/prompts`, `.pi/themes` and similar. Decisions are saved in `~/.pi/agent/trust.json`. Code: [project-trust.ts](../pi/packages/coding-agent/src/core/project-trust.ts), [trust-manager.ts](../pi/packages/coding-agent/src/core/trust-manager.ts).

One exception matters: `AGENTS.md` and `CLAUDE.md` load regardless of trust. They are text, not code, but they still steer the model. The docs say to treat instructions in a folder as untrusted input.

### A permission gate in 20 lines

[examples/extensions/permission-gate.ts](../pi/packages/coding-agent/examples/extensions/permission-gate.ts):

```ts
pi.on("tool_call", async (event, ctx) => {
    if (event.toolName !== "bash") return undefined;
    const command = event.input.command as string;
    if (dangerousPatterns.some((p) => p.test(command))) {
        const choice = await ctx.ui.select(`Dangerous command:\n\n  ${command}\n\nAllow?`, ["Yes", "No"]);
        if (choice !== "Yes") return { block: true, reason: "Blocked by user" };
    }
});
```

Trace it back to step 3: the handler's `{ block: true, reason }` becomes the return value of `beforeToolCall`, `prepareToolCall` turns that into an error result, and the model reads "Blocked by user" and adjusts.

Its limits are worth noticing. A pattern list for dangerous commands is easy to get around (`rm -rf` can be written many ways). This is why the security doc says a permission prompt is not a boundary. It catches mistakes, not attacks.

Related examples: `protected-paths.ts`, `confirm-destructive.ts`, `dirty-repo-guard.ts`, `git-checkpoint.ts`.

## Part B: extensions

### The idea

Pi's README says it "skips features like sub-agents and plan mode". Those exist as extensions you can install or write. The core stays small; behaviour is added from outside.

An extension is a TypeScript module that exports a function. Pi calls it with an API object:

```ts
export default function (pi: ExtensionAPI) {
    pi.registerTool({ ... });            // a new tool for the model
    pi.registerCommand("name", { ... }); // a /slash command for the user
    pi.on("tool_call", handler);         // react to an event
}
```

Reference: [docs/extensions.md](../pi/packages/coding-agent/docs/extensions.md). It is long; read the first sections and then use it as a lookup.

### Where handlers attach

![Where extensions hook into a run](images/16-extension-hooks.svg)

Each row is a point you already know from an earlier step:

| Event | Loop mechanism behind it | Step |
|---|---|---|
| `input` | before `session.prompt` builds the user message | 7 |
| `before_agent_start` | system prompt assembly | 5 |
| `context` | `transformContext` | 3, 5 |
| `before_provider_request` | `onPayload` on the stream function | 13 |
| `tool_call` | `beforeToolCall` ([agent-session.ts:721](../pi/packages/coding-agent/src/core/agent-session.ts)) | 3 |
| `tool_result` | `afterToolCall` (line 747) | 3 |
| `session_before_compact` | compaction | 6 |

There are dozens of event types in total, defined in [core/extensions/types.ts](../pi/packages/coding-agent/src/core/extensions/types.ts).

This is the payoff of the design from step 3: because the loop exposes hooks, features can be added without touching it.

### Features built as extensions

Browse [examples/extensions/](../pi/packages/coding-agent/examples/extensions/). Each is a feature other agents build into their core:

| Example | Feature |
|---|---|
| `plan-mode/` | a read-only planning mode before making changes |
| `subagent/` | delegating work to a second agent with its own context |
| `todo.ts` | a task list the model maintains |
| `custom-compaction.ts` | your own summariser |
| `permission-gate.ts`, `protected-paths.ts` | permissions |
| `ssh.ts` | running the tools on a remote machine |
| `custom-provider-anthropic/` | adding an LLM provider |
| `handoff.ts` | passing work to a fresh session |

Reading `subagent/` and `plan-mode/` is the fastest way to learn how those two features work in any agent.

### Three other extension points

| Mechanism | What it adds | Code needed |
|---|---|---|
| **Skills** | instructions loaded on demand (steps 5, 10, 12) | none: a Markdown file |
| **Prompt templates** | reusable prompts as `/commands` | none: a Markdown file |
| **MCP servers** | tools served by an external process over a standard protocol ([docs/mcp.md](../pi/packages/coding-agent/docs/mcp.md)) | none: a config entry |

MCP (Model Context Protocol) is the cross-agent standard for tools: one server works with any agent that speaks the protocol. Its cost is context: each tool's schema takes tokens, which is where `tool_search` from step 10 helps.

### Extensions and safety meet

Extensions run inside the pi process with its full permissions. An extension is code you are trusting completely. That is why project-local extensions are behind project trust, and why you should read an extension before installing it.

## Exercises

1. Read `permission-gate.ts` in full. Write a command that deletes files and is not caught by its patterns. What does that tell you about pattern-based permission checks?
2. Follow `tool_call` from the extension to the loop: extension handler → `_beforeToolCall` (agent-session.ts:721) → `agent.beforeToolCall` → `prepareToolCall` (agent-loop.ts:737). What does the model see when a call is blocked?
3. Read `plan-mode/index.ts`. Which events and API calls does it use to stop the model from editing files?
4. Read `subagent/README.md`. How does the sub-agent's context differ from the parent's, and what comes back to the parent?
5. Write a `tool_call` handler that blocks `write` and `edit` outside the current directory.
6. List what an attacker could do with a malicious `AGENTS.md` in a repository, given that it loads without a trust prompt. Then say which of the four defence layers would limit the damage.

## Check yourself

- What are the two ways an agent ends up doing something harmful?
- Name the four layers of defence. Which does pi build in?
- What does project trust protect against, and what does it not?
- How does a blocked tool call reach the model?
- Name three features that pi leaves to extensions.
