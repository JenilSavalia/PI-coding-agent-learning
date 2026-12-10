# Pi coding agent: study plan

A step-by-step path through the pi source code for someone learning how coding agents work.

- Source: `../pi` (clone of https://github.com/earendil-works/pi, commit `0859095`, 13 Nov 2026)
- Line numbers in these docs match that commit. If you `git pull`, search by function name instead.
- You only need to read about 3,000 of the repo's lines. These docs tell you which ones.

## Materials

Read [00-materials.md](00-materials.md) before step 0. It lists what you need to know first, what to install, and outside reading matched to each step.

| File | What |
|---|---|
| [00-materials.md](00-materials.md) | prerequisites, setup, reading list, schedule |
| [ts-primer.md](ts-primer.md) | how to read the TypeScript in pi |
| [glossary.md](glossary.md) | every term, defined |
| [cheatsheet.md](cheatsheet.md) | key files, functions, numbers, commands |
| [notes-template.md](notes-template.md) | copy once per step and fill in |

## The one idea to hold on to

![The core loop](images/00-core-loop.svg)


A coding agent is a loop:

```
messages = [system prompt, user message]
repeat:
    reply = call the LLM with (messages, tool definitions)
    add reply to messages
    if reply contains no tool calls: stop
    run each tool call, add each result to messages
```

Everything in pi is either this loop or something built around it. Each step below studies one part.

## How the repo is layered

| Layer | Folder | Job | Study it? |
|---|---|---|---|
| 1 | `packages/ai` | Talk to LLM providers, define message types | Types only |
| 2 | `packages/agent` | The loop | Yes, fully |
| 3 | `packages/coding-agent/src/core` | Tools, system prompt, sessions, compaction | Selected files |
| 4 | `packages/coding-agent/src/modes` | Terminal UI, print mode, RPC | One small file |
| - | `tui`, `chord`, `durable`, `mcp`, `codemode`, `evals`, `apps` | Other products and plumbing | Skip |

## The steps

Do them in order. Each step has a doc, files to read, and a check you should be able to pass before moving on.

| Step | Topic | Doc | Time |
|---|---|---|---|
| 0 | Setup | this file, below | 30 min |
| 1 | Big picture and one full request trace | [01-big-picture.md](01-big-picture.md) | 1 h |
| 2 | Messages and events (the data) | [02-messages-and-events.md](02-messages-and-events.md) | 1 h |
| 3 | The agent loop (the core) | [03-agent-loop.md](03-agent-loop.md) | 3 h |
| 4 | Tools | [04-tools.md](04-tools.md) | 2 h |
| 5 | System prompt and context | [05-system-prompt-and-context.md](05-system-prompt-and-context.md) | 1 h |
| 6 | Sessions and compaction | [06-sessions-and-compaction.md](06-sessions-and-compaction.md) | 2 h |
| 7 | Wiring: Agent, AgentSession, modes | [07-wiring-and-modes.md](07-wiring-and-modes.md) | 2 h |
| 8 | Build your own mini agent | [08-exercises.md](08-exercises.md) | 3 h+ |

Total: about 15 hours. One step per day is a comfortable pace.

## Part 2: the complete agent around the loop

Do part 1 first. Part 2 covers what a production agent needs beyond the loop: context engineering, compression, caching, memory, auth, reliability, evals, safety and extensions.

| Step | Topic | Doc | Time |
|---|---|---|---|
| 9 | Map of a complete agent | [09-around-the-loop.md](09-around-the-loop.md) | 30 min |
| 10 | Context engineering and compression | [10-context-engineering.md](10-context-engineering.md) | 2 h |
| 11 | Prompt caching | [11-caching.md](11-caching.md) | 2 h |
| 12 | Memory | [12-memory.md](12-memory.md) | 1 h |
| 13 | Auth and providers | [13-auth-and-providers.md](13-auth-and-providers.md) | 2 h |
| 14 | Reliability: retries, overflow, cancellation | [14-reliability.md](14-reliability.md) | 2 h |
| 15 | Evals and testing | [15-evals-and-testing.md](15-evals-and-testing.md) | 2 h |
| 16 | Safety and extensions | [16-safety-and-extensions.md](16-safety-and-extensions.md) | 2 h |

Sessions and compaction are in part 1, [step 6](06-sessions-and-compaction.md). Step 10 ties compaction to the other ways of shrinking context.

Part 2 total: about 14 hours.

## Step 0: setup

1. Open the `pi` folder in VS Code.
2. Learn three shortcuts. You will use them constantly:
   - `F12`: go to definition
   - `Shift+F12`: find all references
   - `Ctrl+P`: open file by name
3. Optional, to run pi from source. I have not run this on your machine; the commands come from the repo's own `AGENTS.md` and `pi-test.ps1`. You have Node v24, and pi needs 22.19 or newer.

   ```bash
   cd pi
   ```

   ```bash
   npm install --ignore-scripts
   ```

   ```powershell
   ./pi-test.ps1
   ```

   Pi needs a model provider. Inside pi, run `/login` to connect a subscription or API key.
4. Keep a notes file. After each step, write three sentences in your own words about what you learned. If you cannot, reread.

## Figures

Every step has diagrams, shown inline in its doc. To see all 24 on one page, open [images/gallery.html](images/gallery.html) in a browser. The colours mean the same thing in every figure: amber is you, purple is the model, blue is the harness, green is tools, grey is stored data, red is an error.

## Reading rules

- Follow one path. When code calls a function, open it only if it is on the path described in the doc. Otherwise guess from the name and move on.
- On first pass, skip anything about: abort signals, hooks, telemetry, retries, extensions, error branches.
- Do not open these files yet. They are large and will not teach you the core idea:
  - `packages/coding-agent/src/core/agent-session.ts` (170 KB)
  - `packages/coding-agent/src/modes/interactive/` (66 files)
  - `packages/ai/src/api/` and `packages/ai/src/providers/`
  - `package-manager.ts`, `settings-manager.ts`, `resource-loader.ts`

## Progress checklist

- [ ] Step 0: repo open in VS Code, shortcuts tried
- [ ] Step 1: can draw the four layers and the request trace from memory
- [ ] Step 2: can name the four message roles and the three content block types
- [ ] Step 3: can explain `runLoop` line by line
- [ ] Step 4: can describe what a tool is made of, and why outputs are truncated
- [ ] Step 5: can list what goes into the system prompt
- [ ] Step 6: can explain why a session is a tree and what compaction does
- [ ] Step 7: can trace `pi -p "hello"` from `cli.ts` to `runLoop`
- [ ] Step 8: built a working mini agent
- [ ] Step 9: can name the eight concerns around the loop and what breaks without each
- [ ] Step 10: can name five ways to control context size, with a pi example of each
- [ ] Step 11: can explain what breaks the prompt cache and why sessions are append-only
- [ ] Step 12: can say where each kind of memory lives and when it is loaded
- [ ] Step 13: can list the order in which pi looks for a credential
- [ ] Step 14: can say which failures the model handles and which the harness handles
- [ ] Step 15: can explain the difference between a test and an eval, and write one eval case
- [ ] Step 16: can trace a blocked tool call from an extension to the model

## Will this transfer to other agents?

Yes. Claude Code, Codex CLI, Aider, OpenCode and others all have the same parts: a loop, tool definitions with schemas, a system prompt assembled from pieces, output truncation, a saved transcript, and a way to shrink the transcript when it gets too long. Names and details differ. After pi you will recognise each part in any of them.
