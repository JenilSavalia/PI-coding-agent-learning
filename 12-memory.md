# Step 12: memory

Goal: understand what "memory" means for an agent, and where pi keeps each kind.

![Where an agent's memory lives](images/12-memory-layers.svg)

## The starting fact

The model has no memory. Each request is independent. It knows only what is in that request's context (step 1).

So "agent memory" always means the same two-part trick:

1. **Write** something to storage outside the model.
2. **Load** it back into the context at the right time.

Every memory feature in every agent is a choice about what to write, where, and when to load it.

## The kinds of memory, by lifetime

### 1. Working memory: the context window

The transcript of the current run. Lives in RAM as `Agent.state.messages` (step 7). Lost when the process exits, unless saved.

### 2. Session memory: the session file

The full transcript on disk as JSONL (step 6). This lets you close the terminal and resume tomorrow. It is a recording, loaded in full for that one session. A different session does not see it.

### 3. Compressed memory: the compaction summary

When the session outgrows the window, old history becomes a summary (step 6). The agent now "remembers" the early part of the session only as that summary. Pi's summary also lists which files were read and modified, so the agent knows where to look again.

### 4. Project memory: instruction files

Facts that should hold in every session in this repository: build commands, conventions, things to avoid. Pi reads them from `AGENTS.md` or `CLAUDE.md`.

[resource-loader.ts:260](../pi/packages/coding-agent/src/core/resource-loader.ts) `loadProjectContextFiles` does this:

1. Load the global file from the agent directory (`~/.pi/agent/AGENTS.md`).
2. Walk from the current directory up to the filesystem root, collecting one file per directory.
3. Order them outermost first, so the closest file comes last.

`loadContextFileFromDir` (line 212) tries these names in order and takes the first that exists: `AGENTS.override.md`, `AGENTS.md`, `AGENTS.MD`, `CLAUDE.md`, `CLAUDE.MD`.

All of them are pasted into the `<project_context>` section of the system prompt (step 5), on every request.

This is the simplest long-term memory, and the most widely used across agents. You write it by hand, or ask the agent to update it.

### 5. User memory: the global file

The same mechanism one level up. `~/.pi/agent/AGENTS.md` applies to every project: your preferences, your tools, how you like answers.

### 6. Procedural memory: skills

How to do a kind of task: "how we cut a release", "how to write a migration". Stored as `SKILL.md` files. Only the name and description are in the prompt; the body is loaded when needed (step 5, step 10).

Pi's own repo has examples. Look in [../pi/.pi/skills/](../pi/.pi/skills/).

## What pi does not have

Pi's core ships no automatic long-term memory: nothing that decides on its own to save a fact from this session for future ones. That is a deliberate choice in line with its "minimal core" design. If you want it, you add it as an extension or simply tell the agent to edit `AGENTS.md`.

Other agents add this layer. The common designs are:

| Design | Write | Load | Trade-off |
|---|---|---|---|
| Instruction file | human or agent edits one file | whole file, every request | simple and transparent; grows, costs tokens every turn |
| Memory directory | agent writes one small file per fact, plus an index | index always; a file when relevant | scales better; the agent must choose well what to open |
| Memory tool | model calls `remember(...)` / `recall(...)` | on tool call | flexible; relies on the model remembering to recall |
| Retrieval (embeddings) | everything is indexed | top matches for the current message | automatic; can surface irrelevant or stale items |

All four are "write to storage, load into context". They differ in who decides and when.

## Design questions for any memory

Use these to evaluate a memory feature in any agent:

1. **What is worth saving?** Durable facts and preferences, yes. Task progress and one-off details, no.
2. **Who writes?** The user, the model during a task, or a separate pass afterwards.
3. **When is it loaded?** Always (costs tokens every turn) or on demand (may be missed).
4. **How does it get corrected?** Wrong or outdated memories are worse than none, because the model trusts them.
5. **Can the user see and edit it?** Plain files score well here.
6. **Is it safe?** Memory is text that enters future prompts. Content written from an untrusted source can carry instructions into later sessions.

## Memory and caching

Instruction files sit in the system prompt, at the very start of the request. Changing one mid-session invalidates the cache for everything (step 11). So agents load memory at session start and treat it as fixed for that session.

## Exercises

1. Create a small `AGENTS.md` in a test folder with one rule, for example "Always answer in bullet points". If you run pi there, confirm the rule is followed. Then move the file one directory up and confirm it still applies.
2. Read `loadProjectContextFiles`. If both `~/.pi/agent/AGENTS.md` and `./AGENTS.md` say opposite things, which appears later in the prompt?
3. Design a memory feature for the mini agent from step 8: one tool `remember(fact)` that appends to a file, and loading that file into the system prompt at start. What goes wrong after 500 facts?
4. Read [../pi/AGENTS.md](../pi/AGENTS.md). Sort its contents into "would be needed in every session" and "needed only for some tasks". The second group could be skills.

## Check yourself

- Why does an agent need storage outside the model to remember anything?
- Name the six kinds of memory on this page and where pi keeps each.
- In what order does pi load instruction files?
- What is the difference between a session file and long-term memory?
