# Step 5: system prompt and context

Goal: know exactly what the model is sent on each request, and where each piece comes from.

"Context" means everything in one request: system prompt + tool definitions + message history. Building it well is called context engineering, and it is most of what separates a good agent from a poor one.

## Files

- [../pi/packages/coding-agent/src/core/system-prompt.ts](../pi/packages/coding-agent/src/core/system-prompt.ts) (228 lines): read all of it.
- [../pi/packages/coding-agent/src/core/skills.ts](../pi/packages/coding-agent/src/core/skills.ts): only `formatSkillsForPrompt` (line 358).
- [../pi/packages/coding-agent/src/core/messages.ts](../pi/packages/coding-agent/src/core/messages.ts): `convertToLlm` (line 148), already seen in step 2.

## The system prompt is built from sections

![System prompt sections and their sources](images/05-system-prompt.svg)


`buildSystemPromptSections` ([system-prompt.ts:128](../pi/packages/coding-agent/src/core/system-prompt.ts)) returns named sections in this order:

| Section | Content | Source |
|---|---|---|
| `preamble` | "You are a coding assistant running inside pi, a coding agent harness. Help users inspect files, run commands, and modify code." | hard-coded (156), or your custom prompt |
| `tools` | one line per tool: `- read: Read file contents` | each tool's `promptSnippet` |
| `rules` | bullet list of guidelines | each tool's `promptGuidelines` + two fixed rules |
| `docs` | where pi's own documentation is on disk | hard-coded (162) |
| `addendum` | extra text from user settings | `appendSystemPrompt` |
| `project_context` | contents of project instruction files | `AGENTS.md` / `CLAUDE.md` found on disk |
| `skills` | name, description and file path of each skill | skill files found on disk |
| `cwd` | the working directory | runtime |

Every section except `preamble` is wrapped in an XML-style tag of the same name (line 189):

```
You are a coding assistant running inside pi, ...

<tools>
- read: Read file contents
- bash: Execute bash commands (ls, grep, find, etc.)
- edit: ...
- write: Create or overwrite files

Additional tools may be available.
</tools>

<rules>
- Use read to examine files instead of cat or sed.
- Use write only for new files or complete rewrites.
- Be concise in your responses
- Show file paths clearly when working with files
</rules>

<project_context>
Project-specific instructions and guidelines:

<project_instructions path="/repo/AGENTS.md">
...
</project_instructions>
</project_context>

<cwd>
C:/Jenil/learning/AI Agents/pi
</cwd>
```

## Things to notice

**1. It is short.** Pi's base prompt is a few hundred words. Some agents ship prompts of many thousands of words. Pi's bet is that modern models already know how to code, and need only the tools and the project's rules.

**2. Tools write their own part of the prompt.** Remember `writeToolSystemPromptContribution` from step 4. `buildRules` (line 88) loops over the selected tools and collects their guidelines. Turn a tool off and its rules disappear. The prompt always matches the actual tool set.

**3. Rules depend on which tools exist.** Lines 102-116: if there is `bash` but no `grep`/`find`/`ls` tools, add the rule "Use bash for file operations like ls, rg, find".

**4. Project instructions.** Pi looks for `AGENTS.md` or `CLAUDE.md` (see `resource-loader.ts:213`) and pastes them into `project_context`. This is how you teach an agent your project's conventions without changing its code. Open `../pi/AGENTS.md` to see a real one: that is the file pi's own developers use.

**5. Skills use progressive disclosure.** `formatSkillsForPrompt` puts only each skill's name, description and file location in the prompt. The full instructions stay on disk. If a task matches, the model uses `read` to load the file. This keeps the prompt small while making a lot of knowledge available. The same idea appears in Claude Code skills.

## Two places tool information appears

Do not confuse them:

1. **Tool definitions**: name, description, JSON Schema. Sent to the provider's API in a dedicated field. This is what lets the model emit structured tool calls.
2. **The `<tools>` section of the system prompt**: one-line human summaries. Extra guidance in plain text.

In pi, tool definitions travel on system messages too (`toolsAdded` / `toolsRemoved` on `SystemMessage`, ai/src/types.ts:569), and layer 1 moves them into the right API field for each provider. That is an unusual pi design. For learning purposes, think of it as "system prompt + tool list".

## The full request, assembled

![From transcript to request](images/05-context-pipeline.svg)


Before each LLM call (`streamAssistantResponse`, step 3):

```
AgentMessage[]  (the transcript held by the Agent)
      |
      |  transformContext()     extensions may edit or prune
      v
AgentMessage[]
      |
      |  convertToLlm()         custom roles -> user messages, or dropped
      v
Message[]       system, user, assistant, toolResult only
      |
      |  normalizeContext()     layer 1 prepares it for the provider
      v
HTTP request to the provider
```

## Why the order of things matters: prompt caching

Providers can cache the beginning of a request if it is identical to the previous request. A cached prefix is cheaper and faster. An agent sends the same growing transcript on every turn, so caching matters a lot.

Consequence: agents avoid changing anything early in the context. That is why pi appends new system messages for changes (a section patch, `diffSystemPromptSections` at line 216) instead of rewriting the first one, and why the history is append-only between compactions.

## Exercises

1. By hand, write out the `<rules>` section for a session with only `read` and `bash` enabled. Use `buildRules` and each tool's `promptGuidelines`.
2. Open `../pi/AGENTS.md`. Which section of the system prompt would it land in?
3. If you run pi from source, ask it: "Print your system prompt sections' names." Compare with the table above.
4. Why would putting the current time in the `preamble` hurt prompt caching?

## Check yourself

- Name five sections of pi's system prompt.
- Where do the lines in `<rules>` come from?
- What does the model know about a skill before it reads the skill's file?
- What three transformations happen between the transcript and the HTTP request?
