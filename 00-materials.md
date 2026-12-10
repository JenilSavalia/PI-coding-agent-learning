# Materials for this study

Everything you need besides the step docs: what to know first, what to install, what to keep open, and what to read from outside.

## 1. What is in this folder

| File | Use it |
|---|---|
| [README.md](README.md) | the plan and progress checklist |
| `01` to `16` | one doc per step |
| [ts-primer.md](ts-primer.md) | how to read the TypeScript you will meet in pi |
| [glossary.md](glossary.md) | every term used in the docs, in one place |
| [cheatsheet.md](cheatsheet.md) | key files, key functions, commands, on one page |
| [notes-template.md](notes-template.md) | copy once per step and fill in |
| [images/gallery.html](images/gallery.html) | all 24 figures on one page |
| `../pi` | the source code |

## 2. Knowledge to have first

You do not need to be an expert in any of these. You need enough to read code, not write it.

| Topic | How much | Needed from | If you lack it |
|---|---|---|---|
| Programming basics: functions, loops, objects, arrays | comfortable | step 1 | learn this first, in any language |
| JavaScript syntax | can read it | step 2 | [ts-primer.md](ts-primer.md), then MDN |
| TypeScript types | recognise `interface`, `type`, `A \| B`, `?` | step 2 | [ts-primer.md](ts-primer.md) |
| `async` / `await` and promises | understand "wait for this to finish" | step 3 | [MDN: how to use promises](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Async_JS/Promises) |
| JSON | read and write by hand | step 2 | ten minutes with any JSON tutorial |
| JSON Schema | know it describes the shape of JSON | step 4 | [JSON Schema: getting started](https://json-schema.org/learn/getting-started-step-by-step) |
| HTTP APIs | request, response, status codes, headers | step 11 | any REST API introduction |
| Command line | `cd`, `ls`, running a script, environment variables | step 0 | practise in a terminal |
| Git | clone, branch, diff | step 8 | only needed for Project C |
| What an LLM is | text in, text out, measured in tokens | step 1 | section 3 below |

Not needed: machine learning theory, model training, Python, React, or any agent framework.

## 3. LLM basics in one page

If these seven facts are clear, you know enough about models for this study.

1. **A model is a function from text to text.** You send a list of messages; it returns the next message.
2. **Tokens.** Text is split into tokens, pieces of roughly three to four characters of English. Limits and prices are counted in tokens.
3. **Context window.** The maximum number of tokens in one request, input and output together. Everything the model knows about your task must fit in it.
4. **Stateless.** The model keeps nothing between requests. To continue a conversation you send the whole conversation again.
5. **Tool calling.** You describe functions to the model (name, description, parameters). It can reply with a structured request to call one. Your code runs it and sends back the result. The model never runs anything itself.
6. **Streaming.** The reply arrives piece by piece, so the user sees text appear as it is written.
7. **Not deterministic.** The same request can produce different replies.

For hands-on practice with fact 5, read one provider's tool calling guide and run its first example:

- [Claude: tool use overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)
- [OpenAI: function calling](https://platform.openai.com/docs/guides/function-calling)

## 4. Software to install

| Tool | For | Notes |
|---|---|---|
| [VS Code](https://code.visualstudio.com/) | reading the code | any editor with "go to definition" works |
| [Node.js](https://nodejs.org/en/download) 22.19 or newer | running pi and TypeScript | you already have v24 |
| Git | the clone, and Project C | already used to clone `pi` |
| A terminal | running commands | PowerShell or Git Bash |
| An LLM API key or subscription | running pi, steps 7-8 and 15 | optional for reading; required for building. Keep it out of files you share. |
| Docker | pi's documentation evals only | optional, step 15 |

VS Code setup that helps:

- Open the `pi` folder as the workspace, so navigation works across packages.
- Learn the navigation keys in [VS Code: code navigation](https://code.visualstudio.com/docs/editor/editingevolved): `F12` go to definition, `Alt+Left` go back, `Shift+F12` find references, `Ctrl+P` open file, `Ctrl+G` go to line, `Ctrl+Shift+O` list symbols in the file.
- Open the Markdown preview for these docs with `Ctrl+Shift+V`.

You do not need to install pi's dependencies to read the code. You need them only to run it (README, step 0).

## 5. What to keep open while studying

A layout that works: three panes.

1. The step doc, in preview.
2. The source file the step names.
3. [glossary.md](glossary.md) or [cheatsheet.md](cheatsheet.md).

And a notes file per step, from [notes-template.md](notes-template.md).

## 6. Pi's own documentation

The best companion to the code is the docs folder inside the clone. These are the pages that match the steps:

| Step | Pi doc |
|---|---|
| 1 | [how-pi-works.md](../pi/packages/coding-agent/docs/how-pi-works.md) |
| 2 | [message-types.md](../pi/packages/coding-agent/docs/message-types.md), [json.md](../pi/packages/coding-agent/docs/json.md) |
| 3 | [packages/agent/README.md](../pi/packages/agent/README.md) |
| 5 | [skills.md](../pi/packages/coding-agent/docs/skills.md), [prompt-templates.md](../pi/packages/coding-agent/docs/prompt-templates.md) |
| 6 | [session-format.md](../pi/packages/coding-agent/docs/session-format.md), [sessions.md](../pi/packages/coding-agent/docs/sessions.md), [compaction.md](../pi/packages/coding-agent/docs/compaction.md) |
| 7 | [sdk.md](../pi/packages/coding-agent/docs/sdk.md), [cli.md](../pi/packages/coding-agent/docs/cli.md), [rpc.md](../pi/packages/coding-agent/docs/rpc.md) |
| 13 | [providers.md](../pi/packages/coding-agent/docs/providers.md), [models.md](../pi/packages/coding-agent/docs/models.md), [custom-provider.md](../pi/packages/coding-agent/docs/custom-provider.md) |
| 15 | [packages/evals/README.md](../pi/packages/evals/README.md) |
| 16 | [security.md](../pi/packages/coding-agent/docs/security.md), [extensions.md](../pi/packages/coding-agent/docs/extensions.md), [mcp.md](../pi/packages/coding-agent/docs/mcp.md), [containerization.md](../pi/packages/coding-agent/docs/containerization.md) |

The same docs are online at [pi.dev/docs/latest](https://pi.dev/docs/latest).

Runnable examples in the clone:

- [examples/sdk/](../pi/packages/coding-agent/examples/sdk/): 14 numbered scripts, from minimal to full control. Read `01-minimal.ts`, `05-tools.ts`, `11-sessions.ts`, `12-full-control.ts`.
- [examples/extensions/](../pi/packages/coding-agent/examples/extensions/): about 80 small extensions. Start with `hello.ts`, `permission-gate.ts`, `todo.ts`.

## 7. Outside reading

Each item is matched to the step where it helps most. Read it after the step, to see the same idea from another source. I confirmed that every link opens; the descriptions are short on purpose, so read the originals for detail.

### Start here (before or during part 1)

| Reading | Why | Step |
|---|---|---|
| [How to build an agent](https://ampcode.com/how-to-build-an-agent), Thorsten Ball | Builds a working coding agent from scratch in one article. The clearest demonstration that an agent is a model, a loop and a few tools. | 1, 8 |
| [What I learned building an opinionated and minimal coding agent](https://www.mariozechner.at/posts/2025-11-30-pi-coding-agent/), Mario Zechner | Pi's author explains why pi is built the way it is. Read after step 7; you will recognise every part. Written in 2025, so some details differ from today's code. | 1-7 |
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents), Anthropic | Vocabulary for agents and simpler alternatives, and when each fits. | 1 |

### Tools and context (steps 4, 5, 10)

| Reading | Why | Step |
|---|---|---|
| [Writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents), Anthropic | How to design tool names, descriptions and results for a model to use. | 4 |
| [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic | The general theory behind step 10: context as a limited resource. | 5, 10 |
| [TypeBox](https://github.com/sinclairzx81/typebox) | The library behind `Type.Object(...)` in pi's tool schemas. Read the first screen of its README. | 4 |

### Caching and provider APIs (steps 11, 13)

| Reading | Why | Step |
|---|---|---|
| [Claude: prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) | The official rules for breakpoints, lifetimes and pricing that `anthropic-messages.ts` implements. | 11 |
| [OpenAI: prompt caching](https://platform.openai.com/docs/guides/prompt-caching) | The same idea done automatically, for contrast. | 11 |
| [OAuth: refreshing access tokens](https://www.oauth.com/oauth2-servers/access-tokens/refreshing-access-tokens/) | Background for the refresh logic in step 13. | 13 |

### Evals (step 15)

| Reading | Why | Step |
|---|---|---|
| [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents), Anthropic | Types of graders and how to build an eval suite for an agent. | 15 |
| [SWE-bench](https://www.swebench.com/) | The best-known public benchmark for coding agents: real GitHub issues, checked by running the project's tests. | 15 |

### Safety and extensions (step 16)

| Reading | Why | Step |
|---|---|---|
| [The lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/), Simon Willison | A short, clear model of when prompt injection becomes dangerous. | 16 |
| [Model Context Protocol: introduction](https://modelcontextprotocol.io/introduction) | The standard for external tools that most agents support. | 16 |

### Language references (as needed)

| Reading | Why |
|---|---|
| [TypeScript for JavaScript programmers](https://www.typescriptlang.org/docs/handbook/typescript-in-5-minutes.html) | Five-minute official overview |
| [TypeScript: everyday types](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html) | The types you will see most in pi |
| [MDN: `for await...of`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Statements/for-await...of) | How `streamAssistantResponse` consumes the stream (step 3) |
| [MDN: AbortController](https://developer.mozilla.org/en-US/docs/Web/API/AbortController) | How cancellation works (step 14) |
| [JSON Lines](https://jsonlines.org/) | The session file format (step 6) |

## 8. Other agents to read afterwards

Read a second agent only after finishing part 1. Compare how each solves the same problems.

| Agent | Language | Look at |
|---|---|---|
| [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | Python | a deliberately tiny agent built around `bash` alone; good second read |
| [Aider](https://github.com/Aider-AI/aider) | Python | diff-based edit formats and its map of the repository |
| [Codex CLI](https://github.com/openai/codex) | Rust | sandboxing and approval modes, the opposite choice to pi's |
| [OpenCode](https://github.com/sst/opencode) | TypeScript | a client-server design with a richer built-in feature set |

Use the comparison table at the end of [cheatsheet.md](cheatsheet.md) to take notes.

## 9. A suggested schedule

Four weeks at about one hour a day. Adjust freely.

| Week | Days | Work |
|---|---|---|
| 1 | 1-2 | Sections 2-4 of this file, [ts-primer.md](ts-primer.md), step 0 |
| 1 | 3-7 | Steps 1, 2, 3 (step 3 takes three days) |
| 2 | 1-5 | Steps 4, 5, 6, 7 |
| 2 | 6-7 | Step 8, Project A1-A4; read Thorsten Ball's article |
| 3 | 1-3 | Step 8, Project A5-A8; read Mario Zechner's article |
| 3 | 4-7 | Steps 9, 10, 11, 12 |
| 4 | 1-4 | Steps 13, 14, 15, 16 |
| 4 | 5-7 | Project B or C; start reading a second agent |

## 10. How to study a step

1. Read the step doc's goal and look at its figures.
2. Open the named source file. Read only the named lines.
3. Look up unknown words in [glossary.md](glossary.md) and unknown syntax in [ts-primer.md](ts-primer.md).
4. Do the exercises. Write the answers down.
5. Answer the "check yourself" questions without looking.
6. Fill in a notes file. Tick the checklist in the README.

If a step feels too hard, the usual cause is a missing prerequisite from section 2, not the step itself.
