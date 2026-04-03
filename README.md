# LLM Council

Multi-model decision analysis tool. Run any question through 5 AI advisors (Contrarian, First Principles Thinker, Expansionist, Outsider, Executor), have them peer-review each other anonymously, then synthesize a final verdict.

Adapted from [Andrej Karpathy's LLM Council](https://x.com/karpathy) methodology. Uses Claude, Gemini, and Codex CLIs as different advisor voices.

## Install

```bash
pipx install git+https://github.com/SheldonChangL/council
```

## Usage

```bash
council "Should I launch a $97 workshop or a $497 course?"
echo "my question" | council
council --list-clis
```

## Requirements

At least one of:
- [Claude CLI](https://claude.ai/code)
- [Gemini CLI](https://github.com/google-gemini/gemini-cli)
- [Codex CLI](https://github.com/openai/codex)

## Output

Each session generates two files in the current directory:

- `council-report-[timestamp].html` — visual report, opens automatically
- `council-transcript-[timestamp].md` — full transcript with all advisor responses

## How it works

1. **5 advisors** analyze your question independently (in parallel)
2. **Peer review** — responses are anonymized and each advisor reviews all others
3. **Chairman** synthesizes everything into a final verdict with clear recommendation
