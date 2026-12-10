# Step 4: tools

Goal: understand what a tool is, and the engineering that makes tools reliable for a model to use.

Folder: [../pi/packages/coding-agent/src/core/tools/](../pi/packages/coding-agent/src/core/tools/)

## What a tool is made of

![What a tool is made of](images/04-tool-anatomy.svg)


Five things:

| Part | For whom | Example (`write`) |
|---|---|---|
| `name` | model | `"write"` |
| `description` | model | "Write content to a file. Creates the file if it doesn't exist..." |
| `parameters` (JSON Schema) | model, and the validator | `{ path: string, content: string }` |
| `execute(id, params, signal, onUpdate)` | harness | does the work, returns `{ content, details }` |
| `label`, renderers | UI | how to draw the call in the terminal |

The model only sees the first three. Writing a good `description` and good parameter descriptions is prompt engineering: it is how the model learns when and how to use the tool.

## Reading order

| # | File | Lines | Why |
|---|---|---|---|
| 1 | [write.ts](../pi/packages/coding-agent/src/core/tools/write.ts) | 96 | Smallest complete tool. Read every line. |
| 2 | [index.ts](../pi/packages/coding-agent/src/core/tools/index.ts) | 224 | The tool list. Read from line 96. |
| 3 | [read.ts](../pi/packages/coding-agent/src/core/tools/read.ts) | 363 | Schema (14-18), description (239), then `execute`. |
| 4 | [truncate.ts](../pi/packages/coding-agent/src/core/tools/truncate.ts) | 302 | `truncateHead` and `truncateTail`. |
| 5 | [bash.ts](../pi/packages/coding-agent/src/core/tools/bash.ts) | 476 | Schema (39-42), then `createShellToolDefinition` (271). |
| 6 | [edit.ts](../pi/packages/coding-agent/src/core/tools/edit.ts) | 221 | Schema (18-38), description (146), `execute`. |
| 7 | [edit-diff.ts](../pi/packages/coding-agent/src/core/tools/edit-diff.ts) | 745 | Only `fuzzyFindText` (250) and `applyEditsToNormalizedContent` (343). |

Skip `renderers/` (terminal drawing), `grep.ts`, `find.ts`, `ls.ts` (same pattern as `read`), and `powershell.ts`.

## Walkthrough: `write.ts`

```ts
const writeSchema = Type.Object({                       // line 10: the parameter schema
    path: Type.String({ description: "Path to the file to write (relative or absolute)" }),
    content: Type.String({ description: "Content to write to the file" }),
});
```

`Type.Object` comes from TypeBox, a library that builds a JSON Schema and a TypeScript type from one definition. The schema goes to the model. The same schema validates what the model sends back (in `prepareToolCall`, step 3).

```ts
async execute(_toolCallId, { path, content }, signal) {          // line 58
    const absolutePath = resolveToCwd(path, ctx?.cwd || cwd);
    return withFileMutationQueue(absolutePath, async () => {
        await ops.mkdir(dir);
        await ops.writeFile(absolutePath, content);
        return {
            content: [{ type: "text", text: `Successfully wrote to ${path}` }],
            details: undefined,
        };
    });
}
```

Things to notice:

- **The return value is text for the model.** `content` becomes the `toolResult` message. Keep it short: the model needs "it worked", not the file echoed back.
- **`withFileMutationQueue`**: tools can run in parallel (step 3). Two edits to the same file at once would corrupt it, so file-changing tools queue up per file.
- **`ops`**: file operations are passed in, not hard-coded. Swap them and the same tool writes over SSH.
- **`writeToolSystemPromptContribution`** (line 15): each tool contributes a one-line snippet and guidelines to the system prompt. You will see where they go in step 5.

## The default tool set

[index.ts:164](../pi/packages/coding-agent/src/core/tools/index.ts): `createCodingToolDefinitions` returns four tools.

| Tool | Does |
|---|---|
| `read` | read a file, with `offset` and `limit` |
| `bash` | run a shell command |
| `edit` | replace exact text in a file |
| `write` | create or overwrite a file |

Four tools are enough for a coding agent. `bash` covers search, listing, tests, git and everything else. `grep`, `find` and `ls` exist as optional dedicated tools.

## Lesson 1: truncation

![Head and tail truncation](images/04-truncation.svg)


A model has a limited context window. One `cat` of a large log would fill it. So every tool that returns variable-size output limits it.

[truncate.ts:11](../pi/packages/coding-agent/src/core/tools/truncate.ts):

```ts
export const DEFAULT_MAX_LINES = 2000;
export const DEFAULT_MAX_BYTES = 50 * 1024; // 50KB
```

- `read` keeps the **head** of the file (`truncateHead`) and tells the model to continue with `offset`. The description says so: "Use offset/limit for large files."
- `bash` keeps the **tail** of the output (`truncateTail`), because errors and results are usually at the end. The full output is saved to a temp file and the path is given to the model.

The key detail: when output is cut, the tool **says so in the result** and tells the model how to get the rest. A silent cut would make the model believe it saw everything.

## Lesson 2: editing files

![How edit matches text](images/04-edit-matching.svg)


Why not let the model rewrite the whole file? It is slow, costs many tokens, and the model may drop lines by accident. So agents use a targeted edit.

Pi's `edit` takes a path and a list of `{ oldText, newText }` pairs ([edit.ts:18-38](../pi/packages/coding-agent/src/core/tools/edit.ts)). The rule from its description: every `oldText` must match a **unique** region of the file.

- Not found: error. The model must reread the file.
- Found more than once: error. The model must add more surrounding text.

See `getNotFoundError` and `getDuplicateError` in `edit-diff.ts` (296, 307). The error messages are written for the model to act on.

`fuzzyFindText` (250) first tries an exact match, then a normalised match (whitespace and similar differences), because models often get small whitespace details wrong.

This "exact unique string replacement" design is the same idea used by Claude Code's edit tool. Other agents use diffs or patches instead. It is one of the main design choices that differ between agents.

## Lesson 3: `bash` is the universal tool

`bash.ts` spawns a shell, streams output through `onUpdate` (so the UI shows progress), supports a timeout and abort, and reports the exit code. A non-zero exit code is returned to the model as an error result, not thrown at the user.

Note what is absent: pi has no sandbox or permission prompt by default. From `how-pi-works.md`: tools run with the operating-system permissions of the pi process. Other agents put approval prompts or sandboxes here. In pi you add that through the `beforeToolCall` hook from step 3.

## From ToolDefinition to AgentTool

The coding agent defines tools as `ToolDefinition` (model fields + `execute` + prompt snippets + renderers). The loop wants the smaller `AgentTool`. [tool-definition-wrapper.ts:28](../pi/packages/coding-agent/src/core/tools/tool-definition-wrapper.ts) `wrapToolDefinition` copies the fields across. That is why each tool file exports two functions: `createXToolDefinition` and `createXTool`.

## Exercises

1. Read `write.ts` fully. List every field of the object returned by `createWriteToolDefinition` and say who uses it (model, loop, or UI).
2. In `read.ts`, find where the "file was truncated, continue with offset" note is built.
3. On paper, design a `count_lines` tool: name, description, schema, what `execute` returns on success and on a missing file.
4. Why does `bash` keep the tail and `read` keep the head?

## Check yourself

- Which parts of a tool does the model see?
- What happens if the model calls `edit` with `oldText` that appears twice?
- What are the two truncation limits?
- Where would you add a "confirm before running `rm`" check?
