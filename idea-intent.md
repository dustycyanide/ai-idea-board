# Multi-Model Idea Board — Intent Document

## Purpose

This system exists to separate two distinct modes of work: **thinking** and **building**.

When a new idea is introduced, the best outcome comes from genuinely exploring it before committing to an approach. This system routes an idea through a structured discussion between three AI models — Gemini, Opus, and Codex — each bringing independent perspective, then converging on a direction. Once a direction is chosen, Codex takes that output and moves into planning and implementation.

The system is invoked manually. Everything that happens after invocation is automated.

---

## The Three Models and Their Roles

**Gemini** is a strong independent thinker on ideas and approaches. It participates in the board as a peer reviewer and proposer.

**Opus** is a rigorous analytical reasoner. It participates in the board as a peer reviewer and proposer.

**Codex** is the builder. It participates in the board as a peer reviewer and proposer, but its most important role comes after the board concludes: it takes the collective output and turns it into a concrete plan, then implements that plan.

All three models are peers during the board. After the board, Codex is the executor.

---

## Workflow Overview

The workflow has four stages:

1. **Idea Input** — A human provides an idea brief and manually invokes the system.
2. **Round 1: Independent Proposals** — All three models independently develop their own proposed approach to the idea, without seeing each other's work.
3. **Round 2: Cross-Review and Scoring** — All three models read the other two proposals, share what they found interesting or concerning, update their own thinking, and score all three approaches.
4. **Round 3: Final Synthesis** — All three models read all Round 2 outputs and produce a final recommendation. The board then produces a collective summary: what was agreed on, what was disagreed on, and what Codex should do next.

After Round 3, Codex produces an implementation plan and begins building.

---

## The Idea Brief

When the system is invoked, the human provides an idea brief. A good idea brief answers:

- What problem does this solve?
- Who is it for?
- What constraints exist? (time, tools, team, known limitations)
- What does success look like?

The brief does not need to be long. Two to five sentences is enough. The models will work with whatever is provided, but more context produces better output.

---

## Round 1: Independent Proposals

Each model receives the idea brief and nothing else. They do not see each other's work. Each model produces a response covering:

**Thesis** — A single clear statement of the approach they recommend and why it is the right one.

**Approach** — Five to eight concrete, sequential steps. Steps should be specific about decisions, not just categories of work.

**Why This Can Win** — What properties of this approach make it stronger than the obvious alternatives?

**Risks and Failure Modes** — The top three to five risks. For each: what the failure looks like, how likely it is, and a specific mitigation — not generic advice.

**Assumptions to Validate** — What the model is treating as true that could be wrong. Three to five explicit assumptions.

---

## Round 2: Cross-Review and Scoring

Each model receives all three Round 1 proposals — including its own — and produces a response covering:

**What I Learned From Peers** — What was genuinely strong, novel, or surprising in the other two proposals? Be specific. Generic praise is not useful.

**How I Updated My Approach** — What changed in the model's own thinking as a result of reading the others? Or, if nothing changed, why not? The model should defend its position or update it — not do both vaguely.

**Score Highlights** — A short narrative explaining what drove the high and low scores before presenting the numbers.

**Scorecard** — Each model scores all three proposals (including its own) across six criteria, each on a scale of 1 to 10:

- **Problem Fit** — Does this approach actually solve the stated problem?
- **Feasibility** — Can this realistically be built given the constraints?
- **Risk Profile** — How well does this approach anticipate and mitigate failure?
- **Speed to Value** — How quickly does this produce something meaningful?
- **Maintainability** — How easy is this to extend, debug, or hand off?
- **Differentiation** — Does this approach do something genuinely better than the alternatives?

Scoring anchors:

- 1–3: Fundamentally flawed or inapplicable
- 4–5: Workable but with significant gaps
- 6–7: Solid, with manageable tradeoffs
- 8–9: Strong, well-justified, low residual risk
- 10: Reserved for exceptional cases

Each model also produces a ranking of all three approaches with a short rationale for each placement.

---

## Round 3: Final Synthesis

Each model receives all Round 1 and Round 2 outputs from all three models, plus its own prior outputs. Each model produces a final response covering:

**Updated Recommendation** — The model's final recommended approach, incorporating everything from all three rounds.

**What Changed Since Round 1** — Specifically what peer review revealed that shifted thinking.

**Final Ranked Approaches** — All three approaches ranked, with two to three sentences of rationale per approach.

**Consensus Points** — Where all three models converged. Specific agreements, not summaries.

**Disagreement Points** — Where the board genuinely diverged. These should be named clearly and not softened. The implementer needs to know where real uncertainty lives.

**Implementation Handoff** — The top five prioritized actions for Codex to take. Plus: the single highest-risk assumption that should be validated before building begins.

---

## The Board Packet

After all three Round 3 outputs are produced, a board packet is assembled. This is the collective summary of the entire session and is what Codex uses to move into implementation. It contains:

- A summary of where all three models agreed
- A summary of where they disagreed and why the disagreement was not resolved
- The final ranked direction
- The implementation handoff (the prioritized action list and the top assumption to validate)

The board packet should read as a single coherent document, not three separate outputs stapled together.

---

## After the Board: Codex Implements

Codex reads the board packet and produces:

1. **A concrete implementation plan** — broken into milestones, with the first milestone being the validation of the highest-risk assumption identified in the handoff.
2. **The implementation itself** — Codex builds the plan into working code.

---

## Principles

**Independence in Round 1 is non-negotiable.** If models see each other's work before Round 1 is complete, the value of the board collapses into groupthink. The whole point is three genuinely separate starting points.

**Disagreement is valuable, not a failure.** If the board reaches easy consensus, it likely means the idea was not explored deeply enough. Disagreements in Round 3 should be surfaced clearly, not smoothed over.

**The board informs; Codex decides.** After the board, there is still a decision to make. The board produces the best possible input for that decision — it does not make the decision automatically. Codex (or the human) takes the board packet and commits to a direction.

**Scoring serves the discussion, not the other way around.** The scorecards are a tool to force explicit reasoning. They are not the output. If a model's written reasoning contradicts its scores, the reasoning is what matters.

**The highest-risk assumption comes first.** Whatever Codex builds first should be designed to validate the thing most likely to invalidate the whole plan. Build to learn before building to ship.
