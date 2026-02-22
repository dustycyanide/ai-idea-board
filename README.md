# AI Idea Review Board

You have a new startup idea. The problem isn't generating ideas — it's stress-testing them honestly before you've committed to anything. This tool does that.

It runs your idea through a structured three-round review between Gemini, Opus, and Codex. They work completely independently in Round 1, cross-examine each other's proposals in Round 2, and converge in Round 3. The output is a board packet you can act on: where they agreed, where they diverged, and a concrete implementation plan ready for Codex to execute.

The whole thing runs unattended. You give it an idea brief, it gives you a board.

## What you get

After a run, everything lands in `runs/<timestamp>/`:

- Three independent proposals, scored and ranked by the board
- A board packet — agreements, disagreements, and final direction
- An implementation plan broken into milestones (first milestone = validate the assumption most likely to kill the idea)
- Optional milestone build drafts

Each call is fully captured under `calls/<stage>/<member>/attempt-*/` with the prompt, request, response, and output — so runs are auditable and reproducible.

## Getting started

Requires Python 3.11+ and an [OpenRouter](https://openrouter.ai) API key.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

```bash
export OPENROUTER_API_KEY="your_key_here"
```

Write a 2–5 sentence idea brief. A good brief answers: what problem does this solve, who is it for, what constraints exist, and what does success look like. Then run it:

```bash
idea-board --idea "Your idea brief here" --config board_config.example.json
```

Or from a file:

```bash
idea-board --idea-file ideas/my-idea.md --config board_config.example.json
```

## Common variants

Skip milestone generation (stop after board packet + implementation plan):

```bash
idea-board --idea-file ideas/my-idea.md --config board_config.example.json --skip-build
```

Offline dry run with mock providers — no API key needed:

```bash
idea-board --idea-file ideas/my-idea.md --config board_config.mock.json
```

Full CLI reference:

```bash
idea-board --help
```

Run tests:

```bash
pytest
```

## Configuration

- `board_config.example.json` — real-provider setup via OpenRouter
- `board_config.mock.json` — offline/mock setup for local development
- `prompts.md` — all prompt templates, version-controlled and loaded at runtime

Optional OpenRouter headers: `OPENROUTER_HTTP_REFERER`, `OPENROUTER_X_TITLE`

---

## If you're an agent

> This section is for agents. If you are a human reading this, everything above is enough to get started.

### What this codebase is

A CLI tool that orchestrates a multi-model idea review process. Three models (Gemini, Opus, Codex) run in parallel through three structured rounds, produce scored proposals, and converge on an implementation handoff. The orchestrator handles provider calls, quality validation, retries, and artifact capture.

### Entry points

- `AGENTS.md` — your primary operational guide. Start here for run commands, output structure, and troubleshooting.
- `idea-intent.md` — design intent and principles behind the system. Read this to understand why things work the way they do.
- `workflow-map.md` — step-by-step data flow with prompt variable names. Reference when tracing a specific stage.
- `prompts.md` — all prompt templates at runtime. Do not modify unless intentionally changing system behavior.

### Codebase orientation

```
src/idea_board/
├── cli.py              # Argument parsing and entry point
├── orchestrator.py     # Round orchestration, fan-out, collection, artifact writing
├── providers.py        # Provider abstraction and HTTP calls
├── prompt_library.py   # Loads and resolves prompts from prompts.md
├── quality.py          # Heading validation and quality heuristics
├── config.py           # Config loading and schema
├── render.py           # Output rendering
└── types.py            # Shared types

tests/                  # Unit tests (pytest)
docs/                   # Knowledge base and Mintlify site
```

### Key conventions

- Prompt templates live in `prompts.md`, not inline in code. Loading is handled by `prompt_library.py`.
- Config files (`board_config.*.json`) control which providers/models are used. Swapping models doesn't require code changes.
- Every LLM call writes its full request, response, and output to `calls/<stage>/<member>/attempt-*/`. Check there first when debugging a bad output.
- Round 2 has a quality gate — weak critique patterns trigger one automatic retry. Details in `quality.py`.
- `manifest.json` in each run directory captures the prompt hashes, config, and hardening policy used. Use this to reproduce a run exactly.

### Adding a new idea

```bash
mkdir -p ideas
cat > ideas/my-idea.md << 'EOF'
What problem does this solve?
Who is it for?
What constraints exist?
What does success look like?
EOF

idea-board --idea-file ideas/my-idea.md --config board_config.example.json
```

### Docs

The `docs/` directory contains:
- Mintlify-based web docs under `guides/` and `reference/`
- Knowledge-base markdown files (`ARCHITECTURE.md`, `design-docs/`, `exec-plans/`) as the agent system of record

See `docs/AGENTS.md` for docs-writing conventions.
