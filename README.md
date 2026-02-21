# AI Idea Review Board

Run a structured, multi-model startup-idea review with a fixed three-round process:

1. Round 1: Gemini, Opus, and Codex propose independently.
2. Round 2: They cross-review and score all proposals.
3. Round 3: They synthesize final recommendations.
4. The app assembles a board packet and implementation plan.
5. Optional milestone build outputs are generated as text artifacts.

Prompt templates are loaded directly from `prompts.md` at runtime.

## Why this project

- Forces independent first-pass thinking before convergence.
- Produces auditable artifacts for each stage.
- Applies quality gates and retries to reduce weak outputs.
- Keeps prompt text as source-controlled configuration.

## Requirements

- Python 3.11+
- An OpenRouter API key for real-provider runs

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e ".[dev]"
```

## Quick start

1. Set credentials:

```bash
export OPENROUTER_API_KEY="your_key_here"
```

2. Run with an idea file:

```bash
idea-board --idea-file idea.txt --config board_config.example.json
```

3. Or pass inline idea text:

```bash
idea-board --idea "Your 2-5 sentence idea brief" --config board_config.example.json
```

## Common commands

Run with local mock providers:

```bash
idea-board --idea-file idea.txt --config board_config.mock.json
```

Stop after board packet + implementation plan:

```bash
idea-board --idea-file idea.txt --config board_config.example.json --skip-build
```

CLI help:

```bash
idea-board --help
```

Run tests:

```bash
pytest
```

## Configuration

- `board_config.example.json`: real-provider setup via OpenRouter
- `board_config.mock.json`: offline/mock setup for local development
- `prompts.md`: prompt templates and role framings (runtime source of truth)

Optional OpenRouter headers:

- `OPENROUTER_HTTP_REFERER`
- `OPENROUTER_X_TITLE`

## Output layout

Each run writes artifacts under `runs/<timestamp>/`:

- `idea_brief.md`
- `manifest.json`
- `quality_report.json`
- `round1/*.md`, `round2/*.md`, `round3/*.md`
- `r1Bundle.xml`, `r2Bundle.xml`, `r3Bundle.xml`
- `board_packet.md`
- `implementation_plan.md`
- `milestones/milestone-*.md` (unless `--skip-build`)
- `calls/<stage>/<member>/attempt-*/` with request/response/meta/output artifacts

## Reliability and hardening

- Retry on transient provider failures
- Required-heading validation for key outputs
- One automatic retry on validation failures
- Round 2 quality heuristics to reduce shallow/uniform critique
- Per-call artifact capture for debugging and reproducibility

## Project structure

- `src/idea_board/`: orchestration and provider code
- `tests/`: unit tests
- `workflow-map.md`: end-to-end flow definition
- `idea-intent.md`: system intent and principles

## Notes for publishing

This repository includes a `.gitignore` that excludes local/private artifacts by default, including:

- `runs/`
- `ideas/`
- `idea.txt`
- virtualenvs, caches, and packaging build artifacts
