#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

"""
LLM Council - Multi-model decision analysis tool
Based on Andrej Karpathy's LLM Council methodology.

Usage:
    council "Should I launch a $97 workshop or a $497 course?"
    echo "my question" | council
    council --list-clis
"""

import asyncio
import html as _html
import json
import os
import random
import re
import shutil
import sys
import threading
import time
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


# ─── Advisor Definitions ──────────────────────────────────────────────────────

ADVISORS = [
    {
        "id": "contrarian",
        "name": "The Contrarian",
        "style": (
            "Actively looks for what's wrong, what's missing, what will fail. "
            "Assumes the idea has a fatal flaw and tries to find it. If everything "
            "looks solid, digs deeper. Not a pessimist — the friend who saves you "
            "from a bad deal by asking the questions you're avoiding."
        ),
        "preferred_cli": "claude",
    },
    {
        "id": "first-principles",
        "name": "The First Principles Thinker",
        "style": (
            "Ignores the surface-level question and asks 'what are we actually "
            "trying to solve here?' Strips away assumptions. Rebuilds the problem "
            "from the ground up. Sometimes the most valuable output is saying "
            "'you're asking the wrong question entirely.'"
        ),
        "preferred_cli": "gemini",
    },
    {
        "id": "expansionist",
        "name": "The Expansionist",
        "style": (
            "Looks for upside everyone else is missing. What could be bigger? "
            "What adjacent opportunity is hiding? What's being undervalued? "
            "Doesn't care about risk — cares about what happens if this works "
            "even better than expected."
        ),
        "preferred_cli": "codex",
    },
    {
        "id": "outsider",
        "name": "The Outsider",
        "style": (
            "Has zero context about the user, their field, or their history. "
            "Responds purely to what's in front of them. Catches the curse of "
            "knowledge: things that are obvious to insiders but confusing to "
            "everyone else."
        ),
        "preferred_cli": "gemini",
    },
    {
        "id": "executor",
        "name": "The Executor",
        "style": (
            "Only cares about one thing: can this actually be done, and what's "
            "the fastest path to doing it? Ignores theory, strategy, and big-picture "
            "thinking. Looks at every idea through the lens of 'OK but what do you "
            "do Monday morning?'"
        ),
        "preferred_cli": "claude",
    },
]


# ─── CLI Configurations ───────────────────────────────────────────────────────

CLI_CONFIGS = {
    "claude": {
        "binary": "claude",
        "args": lambda cwd: [
            "-p",
            "--output-format", "stream-json",
            "--verbose",  # required when -p is combined with stream-json
            "--permission-mode", "bypassPermissions",
            "--dangerously-skip-permissions",
            "--add-dir", cwd,
        ],
        "env": {},
    },
    "gemini": {
        "binary": "gemini",
        "args": lambda cwd: [
            "--prompt", "",
            "--yolo",
            "--include-directories", cwd,
            "--output-format", "json",
        ],
        "env": {},
    },
    "codex": {
        "binary": "codex",
        "args": lambda cwd: [
            "exec",
            "--skip-git-repo-check",
            "--dangerously-bypass-approvals-and-sandbox",
            "--color", "never",
            "--json", "-",
        ],
        "env": {"OTEL_SDK_DISABLED": "true"},
    },
}


# ─── Output Parsers ───────────────────────────────────────────────────────────

def parse_claude_output(raw: str) -> str:
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if obj.get("type") == "result" and obj.get("subtype") == "success":
                return obj.get("result", "").strip()
        except json.JSONDecodeError:
            continue
    return raw.strip()


def parse_gemini_output(raw: str) -> str:
    # Skip prefix lines (YOLO mode messages etc.) until we hit JSON
    json_start = -1
    lines = raw.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith("{"):
            json_start = i
            break
    if json_start >= 0:
        try:
            obj = json.loads("\n".join(lines[json_start:]))
            return obj.get("response", "").strip()
        except json.JSONDecodeError:
            pass
    return raw.strip()


def parse_codex_output(raw: str) -> str:
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if obj.get("type") == "item.completed":
                item = obj.get("item", {})
                if item.get("type") == "agent_message":
                    return item.get("text", "").strip()
        except json.JSONDecodeError:
            continue
    return raw.strip()


PARSERS = {
    "claude": parse_claude_output,
    "gemini": parse_gemini_output,
    "codex": parse_codex_output,
}


# ─── CLI Detection & Assignment ───────────────────────────────────────────────

def detect_available_clis() -> list[str]:
    return [name for name, cfg in CLI_CONFIGS.items() if shutil.which(cfg["binary"])]


def assign_clis(available: list[str]) -> list[str]:
    """Assign a CLI to each of the 5 advisors, respecting preferences."""
    result = []
    for advisor in ADVISORS:
        preferred = advisor["preferred_cli"]
        result.append(preferred if preferred in available else available[len(result) % len(available)])
    return result


def fallbacks_for(primary: str, available: list[str]) -> list[str]:
    """Return the remaining available CLIs to try if `primary` fails, preserving a stable order."""
    order = ["claude", "gemini", "codex"]
    return [c for c in order if c in available and c != primary]


def pick_chairman_cli(available: list[str]) -> tuple[str, list[str]]:
    """Pick a primary Chairman CLI and a fallback list."""
    primary = next((c for c in ["claude", "gemini", "codex"] if c in available), available[0])
    return primary, fallbacks_for(primary, available)


# ─── Async CLI Runner ─────────────────────────────────────────────────────────

async def run_cli(cli_name: str, prompt: str, cwd: str, label: str = "") -> dict:
    """Run one CLI invocation and return a structured result.

    Returns dict with keys:
      cli, ok, text, stderr_tail, exit_code, error
    `ok` is True only if exit_code == 0 AND parsed text is non-empty.
    """
    config = CLI_CONFIGS[cli_name]
    env = {**os.environ, **config["env"]}

    try:
        proc = await asyncio.create_subprocess_exec(
            config["binary"], *config["args"](cwd),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            cwd=cwd,
        )
        stdout_bytes, stderr_bytes = await proc.communicate(input=prompt.encode())
        exit_code = proc.returncode if proc.returncode is not None else -1
        stderr_text = stderr_bytes.decode(errors="replace").strip()
        parsed = PARSERS[cli_name](stdout_bytes.decode(errors="replace"))
        stderr_tail = stderr_text[-400:] if stderr_text else ""
        ok = exit_code == 0 and bool(parsed)
        return {
            "cli": cli_name,
            "ok": ok,
            "text": parsed,
            "stderr_tail": stderr_tail,
            "exit_code": exit_code,
            "error": None if ok else ("empty stdout" if exit_code == 0 else f"exit {exit_code}"),
        }

    except Exception as e:
        return {
            "cli": cli_name,
            "ok": False,
            "text": "",
            "stderr_tail": "",
            "exit_code": -1,
            "error": f"exception: {e}",
        }


async def run_cli_with_fallback(
    primary: str,
    fallbacks: list[str],
    prompt: str,
    cwd: str,
    label: str,
) -> dict:
    """Try primary CLI (with one retry), then fall back through fallbacks.

    Returns dict with keys:
      label, primary, used_cli, status ("success"|"recovered"|"failed"),
      text, attempts (list of attempt dicts: cli, attempt, ok, error, stderr_tail)
    """
    print(f"  • {label} [{primary}]...", flush=True)
    attempts: list[dict] = []
    # primary gets 2 tries (defends against transient blips), fallbacks get 1 each
    plan: list[tuple[str, int]] = [(primary, 2)] + [(c, 1) for c in fallbacks if c != primary]

    for cli, tries in plan:
        for n in range(tries):
            r = await run_cli(cli, prompt, cwd, label)
            attempts.append({
                "cli": cli,
                "attempt": n + 1,
                "ok": r["ok"],
                "error": r["error"],
                "stderr_tail": r["stderr_tail"],
            })
            if r["ok"]:
                preview = r["text"][:60].replace("\n", " ")
                if cli == primary and n == 0:
                    status = "success"
                    print(f"  ✓ {label} — {preview}...", flush=True)
                else:
                    status = "recovered"
                    print(f"  ⚠ {label} recovered via {cli} (attempt {len(attempts)}) — {preview}...", flush=True)
                return {
                    "label": label,
                    "primary": primary,
                    "used_cli": cli,
                    "status": status,
                    "text": r["text"],
                    "attempts": attempts,
                }
            err_short = (r["stderr_tail"][:120] + "...") if len(r["stderr_tail"]) > 120 else r["stderr_tail"]
            print(f"  ✗ {label} [{cli} try {n+1}/{tries}] {r['error']}{(' | ' + err_short) if err_short else ''}", flush=True)

    # all failed
    err_lines = [f"{a['cli']} (try {a['attempt']}): {a['error']}{(' | ' + a['stderr_tail']) if a['stderr_tail'] else ''}" for a in attempts]
    text = "[ALL CLIs FAILED]\n" + "\n".join(err_lines)
    return {
        "label": label,
        "primary": primary,
        "used_cli": None,
        "status": "failed",
        "text": text,
        "attempts": attempts,
    }


# ─── Language Detection ───────────────────────────────────────────────────────

def detect_language(text: str) -> str:
    """Return 'zh' if the text is meaningfully CJK, else 'en'."""
    if not text:
        return "en"
    cjk = sum(1 for c in text if "一" <= c <= "鿿")
    return "zh" if cjk / len(text) >= 0.15 else "en"


LANGUAGE_DIRECTIVES = {
    "zh": (
        "IMPORTANT: Respond entirely in Traditional Chinese (繁體中文). "
        "Technical terms, code identifiers, and well-known acronyms may stay in their original form. "
        "Do not mix English prose into your answer."
    ),
    "en": "",
}


def language_block(lang: str) -> str:
    d = LANGUAGE_DIRECTIVES.get(lang, "")
    return f"\n\n{d}" if d else ""


# ─── Moderator Templates ──────────────────────────────────────────────────────

MODERATOR_LINES = {
    "zh": {
        "intro":     "今天的議題：「{question}」。請各位顧問依序發言。",
        "r1-to-r2":  "謝謝各位的發言。現在請走到別人桌前，看看不同角度。",
        "r2-to-r3":  "讀完別人意見了？現在進入反駁環節 — 誰要先質疑？",
        "r3-to-r4":  "夠了，火藥味十足。讓我整理一下大家的觀點。",
    },
    "en": {
        "intro":     'Today\'s question: "{question}". Advisors, please proceed.',
        "r1-to-r2":  "Thank you, advisors. Now please review each other.",
        "r2-to-r3":  "Read everyone's argument? Open the floor for rebuttals.",
        "r3-to-r4":  "Enough fireworks. Let me synthesize.",
    },
}


def moderator_text(lang: str, phase: str, **fmt) -> str:
    lines = MODERATOR_LINES.get(lang, MODERATOR_LINES["en"])
    raw = lines.get(phase, "")
    return raw.format(**fmt) if fmt else raw


# ─── Timeline Recorder ────────────────────────────────────────────────────────

class TimelineRecorder:
    """記錄 council session 所有事件，符合 chamber/PROTOCOL.md v1.1 schema.

    若帶入 chamber_server，emit() 同時 push event 給 SSE subscribers。"""

    def __init__(self, question: str, language: str, chamber_server: "ChamberServer | None" = None):
        self.session_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.question = question
        self.language = language
        self.start_wall = time.time()
        self.events: list[dict] = []
        self.chamber_server = chamber_server

    def emit(self, event_type: str, **params) -> dict:
        event = {
            "type": event_type,
            "wall_clock": time.time(),
            **params,
        }
        self.events.append(event)
        if self.chamber_server is not None:
            self.chamber_server.push(event)
        return event

    def emit_moderate(self, phase: str, **fmt) -> dict:
        text = moderator_text(self.language, phase, **fmt)
        return self.emit(
            "chairman-moderate",
            phase=phase,
            text=text,
            duration_hint_sec=4.0 if phase == "intro" else 2.5,
        )

    def save(self, path: Path) -> None:
        data = {
            "version": "1.1",
            "meta": {
                "session_id": self.session_id,
                "question": self.question,
                "language": self.language,
                "started_at": self.start_wall,
                "ended_at": self.events[-1]["wall_clock"] if self.events else self.start_wall,
                "event_count": len(self.events),
            },
            "events": self.events,
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


async def run_advisor_call_recorded(
    recorder: TimelineRecorder,
    actor_id: str,
    round_num: int,
    primary: str,
    fallbacks: list[str],
    prompt: str,
    cwd: str,
    label: str,
) -> dict:
    """執行 advisor CLI call 並 emit advisor-call-start/complete events."""
    recorder.emit("advisor-call-start", actor=actor_id, round=round_num, primary_cli=primary)
    t0 = time.time()
    result = await run_cli_with_fallback(primary, fallbacks, prompt, cwd, label)
    recorder.emit(
        "advisor-call-complete",
        actor=actor_id,
        round=round_num,
        duration_sec=time.time() - t0,
        status=result["status"],
        used_cli=result["used_cli"],
        text=result["text"],
        attempts=result["attempts"],
    )
    return result


async def run_chairman_call_recorded(
    recorder: TimelineRecorder,
    primary: str,
    fallbacks: list[str],
    prompt: str,
    cwd: str,
) -> dict:
    """執行 Chairman CLI call 並 emit advisor-call-start + verdict-complete."""
    recorder.emit("advisor-call-start", actor="chairman", round=4, primary_cli=primary)
    t0 = time.time()
    result = await run_cli_with_fallback(primary, fallbacks, prompt, cwd, "Chairman")
    recorder.emit(
        "verdict-complete",
        duration_sec=time.time() - t0,
        status=result["status"],
        used_cli=result["used_cli"],
        text=result["text"],
        attempts=result["attempts"],
    )
    return result


# ─── Prompt Templates ─────────────────────────────────────────────────────────

def build_advisor_prompt(advisor: dict, framed_question: str, lang: str = "en") -> str:
    return f"""You are {advisor['name']} on an LLM Council.

Your thinking style: {advisor['style']}

A user has brought this question to the council:

---
{framed_question}
---

Respond from your perspective. Be direct and specific. Don't hedge or try to be balanced. Lean fully into your assigned angle. The other advisors will cover the angles you're not covering.

Develop your argument in depth — name concrete mechanisms, numbers, failure modes, or examples rather than abstract claims. Aim for 350-550 words. No preamble. Go straight into your analysis.{language_block(lang)}"""


def build_rebuttal_prompt(
    advisor: dict,
    framed_question: str,
    own_response: str,
    other_responses: list[dict],
    peer_reviews: list[str],
    lang: str = "en",
) -> str:
    others_block = "\n\n".join(
        f"**{r['advisor']}**:\n{r['response']}" for r in other_responses
    )
    reviews_block = "\n\n---\n\n".join(peer_reviews)
    return f"""You are {advisor['name']} on an LLM Council. You and four other advisors gave initial responses to this question:

---
{framed_question}
---

YOUR ORIGINAL RESPONSE:

{own_response}

THE OTHER FOUR ADVISORS SAID:

{others_block}

FIVE REVIEWERS THEN AUDITED ALL FIVE RESPONSES (anonymized as A–E). Their reviews:

{reviews_block}

Now write your rebuttal. This is the round where the council actually argues. Do four things, in this order:

1. **Concede** — name the specific criticism(s) you accept. Quote or paraphrase. Update your position accordingly.
2. **Push back** — name the specific criticism(s) you reject, and give your reasoning. Be willing to disagree with both the other advisors and the reviewers.
3. **Counter-attack** — pick the other advisor whose argument you find weakest and explain why. Be concrete; do not be polite.
4. **Sharpen** — given everything you've now seen, what is the single sharpest version of your original stance? One paragraph.

Aim for 250-450 words. Do NOT restate your original answer. This is a second pass — make it visibly different.{language_block(lang)}"""


def build_reviewer_prompt(framed_question: str, anon_responses: dict, lang: str = "en") -> str:
    blocks = "\n\n".join(f"**Response {k}:**\n{v}" for k, v in anon_responses.items())
    return f"""You are reviewing the outputs of an LLM Council. Five advisors independently answered this question:

---
{framed_question}
---

Here are their anonymized responses:

{blocks}

Answer these three questions. Be specific. Reference responses by letter.

1. Which response is the strongest? Why?
2. Which response has the biggest blind spot? What is it missing?
3. What did ALL five responses miss that the council should consider?

Keep your review under 200 words. Be direct.

If any response is missing or marked as failed, simply note that it could not be reviewed and proceed with the remaining responses — do not refuse the entire review.{language_block(lang)}"""


def build_chairman_prompt(
    framed_question: str,
    advisor_responses: list[dict],
    peer_reviews: list[str],
    rebuttals: list[dict],
    lang: str = "en",
) -> str:
    advisor_blocks = "\n\n".join(
        f"**{r['advisor']}:**\n{r['response']}" for r in advisor_responses
    )
    review_blocks = "\n\n---\n\n".join(peer_reviews)
    rebuttal_blocks = "\n\n".join(
        f"**{r['advisor']} — rebuttal:**\n{r['response']}" for r in rebuttals
    )
    return f"""You are the Chairman of an LLM Council. Your job is to synthesize three rounds of debate into a final verdict.

The question brought to the council:

---
{framed_question}
---

ROUND 1 — ADVISOR RESPONSES:

{advisor_blocks}

ROUND 2 — PEER REVIEWS:

{review_blocks}

ROUND 3 — ADVISOR REBUTTALS (after seeing each other and the reviews):

{rebuttal_blocks}

Produce the council verdict using this exact structure:

## Where the Council Agrees
Points multiple advisors converged on independently — especially anything that **survived the rebuttal round** (no one walked it back). These are the high-confidence signals. Cite which advisors aligned.

## Where the Council Clashes
For each genuine disagreement, do not just list both sides. For each clash:
  - State the precise **decision point** they disagree on (one sentence).
  - Show whose argument got **stronger or weaker** after the rebuttal — who conceded what, who held the line.
  - Name the **single piece of information or constraint** that would tilt the answer.

Identify at least 2 distinct clashes if the material supports it.

## Blind Spots the Council Caught
Things that only emerged through peer review or rebuttal — things individual advisors missed in round 1 and another participant flagged. Cite who caught what.

## Deep Dive: The Biggest Open Question
Pick the **single most important unresolved tension** from the debate. Spend 2–3 substantive paragraphs:
  - Why this tension exists (root cause, not symptom).
  - The strongest steelman of each side — write each as if you believed it.
  - The specific conditions under which each side wins. What would you need to learn about the user's situation to call it?

## The Recommendation
A clear, direct recommendation. Not "it depends." A real answer with reasoning, calibrated to what the user most plausibly needs given the question.

## The One Thing to Do First
A single concrete next step. Not a list. One thing.

Be direct. Don't hedge. If some advisor responses are missing or failed, synthesize from what's available rather than refusing.{language_block(lang)}"""


# ─── HTML Report ──────────────────────────────────────────────────────────────

ADVISOR_COLORS = ["#4f46e5", "#0891b2", "#059669", "#d97706", "#dc2626"]

STATUS_META = {
    "success":   {"dot": "ok",   "color": "#10b981", "label": "OK"},
    "recovered": {"dot": "warn", "color": "#f59e0b", "label": "recovered"},
    "failed":    {"dot": "fail", "color": "#ef4444", "label": "failed"},
}


def md_to_html(text: str) -> str:
    """Markdown → HTML supporting headers, lists, bold, inline code, and paragraphs."""
    text = _html.escape(text or "")
    lines = text.split("\n")
    out: list[str] = []
    in_list = False
    in_para = False

    def render_inline(s: str) -> str:
        s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        return s

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def close_para():
        nonlocal in_para
        if in_para:
            out.append("</p>")
            in_para = False

    for raw in lines:
        line = raw.rstrip()
        stripped = line.lstrip()
        if not stripped:
            close_list()
            close_para()
            continue
        if stripped.startswith("## "):
            close_list(); close_para()
            out.append(f"<h3>{render_inline(stripped[3:])}</h3>")
        elif stripped.startswith("### "):
            close_list(); close_para()
            out.append(f"<h4>{render_inline(stripped[4:])}</h4>")
        elif stripped.startswith("- ") or stripped.startswith("* "):
            close_para()
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append(f"<li>{render_inline(stripped[2:])}</li>")
        else:
            close_list()
            if not in_para:
                out.append("<p>"); in_para = True
                out.append(render_inline(stripped))
            else:
                out.append(" " + render_inline(stripped))
    close_list()
    close_para()
    return "\n".join(out)


def _badge_for(status: str, used_cli: str | None, primary: str) -> str:
    """Return an HTML badge describing the call outcome."""
    meta = STATUS_META[status]
    if status == "success":
        return f'<span class="badge ok">{primary}</span>'
    if status == "recovered":
        return f'<span class="badge warn">{primary} → {used_cli}</span>'
    return f'<span class="badge fail">✗ {primary} failed</span>'


def generate_html_report(
    question: str,
    advisor_responses: list[dict],
    peer_reviews: list[dict],
    rebuttals: list[dict],
    verdict_call: dict,
    timestamp: str,
) -> str:
    # Council Pulse — five dots, one per advisor
    pulse_dots = ""
    for i, r in enumerate(advisor_responses):
        meta = STATUS_META[r["status"]]
        tip = f"{r['advisor']}: {r['status']}" + (f" via {r['used_cli']}" if r["status"] == "recovered" else "")
        pulse_dots += f'<span class="pulse-dot {meta["dot"]}" title="{_html.escape(tip)}"></span>'

    # Advisor cards
    advisor_cards = ""
    for i, r in enumerate(advisor_responses):
        color = ADVISOR_COLORS[i]
        body_html = md_to_html(r["response"])
        badge = _badge_for(r["status"], r["used_cli"], r["primary"])
        advisor_cards += f"""
        <div class="card advisor-card" id="adv-{i}">
          <button class="collapsible" onclick="toggle('adv-{i}')" style="border-left:4px solid {color}">
            <span class="adv-name" style="color:{color}">{_html.escape(r['advisor'])}</span>
            {badge}
            <span class="chevron">›</span>
          </button>
          <div class="collapsible-body">
            {body_html}
          </div>
        </div>"""

    # Peer reviews
    review_items = ""
    for i, r in enumerate(peer_reviews):
        badge = _badge_for(r["status"], r["used_cli"], r["primary"])
        body_html = md_to_html(r["response"])
        review_items += f'<div class="review-item"><div class="review-head"><strong>Review {i+1}</strong>{badge}</div>{body_html}</div>'

    # Rebuttals
    rebuttal_cards = ""
    for i, r in enumerate(rebuttals):
        color = ADVISOR_COLORS[i]
        badge = _badge_for(r["status"], r["used_cli"], r["primary"])
        body_html = md_to_html(r["response"])
        rebuttal_cards += f"""
        <div class="card advisor-card" id="reb-{i}">
          <button class="collapsible" onclick="toggle('reb-{i}')" style="border-left:4px solid {color}">
            <span class="adv-name" style="color:{color}">{_html.escape(r['advisor'])} <span class="round-tag">rebuttal</span></span>
            {badge}
            <span class="chevron">›</span>
          </button>
          <div class="collapsible-body">
            {body_html}
          </div>
        </div>"""

    # Verdict
    verdict_badge = _badge_for(verdict_call["status"], verdict_call["used_cli"], verdict_call["primary"])
    verdict_html = md_to_html(verdict_call["response"])

    # Reliability ledger
    rebuttal_calls_view = [{"advisor": f"{r['advisor']} (rebuttal)", **{k: v for k, v in r.items() if k != "advisor"}} for r in rebuttals]
    all_calls = advisor_responses + peer_reviews + rebuttal_calls_view + [{"advisor": "Chairman", **verdict_call}]
    success_n = sum(1 for c in all_calls if c["status"] == "success")
    recovered_n = sum(1 for c in all_calls if c["status"] == "recovered")
    failed_n = sum(1 for c in all_calls if c["status"] == "failed")
    total_n = len(all_calls)

    rows = ""
    for c in all_calls:
        name = c.get("advisor") or c.get("label", "?")
        meta = STATUS_META[c["status"]]
        used = c["used_cli"] or "—"
        attempts = c.get("attempts", [])
        attempts_desc = " · ".join(
            f"{a['cli']}#{a['attempt']}{'✓' if a['ok'] else '✗'}" for a in attempts
        ) or "—"
        rows += f'<tr><td>{_html.escape(name)}</td><td>{c["primary"]}</td><td>{used}</td><td><span class="dot {meta["dot"]}"></span>{meta["label"]}</td><td class="mono">{_html.escape(attempts_desc)}</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Council Report</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#f8fafc;color:#1e293b;line-height:1.65}}
.wrap{{max-width:820px;margin:0 auto;padding:40px 24px}}
.label{{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.1em;color:#94a3b8;margin-bottom:6px}}
.question-box{{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:22px 26px;font-size:17px;font-weight:500;margin-bottom:32px}}
.verdict-card{{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:28px 32px;margin-bottom:32px}}
.verdict-head{{display:flex;align-items:center;gap:10px;margin-bottom:14px}}
.verdict-card h2{{font-size:18px;font-weight:700;color:#0f172a;flex:1}}
.verdict-card h3{{font-size:14px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:#4f46e5;margin:20px 0 6px;padding-top:18px;border-top:1px solid #f1f5f9}}
.verdict-card h3:first-of-type{{border-top:none;padding-top:0;margin-top:0}}
.verdict-card h4{{font-size:14px;font-weight:600;color:#334155;margin:14px 0 4px}}
.verdict-card p{{color:#374151;font-size:15px;margin-bottom:10px}}
.verdict-card ul{{padding-left:22px;margin:6px 0 14px;color:#374151;font-size:15px}}
.verdict-card li{{margin-bottom:4px}}
.verdict-card code{{background:#f1f5f9;padding:1px 6px;border-radius:4px;font-size:13px;font-family:ui-monospace,monospace;color:#0f172a}}
.pulse{{display:flex;gap:6px;margin-bottom:16px;padding-bottom:14px;border-bottom:1px solid #f1f5f9}}
.pulse-dot{{width:11px;height:11px;border-radius:50%;display:inline-block}}
.pulse-dot.ok{{background:#10b981}}
.pulse-dot.warn{{background:#f59e0b}}
.pulse-dot.fail{{background:#ef4444}}
.section-title{{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#94a3b8;margin:28px 0 10px}}
.card{{margin-bottom:8px}}
.collapsible{{width:100%;background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:13px 16px;cursor:pointer;display:flex;align-items:center;gap:10px;text-align:left;font-size:14px;font-weight:600;transition:background .15s}}
.collapsible:hover{{background:#f8fafc}}
.adv-name{{flex:1}}
.badge{{background:#f1f5f9;color:#64748b;font-size:11px;padding:2px 8px;border-radius:100px;font-family:ui-monospace,monospace}}
.badge.ok{{background:#ecfdf5;color:#047857}}
.badge.warn{{background:#fffbeb;color:#b45309}}
.badge.fail{{background:#fef2f2;color:#b91c1c}}
.chevron{{color:#cbd5e1;font-size:18px;line-height:1;transition:transform .2s}}
.open .chevron{{transform:rotate(90deg)}}
.collapsible-body{{display:none;background:#fff;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 8px 8px;padding:18px 20px;margin-top:-8px;font-size:14px;color:#374151}}
.collapsible-body p{{margin-bottom:10px}}
.collapsible-body ul{{padding-left:22px;margin:6px 0 12px}}
.collapsible-body li{{margin-bottom:3px}}
.collapsible-body code{{background:#f1f5f9;padding:1px 6px;border-radius:4px;font-size:13px;font-family:ui-monospace,monospace}}
.collapsible-body h3,.collapsible-body h4{{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:#475569;margin:14px 0 6px}}
.review-item{{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:14px 18px;margin-bottom:8px}}
.review-head{{display:flex;align-items:center;gap:10px;margin-bottom:8px}}
.review-item strong{{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#94a3b8;flex:1}}
.review-item p,.review-item li{{font-size:14px;color:#374151}}
.round-tag{{font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;background:#eef2ff;color:#4338ca;padding:2px 7px;border-radius:100px;margin-left:8px;vertical-align:middle}}
.reliability{{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:20px 24px;margin-top:14px}}
.rel-stats{{display:flex;gap:16px;margin-bottom:12px;flex-wrap:wrap}}
.rel-stat{{font-size:13px;font-weight:600;display:flex;align-items:center;gap:6px}}
.dot{{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:4px}}
.dot.ok{{background:#10b981}}.dot.warn{{background:#f59e0b}}.dot.fail{{background:#ef4444}}
table.rel{{width:100%;font-size:12px;border-collapse:collapse}}
table.rel th{{text-align:left;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em;font-size:11px;padding:6px 8px;border-bottom:1px solid #e2e8f0}}
table.rel td{{padding:6px 8px;border-bottom:1px solid #f1f5f9;color:#475569}}
.mono{{font-family:ui-monospace,monospace;font-size:11px;color:#64748b}}
.footer{{text-align:center;font-size:12px;color:#94a3b8;margin-top:48px;padding-top:20px;border-top:1px solid #e2e8f0}}
</style>
</head>
<body>
<div class="wrap">
  <div class="label">Council Report &middot; {timestamp}</div>
  <div class="question-box">{_html.escape(question)}</div>

  <div class="verdict-card">
    <div class="verdict-head">
      <h2>Chairman's Verdict</h2>
      {verdict_badge}
    </div>
    <div class="pulse" title="Council Pulse — green = ok, amber = recovered via fallback, red = failed">
      {pulse_dots}
    </div>
    {verdict_html}
  </div>

  <div class="section-title">Advisor Responses</div>
  {advisor_cards}

  <div class="section-title">Peer Reviews</div>
  <div class="card" id="reviews">
    <button class="collapsible" onclick="toggle('reviews')" style="border-left:4px solid #94a3b8">
      <span class="adv-name">Peer Review Highlights</span>
      <span class="chevron">›</span>
    </button>
    <div class="collapsible-body">
      {review_items}
    </div>
  </div>

  <div class="section-title">Advisor Rebuttals (Round 3)</div>
  {rebuttal_cards}

  <div class="section-title">Reliability</div>
  <div class="reliability">
    <div class="rel-stats">
      <div class="rel-stat"><span class="dot ok"></span>{success_n}/{total_n} primary OK</div>
      <div class="rel-stat"><span class="dot warn"></span>{recovered_n}/{total_n} recovered via fallback</div>
      <div class="rel-stat"><span class="dot fail"></span>{failed_n}/{total_n} fully failed</div>
    </div>
    <table class="rel">
      <thead><tr><th>Role</th><th>Primary</th><th>Used</th><th>Status</th><th>Attempts</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </div>

  <div class="footer">LLM Council &middot; {timestamp}</div>
</div>
<script>
function toggle(id){{
  var el=document.getElementById(id);
  var btn=el.querySelector('.collapsible');
  var body=el.querySelector('.collapsible-body');
  var open=body.style.display==='block';
  body.style.display=open?'none':'block';
  btn.classList.toggle('open',!open);
}}
</script>
</body>
</html>"""


# ─── Transcript ───────────────────────────────────────────────────────────────

def _call_tag(call: dict) -> str:
    if call["status"] == "success":
        return f"[{call['primary']} ✓]"
    if call["status"] == "recovered":
        return f"[{call['primary']} → {call['used_cli']} ⚠]"
    return f"[{call['primary']} ✗ failed]"


def generate_transcript(
    question: str,
    framed_question: str,
    language: str,
    advisor_responses: list[dict],
    anon_map: dict,
    peer_reviews: list[dict],
    rebuttals: list[dict],
    verdict_call: dict,
    timestamp: str,
) -> str:
    advisor_blocks = "\n\n".join(
        f"### {r['advisor']} {_call_tag(r)}\n\n{r['response']}" for r in advisor_responses
    )
    anon_reveal = "\n".join(f"- {k} = {v}" for k, v in anon_map.items())
    review_blocks = "\n\n---\n\n".join(
        f"**Review {i+1} {_call_tag(r)}:**\n\n{r['response']}" for i, r in enumerate(peer_reviews)
    )
    rebuttal_blocks = "\n\n".join(
        f"### {r['advisor']} — rebuttal {_call_tag(r)}\n\n{r['response']}" for r in rebuttals
    )

    rebuttal_calls_view = [{"advisor": f"{r['advisor']} (rebuttal)", **{k: v for k, v in r.items() if k != "advisor"}} for r in rebuttals]
    all_calls = advisor_responses + peer_reviews + rebuttal_calls_view + [{"advisor": "Chairman", **verdict_call}]
    rel_lines = []
    for c in all_calls:
        name = c.get("advisor") or c.get("label", "?")
        attempts = c.get("attempts", [])
        att_desc = " · ".join(
            f"{a['cli']}#{a['attempt']}{'✓' if a['ok'] else '✗'}" + (f"({a['error']})" if not a['ok'] and a.get('error') else "")
            for a in attempts
        ) or "—"
        rel_lines.append(f"- **{name}** — primary `{c['primary']}`, used `{c['used_cli'] or '—'}`, status `{c['status']}` | attempts: {att_desc}")

    failures_detail = []
    for c in all_calls:
        if c["status"] == "failed":
            for a in c.get("attempts", []):
                if a.get("stderr_tail"):
                    failures_detail.append(f"### {c.get('advisor') or c.get('label')} — {a['cli']} attempt {a['attempt']}\n\n```\n{a['stderr_tail']}\n```")

    failure_section = "\n\n".join(failures_detail) if failures_detail else "_(none)_"

    return f"""# Council Transcript
*{timestamp} · language: {language}*

## Question

{question}

## Framed Question

{framed_question}

## Advisor Responses

{advisor_blocks}

## Anonymization Map (peer review)

{anon_reveal}

## Peer Reviews

{review_blocks}

## Advisor Rebuttals (Round 3)

{rebuttal_blocks}

## Chairman's Verdict {_call_tag(verdict_call)}

{verdict_call['response']}

## Reliability Ledger

{chr(10).join(rel_lines)}

## Failure Details

{failure_section}
"""


# ─── Chamber Server (M3.B) — local SSE + 靜態檔 serve ─────────────────────────

class SSESubscriber:
    """單一 SSE 連線 — 把 timeline events 推給 browser。"""

    def __init__(self, wfile):
        self.wfile = wfile
        self.alive = True
        self.lock = threading.Lock()

    def send(self, event_dict: dict) -> None:
        if not self.alive:
            return
        try:
            data = json.dumps(event_dict, ensure_ascii=False)
            with self.lock:
                self.wfile.write(f"data: {data}\n\n".encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            self.alive = False


class ChamberServer:
    """Local SSE server (port 7878) — serve chamber-final.html + push events."""

    def __init__(self, port: int = 7878):
        self.port = port
        self.subscribers: list[SSESubscriber] = []
        self.lock = threading.Lock()
        self.server: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None
        self.pending_question: str | None = None
        self.question_event = threading.Event()

    def push(self, event_dict: dict) -> None:
        with self.lock:
            for sub in self.subscribers[:]:
                sub.send(event_dict)
                if not sub.alive:
                    self.subscribers.remove(sub)

    def add_subscriber(self, sub: SSESubscriber) -> None:
        with self.lock:
            self.subscribers.append(sub)

    def submit_question(self, q: str) -> None:
        self.pending_question = q
        self.question_event.set()

    def start(self) -> None:
        cs = self  # capture

        chamber_dir = Path(__file__).parent / "chamber"

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):  # silence
                pass

            def _cors(self):
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")

            def do_OPTIONS(self):
                self.send_response(204)
                self._cors()
                self.end_headers()

            def do_GET(self):
                path = urllib.parse.urlparse(self.path).path
                if path in ("/", "/index.html"):
                    self._serve_file("chamber-final.html", "text/html; charset=utf-8")
                elif path == "/events":
                    self._serve_sse()
                elif path.startswith("/") and (
                    path.endswith(".js") or path.endswith(".css") or path.endswith(".png")
                ):
                    name = path[1:]
                    # 安全檢查：不允許 ".." / 絕對路徑；子目錄白名單限 sprites/
                    if ".." in name or name.startswith("/"):
                        self.send_response(404); self.end_headers(); return
                    if "/" in name and not name.startswith("sprites/"):
                        self.send_response(404); self.end_headers(); return
                    mime_map = {
                        ".js":  "application/javascript; charset=utf-8",
                        ".css": "text/css",
                        ".png": "image/png",
                    }
                    ext = name[name.rfind("."):] if "." in name else ""
                    self._serve_file(name, mime_map.get(ext, "application/octet-stream"))
                else:
                    self.send_response(404); self.end_headers()

            def do_POST(self):
                path = urllib.parse.urlparse(self.path).path
                if path == "/api/start":
                    length = int(self.headers.get("Content-Length", 0))
                    body = self.rfile.read(length)
                    try:
                        question = json.loads(body).get("question", "").strip()
                    except Exception:
                        question = ""
                    if not question:
                        self.send_response(400); self._cors(); self.end_headers()
                        return
                    cs.submit_question(question)
                    self.send_response(202)
                    self._cors()
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(b'{"ok":true}')
                else:
                    self.send_response(404); self.end_headers()

            def _serve_file(self, name: str, mime: str):
                p = chamber_dir / name
                if not p.exists():
                    self.send_response(404); self.end_headers(); return
                content = p.read_bytes()
                self.send_response(200)
                self._cors()
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            def _serve_sse(self):
                self.send_response(200)
                self._cors()
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                sub = SSESubscriber(self.wfile)
                cs.add_subscriber(sub)
                # 保持連線（直到 sub.alive 變 False）
                while sub.alive and cs.server is not None:
                    time.sleep(0.5)
                    # 心跳 (comment line)
                    try:
                        with sub.lock:
                            self.wfile.write(b": ping\n\n")
                            self.wfile.flush()
                    except (BrokenPipeError, ConnectionResetError, OSError):
                        sub.alive = False

        self.server = ThreadingHTTPServer(("localhost", self.port), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None


# ─── Chamber Report (M3.D) — self-contained pixel office animation ───────────

# Spawn 位置（與 chamber/default-layout.js 對齊）
ADVISOR_SPAWN = {
    "contrarian":       {"x":  96, "y": 352},
    "first-principles": {"x": 192, "y": 352},
    "expansionist":     {"x": 320, "y": 352},
    "outsider":         {"x": 448, "y": 352},
    "executor":         {"x": 576, "y": 352},
}
CHAIRMAN_SPAWN = {"x": 352, "y": 192}
VERDICT_RING = [
    {"x": 200, "y": 232}, {"x": 264, "y": 232}, {"x": 384, "y": 248},
    {"x": 448, "y": 232}, {"x": 512, "y": 232},
]

# 動畫節奏（秒，與 chamber/PROTOCOL.md v1.1 Layer 2 對齊）
ANIM_INTRO    = 4.0
ANIM_R1       = 5.5
ANIM_MODERATE = 4.0
ANIM_R2       = 6.5
ANIM_R3       = 6.5
ANIM_R4       = 10.5

PEER_TARGET     = [1, 2, 3, 4, 0]
REBUTTAL_TARGET = [2, 3, 4, 0, 1]


def build_chamber_timeline_layer2(recorder: TimelineRecorder) -> dict:
    """從 recorder.events (Layer 1 LLM events) 推導 Layer 2 animation timeline。

    Layer 2 schema 與 chamber/default-timeline.js 相同，可直接餵給 chamber-c3 動畫引擎。
    """
    advisor_ids = list(ADVISOR_SPAWN.keys())

    by_round_actor: dict[tuple, dict] = {}
    moderates: dict[str, dict] = {}
    verdict_event: dict | None = None
    session_start: dict | None = None
    for e in recorder.events:
        t = e["type"]
        if t == "advisor-call-complete":
            by_round_actor[(e["round"], e["actor"])] = e
        elif t == "chairman-moderate":
            moderates[e["phase"]] = e
        elif t == "verdict-complete":
            verdict_event = e
        elif t == "session-start":
            session_start = e

    # Actors
    advisors_meta = session_start["advisors"] if session_start else []
    actors = [
        {"id": a["id"], "type": "advisor", "name": a["name"], "spawn": ADVISOR_SPAWN[a["id"]]}
        for a in advisors_meta
    ]
    actors.append({"id": "chairman", "type": "chairman", "name": "Chairman", "spawn": CHAIRMAN_SPAWN})

    events: list[dict] = []
    t = 0.0

    def trim(text: str | None, n: int) -> str:
        if not text:
            return ""
        return (text[:n] + "...") if len(text) > n else text

    # 動態 speak dur：14 字/秒打字 + 2 秒讀完緩衝，最少 5 秒
    def compute_speak_dur(text: str | None) -> float:
        if not text:
            return 4.0
        TYPE_SPEED = 14
        TYPE_RATIO = 0.85
        READ_BUFFER = 2.0
        return max(5.0, len(text) / TYPE_SPEED / TYPE_RATIO + READ_BUFFER)

    def push_moderate(phase: str):
        nonlocal t
        if phase not in moderates:
            return
        text = moderates[phase]["text"]
        speak_dur = max(3.0, compute_speak_dur(text) * 0.7)
        events.append({"actor": "chairman", "t": t,                       "dur": 1.0,       "type": "walk",  "params": {"tx": 352, "ty": 280}})
        events.append({"actor": "chairman", "t": t + 1.0,                 "dur": speak_dur, "type": "speak", "params": {"text": text}})
        events.append({"actor": "chairman", "t": t + 1.0 + speak_dur,     "dur": 1.0,       "type": "walk",  "params": {"tx": 352, "ty": 192}})
        t += 1.0 + speak_dur + 1.0 + 0.5

    # === Intro ===
    if "intro" in moderates:
        intro_text = moderates["intro"]["text"]
        intro_dur = compute_speak_dur(intro_text)
        events.append({"actor": "chairman", "t": 0.5, "dur": intro_dur, "type": "speak-big",
                       "params": {"text": intro_text}})
        t = 0.5 + intro_dur + 1.0

    # === R1 sequential ─── 5 個 advisor 依序講完 ===
    r1_start = t
    for aid in advisor_ids:
        ev = by_round_actor.get((1, aid))
        if not ev:
            continue
        if ev["status"] == "failed":
            events.append({"actor": aid, "t": t + 0.3, "dur": 4.0, "type": "fail",
                           "params": {"text": "[CLI 失敗]"}})
            t += 5
        else:
            speak_text = trim(ev.get("text"), 200)
            speak_dur = compute_speak_dur(speak_text)
            events.append({
                "actor": aid, "t": t + 0.3, "dur": speak_dur, "type": "speak",
                "params": {
                    "text": speak_text,
                    "recovered": ev["status"] == "recovered",
                },
            })
            t += 0.3 + speak_dur + 0.7
    t += 1.0
    r1_end = t

    push_moderate("r1-to-r2")

    # === R2: peer review — 5 人並行圍到 Chairman 桌讀 ===
    r2_start = t
    for i, aid in enumerate(advisor_ids):
        ev = by_round_actor.get((2, aid))
        if not ev or ev["status"] == "failed":
            continue
        target = VERDICT_RING[i]
        own_spawn = ADVISOR_SPAWN[aid]
        events.append({"actor": aid, "t": t,       "dur": 1.5, "type": "walk",
                       "params": {"tx": target["x"], "ty": target["y"]}})
        events.append({"actor": aid, "t": t + 1.5, "dur": 3.0, "type": "read", "params": {}})
        events.append({"actor": aid, "t": t + 4.5, "dur": 1.5, "type": "walk",
                       "params": {"tx": own_spawn["x"], "ty": own_spawn["y"]}})
    t += 6.5
    r2_end = t

    push_moderate("r2-to-r3")

    # === R3 sequential ─── 一次一個 advisor 走到 target 指人 + 罵 ===
    r3_start = t
    for i, aid in enumerate(advisor_ids):
        ev = by_round_actor.get((3, aid))
        if not ev or ev["status"] == "failed":
            continue
        target_aid = advisor_ids[REBUTTAL_TARGET[i]]
        target_spawn = ADVISOR_SPAWN[target_aid]
        own_spawn = ADVISOR_SPAWN[aid]
        side = -1 if target_spawn["x"] > own_spawn["x"] else 1
        point_text = trim(ev.get("text"), 150)
        speak_dur = compute_speak_dur(point_text)
        events.append({"actor": aid, "t": t,                          "dur": 1.5,       "type": "walk",
                       "params": {"tx": target_spawn["x"] + side * 56, "ty": target_spawn["y"]}})
        events.append({"actor": aid, "t": t + 1.5,                    "dur": speak_dur, "type": "point",
                       "params": {"toActor": target_aid, "text": point_text}})
        events.append({"actor": aid, "t": t + 1.5 + speak_dur,        "dur": 1.5,       "type": "walk",
                       "params": {"tx": own_spawn["x"], "ty": own_spawn["y"]}})
        t += 1.5 + speak_dur + 1.5 + 0.5
    t += 1.0
    r3_end = t

    push_moderate("r3-to-r4")

    # === R4: verdict（chairman speak-big 完整宣判） ===
    r4_start = t
    for i, aid in enumerate(advisor_ids):
        events.append({"actor": aid, "t": t, "dur": 2.0, "type": "walk",
                       "params": {"tx": VERDICT_RING[i]["x"], "ty": VERDICT_RING[i]["y"]}})

    if verdict_event:
        verdict_text = trim(verdict_event.get("text"), 350)
        verdict_dur = compute_speak_dur(verdict_text) + 2.0   # verdict 多 2 秒讀完
        events.append({"actor": "chairman", "t": t + 2.5, "dur": verdict_dur, "type": "speak-big",
                       "params": {"text": verdict_text}})
        for aid in advisor_ids:
            events.append({"actor": aid, "t": t + 2.5, "dur": verdict_dur, "type": "listen", "params": {}})
        t += 2.5 + verdict_dur + 1.0
    else:
        t += 2.5

    return {
        "version": 1,
        "meta": {
            "session_id": recorder.session_id,
            "question": recorder.question,
            "language": recorder.language,
            "source": "council.py M3.D",
        },
        "duration": round(t, 1),
        "rounds": [
            {"id": "r1", "name": "R1 · Advisors",    "start": round(r1_start, 1), "end": round(r1_end, 1), "color": "#4f46e5"},
            {"id": "r2", "name": "R2 · Peer Review", "start": round(r2_start, 1), "end": round(r2_end, 1), "color": "#0891b2"},
            {"id": "r3", "name": "R3 · Rebuttal",    "start": round(r3_start, 1), "end": round(r3_end, 1), "color": "#dc2626"},
            {"id": "r4", "name": "R4 · Verdict",     "start": round(r4_start, 1), "end": round(t,        1), "color": "#d4a017"},
        ],
        "actors": actors,
        "events": events,
    }


def generate_chamber_report(layer2_timeline: dict, timestamp: str) -> str:
    """讀 chamber-c3.html template、替換 script src 為 inline，產出 self-contained HTML。
    同時把 sprites/*.png base64 inline 進去，offline 開啟也能顯示 PNG 角色。"""
    import base64
    chamber_dir = Path(__file__).parent / "chamber"
    template_path = chamber_dir / "chamber-c3.html"
    chars_path = chamber_dir / "characters.js"
    sprites_dir = chamber_dir / "sprites"

    if not template_path.exists() or not chars_path.exists():
        return ""

    template = template_path.read_text()
    characters_js = chars_path.read_text()
    timeline_json = json.dumps(layer2_timeline, ensure_ascii=False, indent=2)

    # PNG sprites → base64 data URLs（讓 offline replay 也能顯示）
    sprite_urls: dict[str, str] = {}
    for key in ("p0", "p1", "p2", "p3"):
        p = sprites_dir / f"{key}.png"
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            sprite_urls[key] = f"data:image/png;base64,{b64}"

    inline_sprites  = f"<script>\nconst SPRITE_DATA_URLS = {json.dumps(sprite_urls)};\n</script>"
    inline_chars    = f"<script>\n{characters_js}\n</script>"
    inline_timeline = f"<script>\nconst TIMELINE_DEFAULT = {timeline_json};\n</script>"

    html = template
    # SPRITE_DATA_URLS 要在 characters.js 之前定義
    html = html.replace('<script src="characters.js"></script>',
                        inline_sprites + "\n" + inline_chars)
    html = html.replace('<script src="default-timeline.js"></script>', inline_timeline)

    html = html.replace('Council Office — C3 4-Round 動畫', f'Council Report — {timestamp}')
    html = html.replace('M1 · Checkpoint 3', 'Council Report')
    html = html.replace(
        'Mock timeline · 接 council.py 後會由實際 LLM 事件驅動',
        f'Real LLM session · {timestamp}',
    )
    return html


# ─── Main Council Session ─────────────────────────────────────────────────────

async def run_council(
    question: str,
    timeline_out: str | None = None,
    chamber_server: "ChamberServer | None" = None,
) -> None:
    cwd = str(Path.cwd())
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    language = detect_language(question)

    print()
    print("╔══════════════════════════╗")
    print("║      LLM COUNCIL         ║")
    print("╚══════════════════════════╝")
    print()

    available = detect_available_clis()
    if not available:
        print("✗ No supported CLIs found. Please install claude, gemini, or codex.")
        sys.exit(1)

    print(f"CLIs detected : {', '.join(available)}")
    assignments = assign_clis(available)
    chairman_primary, chairman_fallbacks = pick_chairman_cli(available)

    print(f"Chairman      : {chairman_primary} (fallbacks: {', '.join(chairman_fallbacks) or 'none'})")
    print(f"Language      : {language}")
    for i, adv in enumerate(ADVISORS):
        fb = fallbacks_for(assignments[i], available)
        fb_str = f" (fallbacks: {', '.join(fb)})" if fb else ""
        print(f"  {adv['name']:<28} → {assignments[i]}{fb_str}")
    print()
    print(f"Question: {question[:80]}{'...' if len(question) > 80 else ''}")
    print()

    # ── Timeline recorder（M3.A: 記錄所有事件到 timeline.json）──
    recorder = TimelineRecorder(question, language, chamber_server=chamber_server)
    recorder.emit(
        "session-start",
        session_id=recorder.session_id,
        question=question,
        language=language,
        advisors=[
            {"id": ADVISORS[i]["id"], "name": ADVISORS[i]["name"], "primary_cli": assignments[i]}
            for i in range(5)
        ],
        chairman={"primary_cli": chairman_primary},
    )
    recorder.emit_moderate("intro", question=question)

    # ── Step 1: Advisors (parallel) ──
    print("── [1/4] Advisors (parallel) ───────────────────────────────")
    recorder.emit("round-start", round=1, name="Advisors")
    tasks = [
        run_advisor_call_recorded(
            recorder,
            ADVISORS[i]["id"],
            1,
            assignments[i],
            fallbacks_for(assignments[i], available),
            build_advisor_prompt(ADVISORS[i], question, language),
            cwd,
            ADVISORS[i]["name"],
        )
        for i in range(5)
    ]
    advisor_calls = await asyncio.gather(*tasks)
    recorder.emit("round-end", round=1)
    recorder.emit_moderate("r1-to-r2")

    advisor_responses = [
        {
            "advisor": ADVISORS[i]["name"],
            "primary": assignments[i],
            "used_cli": advisor_calls[i]["used_cli"],
            "status": advisor_calls[i]["status"],
            "response": advisor_calls[i]["text"],
            "attempts": advisor_calls[i]["attempts"],
        }
        for i in range(5)
    ]

    # ── Step 2: Peer review (parallel, anonymized) ──
    print()
    print("── [2/4] Peer review (parallel) ────────────────────────────")
    letters = ["A", "B", "C", "D", "E"]
    order = list(range(5))
    random.shuffle(order)
    anon_map = {letters[pos]: ADVISORS[order[pos]]["name"] for pos in range(5)}
    anon_responses = {letters[pos]: advisor_responses[order[pos]]["response"] for pos in range(5)}

    recorder.emit("round-start", round=2, name="Peer Review")
    review_tasks = [
        run_advisor_call_recorded(
            recorder,
            ADVISORS[i]["id"],
            2,
            assignments[i],
            fallbacks_for(assignments[i], available),
            build_reviewer_prompt(question, anon_responses, language),
            cwd,
            f"Reviewer {i+1}",
        )
        for i in range(5)
    ]
    review_calls = list(await asyncio.gather(*review_tasks))
    recorder.emit("round-end", round=2)
    recorder.emit_moderate("r2-to-r3")
    peer_reviews = [
        {
            "label": f"Reviewer {i+1}",
            "primary": assignments[i],
            "used_cli": review_calls[i]["used_cli"],
            "status": review_calls[i]["status"],
            "response": review_calls[i]["text"],
            "attempts": review_calls[i]["attempts"],
        }
        for i in range(5)
    ]

    # ── Step 3: Rebuttals (parallel; each advisor sees others + reviews) ──
    print()
    print("── [3/4] Rebuttals (parallel) ──────────────────────────────")
    recorder.emit("round-start", round=3, name="Rebuttals")
    rebuttal_tasks = [
        run_advisor_call_recorded(
            recorder,
            ADVISORS[i]["id"],
            3,
            assignments[i],
            fallbacks_for(assignments[i], available),
            build_rebuttal_prompt(
                ADVISORS[i],
                question,
                advisor_responses[i]["response"],
                [advisor_responses[j] for j in range(5) if j != i],
                [r["response"] for r in peer_reviews],
                language,
            ),
            cwd,
            f"{ADVISORS[i]['name']} (rebuttal)",
        )
        for i in range(5)
    ]
    rebuttal_calls = list(await asyncio.gather(*rebuttal_tasks))
    recorder.emit("round-end", round=3)
    recorder.emit_moderate("r3-to-r4")
    rebuttals = [
        {
            "advisor": ADVISORS[i]["name"],
            "primary": assignments[i],
            "used_cli": rebuttal_calls[i]["used_cli"],
            "status": rebuttal_calls[i]["status"],
            "response": rebuttal_calls[i]["text"],
            "attempts": rebuttal_calls[i]["attempts"],
        }
        for i in range(5)
    ]

    # ── Step 4: Chairman ──
    print()
    print("── [4/4] Chairman synthesis ─────────────────────────────────")
    recorder.emit("round-start", round=4, name="Chairman Verdict")
    verdict_call_raw = await run_chairman_call_recorded(
        recorder,
        chairman_primary,
        chairman_fallbacks,
        build_chairman_prompt(
            question,
            advisor_responses,
            [r["response"] for r in peer_reviews],
            rebuttals,
            language,
        ),
        cwd,
    )
    recorder.emit("round-end", round=4)
    verdict_call = {
        "label": "Chairman",
        "primary": chairman_primary,
        "used_cli": verdict_call_raw["used_cli"],
        "status": verdict_call_raw["status"],
        "response": verdict_call_raw["text"],
        "attempts": verdict_call_raw["attempts"],
    }

    # ── Reliability summary ──
    all_calls = advisor_responses + peer_reviews + rebuttals + [verdict_call]
    success_n = sum(1 for c in all_calls if c["status"] == "success")
    recovered_n = sum(1 for c in all_calls if c["status"] == "recovered")
    failed_n = sum(1 for c in all_calls if c["status"] == "failed")
    total_n = len(all_calls)

    print()
    print("── Reliability ─────────────────────────────────────────────")
    print(f"  ✓ {success_n}/{total_n} primary CLI calls succeeded")
    if recovered_n:
        print(f"  ⚠ {recovered_n}/{total_n} recovered via fallback")
    if failed_n:
        print(f"  ✗ {failed_n}/{total_n} fully failed")

    # ── Outputs ──
    print()
    print("── Saving outputs ───────────────────────────────────────────")
    html_path = Path(cwd) / f"council-report-{timestamp}.html"
    md_path = Path(cwd) / f"council-transcript-{timestamp}.md"
    timeline_path = Path(timeline_out) if timeline_out else (Path(cwd) / f"council-timeline-{timestamp}.json")

    html_path.write_text(
        generate_html_report(question, advisor_responses, peer_reviews, rebuttals, verdict_call, timestamp)
    )
    md_path.write_text(
        generate_transcript(question, question, language, advisor_responses, anon_map, peer_reviews, rebuttals, verdict_call, timestamp)
    )

    # ── Timeline JSON (M3.A) ──
    recorder.emit(
        "session-end",
        session_id=recorder.session_id,
        total_duration_sec=time.time() - recorder.start_wall,
        stats={
            "total_calls": total_n,
            "success": success_n,
            "recovered": recovered_n,
            "failed": failed_n,
        },
        report_path=str(html_path),
        transcript_path=str(md_path),
    )
    recorder.save(timeline_path)

    # ── Chamber Report (M3.D): self-contained 動畫重播 HTML ──
    chamber_path = Path(cwd) / f"council-chamber-{timestamp}.html"
    try:
        layer2 = build_chamber_timeline_layer2(recorder)
        chamber_html = generate_chamber_report(layer2, timestamp)
        if chamber_html:
            chamber_path.write_text(chamber_html)
    except Exception as e:
        chamber_html = ""
        print(f"  ⚠ Chamber report 失敗: {e}")

    print(f"  ✓ Report     → {html_path.name}")
    print(f"  ✓ Transcript → {md_path.name}")
    print(f"  ✓ Timeline   → {timeline_path.name}")
    if chamber_html:
        print(f"  ✓ Chamber    → {chamber_path.name}  (pixel 動畫重播)")

    # 預設開 chamber report，沒有 chamber 則開純文字 report
    open_path = chamber_path if chamber_html else html_path
    os.system(f"open '{open_path}'")

    print()
    print("═" * 60)
    print("VERDICT")
    print("═" * 60)
    print(verdict_call["response"])
    print("═" * 60)
    print()


# ─── Entry Point ──────────────────────────────────────────────────────────────

def main() -> None:
    args = sys.argv[1:]

    if "--list-clis" in args:
        available = detect_available_clis()
        print("Available CLIs:")
        for cli in ["claude", "gemini", "codex"]:
            mark = "✓" if cli in available else "✗"
            print(f"  {mark} {cli}")
        return

    # 解析 --timeline-out PATH
    timeline_out = None
    if "--timeline-out" in args:
        idx = args.index("--timeline-out")
        if idx + 1 >= len(args):
            print("Error: --timeline-out requires a path argument")
            sys.exit(1)
        timeline_out = args[idx + 1]
        args = args[:idx] + args[idx + 2 :]

    # 解析 --chamber-port PORT
    chamber_port = 7878
    if "--chamber-port" in args:
        idx = args.index("--chamber-port")
        if idx + 1 >= len(args):
            print("Error: --chamber-port requires a number")
            sys.exit(1)
        try:
            chamber_port = int(args[idx + 1])
        except ValueError:
            print(f"Error: invalid port {args[idx + 1]}")
            sys.exit(1)
        args = args[:idx] + args[idx + 2 :]

    # 解析 --chamber / --chamber-only flags
    chamber_mode = False
    chamber_only = False
    if "--chamber-only" in args:
        chamber_only = True
        chamber_mode = True
        args = [a for a in args if a != "--chamber-only"]
    if "--chamber" in args:
        chamber_mode = True
        args = [a for a in args if a != "--chamber"]

    # === Chamber 模式 ===
    if chamber_mode:
        server = ChamberServer(port=chamber_port)
        try:
            server.start()
        except OSError as e:
            print(f"✗ 無法開啟 chamber server on port {chamber_port}: {e}")
            sys.exit(1)
        url = f"http://localhost:{chamber_port}"
        print(f"Chamber server: {url}")
        # 自動開瀏覽器
        try:
            os.system(f"open '{url}'")
        except Exception:
            pass

        # 取得議題
        if chamber_only:
            # 等 browser 提交議題
            print("Waiting for question from browser...")
            try:
                server.question_event.wait()
            except KeyboardInterrupt:
                server.stop()
                sys.exit(0)
            question = server.pending_question or ""
        else:
            # 從 CLI / stdin 取
            if args:
                question = " ".join(args)
            elif not sys.stdin.isatty():
                question = sys.stdin.read().strip()
            else:
                print("Usage: council --chamber \"your question\"")
                server.stop()
                sys.exit(1)

        if not question:
            print("Error: empty question")
            server.stop()
            sys.exit(1)

        try:
            asyncio.run(run_council(question, timeline_out=timeline_out, chamber_server=server))
        finally:
            # 多留 5 秒讓 browser 把最後 events 處理完
            print("\nChamber server will close in 5s...")
            time.sleep(5)
            server.stop()
        return

    # === 既有非 chamber 模式 ===
    if args:
        question = " ".join(args)
    elif not sys.stdin.isatty():
        question = sys.stdin.read().strip()
    else:
        print("Usage:")
        print('  council "your question here"')
        print('  echo "your question" | council')
        print("  council --list-clis")
        print("  council --timeline-out path.json \"...\"")
        print("  council --chamber \"...\"           (Live SSE + 瀏覽器看戲)")
        print("  council --chamber-only             (等 browser 提交議題)")
        print("  council --chamber-port 7878 ...    (自訂 SSE port)")
        sys.exit(1)

    if not question:
        print("Error: empty question")
        sys.exit(1)

    asyncio.run(run_council(question, timeline_out=timeline_out))


if __name__ == "__main__":
    main()
