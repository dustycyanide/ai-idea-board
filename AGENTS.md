# AI Idea Review Board — Agent Guide

## What This App Is

This project runs a structured multi-model review process for a startup idea:

1. Round 1: Gemini, Opus, and Codex propose independently.
2. Round 2: They cross-review and score all proposals.
3. Round 3: They synthesize final recommendations.
4. Board packet assembly + implementation plan.
5. Optional milestone build outputs (text outputs, not auto-written source files).

Prompt templates are loaded directly from `prompts.md` at runtime.
Do not change prompt wording unless intentionally updating system behavior.

## Quick Run (OpenRouter, Single Key)

From the project root:

```bash
export OPENROUTER_API_KEY="your_key_here"
idea-board --idea-file idea.txt --config board_config.example.json
```

If you prefer inline text instead of a file:

```bash
idea-board --idea "Your 2-5 sentence idea brief" --config board_config.example.json
```

## Add a New Idea

Create a new markdown or text file anywhere (recommended under `ideas/`):

```bash
mkdir -p ideas
cat > ideas/my-next-idea.md <<'EOF_IDEA'
What problem does this solve?
Who is it for?
What constraints exist (time/tools/team/known limits)?
What does success look like?
EOF_IDEA
```

Run it:

```bash
idea-board --idea-file ideas/my-next-idea.md --config board_config.example.json
```

## Useful Run Variants

- Stop after board packet + implementation plan:

```bash
idea-board --idea-file ideas/my-next-idea.md --config board_config.example.json --skip-build
```

- Local/offline dry run with mock models:

```bash
idea-board --idea-file ideas/my-next-idea.md --config board_config.mock.json
```

## Output Structure

Each run creates `runs/<timestamp>/` with:

- `idea_brief.md`
- `manifest.json` (prompt hashes, config, hardening policy)
- `quality_report.json` (validation/retry details)
- `round1/*.md`, `round2/*.md`, `round3/*.md`
- `r1Bundle.xml`, `r2Bundle.xml`, `r3Bundle.xml`
- `board_packet.md`
- `implementation_plan.md`
- `milestones/milestone-*.md` (unless `--skip-build`)
- `calls/<stage>/<member>/attempt-*/` with:
  - `prompt.txt`
  - `request.json`
  - `response.json`
  - `meta.json`
  - `output.md`

## Key Files

- `prompts.md` — source of all prompt templates and role framings
- `workflow-map.md` — end-to-end flow definition
- `idea-intent.md` — system intent and principles
- `board_config.example.json` — real-provider config (OpenRouter)
- `board_config.mock.json` — mock-provider config

## Troubleshooting

- Missing key:
  - `OPENROUTER_API_KEY` must be set for `board_config.example.json`.
- Validation retries:
  - Check `quality_report.json` and `calls/.../attempt-*` for details.
- Provider errors:
  - Transient failures are auto-retried; final failures are surfaced with context.
