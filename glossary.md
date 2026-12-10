# Glossary

Terms used in the study docs, in plain words. The step in brackets is where each is explained.

## Core ideas

| Term | Meaning |
|---|---|
| **LLM / model** | A program that takes text and produces the next piece of text. It has no memory between requests. |
| **Token** | The unit models count text in; roughly three to four characters of English. Limits and prices are in tokens. |
| **Agent** | A model, plus tools, plus a loop that keeps calling the model until the task is done. [1] |
| **Harness** | All the code around the model: the loop, tools, prompt building, storage. Pi is a harness. [1] |
| **Agent loop** | Call the model; if it asks for tools, run them and call again; stop when it asks for none. [3] |
| **Turn** | One model reply plus the tool results it asked for. [1] |
| **Run** | All the turns triggered by one user message. [1] |
| **Context** | Everything sent in one request: system prompt, tool definitions, message history. [5] |
| **Context window** | The maximum number of tokens a model accepts in one request. [6, 10] |
| **Transcript** | The ordered list of messages so far. The agent's working memory. [2] |

## Messages

| Term | Meaning |
|---|---|
| **Message** | One item in the transcript. Has a `role`. [2] |
| **Role** | Who wrote a message: `system`, `user`, `assistant` or `toolResult`. [2] |
| **System prompt** | Instructions at the start of the context that set the model's behaviour. [5] |
| **Content block** | One part of an assistant message: `text`, `thinking` or `toolCall`. [2] |
| **Thinking** | The model's reasoning, emitted as a separate block when enabled. [2] |
| **Stop reason** | Why the model stopped: `stop`, `toolUse`, `length`, `error`, `aborted`. [2] |
| **Streaming** | Receiving the reply in small pieces as it is generated. [2, 3] |
| **Delta** | One small piece of a streamed reply. [2] |
| **AgentMessage** | Pi's wider message type: the four roles plus custom ones the model never sees directly. [2] |
| **convertToLlm** | The function that turns `AgentMessage[]` into messages a model understands. [2] |

## Tools

| Term | Meaning |
|---|---|
| **Tool** | A function the model may ask the harness to run. [4] |
| **Tool definition** | What the model is told about a tool: name, description, parameter schema. [4] |
| **Tool call** | The model's request to run a tool, with arguments. [2] |
| **Tool result** | The harness's reply, containing the tool's output. [2] |
| **JSON Schema** | A standard way to describe the shape of JSON data. Used for tool parameters. [4] |
| **TypeBox** | The library pi uses to write JSON Schemas in TypeScript (`Type.Object(...)`). [4] |
| **Truncation** | Cutting a tool's output to a size limit and saying so. [4, 10] |
| **Sequential / parallel execution** | Running a reply's tool calls one by one, or at the same time. [3] |
| **MCP** | Model Context Protocol. A standard that lets an external server offer tools to any agent. [16] |

## The loop's vocabulary

| Term | Meaning |
|---|---|
| **Event** | A notification from the loop about what just happened. For the UI and storage, not the model. [2] |
| **Hook / callback** | A function you hand to the loop, which it calls at a set point. [3] |
| **Steering message** | User input queued mid-run, delivered after the current turn's tools finish. [3] |
| **Follow-up message** | User input queued mid-run, delivered when the agent would otherwise stop. [3] |
| **Abort / AbortSignal** | Cancelling a run. The signal is passed to everything that needs to stop. [14] |
| **Mode** | How pi is driven: interactive, print, JSON or RPC. [7] |
| **TUI** | Terminal user interface. [7] |
| **RPC** | Remote procedure call. Here: another program controlling pi through stdin and stdout. [7] |
| **SDK** | Software development kit. Here: using pi as a library from your own code. [7] |

## Context management

| Term | Meaning |
|---|---|
| **Context engineering** | Deciding what goes into each request. [10] |
| **Progressive disclosure** | Showing the model a short pointer first, and the full content only when needed. [5, 10] |
| **Skill** | A Markdown file of instructions for a kind of task, loaded on demand. [5] |
| **Prompt template** | A reusable prompt invoked as a `/command`. [5] |
| **Context file** | `AGENTS.md` or `CLAUDE.md`: project instructions loaded into the system prompt. [5, 12] |
| **Compaction** | Replacing old history with an LLM-written summary. [6] |
| **Cut point** | Where compaction splits "old, to summarise" from "recent, to keep". [6] |
| **Context edit** | A session entry that hides or replaces an earlier entry for the model. [10] |
| **Context overflow** | A request too large for the model's window. [14] |
| **Tool search / deferred tool** | Keeping a tool undeclared until the model searches for it. [10] |

## Storage

| Term | Meaning |
|---|---|
| **Session** | One saved conversation. [6] |
| **JSONL** | A file with one JSON object per line. [6] |
| **Entry** | One line of a session file: a message, a model change, a compaction, and so on. [6] |
| **Append-only** | New data is added at the end; old data is never rewritten. [6] |
| **Branch** | A path through the session tree. Created by continuing from an earlier entry. [6] |
| **Active branch** | The branch ending at the current entry. Only it is sent to the model. [6] |
| **Memory** | Anything written to storage and loaded into a later context. [12] |

## Cost and caching

| Term | Meaning |
|---|---|
| **Usage** | Token counts reported with each reply: input, output, cache read, cache write. [11] |
| **Prompt caching** | The provider reusing its processing of a request prefix it has seen recently. [11] |
| **Prefix** | The beginning of a request, from the first byte to some point. [11] |
| **Cache breakpoint** | A marker in the request up to which content may be cached. [11] |
| **Cache hit / miss** | The prefix was reused / was not. [11] |
| **TTL** | Time to live: how long a cache entry lasts without being used. [11] |
| **Cache warming** | Re-sending a request cheaply just to keep its cache entry alive. [11] |

## Providers and auth

| Term | Meaning |
|---|---|
| **Provider** | A company or gateway serving models: Anthropic, OpenAI, and others. [13] |
| **API (in pi)** | A wire protocol, such as Anthropic Messages. Several providers can share one. [13] |
| **API key** | A long-lived secret string that identifies who pays. [13] |
| **OAuth** | Signing in through a browser to get tokens, instead of copying a key. [13] |
| **Access token** | A short-lived credential sent with requests. [13] |
| **Refresh token** | A longer-lived credential used to get a new access token. [13] |
| **Token rotation** | Each refresh returns a new refresh token and cancels the old one. [13] |
| **Ambient credentials** | Credentials found in the environment: variables, cloud config files. [13] |
| **File lock** | A way for several processes to take turns writing one file. [13] |

## Reliability

| Term | Meaning |
|---|---|
| **Transient error** | A failure that may succeed if tried again: overload, rate limit. [14] |
| **Rate limit** | A provider refusing requests because too many were sent. [14] |
| **Retry** | Sending the same request again after a failure. [14] |
| **Exponential backoff** | Doubling the wait between retries. [14] |
| **Jitter** | Small random variation added to a wait, so many clients do not retry at once. [14] |

## Evaluation

| Term | Meaning |
|---|---|
| **Test** | A deterministic check, here with a scripted fake model. [15] |
| **Faux provider** | Pi's fake model, which returns scripted replies. [15] |
| **Eval** | A check that runs the real agent with a real model on a task. [15] |
| **Case** | One task in an eval: a prompt, starting state, and a check. [15] |
| **Judge / grader** | The code or model that decides whether a run passed. [15] |
| **Pass rate** | The share of repeated runs that passed. [15] |
| **Lift** | How much the pass rate changed between two versions. [15] |
| **Regression** | Something that used to work and now does not. [15] |

## Safety and extension

| Term | Meaning |
|---|---|
| **Prompt injection** | Text the agent reads that contains instructions the model then follows. [16] |
| **Sandbox** | A restricted environment that limits what a process can reach. [16] |
| **Permission prompt** | Asking the user before a risky tool call. [16] |
| **Project trust** | Pi's check before loading code and config from a folder. [16] |
| **Extension** | A TypeScript module that adds tools, commands or event handlers to pi. [16] |
| **Sub-agent** | A second agent started by the first, with its own context, for a delegated task. [16] |
| **Plan mode** | A mode where the agent may read and plan but not change anything. [16] |
