"""Generate the SVG figures for the pi study docs. Usage: python make_figures.py <output-dir>"""
import os
import sys
from html import escape

OUT = sys.argv[1]
INK, MUTED, LINE, RED = "#1f2937", "#6b7280", "#475569", "#dc2626"
KIND = {
    "user": ("#fef3c7", "#d97706"),
    "model": ("#ede9fe", "#7c3aed"),
    "harness": ("#dbeafe", "#2563eb"),
    "tool": ("#dcfce7", "#16a34a"),
    "store": ("#f1f5f9", "#64748b"),
    "error": ("#fee2e2", "#dc2626"),
    "plain": ("#ffffff", "#94a3b8"),
}
SANS = "Segoe UI, Helvetica, Arial, sans-serif"
MONO = "Consolas, Menlo, monospace"


class Fig:
    def __init__(self, name, w, h, title):
        self.name, self.w, self.h, self.e, self.colors = name, w, h, [], set()
        self.text(24, 30, title, size=17, anchor="start", bold=True)

    def rect(self, x, y, w, h, kind="plain", rx=8, dash=False, sw=1.5):
        fill, stroke = KIND[kind]
        d = ' stroke-dasharray="5 4"' if dash else ""
        self.e.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
        )

    def text(self, x, y, t, size=13, anchor="middle", bold=False, fill=INK, mono=False, halo=False):
        style = "paint-order:stroke;stroke:#ffffff;stroke-width:4px;" if halo else ""
        self.e.append(
            f'<text x="{x}" y="{y}" font-family="{MONO if mono else SANS}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{700 if bold else 400}" fill="{fill}" style="{style}">{escape(t)}</text>'
        )

    def box(self, x, y, w, h, lines, kind="plain", size=13, mono_sub=False, rx=8):
        """Rectangle with centred lines: the first bold, the rest smaller and muted."""
        self.rect(x, y, w, h, kind, rx=rx)
        sub = size - 2
        total = size + (len(lines) - 1) * (sub + 5)
        cy = y + (h - total) / 2 + size - 2
        for i, line in enumerate(lines):
            if i == 0:
                self.text(x + w / 2, cy, line, size=size, bold=True)
            else:
                self.text(x + w / 2, cy + i * (sub + 5), line, size=sub, fill=MUTED, mono=mono_sub)

    def diamond(self, cx, cy, w, h, lines, kind="plain", size=12.5):
        fill, stroke = KIND[kind]
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        self.e.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        y0 = cy - (len(lines) - 1) * (size + 3) / 2 + size / 3
        for i, line in enumerate(lines):
            self.text(cx, y0 + i * (size + 3), line, size=size, bold=(i == 0 and len(lines) == 1))

    def line(self, pts, color=LINE, dash=False, arrow=True, sw=1.6):
        self.colors.add(color)
        d = ' stroke-dasharray="6 4"' if dash else ""
        m = f' marker-end="url(#a{color[1:]})"' if arrow else ""
        p = " ".join(f"{x},{y}" for x, y in pts)
        self.e.append(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{sw}"{d}{m}/>')

    def legend(self, x, y, items):
        for kind, label in items:
            self.rect(x, y - 11, 14, 14, kind, rx=3)
            self.text(x + 20, y, label, size=12, anchor="start", fill=MUTED)
            x += 34 + len(label) * 6.6

    def save(self):
        markers = "".join(
            f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
            for c in sorted(self.colors)
        )
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">'
            f"<defs>{markers}</defs>"
            f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>' + "".join(self.e) + "</svg>"
        )
        with open(os.path.join(OUT, self.name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)


def core_loop():
    f = Fig("00-core-loop", 900, 400, "The core idea: an agent is a loop")
    f.box(30, 180, 140, 60, ["Your message"], "user")
    f.box(220, 180, 160, 60, ["Message list", "the agent's whole memory"], "store")
    f.box(440, 180, 170, 60, ["Call the model", "messages + tool definitions"], "model")
    f.diamond(745, 210, 190, 90, ["Reply has", "tool calls?"], "harness")
    f.box(440, 70, 170, 56, ["Run the tools", "read, bash, edit, write"], "tool")
    f.box(665, 320, 160, 50, ["Done", "show the answer"], "user")
    f.line([(170, 210), (220, 210)])
    f.line([(380, 210), (440, 210)])
    f.line([(610, 210), (650, 210)])
    f.line([(745, 165), (745, 98), (610, 98)])
    f.text(760, 135, "yes", size=12, anchor="start", fill=MUTED)
    f.line([(440, 98), (300, 98), (300, 180)])
    f.text(370, 88, "append tool results", size=12, fill=MUTED)
    f.line([(745, 255), (745, 320)])
    f.text(760, 292, "no", size=12, anchor="start", fill=MUTED)
    f.text(300, 262, "sent in full on every turn", size=12, fill=MUTED)
    f.text(525, 262, "the reply is appended too", size=12, fill=MUTED)
    f.legend(30, 375, [("user", "you"), ("model", "model"), ("harness", "harness"), ("tool", "tools"), ("store", "stored data")])
    f.save()


def layers():
    f = Fig("01-layers", 900, 490, "Pi in four layers")
    bands = [
        ("user", "4  Modes", "interactive TUI · print · JSON · RPC · SDK", "packages/coding-agent/src/modes/"),
        ("harness", "3  AgentSession", "tools · system prompt · sessions · compaction", "packages/coding-agent/src/core/"),
        ("harness", "2  Agent + agent loop", "call the model, run tools, repeat", "packages/agent/src/agent-loop.ts"),
        ("model", "1  pi-ai", "one LLM request, streamed back as events", "packages/ai/src/"),
    ]
    for i, (kind, name, desc, path) in enumerate(bands):
        y = 70 + i * 85
        f.rect(150, y, 600, 70, kind)
        f.text(172, y + 28, name, size=15, anchor="start", bold=True)
        f.text(172, y + 52, desc, size=12.5, anchor="start", fill=MUTED)
        f.text(730, y + 40, path, size=11.5, anchor="end", mono=True, fill=MUTED)
    f.box(150, 420, 600, 44, ["Anthropic · OpenAI · Google · other providers"], "store")
    f.line([(450, 395), (450, 420)])
    f.text(100, 58, "calls", size=13, bold=True)
    f.line([(100, 70), (100, 395)])
    f.text(800, 58, "events", size=13, bold=True)
    f.line([(800, 395), (800, 70)])
    f.text(100, 420, "go down", size=12, fill=MUTED)
    f.text(800, 420, "come back up", size=12, fill=MUTED)
    f.save()


def request_trace():
    f = Fig("01-request-trace", 900, 620, "One request: three turns, three LLM calls")
    you, pi, model = 110, 450, 790
    y = lambda r: 135 + 46 * (r - 1)
    for first, last, label in [(2, 4, "Turn 1"), (5, 7, "Turn 2"), (8, 9, "Turn 3")]:
        f.e.append(f'<rect x="16" y="{y(first) - 30}" width="868" height="{y(last) - y(first) + 50}" rx="6" fill="#f8fafc" stroke="#e2e8f0"/>')
        f.text(26, y(first) - 12, label, size=12, anchor="start", bold=True, fill=MUTED)
    for x in (you, pi, model):
        f.line([(x, 90), (x, 585)], color="#cbd5e1", arrow=False, dash=True)
    f.box(you - 65, 50, 130, 40, ["You"], "user")
    f.box(pi - 85, 50, 170, 40, ["pi (the harness)"], "harness")
    f.box(model - 65, 50, 130, 40, ["Model"], "model")

    def msg(r, a, b, label, dash=False):
        f.line([(a, y(r)), (b, y(r))], dash=dash)
        f.text((a + b) / 2, y(r) - 7, label, size=12, halo=True)

    def tool(r, label):
        f.box(pi - 130, y(r) - 17, 260, 32, [label], "tool", size=12)

    msg(1, you, pi, "Add a hello function to utils.py")
    msg(2, pi, model, "request 1: system prompt + user message + tool definitions")
    msg(3, model, pi, 'reply: text + toolCall read({ path: "utils.py" })', dash=True)
    tool(4, "pi runs read → file contents")
    msg(5, pi, model, "request 2: everything so far + file contents")
    msg(6, model, pi, "reply: toolCall edit({ path, edits })", dash=True)
    tool(7, "pi runs edit → confirmation")
    msg(8, pi, model, "request 3: everything so far + edit result")
    msg(9, model, pi, 'reply: text only, "Added hello() to utils.py."', dash=True)
    msg(10, pi, you, "final answer (no tool calls, so the run ends)", dash=True)
    f.save()


def message_anatomy():
    f = Fig("02-message-anatomy", 900, 590, "The transcript: four roles, three block types")
    f.text(690, 56, "Written by", size=13, anchor="start", bold=True)

    def card(y, h, kind, role, detail, who):
        f.rect(40, y, 540, h, kind)
        f.text(56, y + 28, role, size=13.5, anchor="start", bold=True, mono=True)
        f.text(170, y + 28, detail, size=12.5, anchor="start")
        f.rect(690, y + h / 2 - 7, 14, 14, kind, rx=3)
        f.text(712, y + h / 2 + 5, who, size=12.5, anchor="start")

    def block(y, h, name, lines):
        f.rect(60, y, 500, h, "plain", rx=5)
        f.text(74, y + 22, name, size=12, anchor="start", bold=True, mono=True)
        for i, line in enumerate(lines):
            f.text(160, y + 22 + i * 18, line, size=12, anchor="start", mono=True)

    card(66, 46, "harness", "system", "instructions + which tools exist", "the harness")
    card(124, 46, "user", "user", '"Add a hello function to utils.py"', "you")
    card(182, 156, "model", "assistant", "stopReason: toolUse", "the model")
    block(222, 40, "text", ['"I\'ll read the file first."'])
    block(270, 56, "toolCall", ["id: call_1   name: read", 'arguments: { path: "utils.py" }'])
    card(350, 76, "tool", "toolResult", "toolCallId: call_1   isError: false", "the harness (tool output)")
    f.text(170, 406, 'content: "def add(a, b): ..."', size=12, anchor="start", mono=True)
    card(438, 92, "model", "assistant", "stopReason: stop", "the model")
    block(476, 40, "text", ['"Added hello() to utils.py."'])
    f.line([(560, 298), (606, 298), (606, 388), (580, 388)], color=RED)
    f.text(614, 338, "same id", size=12, anchor="start", fill=RED, bold=True)
    f.text(40, 562, "An assistant message holds a list of blocks: text, thinking, toolCall.", size=12.5, anchor="start", fill=MUTED)
    f.save()


def event_timeline():
    f = Fig("02-event-timeline", 900, 400, "Events during one run (time flows left to right)")
    rows = [("agent_*", 70), ("turn_*", 122), ("message_*", 174), ("tool_execution_*", 226)]
    for name, y in rows:
        f.text(20, y + 25, name, size=11.5, anchor="start", mono=True, fill=MUTED)

    def bar(x1, x2, y, kind, lines):
        f.box(x1, y, x2 - x1, 40, lines, kind, size=12)

    bar(150, 870, 70, "store", ["agent_start  …  agent_end"])
    bar(160, 610, 122, "harness", ["turn 1: turn_start … turn_end"])
    bar(625, 860, 122, "harness", ["turn 2"])
    bar(168, 238, 174, "user", ["user"])
    bar(246, 420, 174, "model", ["assistant", "message_update × many"])
    bar(522, 602, 174, "tool", ["toolResult"])
    bar(633, 852, 174, "model", ["assistant", "message_update × many"])
    bar(428, 514, 226, "tool", ["read"])
    f.line([(150, 290), (870, 290)])
    f.text(510, 308, "time", size=12, fill=MUTED)
    f.text(150, 338, "Who listens:", size=12.5, anchor="start", bold=True)
    f.box(150, 348, 225, 40, ["The UI", "redraws on every event"], "user", size=12)
    f.box(397, 348, 225, 40, ["Agent", "adds message to state on message_end"], "harness", size=12)
    f.box(644, 348, 226, 40, ["AgentSession", "saves to disk on message_end"], "store", size=12)
    f.save()


def loop_flowchart():
    f = Fig("03-loop-flowchart", 900, 860, "runLoop, step by step (agent-loop.ts, line numbers in grey)")
    cx = 400
    f.box(280, 55, 240, 44, ["runLoop starts"], "store", rx=22)
    f.box(240, 125, 320, 48, ["Add queued messages to the context", "lines 220–226"], "harness")
    f.box(240, 205, 320, 48, ["Ask the model: streamAssistantResponse", "line 251"], "model")
    f.diamond(cx, 305, 300, 76, ["error or aborted?", "line 254"], "plain")
    f.box(650, 281, 200, 48, ["emit agent_end, return"], "error")
    f.diamond(cx, 410, 300, 76, ["tool calls in the reply?", "line 268"], "plain")
    f.box(650, 386, 210, 48, ["Run tools, append results", "lines 276–286"], "tool")
    f.box(240, 490, 320, 48, ["Poll the steering queue", "line 304"], "harness")
    f.diamond(cx, 615, 300, 80, ["tools ran, or messages queued?", "line 192"], "plain")
    f.diamond(cx, 725, 300, 76, ["follow-up messages queued?", "line 311"], "plain")
    f.box(280, 795, 240, 44, ["emit agent_end", "line 329"], "store", rx=22)
    for a, b in [(99, 125), (173, 205), (253, 267), (343, 372), (448, 490), (538, 575), (655, 687), (763, 795)]:
        f.line([(cx, a), (cx, b)])
    for yy in (357, 468, 671, 779):
        f.text(cx + 10, yy, "no", size=12, anchor="start", fill=MUTED, halo=True)
    f.line([(550, 305), (650, 305)])
    f.text(600, 297, "yes", size=12, fill=MUTED)
    f.line([(550, 410), (650, 410)])
    f.text(600, 402, "yes", size=12, fill=MUTED)
    f.line([(755, 434), (755, 514), (560, 514)])
    f.line([(250, 615), (130, 615), (130, 161), (240, 161)], color="#2563eb")
    f.text(138, 380, "yes:", size=12, anchor="start", fill="#2563eb", bold=True)
    f.text(138, 397, "next turn", size=12, anchor="start", fill="#2563eb", bold=True)
    f.text(138, 414, "(inner loop)", size=11.5, anchor="start", fill="#2563eb")
    f.line([(250, 725), (40, 725), (40, 137), (240, 137)], color="#d97706")
    f.text(48, 470, "yes:", size=12, anchor="start", fill="#d97706", bold=True)
    f.text(48, 487, "run again", size=12, anchor="start", fill="#d97706", bold=True)
    f.text(48, 504, "(outer loop)", size=11.5, anchor="start", fill="#d97706")
    f.save()


def tool_pipeline():
    f = Fig("03-tool-pipeline", 900, 380, "What happens to one tool call (prepareToolCall → execute → finalize)")
    steps = [
        ("model", ["toolCall", "from the model"]),
        ("harness", ["Find tool", "by name"]),
        ("harness", ["Validate", "arguments"]),
        ("harness", ["beforeToolCall", "permission hook"]),
        ("tool", ["tool.execute()", "does the work"]),
        ("harness", ["afterToolCall", "hook may edit"]),
        ("tool", ["toolResult", "message"]),
    ]
    xs = [11 + i * 128 for i in range(7)]
    for x, (kind, lines) in zip(xs, steps):
        f.box(x, 90, 110, 64, lines, kind, size=12.5)
    for a, b in zip(xs, xs[1:]):
        f.line([(a + 110, 122), (b, 122)])
    f.rect(xs[1], 245, xs[4] + 110 - xs[1], 50, "error")
    f.text((xs[1] + xs[4] + 110) / 2, 266, "error result: isError = true", size=13, bold=True)
    f.text((xs[1] + xs[4] + 110) / 2, 284, "the loop does not crash", size=11.5, fill=MUTED)
    for x, why in zip(xs[1:5], ["not found", "invalid", "blocked", "threw"]):
        f.line([(x + 55, 154), (x + 55, 245)], color=RED, dash=True)
        f.text(x + 63, 204, why, size=12, anchor="start", fill=RED)
    f.line([(xs[4] + 110, 270), (xs[6] + 55, 270), (xs[6] + 55, 154)], color=RED)
    f.text(24, 345, "Either way the model receives a toolResult and decides what to do next.", size=13, anchor="start", fill=MUTED)
    f.save()


def tool_anatomy():
    f = Fig("04-tool-anatomy", 900, 400, "What a tool is made of, and who uses each part")
    cols = [("Model", 622, "model"), ("Loop", 707, "harness"), ("UI", 792, "user")]
    f.text(40, 68, "Field", size=12.5, anchor="start", bold=True)
    f.text(220, 68, "Example from the write tool", size=12.5, anchor="start", bold=True)
    for name, x, _ in cols:
        f.text(x + 32, 68, name, size=12.5, bold=True)
    rows = [
        ("name", '"write"', (1, 1, 0)),
        ("description", '"Write content to a file. Creates the file if…"', (1, 0, 0)),
        ("parameters", "{ path: string, content: string }  (JSON Schema)", (1, 1, 0)),
        ("execute()", "writes the file, returns { content, details }", (0, 1, 0)),
        ("label, renderers", "how the call is drawn in the terminal", (0, 0, 1)),
    ]
    for i, (field, example, uses) in enumerate(rows):
        y = 80 + i * 54
        f.rect(30, y, 840, 46, "store" if i % 2 == 0 else "plain", rx=6, sw=1)
        f.text(44, y + 28, field, size=13, anchor="start", bold=True, mono=True)
        f.text(220, y + 28, example, size=12.5, anchor="start")
        for (name, x, kind), used in zip(cols, uses):
            if used:
                f.rect(x, y + 10, 64, 26, kind, rx=13)
                f.text(x + 32, y + 28, "uses", size=11.5)
            else:
                f.rect(x, y + 10, 64, 26, "plain", rx=13, dash=True, sw=1)
    f.text(30, 378, "The model only ever sees name, description and parameters.", size=13, anchor="start", fill=MUTED)
    f.save()


def truncation():
    f = Fig("04-truncation", 900, 440, "Output limits: 2,000 lines or 50 KB, whichever comes first")

    def panel(x, title, kept_top, lines):
        f.text(x, 76, title, size=14, anchor="start", bold=True)
        top, kept, total = 96, 90, 260
        f.rect(x, top, 120, total, "store", rx=6)
        ky = top if kept_top else top + total - kept
        f.rect(x, ky, 120, kept, "tool", rx=6)
        f.text(x + 60, ky + 50, "kept", size=13, bold=True)
        f.text(x + 60, (top + kept + 95) if kept_top else top + 90, "cut", size=13, fill=MUTED)
        for i, (line, mono) in enumerate(lines):
            f.text(x + 140, 130 + i * 22, line, size=11.5 if mono else 12.5, anchor="start", mono=mono, fill=INK if mono else MUTED)

    panel(60, "read keeps the head", True, [
        ("The model asked for a file,", False), ("so it starts at the top.", False), ("", False),
        ("The result ends with:", False),
        ("[Showing lines 1-2000 of 9000.", True), (" Use offset=2001 to continue.]", True),
    ])
    panel(490, "bash keeps the tail", False, [
        ("Errors and final results are", False), ("usually at the end of output.", False), ("", False),
        ("The full output is saved to a", False), ("temp file, and the result tells", False), ("the model that file's path.", False),
    ])
    f.text(30, 410, "A cut is always announced in the result, with a way to get the rest.", size=13, anchor="start", fill=MUTED)
    f.save()


def edit_matching():
    f = Fig("04-edit-matching", 900, 340, "edit: oldText must match exactly one place in the file")
    cases = [
        ("found once", [2], "tool", "tool", ["Replaced", "result: success"]),
        ("found 0 times", [], "tool", "error", ["Error: not found", "model rereads the file"]),
        ("found 2 times", [1, 4], "user", "error", ["Error: not unique", "model adds surrounding text"]),
    ]
    for i, (title, hits, hit_kind, kind, result) in enumerate(cases):
        x = 30 + i * 290
        f.text(x + 130, 70, title, size=14, bold=True)
        f.rect(x + 40, 84, 180, 124, "plain")
        for row in range(6):
            k = hit_kind if row in hits else "store"
            f.rect(x + 54, 96 + row * 18, 152 if row % 2 == 0 else 120, 11, k, rx=3, sw=1)
        f.line([(x + 130, 208), (x + 130, 244)])
        f.box(x + 20, 244, 220, 52, result, kind, size=13)
    f.text(30, 325, "Both errors are written for the model to act on, so it can fix its own call.", size=13, anchor="start", fill=MUTED)
    f.save()


def system_prompt():
    f = Fig("05-system-prompt", 900, 520, "The system prompt is assembled from sections")
    f.text(50, 62, "System prompt, in order", size=13, anchor="start", bold=True)
    f.text(520, 62, "Where each section comes from", size=13, anchor="start", bold=True)
    rows = [
        ("preamble", "harness", "one hard-coded sentence, or your custom prompt"),
        ("<tools>", "tool", "each tool's promptSnippet"),
        ("<rules>", "tool", "each tool's promptGuidelines + 2 fixed rules"),
        ("<docs>", "harness", "hard-coded: where pi's own docs are on disk"),
        ("<addendum>", "user", "appendSystemPrompt in your settings"),
        ("<project_context>", "user", "AGENTS.md / CLAUDE.md found on disk"),
        ("<skills>", "user", "each skill's name, description, path (not its body)"),
        ("<cwd>", "store", "the working directory at runtime"),
    ]
    for i, (name, kind, source) in enumerate(rows):
        y = 74 + i * 50
        f.rect(50, y, 330, 42, kind)
        f.text(215, y + 26, name, size=13.5, bold=True, mono=True)
        f.line([(520, y + 21), (380, y + 21)])
        f.text(532, y + 26, source, size=12.5, anchor="start")
    f.legend(50, 496, [("harness", "fixed by pi"), ("tool", "contributed by tools"), ("user", "from you and your project"), ("store", "runtime")])
    f.save()


def context_pipeline():
    f = Fig("05-context-pipeline", 900, 420, "From transcript to request, and why the order matters")
    steps = [
        (20, 150, "store", ["Transcript", "AgentMessage[]"]),
        (200, 165, "harness", ["transformContext", "extensions edit or prune"]),
        (395, 175, "harness", ["convertToLlm", "custom roles → user, or dropped"]),
        (600, 150, "harness", ["normalizeContext", "shape for the provider"]),
        (780, 100, "model", ["HTTP request"]),
    ]
    for x, w, kind, lines in steps:
        f.box(x, 62, w, 60, lines, kind, size=12.5)
    for (x, w, _, _), (nx, _, _, _) in zip(steps, steps[1:]):
        f.line([(x + w, 92), (nx, 92)])
    f.text(40, 178, "What one request contains", size=13.5, anchor="start", bold=True)
    segs = [
        (40, 170, "harness", ["system prompt"]),
        (210, 160, "tool", ["tool definitions"]),
        (370, 150, "store", ["turn 1 messages"]),
        (520, 150, "store", ["turn 2 messages"]),
        (670, 190, "user", ["new this turn"]),
    ]
    for x, w, kind, lines in segs:
        f.box(x, 192, w, 54, lines, kind, size=12.5, rx=0)
    for a, b, label, color in [(40, 668, "identical to the previous request → read from the provider's cache", "#2563eb"), (672, 860, "only this part is new", "#d97706")]:
        f.line([(a, 256), (a, 266), (b, 266), (b, 256)], color=color, arrow=False)
        f.text((a + b) / 2, 286, label, size=12.5, fill=color, bold=True)
    f.text(40, 340, "A cached prefix is cheaper and faster. So agents append to the end of the context", size=13, anchor="start", fill=MUTED)
    f.text(40, 360, "and avoid rewriting anything near the start.", size=13, anchor="start", fill=MUTED)
    f.save()


def session_tree():
    f = Fig("06-session-tree", 900, 430, "A session file is append-only, and its entries form a tree")
    f.text(30, 64, "The file: one JSON object per line", size=13, anchor="start", bold=True)
    f.rect(30, 76, 410, 216, "store")
    lines = [
        '{"type":"session", "id":"...", "cwd":"..."}',
        '{"id":"a1", "parentId":null, user}',
        '{"id":"a2", "parentId":"a1", assistant}',
        '{"id":"a3", "parentId":"a2", user}',
        '{"id":"a4", "parentId":"a3", assistant}',
        '{"id":"b3", "parentId":"a2", user}',
        '{"id":"b4", "parentId":"b3", assistant}',
    ]
    for i, line in enumerate(lines):
        f.text(46, 104 + i * 27, line, size=12, anchor="start", mono=True)
    f.text(30, 318, "New entries are added at the end.", size=12.5, anchor="start", fill=MUTED)
    f.text(30, 338, "Old lines are never rewritten.", size=12.5, anchor="start", fill=MUTED)
    f.text(500, 64, "The tree: parentId links each entry to the one before", size=13, anchor="start", bold=True)
    nodes = {
        "a1": (625, 84, "harness", "a1  user"), "a2": (625, 156, "harness", "a2  assistant"),
        "a3": (520, 240, "store", "a3  user"), "a4": (520, 312, "store", "a4  assistant"),
        "b3": (730, 240, "harness", "b3  user"), "b4": (730, 312, "harness", "b4  assistant"),
    }
    for x, y, kind, label in nodes.values():
        f.box(x, y, 130, 40, [label], kind, size=12.5)
    for a, b in [("a1", "a2"), ("a2", "a3"), ("a3", "a4"), ("a2", "b3"), ("b3", "b4")]:
        (ax, ay, _, _), (bx, by, _, _) = nodes[a], nodes[b]
        f.line([(ax + 65, ay + 40), (bx + 65, by)])
    f.text(585, 376, "earlier branch:", size=12.5, fill=MUTED)
    f.text(585, 394, "kept in the file, not sent", size=12.5, fill=MUTED)
    f.text(795, 376, "active branch:", size=12.5, fill="#2563eb", bold=True)
    f.text(795, 394, "sent to the model", size=12.5, fill="#2563eb", bold=True)
    f.save()


def compaction():
    f = Fig("06-compaction", 900, 520, "Compaction: replace old history with a summary")
    f.text(40, 62, "Context window: 200,000 tokens", size=13, anchor="start", bold=True)
    f.rect(40, 72, 820, 26, "store", rx=4)
    f.rect(40, 72, 758, 26, "user", rx=4)
    f.text(419, 90, "used: 185,000", size=12, bold=True)
    f.line([(793, 64), (793, 108)], color=RED, arrow=False, sw=2)
    f.text(793, 124, "trigger: window − reserveTokens (16,384) = 183,616", size=12, anchor="end", fill=RED, bold=True)
    roles = {"u": ("user", "user"), "a": ("model", "asst"), "t": ("tool", "tool")}

    def cells(x, y, seq):
        for i, r in enumerate(seq):
            kind, label = roles[r]
            f.box(x + i * 62, y, 56, 40, [label], kind, size=12)

    f.text(40, 168, "Before", size=13.5, anchor="start", bold=True)
    cells(40, 178, "uattata" + "uatat")
    cut = 40 + 7 * 62 - 3
    f.line([(cut, 160), (cut, 236)], color=RED, arrow=False, dash=True, sw=2)
    f.text(cut, 154, "cut point", size=12, fill=RED, bold=True)
    for a, b, label in [(40, 468, "old: summarised"), (474, 778, "recent ≈ keepRecentTokens (20,000): kept as is")]:
        f.line([(a, 226), (a, 236), (b, 236), (b, 226)], arrow=False)
        f.text(a, 254, label, size=12.5, anchor="start", fill=MUTED)
    f.line([(254, 262), (254, 296)])
    f.box(144, 296, 220, 44, ["An LLM writes a summary"], "model")
    f.line([(254, 340), (254, 400)])
    f.line([(626, 262), (451, 400)], dash=True)
    f.text(560, 336, "unchanged", size=12, anchor="start", fill=MUTED)
    f.text(40, 390, "After", size=13.5, anchor="start", bold=True)
    f.box(40, 400, 250, 40, ["summary (one user message)"], "user", size=12.5)
    cells(296, 400, "uatat")
    f.text(40, 482, "Nothing is deleted. Old entries stay in the session file; they are just no longer sent.", size=13, anchor="start", fill=MUTED)
    f.save()


def wiring():
    f = Fig("07-wiring", 900, 560, "How the objects are connected")
    stack = [
        (60, "user", ["Mode: print, TUI or RPC", "modes/print-mode.ts"]),
        (170, "harness", ["AgentSession", "core/agent-session.ts"]),
        (280, "harness", ["Agent: state + queues", "agent/src/agent.ts"]),
        (390, "harness", ["runLoop", "agent/src/agent-loop.ts"]),
    ]
    for y, kind, lines in stack:
        f.box(220, y, 360, 70, lines, kind, size=14, mono_sub=True)
    for y, call in [(130, "session.prompt(text)"), (240, "agent.prompt(messages)"), (350, "runAgentLoop(...)")]:
        f.line([(310, y), (310, y + 40)])
        f.text(302, y + 24, call, size=11.5, anchor="end", mono=True, halo=True)
        f.line([(490, y + 40), (490, y)], color="#d97706")
        f.text(498, y + 24, "events", size=12, anchor="start", fill="#d97706", bold=True)
    f.box(20, 180, 160, 50, ["tools · system prompt", "compaction · extensions"], "plain", size=12)
    f.line([(180, 205), (220, 205)])
    f.box(20, 290, 160, 50, ["steer() / followUp()", "your queued input"], "user", size=12)
    f.line([(180, 315), (220, 315)])
    f.box(640, 180, 230, 50, ["SessionManager → JSONL file", "saves on message_end"], "store", size=12)
    f.line([(580, 205), (640, 205)])
    f.box(640, 380, 230, 40, ["streamFn → LLM provider"], "model", size=12)
    f.line([(580, 410), (640, 400)])
    f.box(640, 430, 230, 40, ["tool.execute() → your files"], "tool", size=12)
    f.line([(580, 440), (640, 450)])
    f.text(24, 520, "Calls go down. Events come back up, and each layer listens and forwards them.", size=13, anchor="start", fill=MUTED)
    f.save()


def roadmap():
    f = Fig("08-roadmap", 900, 400, "Project A: build a mini agent in seven steps")
    steps = [
        ("A1  One request", "pi-ai", "model"), ("A2  One tool", "AgentTool", "tool"), ("A3  The loop", "runLoop", "harness"),
        ("A4  More tools", "core/tools/", "tool"), ("A5  Truncation", "truncate.ts", "tool"),
        ("A6  Save, resume", "session-manager", "store"), ("A7  Compaction", "compaction.ts", "store"),
    ]
    for i, (name, pi_part, kind) in enumerate(steps):
        x, y = 22 + i * 124, 290 - i * 34
        f.box(x, y, 114, 56, [name, pi_part], kind, size=12, mono_sub=True)
        if i:
            f.line([(x - 10 - 57, y + 34), (x - 10 - 57, y + 28), (x, y + 28)])
    f.text(22, 76, "Each step adds one idea from the study docs.", size=13, anchor="start", fill=MUTED)
    f.text(22, 96, "The grey line names pi's version of the same part.", size=13, anchor="start", fill=MUTED)
    f.text(22, 380, "A8: compare each part with pi's version and list what pi handles that yours does not.", size=13, anchor="start", fill=MUTED)
    f.save()


def agent_map():
    f = Fig("09-agent-map", 900, 500, "A complete agent: the loop and everything around it")
    cx, cy = 450, 255
    ring = [
        (40, 70, "user", ["Context engineering", "what goes into each request?", "step 10"]),
        (335, 70, "model", ["Caching", "how to avoid paying twice?", "step 11"]),
        (630, 70, "user", ["Memory", "what survives between sessions?", "step 12"]),
        (40, 223, "store", ["Sessions, compaction", "how is history stored and shrunk?", "step 6"]),
        (630, 223, "model", ["Auth, providers", "who is calling, and with what key?", "step 13"]),
        (40, 376, "error", ["Reliability", "what if a request fails?", "step 14"]),
        (335, 376, "tool", ["Evals, tests", "did a change make it better?", "step 15"]),
        (630, 376, "plain", ["Safety, extensions", "what may it do? how to extend it?", "step 16"]),
    ]
    for x, y, _, _ in ring:
        f.line([(x + 115, y + 32), (cx, cy)], color="#cbd5e1", arrow=False)
    for x, y, kind, lines in ring:
        f.box(x, y, 230, 64, lines, kind, size=13.5)
    f.box(335, 215, 230, 80, ["The agent loop", "call model, run tools, repeat", "steps 1-5, 7"], "harness", size=15)
    f.text(24, 478, "The loop is small. Most of a production agent's code is in the boxes around it.", size=13, anchor="start", fill=MUTED)
    f.save()


def context_budget():
    f = Fig("10-context-budget", 900, 400, "The context window is a budget")
    segs = [
        (70, "harness", "system"), (90, "tool", "tool defs"), (90, "user", "AGENTS.md"), (190, "store", "conversation"),
        (260, "tool", "tool results (usually the largest part)"), (60, "plain", "free"), (60, "model", "output"),
    ]
    x = 40
    for w, kind, label in segs:
        f.box(x, 62, w, 50, [label], kind, size=11.5, rx=0)
        x += w
    f.line([(40, 122), (40, 130), (860, 130), (860, 122)], arrow=False)
    f.text(450, 150, "one request = the whole window, sent again on every turn", size=12.5, fill=MUTED)
    f.text(40, 192, "Five ways pi keeps it under control", size=13.5, anchor="start", bold=True)
    levers = [
        ("tool", ["Limit at the source", "truncate tool output", "page with offset"]),
        ("user", ["Load on demand", "skills: name only", "tool_search for tools"]),
        ("store", ["Edit afterwards", "context_edit entry", "hide or replace an entry"]),
        ("model", ["Summarise", "compaction", "old history → summary"]),
        ("harness", ["Keep the prefix stable", "append, don't rewrite", "so the cache still hits"]),
    ]
    for i, (kind, lines) in enumerate(levers):
        f.box(40 + i * 166, 206, 156, 96, lines, kind, size=12.5)
    f.text(40, 350, "Every token in the context costs money and attention on every turn.", size=13, anchor="start", fill=MUTED)
    f.text(40, 370, "The goal is the smallest context that still lets the model do the task.", size=13, anchor="start", fill=MUTED)
    f.save()


def caching():
    f = Fig("11-caching", 900, 500, "Prompt caching: pay full price for a prefix once")
    f.text(40, 64, "Where pi puts cache breakpoints (Anthropic)", size=13.5, anchor="start", bold=True)
    segs = [(40, 180, "harness", "system prompt"), (220, 180, "tool", "tool definitions"), (400, 260, "store", "earlier messages"), (660, 200, "user", "last user / tool result")]
    for x, w, kind, label in segs:
        f.box(x, 76, w, 46, [label], kind, size=12.5, rx=0)
    for bx in (220, 400, 860):
        f.e.append(f'<polygon points="{bx},126 {bx - 8},142 {bx + 8},142" fill="{RED}"/>')
    f.text(40, 160, "▲ = breakpoint: everything to its left can be stored and reused", size=12.5, anchor="start", fill=RED, bold=True)
    rows = [
        (212, "Turn 5", [(150, 450, "store", "written to the cache")]),
        (272, "Turn 6", [(150, 450, "harness", "read from cache: cheap"), (600, 150, "user", "new: full price")]),
        (332, "Turn 7", [(150, 600, "harness", "read from cache: cheap"), (750, 110, "user", "new")]),
        (392, "After idle", [(150, 710, "error", "cache expired: the whole prompt at full price again")]),
    ]
    for y, label, bars in rows:
        f.text(40, y + 26, label, size=13, anchor="start", bold=True)
        for x, w, kind, text in bars:
            f.box(x, y, w, 40, [text], kind, size=12, rx=0)
    f.text(40, 462, "usage.cacheRead, usage.cacheWrite and usage.input on each reply tell you which case happened.", size=13, anchor="start", fill=MUTED)
    f.text(40, 482, "Cache warming re-sends the last request with a 1-token cap before expiry, when that is cheaper than a miss.", size=13, anchor="start", fill=MUTED)
    f.save()


def memory_layers():
    f = Fig("12-memory-layers", 900, 480, "Where an agent's memory lives, from shortest to longest lived")
    f.text(60, 64, "What", size=12.5, anchor="start", bold=True)
    f.text(290, 64, "Remembers", size=12.5, anchor="start", bold=True)
    f.text(590, 64, "Lives in", size=12.5, anchor="start", bold=True)
    rows = [
        ("store", "Context window", "everything in the current run", "Agent state (RAM)"),
        ("store", "Session file", "the full transcript, resumable", "~/.pi/agent/sessions/*.jsonl"),
        ("model", "Compaction summary", "the gist of old history", "CompactionEntry in the session"),
        ("user", "Project instructions", "rules for this repository", "AGENTS.md / CLAUDE.md"),
        ("user", "Global instructions", "your rules for every project", "~/.pi/agent/AGENTS.md"),
        ("tool", "Skills", "how to do a kind of task", "SKILL.md files, read on demand"),
    ]
    for i, (kind, what, remembers, where) in enumerate(rows):
        y = 76 + i * 56
        f.rect(46, y, 824, 46, kind)
        f.text(60, y + 28, what, size=13.5, anchor="start", bold=True)
        f.text(290, y + 28, remembers, size=12.5, anchor="start")
        f.text(590, y + 28, where, size=11.5, anchor="start", mono=True)
    f.line([(24, 80), (24, 400)])
    f.text(24, 422, "lasts", size=11.5, fill=MUTED)
    f.text(24, 436, "longer", size=11.5, fill=MUTED)
    f.text(60, 440, "The model itself remembers nothing. Anything that must survive is written to a file", size=13, anchor="start", fill=MUTED)
    f.text(60, 460, "and loaded back into the context later.", size=13, anchor="start", fill=MUTED)
    f.save()


def auth_flow():
    f = Fig("13-auth-flow", 900, 560, "How pi finds a credential for each request")
    cx = 280
    f.box(120, 52, 320, 44, ["A request needs auth for a provider"], "store", rx=22)
    f.diamond(cx, 160, 320, 76, ["key passed explicitly?", "CLI flag or SDK option"], "plain")
    f.box(560, 136, 290, 48, ["Use that key"], "tool")
    f.diamond(cx, 275, 320, 76, ["credential stored?", "auth.json"], "plain")
    f.box(560, 222, 290, 48, ["api_key: use it", "may be a !command that prints the key"], "tool", size=12.5)
    f.box(560, 280, 290, 48, ["oauth: refresh if it expires within 5 min", "under a file lock, then save and use"], "harness", size=12.5)
    f.diamond(cx, 390, 320, 76, ["found in the environment?", "env var or cloud credentials"], "plain")
    f.box(560, 366, 290, 48, ["Use it", "e.g. ANTHROPIC_API_KEY"], "tool", mono_sub=True)
    f.box(120, 470, 320, 48, ["Not configured", "the user must run /login"], "error")
    for a, b in [(96, 122), (198, 237), (313, 352), (428, 470)]:
        f.line([(cx, a), (cx, b)])
    for yy in (220, 335, 452):
        f.text(cx + 10, yy, "no", size=12, anchor="start", fill=MUTED, halo=True)
    f.line([(440, 160), (560, 160)])
    f.line([(440, 275), (500, 275), (500, 246), (560, 246)])
    f.line([(500, 275), (500, 304), (560, 304)])
    f.line([(440, 390), (560, 390)])
    for yy in (152, 267, 382):
        f.text(470, yy, "yes", size=12, fill=MUTED)
    f.text(560, 486, "Every 'use' produces ModelAuth:", size=13, anchor="start", fill=MUTED)
    f.text(560, 506, "{ apiKey, headers, baseUrl }", size=12.5, anchor="start", mono=True)
    f.text(560, 526, "which layer 1 adds to the HTTP request.", size=13, anchor="start", fill=MUTED)
    f.save()


def reliability():
    f = Fig("14-reliability", 900, 480, "What pi does with each kind of model reply")
    f.text(40, 64, "The reply's stopReason and error", size=12.5, anchor="start", bold=True)
    f.text(450, 64, "What happens next", size=12.5, anchor="start", bold=True)
    rows = [
        ("stop or toolUse", "tool", ["Normal: continue the loop"]),
        ("error: overloaded, rate limit, 5xx", "harness", ["Retry with backoff: 2 s, 4 s, 8 s", "at most 3 retries, each wait capped at 60 s"]),
        ("error: quota or billing limit", "error", ["Do not retry: show the error"]),
        ("error: context overflow", "harness", ["Compact the history, then retry once"]),
        ("length: output limit hit", "user", ["Fail its tool calls so the model re-issues them", "may also compact and retry once"]),
        ("aborted by the user", "store", ["Stop: queued messages go back to the editor"]),
    ]
    for i, (cond, kind, action) in enumerate(rows):
        y = 76 + i * 58
        f.box(40, y, 330, 48, [cond], "plain", size=13)
        f.line([(370, y + 24), (450, y + 24)])
        f.box(450, y, 410, 48, action, kind, size=13)
    f.text(40, 452, "Tool failures are separate: they become error results that the model reads (step 3).", size=13, anchor="start", fill=MUTED)
    f.save()


def evals():
    f = Fig("15-evals", 900, 520, "Two ways to check an agent: tests and evals")

    def panel(x, title, kinds, steps, notes):
        f.text(x, 66, title, size=14, anchor="start", bold=True)
        for i, (kind, lines) in enumerate(zip(kinds, steps)):
            bx = x + i * 140
            f.box(bx, 80, 122, 60, lines, kind, size=12)
            if i:
                f.line([(bx - 18, 110), (bx, 110)])
        for i, note in enumerate(notes):
            f.text(x, 166 + i * 20, note, size=12.5, anchor="start", fill=MUTED)

    panel(30, "Tests: scripted model", ["store", "harness", "tool"],
          [["Fake model", "scripted replies"], ["Real session", "real loop, tools"], ["Assert", "exact events"]],
          ["Same result every time. Fast and free.", "Checks the harness, not the model."])
    panel(470, "Evals: real model", ["model", "harness", "tool"],
          [["Real model", "real API calls"], ["Real session", "fresh workspace"], ["Judge", "the outcome"]],
          ["Results vary run to run. Slow, costs tokens.", "Checks model + harness together."])
    f.line([(450, 56), (450, 210)], color="#cbd5e1", arrow=False)
    f.text(30, 256, "Comparing two versions (pi's documentation evals)", size=14, anchor="start", bold=True)
    f.box(30, 290, 150, 96, ["The same cases", "tasks + checks"], "store", size=13)
    f.box(240, 280, 190, 48, ["Variant A", "without the docs"], "plain", size=12.5)
    f.box(240, 348, 190, 48, ["Variant B", "with the docs"], "user", size=12.5)
    f.box(490, 290, 170, 96, ["Run each several times", "fresh container per run"], "harness", size=12.5)
    f.box(720, 290, 150, 96, ["Compare pass rates", "the difference is the lift"], "tool", size=12.5)
    f.line([(180, 338), (210, 338), (210, 304), (240, 304)])
    f.line([(210, 338), (210, 372), (240, 372)])
    f.line([(430, 304), (460, 304), (460, 338), (490, 338)])
    f.line([(430, 372), (460, 372), (460, 338)], arrow=False)
    f.line([(660, 338), (720, 338)])
    f.text(30, 440, "One run proves little, because the model is not deterministic. Repeat, and compare rates.", size=13, anchor="start", fill=MUTED)
    f.text(30, 460, "Judge the result (files on disk, final state), not the exact words the model used.", size=13, anchor="start", fill=MUTED)
    f.save()


def hooks():
    f = Fig("16-extension-hooks", 900, 500, "Where extensions hook into a run")
    f.text(40, 64, "Stage of the run", size=12.5, anchor="start", bold=True)
    f.text(300, 64, "Extension event", size=12.5, anchor="start", bold=True)
    f.text(540, 64, "What a handler can do", size=12.5, anchor="start", bold=True)
    rows = [
        ("user", "You submit a message", "input", "rewrite or intercept what you typed"),
        ("harness", "System prompt is built", "before_agent_start", "change the prompt for this run"),
        ("harness", "Context is assembled", "context", "edit the messages before a request"),
        ("model", "Request is sent", "before_provider_request", "inspect or change the raw payload"),
        ("tool", "Model asks for a tool", "tool_call", "allow or block it (permissions)"),
        ("tool", "Tool has finished", "tool_result", "change what the model will see"),
        ("store", "History is compacted", "session_before_compact", "replace the summariser"),
    ]
    for i, (kind, stage, event, use) in enumerate(rows):
        y = 76 + i * 52
        f.box(40, y, 220, 42, [stage], kind, size=13)
        f.line([(260, y + 21), (296, y + 21)])
        f.text(304, y + 26, event, size=12.5, anchor="start", mono=True, bold=True)
        f.text(540, y + 26, use, size=12.5, anchor="start")
        if i:
            f.line([(150, y - 10), (150, y)])
    f.text(40, 462, "Extensions also register tools, commands and UI. They run inside the pi process", size=13, anchor="start", fill=MUTED)
    f.text(40, 482, "with its full permissions, so project extensions load only after you trust the folder.", size=13, anchor="start", fill=MUTED)
    f.save()


PART2 = [agent_map, context_budget, caching, memory_layers, auth_flow, reliability, evals, hooks]


os.makedirs(OUT, exist_ok=True)
FIGS = [core_loop, layers, request_trace, message_anatomy, event_timeline, loop_flowchart, tool_pipeline, tool_anatomy,
        truncation, edit_matching, system_prompt, context_pipeline, session_tree, compaction, wiring, roadmap]
for fig in FIGS + PART2:
    fig()
names = sorted(n for n in os.listdir(OUT) if n.endswith(".svg"))
with open(os.path.join(OUT, "gallery.html"), "w", encoding="utf-8") as g:
    g.write("<!doctype html><meta charset='utf-8'><title>Pi study figures</title><body style='font-family:Segoe UI,sans-serif;background:#e5e7eb'>")
    for n in names:
        g.write(f"<h3 id='{n[:-4]}'>{n}</h3><div>" + open(os.path.join(OUT, n), encoding="utf-8").read() + "</div>")
print(len(names), "figures")
