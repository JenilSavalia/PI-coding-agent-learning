# Step 8: build it yourself

Goal: prove you understand by building. Reading gives you recognition. Building gives you understanding.

Do these in order. Each one maps to a step you studied.

## Project A: a mini agent from scratch

![Seven build steps](images/08-roadmap.svg)


Write a coding agent in one file, in any language you like, with any LLM provider that supports tool calling. Target: under 150 lines.

### A1. One request (step 2)

Send a system prompt and one user message to the model. Print the reply.

Done when: you can see the reply's content blocks and stop reason.

### A2. One tool (step 4)

Define a `read_file` tool: name, description, JSON Schema with one `path` parameter. Send it with the request. Ask "What is in notes.txt?".

Done when: the reply contains a tool call with `path: "notes.txt"`. Do not run it yet. Print it.

### A3. The loop (step 3)

```
messages = [user message]
loop:
    reply = call_model(system, messages, tools)
    messages.append(reply)
    tool_calls = tool calls in reply
    if none: break
    for each call:
        try:    output = run_tool(call.name, call.arguments)
        except: output = "Error: " + message          # errors go back to the model
        messages.append(tool_result(call.id, output))
print final text
```

Done when: "What is in notes.txt?" produces an answer that quotes the file.

### A4. More tools

Add `bash` (run a command, return stdout + stderr + exit code), `write_file` and `edit_file` (exact unique string replace: error if not found, error if found twice).

Done when: "Create fizzbuzz.py and run it" works end to end.

### A5. Truncation (step 4)

Limit every tool output to 2,000 lines or 50 KB. When you cut, append a note saying so and how to see the rest.

Done when: reading a huge file does not blow up the request, and the model asks for the next part by itself.

### A6. Save and resume (step 6)

Append each message as a JSON line to a file as soon as it is complete. On start, if the file exists, load it into `messages`.

Done when: you can quit, restart, and ask "what did we just do?".

### A7. Compaction (step 6)

Track the token usage the provider reports. When it passes a threshold you choose, ask the model to summarise the old messages, and replace them with one user message holding the summary. Keep the most recent messages. Never cut between a tool call and its result.

Done when: a long session keeps working past the point where it would otherwise fail.

### A8. Compare with pi

For each feature you built, open pi's version and list what it handles that yours does not. This list is the difference between a toy and a product.

| Yours | Pi's | 
|---|---|
| loop | `agent-loop.ts` `runLoop` |
| tool execution | `prepareToolCall`, `executePreparedToolCall` |
| edit | `edit.ts`, `edit-diff.ts` |
| truncation | `truncate.ts` |
| saving | `session-manager.ts` |
| compaction | `compaction/compaction.ts` |

## Project B: use pi's own loop

Use the `Agent` class from `packages/agent` with a tool you write. The quick-start in [../pi/packages/agent/README.md](../pi/packages/agent/README.md) shows the setup.

1. Create an `Agent` with a model and a system prompt.
2. Write one `AgentTool` (step 2 shows the shape): `name`, `label`, `description`, `parameters`, `execute`.
3. `agent.subscribe(...)` and log every event's `type`.
4. `await agent.prompt("...")` with a task that needs your tool.

Done when: your log shows the event sequence from step 2, and you can explain each line.

## Project C: change pi

Small changes inside the clone, to practise navigating real code. Work on a branch so you can throw it away.

1. **Log every LLM request.** In `streamAssistantResponse`, print how many messages are being sent. Run a task and watch the number grow each turn.
2. **Add a permission check.** In `prepareToolCall`, block any `bash` call whose command contains `rm`. Return an error result, and watch how the model reacts.
3. **Change truncation.** Set `DEFAULT_MAX_LINES` to 50. Ask pi to read a long file. Watch it page through with `offset`.
4. **Add a rule.** Add a guideline to the `write` tool's `promptGuidelines`. Confirm it appears in the system prompt.
5. **Write an extension.** Read [../pi/packages/coding-agent/docs/extensions.md](../pi/packages/coding-agent/docs/extensions.md) and add a custom tool without touching pi's source. This is the intended way to extend pi.

## What to study after pi

- **Another agent's source**, to see the same parts with different choices. Good ones to compare: Codex CLI (sandboxing and approvals), Aider (repo map, diff-based edits), OpenCode.
- **Topics pi leaves out on purpose**: sub-agents, plan mode, permission prompts, sandboxing. Pi's README says it skips these. Learn them from agents that have them.
- **Context engineering**: prompt caching, tool result clearing, memory files, retrieval.
- **Evaluation**: how to measure whether a change made the agent better. See `../pi/packages/evals`.

## Final self-test

Answer without notes. If you can, you understand how coding agents work.

1. What is sent to the model on every turn?
2. How does the model "run" a command?
3. What ends a run?
4. What happens when a tool fails?
5. Why are tool outputs truncated, and what must the truncated output say?
6. Why edit by exact string replacement instead of rewriting the file?
7. How does the agent know your project's conventions?
8. What is stored on disk, and how is a session resumed?
9. What happens when the transcript no longer fits the context window?
10. Why does the loop emit events instead of printing to the screen?
