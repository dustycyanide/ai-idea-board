# Core Beliefs

These are the design principles that drove how this system was built. They explain the "why" behind choices that might otherwise look like over-engineering.

## Independence in Round 1 is non-negotiable

If models see each other's work before Round 1 is complete, the whole value of the board collapses into groupthink. Three separate starting points is the point. The orchestrator enforces this structurally — Round 2 doesn't start until all Round 1 calls are complete, and Round 1 calls receive only the idea brief.

## Disagreement is a feature, not a failure

If the board reaches easy consensus, it likely means the idea wasn't explored deeply enough. Round 3 is designed to surface genuine disagreements clearly, not smooth them over. The board packet names what wasn't resolved and why — the implementer needs to know where real uncertainty lives.

## The board informs; it doesn't decide

The board produces the best possible input for a decision — it doesn't make the decision automatically. After the board, there's still a human (or Codex) who commits to a direction. The board packet is an input, not an answer.

## Scoring serves the discussion, not the other way around

The scorecards in Round 2 exist to force explicit reasoning, not to produce a number. If a model's written reasoning contradicts its scores, the reasoning is what matters. Scores are a tool.

## Validate the highest-risk assumption first

Whatever gets built first should be designed to validate the thing most likely to invalidate the whole plan. The implementation plan's first milestone is always the highest-risk assumption from the board's handoff. Build to learn before building to ship.

## Prompt text is configuration, not code

All prompt templates live in `prompts.md`, version-controlled alongside the code. This makes prompt changes visible in git history, auditable, and reviewable. Do not move prompt text inline into code.

## Every call is an artifact

Full request/response/output capture for every LLM call is not optional. Debugging a bad output, reproducing a run, or understanding a retry all require it. The `calls/` directory is the ground truth of what actually happened.
