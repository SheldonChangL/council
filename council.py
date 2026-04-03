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
import json
import os
import random
import shutil
import sys
from datetime import datetime
from pathlib import Path


# ─── Advisor Definitions ──────────────────────────────────────────────────────

ADVISORS = [
    {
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


def pick_chairman_cli(available: list[str]) -> str:
    for preferred in ["claude", "gemini", "codex"]:
        if preferred in available:
            return preferred
    return available[0]


# ─── Async CLI Runner ─────────────────────────────────────────────────────────

async def run_cli(cli_name: str, prompt: str, cwd: str, label: str = "") -> str:
    config = CLI_CONFIGS[cli_name]
    env = {**os.environ, **config["env"]}

    if label:
        print(f"  • {label} [{cli_name}]...", flush=True)

    try:
        proc = await asyncio.create_subprocess_exec(
            config["binary"], *config["args"](cwd),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            cwd=cwd,
        )
        stdout, stderr = await proc.communicate(input=prompt.encode())
        parsed = PARSERS[cli_name](stdout.decode())

        if label:
            preview = parsed[:60].replace("\n", " ")
            print(f"  ✓ {label} — {preview}...", flush=True)

        return parsed if parsed else f"[{cli_name} returned empty response]"

    except Exception as e:
        msg = f"[Error from {cli_name}: {e}]"
        if label:
            print(f"  ✗ {label}: {e}", flush=True)
        return msg


# ─── Prompt Templates ─────────────────────────────────────────────────────────

def build_advisor_prompt(advisor: dict, framed_question: str) -> str:
    return f"""You are {advisor['name']} on an LLM Council.

Your thinking style: {advisor['style']}

A user has brought this question to the council:

---
{framed_question}
---

Respond from your perspective. Be direct and specific. Don't hedge or try to be balanced. Lean fully into your assigned angle. The other advisors will cover the angles you're not covering.

Keep your response between 150-300 words. No preamble. Go straight into your analysis."""


def build_reviewer_prompt(framed_question: str, anon_responses: dict) -> str:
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

Keep your review under 200 words. Be direct."""


def build_chairman_prompt(framed_question: str, advisor_responses: list[dict], peer_reviews: list[str]) -> str:
    advisor_blocks = "\n\n".join(
        f"**{r['advisor']}:**\n{r['response']}" for r in advisor_responses
    )
    review_blocks = "\n\n---\n\n".join(peer_reviews)
    return f"""You are the Chairman of an LLM Council. Your job is to synthesize the work of 5 advisors and their peer reviews into a final verdict.

The question brought to the council:

---
{framed_question}
---

ADVISOR RESPONSES:

{advisor_blocks}

PEER REVIEWS:

{review_blocks}

Produce the council verdict using this exact structure:

## Where the Council Agrees
[Points multiple advisors converged on independently. These are high-confidence signals.]

## Where the Council Clashes
[Genuine disagreements. Present both sides. Explain why reasonable advisors disagree.]

## Blind Spots the Council Caught
[Things that only emerged through peer review. Things individual advisors missed that others flagged.]

## The Recommendation
[A clear, direct recommendation. Not "it depends." A real answer with reasoning.]

## The One Thing to Do First
[A single concrete next step. Not a list. One thing.]

Be direct. Don't hedge."""


# ─── HTML Report ──────────────────────────────────────────────────────────────

ADVISOR_COLORS = ["#4f46e5", "#0891b2", "#059669", "#d97706", "#dc2626"]


def md_to_html(text: str) -> str:
    """Minimal markdown-to-HTML: headers and line breaks."""
    lines = []
    for line in text.split("\n"):
        if line.startswith("## "):
            lines.append(f"<h3>{line[3:]}</h3>")
        elif line.startswith("### "):
            lines.append(f"<h4>{line[4:]}</h4>")
        elif line.strip() == "":
            lines.append("<br>")
        else:
            lines.append(f"{line}<br>")
    return "\n".join(lines)


def generate_html_report(
    question: str,
    advisor_responses: list[dict],
    peer_reviews: list[str],
    verdict: str,
    timestamp: str,
) -> str:
    advisor_cards = ""
    for i, r in enumerate(advisor_responses):
        color = ADVISOR_COLORS[i]
        safe_response = r["response"].replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
        advisor_cards += f"""
        <div class="card advisor-card" id="adv-{i}">
          <button class="collapsible" onclick="toggle('adv-{i}')" style="border-left:4px solid {color}">
            <span class="adv-name" style="color:{color}">{r['advisor']}</span>
            <span class="badge">{r['cli']}</span>
            <span class="chevron">›</span>
          </button>
          <div class="collapsible-body">
            <p>{safe_response}</p>
          </div>
        </div>"""

    review_items = "".join(
        f'<div class="review-item"><strong>Review {i+1}</strong><p>{r.replace(chr(10), "<br>")}</p></div>'
        for i, r in enumerate(peer_reviews)
    )

    verdict_html = md_to_html(verdict)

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
.verdict-card h2{{font-size:18px;font-weight:700;margin-bottom:18px;color:#0f172a}}
.verdict-card h3{{font-size:14px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:#4f46e5;margin:20px 0 6px;padding-top:18px;border-top:1px solid #f1f5f9}}
.verdict-card h3:first-of-type{{border-top:none;padding-top:0;margin-top:0}}
.verdict-card p,.verdict-card br{{color:#374151;font-size:15px}}
.section-title{{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#94a3b8;margin:28px 0 10px}}
.card{{margin-bottom:8px}}
.collapsible{{width:100%;background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:13px 16px;cursor:pointer;display:flex;align-items:center;gap:10px;text-align:left;font-size:14px;font-weight:600;transition:background .15s}}
.collapsible:hover{{background:#f8fafc}}
.adv-name{{flex:1}}
.badge{{background:#f1f5f9;color:#64748b;font-size:11px;padding:2px 8px;border-radius:100px;font-family:monospace}}
.chevron{{color:#cbd5e1;font-size:18px;line-height:1;transition:transform .2s}}
.open .chevron{{transform:rotate(90deg)}}
.collapsible-body{{display:none;background:#fff;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 8px 8px;padding:18px 20px;margin-top:-8px;font-size:14px;color:#374151}}
.review-item{{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:14px 18px;margin-bottom:8px}}
.review-item strong{{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#94a3b8;margin-bottom:6px}}
.review-item p{{font-size:14px;color:#374151}}
.footer{{text-align:center;font-size:12px;color:#94a3b8;margin-top:48px;padding-top:20px;border-top:1px solid #e2e8f0}}
</style>
</head>
<body>
<div class="wrap">
  <div class="label">Council Report &middot; {timestamp}</div>
  <div class="question-box">{question}</div>

  <div class="verdict-card">
    <h2>Chairman's Verdict</h2>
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

def generate_transcript(
    question: str,
    framed_question: str,
    advisor_responses: list[dict],
    anon_map: dict,
    peer_reviews: list[str],
    verdict: str,
    timestamp: str,
) -> str:
    advisor_blocks = "\n\n".join(
        f"### {r['advisor']} [{r['cli']}]\n\n{r['response']}" for r in advisor_responses
    )
    anon_reveal = "\n".join(f"- {k} = {v}" for k, v in anon_map.items())
    review_blocks = "\n\n---\n\n".join(f"**Review {i+1}:**\n\n{r}" for i, r in enumerate(peer_reviews))

    return f"""# Council Transcript
*{timestamp}*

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

## Chairman's Verdict

{verdict}
"""


# ─── Main Council Session ─────────────────────────────────────────────────────

async def run_council(question: str) -> None:
    cwd = str(Path.cwd())
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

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
    chairman_cli = pick_chairman_cli(available)

    print(f"Chairman      : {chairman_cli}")
    for i, adv in enumerate(ADVISORS):
        print(f"  {adv['name']:<28} → {assignments[i]}")
    print()
    print(f"Question: {question[:80]}{'...' if len(question) > 80 else ''}")
    print()

    # ── Step 1: Advisors (parallel) ──
    print("── [1/3] Advisors (parallel) ───────────────────────────────")
    tasks = [
        run_cli(assignments[i], build_advisor_prompt(ADVISORS[i], question), cwd, label=ADVISORS[i]["name"])
        for i in range(5)
    ]
    advisor_texts = await asyncio.gather(*tasks)

    advisor_responses = [
        {"advisor": ADVISORS[i]["name"], "cli": assignments[i], "response": advisor_texts[i]}
        for i in range(5)
    ]

    # ── Step 2: Peer review (parallel, anonymized) ──
    print()
    print("── [2/3] Peer review (parallel) ────────────────────────────")
    letters = ["A", "B", "C", "D", "E"]
    order = list(range(5))
    random.shuffle(order)
    anon_map = {letters[pos]: ADVISORS[order[pos]]["name"] for pos in range(5)}
    anon_responses = {letters[pos]: advisor_texts[order[pos]] for pos in range(5)}

    review_tasks = [
        run_cli(assignments[i], build_reviewer_prompt(question, anon_responses), cwd, label=f"Reviewer {i+1}")
        for i in range(5)
    ]
    peer_reviews = list(await asyncio.gather(*review_tasks))

    # ── Step 3: Chairman ──
    print()
    print("── [3/3] Chairman synthesis ─────────────────────────────────")
    verdict = await run_cli(
        chairman_cli,
        build_chairman_prompt(question, advisor_responses, peer_reviews),
        cwd,
        label=f"Chairman",
    )

    # ── Outputs ──
    print()
    print("── Saving outputs ───────────────────────────────────────────")
    html_path = Path(cwd) / f"council-report-{timestamp}.html"
    md_path = Path(cwd) / f"council-transcript-{timestamp}.md"

    html_path.write_text(
        generate_html_report(question, advisor_responses, peer_reviews, verdict, timestamp)
    )
    md_path.write_text(
        generate_transcript(question, question, advisor_responses, anon_map, peer_reviews, verdict, timestamp)
    )

    print(f"  ✓ Report     → {html_path.name}")
    print(f"  ✓ Transcript → {md_path.name}")

    os.system(f"open '{html_path}'")

    print()
    print("═" * 60)
    print("VERDICT")
    print("═" * 60)
    print(verdict)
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

    if args:
        question = " ".join(args)
    elif not sys.stdin.isatty():
        question = sys.stdin.read().strip()
    else:
        print("Usage:")
        print('  council "your question here"')
        print('  echo "your question" | council')
        print("  council --list-clis")
        sys.exit(1)

    if not question:
        print("Error: empty question")
        sys.exit(1)

    asyncio.run(run_council(question))


if __name__ == "__main__":
    main()
