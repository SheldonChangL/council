# LLM Council

Multi-model decision analysis tool. Run any question through 5 AI advisors (Contrarian, First Principles Thinker, Expansionist, Outsider, Executor), have them peer-review each other anonymously, **argue back in a rebuttal round**, then have a Chairman synthesize the final verdict.

Adapted from [Andrej Karpathy's LLM Council](https://x.com/karpathy) methodology. Uses Claude, Gemini, and Codex CLIs as different advisor voices — with automatic retry and cross-CLI fallback so a single failing CLI doesn't kill the session.

## Install

```bash
pipx install git+https://github.com/SheldonChangL/council
```

## Usage

```bash
council "Should I launch a $97 workshop or a $497 course?"
council "怎麼設計多台無人機透過 BLE 互相回報座標？"
echo "my question" | council
council --list-clis
```

## How it works

1. **Round 1 — Advisors** (5 parallel calls). Each advisor argues from their assigned angle (350–550 words). No hedging.
2. **Round 2 — Peer Review** (5 parallel calls, responses anonymized A–E). Each reviewer flags the strongest response, the biggest blind spot, and what everyone missed.
3. **Round 3 — Rebuttals** (5 parallel calls). Each advisor sees the other four and all five reviews, then concedes specific criticisms, pushes back where they disagree, counter-attacks one peer by name, and sharpens their stance.
4. **Chairman synthesis** (1 call). Outputs *Where the Council Agrees / Clashes*, *Blind Spots*, a *Deep Dive* on the biggest unresolved tension, *Recommendation*, and *The One Thing to Do First*.

Total: 16 LLM calls per session, mostly parallel — typical runtime 1–2 minutes.

## Resilience

- Each call retries the primary CLI once on empty/error, then falls back to other available CLIs in order (`claude → gemini → codex`).
- Chairman selects the best available CLI dynamically — no single point of failure.
- Empty stdout, non-zero exit codes, and stderr tail are captured and surfaced in the report, so you see exactly which call failed and why.

## Language

The question's language is auto-detected (Traditional Chinese vs English by CJK ratio). All prompts and outputs honor that language.

## Requirements

At least one of:
- [Claude CLI](https://claude.ai/code)
- [Gemini CLI](https://github.com/google-gemini/gemini-cli)
- [Codex CLI](https://github.com/openai/codex)

## Output

Each session generates two files in the current directory:

- `council-report-[timestamp].html` — opens automatically. Includes a *Council Pulse* (5 dots showing per-advisor call health), the full verdict with Deep Dive, collapsible per-round views, and a *Reliability* ledger of every CLI attempt.
- `council-transcript-[timestamp].md` — full transcript: every round, the anonymization map, and per-attempt status with stderr tail for any failures.

## Troubleshooting

**`claude` returns empty / errors out**: Recent versions of Claude CLI require `--verbose` when combined with `-p --output-format stream-json`. This flag is already wired in. To verify your install: `claude -p hi --output-format stream-json --verbose`.

**No CLIs detected**: `council --list-clis` shows which of claude/gemini/codex are on PATH.
