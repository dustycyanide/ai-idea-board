# Architecture

## What this system is

A CLI tool that runs a multi-model idea review process. You give it an idea brief; it runs three AI models through three structured rounds and produces a board packet and implementation plan.

## High-level flow

```
User provides idea brief
        │
        ▼
Round 1 — 3 models work independently, no shared context
        │
        ▼
Round 2 — 3 models cross-review all Round 1 proposals, score and rank
        │
        ▼
Round 3 — 3 models synthesize, identify consensus/disagreements, produce handoff
        │
        ▼
Board packet assembly (single synthesizer call)
        │
        ▼
Implementation plan (Codex reads board packet, produces milestoned plan)
        │
        ▼
Optional milestone build outputs
```

Full step-by-step trace with prompt variable names: `workflow-map.md`.

## Layers

**CLI** (`cli.py`) — argument parsing and run invocation. Entry point for `idea-board`.

**Orchestrator** (`orchestrator.py`) — drives the round sequence, fans out parallel provider calls, collects results, runs quality validation, and writes all artifacts to the run directory.

**Providers** (`providers.py`) — provider abstraction. Handles HTTP calls to OpenRouter (or mock providers). Each call captures its full request/response/output to `calls/<stage>/<member>/attempt-*/`.

**Prompt library** (`prompt_library.py`) — loads and resolves templates from `prompts.md`. Prompt text is not inline in code; it lives in source-controlled `prompts.md`.

**Quality** (`quality.py`) — heading validation (ensures required sections are present) and Round 2 quality heuristics (detects weak/uniform critique patterns, triggers one retry if needed).

**Config** (`config.py`) — loads `board_config.*.json`. Provider/model selection is config-driven; changing models doesn't require code changes.

**Types** (`types.py`) — shared data types across the system.

## Config-driven model selection

Which models run as Gemini, Opus, and Codex is controlled by `board_config.*.json`. The roles are logical — "Gemini", "Opus", "Codex" refer to board positions, not necessarily literal models. See `board_config.example.json` for the real-provider mapping.

## Artifact capture

Every LLM call writes to:

```
runs/<timestamp>/calls/<stage>/<member>/attempt-<n>/
├── prompt.txt
├── request.json
├── response.json
├── meta.json
└── output.md
```

`manifest.json` at the run root captures prompt hashes, config, and hardening policy — enough to reproduce any run exactly.

## Quality gates

- Required heading validation is enforced on all major stage outputs.
- Validation failures retry once per call.
- Round 2 has an additional quality heuristic pass. If weak/uniform critique is detected, that call retries once.
- Transient provider errors retry automatically.

## Independence constraint

Round 1 independence is structurally enforced — each model receives only the idea brief, nothing else. The value of the board depends on genuinely separate starting points. This is not a suggestion; it's a hard constraint in the orchestrator.
