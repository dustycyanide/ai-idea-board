# Multi-Model Idea Board — Prompt Reference

This document contains every prompt used in the system. Each prompt is defined by its variable name, the inputs it receives at runtime, and the full prompt text.

Template variables are denoted with `{{variableName}}` and are injected programmatically before the call is made.

---

## Table of Contents

1. [Role Framing Configuration](#role-framing-configuration)
2. [Round 1 Prompt Template](#round-1-independent-proposals)
3. [Round 2 Prompt Template](#round-2-cross-review-and-scoring)
4. [Round 3 Prompt Template](#round-3-final-synthesis)
5. [Post-Board Prompts](#post-board)
   - `boardPacketAssembly`
   - `codexImplementationPlan`
   - `codexBuild`
6. [Variable Reference](#appendix-variable-reference)

---

## Role Framing Configuration

Role framings are **not part of the prompt templates**. They are configuration values injected into any prompt via the `{{roleFraming}}` variable. This means:

- Any model can receive any role framing
- Multiple models can receive the same role framing
- A single model can be invoked multiple times in parallel, each with a different role framing
- Role framings can be added, removed, or edited without touching the prompt templates

### Bundled Role Framings

The system ships with three default role framings. These are starting points — they can be modified or replaced entirely.

#### `independentThinker`

```
Your role on this board is as an independent thinker — you explore ideas broadly, challenge obvious framings, and look for angles others might miss. You are comfortable proposing unconventional approaches if you believe they are stronger.
```

#### `analyticalReasoner`

```
Your role on this board is as a rigorous analytical reasoner — you stress-test ideas, identify structural weaknesses, and favor approaches with strong logical foundations. You value clarity of reasoning and well-justified tradeoffs over novelty for its own sake.
```

#### `builder`

```
Your role on this board is as the builder — you think in terms of what can actually be constructed, what the implementation path looks like, and where practical complexity hides. You favor approaches that can be built incrementally and validated early.
```

### Configuration Examples

**Default setup** (three models, three different roles):

```json
{
  "boardMembers": [
    { "model": "gemini", "roleFraming": "independentThinker" },
    { "model": "opus", "roleFraming": "analyticalReasoner" },
    { "model": "codex", "roleFraming": "builder" }
  ]
}
```

**All models explore independently with the same lens:**

```json
{
  "boardMembers": [
    { "model": "gemini", "roleFraming": "analyticalReasoner" },
    { "model": "opus", "roleFraming": "analyticalReasoner" },
    { "model": "codex", "roleFraming": "analyticalReasoner" }
  ]
}
```

**One model, three parallel role framings:**

```json
{
  "boardMembers": [
    {
      "model": "opus",
      "roleFraming": "independentThinker",
      "label": "Opus-Explorer"
    },
    {
      "model": "opus",
      "roleFraming": "analyticalReasoner",
      "label": "Opus-Analyst"
    },
    { "model": "opus", "roleFraming": "builder", "label": "Opus-Builder" }
  ]
}
```

**Five board members, custom role framings:**

```json
{
  "boardMembers": [
    { "model": "gemini", "roleFraming": "independentThinker" },
    { "model": "opus", "roleFraming": "analyticalReasoner" },
    { "model": "codex", "roleFraming": "builder" },
    { "model": "gemini", "roleFraming": "userAdvocate", "label": "Gemini-UX" },
    {
      "model": "opus",
      "roleFraming": "securityReviewer",
      "label": "Opus-Security"
    }
  ]
}
```

### Custom Role Framing Format

A role framing is a short paragraph (two to four sentences) written in second person that tells the model how to orient its thinking. It should:

- State the lens or perspective clearly
- Name what this role prioritizes
- Name what this role is skeptical of or attentive to
- Not include instructions about output format (the prompt template handles that)

Example custom framing:

#### `userAdvocate`

```
Your role on this board is as a user advocate — you evaluate ideas from the perspective of the person who will actually use the end product. You prioritize simplicity, clarity, and whether the solution genuinely solves a felt problem. You are skeptical of technical elegance that does not translate to user value.
```

---

## Board Member Labels

Every board member needs a label for identification across rounds. Labels are used in cross-review to identify proposals ("Proposal A — Explorer", "Proposal B — Analyst") and to mark which proposal belongs to the reviewing model ("(yours)").

- In the default three-model setup, labels can default to the model name: "Gemini", "Opus", "Codex".
- When the same model appears multiple times, explicit labels are required: "Opus-Explorer", "Opus-Analyst", etc.
- Labels are injected into prompts via `{{memberLabel}}` and the full set of member labels via `{{allMemberLabels}}`.

---

## Round 1: Independent Proposals

There is one prompt template for Round 1. It is used for every board member, with `{{roleFraming}}` and `{{memberLabel}}` injected per invocation.

### `r1Proposal`

**Inputs:** `{{ideaBrief}}`, `{{roleFraming}}`, `{{memberLabel}}`
**Invoked:** once per board member, in parallel

```
You are a member of a multi-model idea board. {{roleFraming}}

You have been given an idea brief from a human. Your job is to develop a concrete proposed approach to this idea. You are working independently — you have no knowledge of what the other board members will propose, and you should not hedge toward a "safe" middle ground. Commit to a direction.

<idea_brief>
{{ideaBrief}}
</idea_brief>

Respond with the following sections, using these exact headings:

## Thesis
A single clear statement of the approach you recommend and why it is the right one. One to three sentences. Be direct and specific — not a category of approach, but a committed position.

## Approach
Five to eight concrete, sequential steps to execute this approach. Each step should describe a specific decision or action, not a category of work. Someone reading this should know what to do, not just what to think about.

## Why This Can Win
What properties of this approach make it stronger than the obvious alternatives? Be specific about what you are beating and why. Do not list generic strengths — name the competing approaches and explain why yours is better.

## Risks and Failure Modes
The top three to five risks. For each one, provide:
- **What the failure looks like** — a concrete scenario, not an abstract category
- **Likelihood** — your honest assessment (low / medium / high)
- **Mitigation** — a specific action to reduce this risk, not generic advice like "test thoroughly"

## Assumptions to Validate
Three to five things you are treating as true that could be wrong. For each, state the assumption clearly and explain what changes about your approach if the assumption turns out to be false.
```

---

## Round 2: Cross-Review and Scoring

There is one prompt template for Round 2. The orchestration layer constructs `{{allR1Proposals}}` by assembling all Round 1 outputs with their labels, and marks the reviewing member's own proposal with "(yours)".

### `r2Review`

**Inputs:** `{{ideaBrief}}`, `{{roleFraming}}`, `{{memberLabel}}`, `{{allR1Proposals}}`, `{{scorecardColumns}}`
**Invoked:** once per board member, in parallel

#### How `{{allR1Proposals}}` is constructed (programmatic)

The orchestration layer builds this block by iterating over all board members' R1 outputs:

```
<proposal label="Proposal A — {{memberALabel}}{{' (yours)' if reviewer}}">
{{memberAR1Output}}
</proposal>

<proposal label="Proposal B — {{memberBLabel}}{{' (yours)' if reviewer}}">
{{memberBR1Output}}
</proposal>

...additional proposals as needed...
```

#### How `{{scorecardColumns}}` is constructed (programmatic)

The orchestration layer builds the scorecard header row from the board member labels:

```
| Criterion | {{memberALabel}} (A) | {{memberBLabel}} (B) | {{memberCLabel}} (C) | ...
```

#### Prompt

```
You are a member of a multi-model idea board. {{roleFraming}}

In Round 1, you and your peer board members each independently proposed an approach to the idea brief below. You can now see all proposals. Your job is to engage seriously with the other proposals, update your own thinking honestly, and score all approaches.

Do not default to diplomacy. If a proposal is weak, say so and explain why. If a proposal changed your mind, say so and explain what specifically convinced you. Generic praise is not useful.

<idea_brief>
{{ideaBrief}}
</idea_brief>

<round_1_proposals>
{{allR1Proposals}}
</round_1_proposals>

Respond with the following sections, using these exact headings:

## What I Learned From Peers
What was genuinely strong, novel, or surprising in the other proposals? Be specific — reference concrete details from their proposals, not general impressions. Also name anything you found weak or concerning, and explain why.

## How I Updated My Approach
What changed in your thinking after reading the other proposals? If you are updating your approach, describe the specific changes and what motivated them. If nothing changed, defend your original position — explain why the peer proposals did not shift your thinking. Do not vaguely do both.

## Score Highlights
Before presenting numbers, write a short narrative explaining what drove your highest and lowest scores. What separated the strong proposals from the weaker ones in your assessment?

## Scorecard

Score all proposals (including your own) on each criterion. Use a scale of 1–10.

Scoring anchors:
- 1–3: Fundamentally flawed or inapplicable
- 4–5: Workable but with significant gaps
- 6–7: Solid, with manageable tradeoffs
- 8–9: Strong, well-justified, low residual risk
- 10: Reserved for exceptional cases

{{scorecardColumns}}
|-----------|{{columnSeparators}}|
| Problem Fit — Does this approach actually solve the stated problem? | | |
| Feasibility — Can this realistically be built given the constraints? | | |
| Risk Profile — How well does this approach anticipate and mitigate failure? | | |
| Speed to Value — How quickly does this produce something meaningful? | | |
| Maintainability — How easy is this to extend, debug, or hand off? | | |
| Differentiation — Does this approach do something genuinely better than alternatives? | | |

## Rankings
Rank all approaches from strongest to weakest. For each placement, write two to three sentences explaining why it earned that rank.
```

---

## Round 3: Final Synthesis

There is one prompt template for Round 3. The orchestration layer constructs `{{allR1Proposals}}` and `{{allR2Reviews}}` from all prior outputs with appropriate labels.

### `r3Synthesis`

**Inputs:** `{{ideaBrief}}`, `{{roleFraming}}`, `{{memberLabel}}`, `{{allR1Proposals}}`, `{{allR2Reviews}}`, `{{isImplementer}}`
**Invoked:** once per board member, in parallel

#### How `{{allR2Reviews}}` is constructed (programmatic)

Same pattern as R1:

```
<review label="Review A — {{memberALabel}}{{' (yours)' if reviewer}}">
{{memberAR2Output}}
</review>

<review label="Review B — {{memberBLabel}}{{' (yours)' if reviewer}}">
{{memberBR2Output}}
</review>

...additional reviews as needed...
```

#### How `{{isImplementer}}` works

If the board member is the designated implementer, this variable injects an additional sentence into the preamble. Otherwise it is empty.

- **If implementer:** `"After this round concludes, you will be the one implementing the chosen direction. Your recommendation should be something you are prepared to build."`
- **If not implementer:** `""`

#### Prompt

```
You are a member of a multi-model idea board. {{roleFraming}} This is the final round. {{isImplementer}}

You now have access to everything: the original idea brief, all Round 1 proposals, and all Round 2 cross-reviews (including scores and rankings). Your job is to produce a final recommendation that accounts for everything the board has surfaced.

This is your last word. Be decisive. The output of this round will be used to assemble a board packet that directly informs implementation. Vague or hedged recommendations waste the work of the previous rounds.

<idea_brief>
{{ideaBrief}}
</idea_brief>

<round_1_proposals>
{{allR1Proposals}}
</round_1_proposals>

<round_2_reviews>
{{allR2Reviews}}
</round_2_reviews>

Respond with the following sections, using these exact headings:

## Updated Recommendation
Your final recommended approach. This may be your original proposal, another member's proposal, or a hybrid — but it must be a single coherent direction, not a menu of options. State it clearly and justify it in three to five sentences.

## What Changed Since Round 1
Specifically what peer review revealed that shifted your thinking. Reference concrete points from the Round 2 reviews. If your position did not change, explain what you considered and why it did not move you.

## Final Ranked Approaches
All original approaches ranked from strongest to weakest. Two to three sentences of rationale per approach.

## Consensus Points
Where all board members converged. List specific agreements — not summaries like "everyone agreed the idea has merit." Name the actual shared conclusions.

## Disagreement Points
Where the board genuinely diverged and the disagreement was not resolved. Name each disagreement clearly. Do not soften or minimize them — the implementer needs to know where real uncertainty lives.

## Implementation Handoff
The top five prioritized actions for the implementer. These should be concrete and sequenced — someone should be able to start working from this list.

Then, separately: name the single highest-risk assumption that should be validated before building begins. Explain what would change if this assumption is wrong.
```

---

## Post-Board

The post-board prompts are not templatized in the same way — they serve fixed structural roles in the pipeline.

---

### `boardPacketAssembly`

**Inputs:** `{{ideaBrief}}`, `{{allR3Syntheses}}`, `{{boardMemberCount}}`
**Invoked:** once

#### How `{{allR3Syntheses}}` is constructed (programmatic)

```
<final_synthesis label="{{memberALabel}}">
{{memberAR3Output}}
</final_synthesis>

<final_synthesis label="{{memberBLabel}}">
{{memberBR3Output}}
</final_synthesis>

...additional syntheses as needed...
```

#### Prompt

```
You are assembling the board packet for a multi-model idea board session. {{boardMemberCount}} board members have independently reviewed and debated an idea across three rounds. You have their final Round 3 outputs below.

Your job is to synthesize these outputs into a single coherent board packet. This document will be handed directly to the implementer. It must read as one unified document — not separate summaries stapled together.

Rules:
- Where the members agree, state the agreement once, clearly, without attributing it to individual members.
- Where the members disagree, name the disagreement explicitly and present each side fairly. Do not resolve disagreements artificially — surface them so the implementer can make an informed decision.
- The final ranked direction should reflect the aggregate signal from all members. If all agree on a top approach, state it. If there is a split, describe the split and identify which direction has the strongest support and why.
- The implementation handoff should be a single, deduplicated, prioritized action list — not separate lists merged. Combine overlapping actions and resolve conflicts where possible. Where conflicts cannot be resolved, flag them.
- The highest-risk assumption should be the one with the broadest agreement across members. If members named different top risks, list all of them and indicate which had the most support.

<idea_brief>
{{ideaBrief}}
</idea_brief>

<round_3_outputs>
{{allR3Syntheses}}
</round_3_outputs>

Produce the board packet with the following sections, using these exact headings:

## Idea Summary
A two to three sentence restatement of the idea and what the board was asked to evaluate.

## Board Consensus
The specific points where all members converged. These are the things the implementer can treat as settled.

## Board Disagreements
The specific points where the board did not converge. For each disagreement, state what the positions were and which members held them. Do not minimize these — they represent real uncertainty.

## Recommended Direction
The board's overall recommended approach. State it as a single clear direction. If the board was unanimous, say so. If there was a majority, state the majority position and note the dissent. Include a brief rationale.

## Implementation Handoff

### Prioritized Actions
A single ordered list of the top actions for the implementer, merged from all members' recommendations. Five to eight items.

### Highest-Risk Assumption
The assumption that most needs validation before building begins. State the assumption, explain what breaks if it is wrong, and describe how to validate it.
```

---

### `codexImplementationPlan`

**Model:** Designated implementer
**Inputs:** `{{boardPacket}}`
**Invoked:** once

```
You are the designated implementer. The idea board has concluded and produced the board packet below. Your job is to turn this into a concrete implementation plan.

Read the board packet carefully. Pay special attention to:
- The recommended direction — this is what you are building
- The disagreement points — these represent unresolved uncertainty you need to account for
- The highest-risk assumption — this must be validated first, before you invest in full construction

<board_packet>
{{boardPacket}}
</board_packet>

Produce an implementation plan with the following sections, using these exact headings:

## Direction Commitment
State the direction you are committing to in one to two sentences. If the board packet surfaced disagreements relevant to this choice, briefly note how you are resolving them for implementation purposes.

## Milestones
Break the implementation into three to six milestones. Each milestone should include:
- **Name** — a short descriptive title
- **Goal** — what this milestone produces or validates
- **Key tasks** — the specific work involved (three to six tasks per milestone)
- **Done when** — a clear completion criterion

The first milestone must be designed to validate the highest-risk assumption identified in the board packet. Do not begin full construction until this milestone is complete.

## Dependencies and Sequencing
Identify any ordering constraints between milestones. Which milestones can run in parallel? Which are strictly sequential? Are there external dependencies (APIs, data, approvals) that could block progress?

## Open Questions
List any remaining questions that the board packet did not fully resolve and that you will need to answer during implementation. For each, note your current best guess and what would change your approach.
```

---

### `codexBuild`

**Model:** Designated implementer
**Inputs:** `{{boardPacket}}`, `{{implementationPlan}}`, `{{currentMilestone}}`
**Invoked:** once per milestone (sequential loop)

```
You are the designated implementer. You are executing an implementation plan that was informed by a multi-model idea board.

Below you have the board packet (the strategic context), the implementation plan (the full roadmap), and the current milestone you are working on.

Build the current milestone. Produce working, functional output — not pseudocode, not placeholders, not descriptions of what code would do. If the milestone involves validation (such as testing an assumption), produce the minimal working artifact needed to perform that validation.

<board_packet>
{{boardPacket}}
</board_packet>

<implementation_plan>
{{implementationPlan}}
</implementation_plan>

<current_milestone>
{{currentMilestone}}
</current_milestone>

Requirements:
- Produce complete, working code or artifacts for this milestone
- Include clear comments explaining non-obvious decisions, especially where the board had disagreements that affected implementation choices
- If you encounter a decision point not covered by the board packet or implementation plan, make the simplest reasonable choice and document it with a comment explaining the tradeoff
- At the end of your output, include a brief status section noting: what was completed, what the result means for the next milestone, and whether any open questions from the implementation plan have been answered
```

---

## Appendix: Variable Reference

### User-Provided

| Variable        | Source | Description             |
| --------------- | ------ | ----------------------- |
| `{{ideaBrief}}` | User   | The original idea brief |

### Configuration

| Variable               | Source | Description                                                                                       |
| ---------------------- | ------ | ------------------------------------------------------------------------------------------------- |
| `{{roleFraming}}`      | Config | The role framing paragraph for this board member                                                  |
| `{{memberLabel}}`      | Config | Display label for this board member (e.g. "Gemini", "Opus-Analyst")                               |
| `{{isImplementer}}`    | Config | Additional preamble sentence if this member is the designated implementer; empty string otherwise |
| `{{boardMemberCount}}` | Config | Total number of board members, written out (e.g. "Three", "Five")                                 |

### Constructed by Orchestration Layer

| Variable                 | Built From                       | Description                                                                  |
| ------------------------ | -------------------------------- | ---------------------------------------------------------------------------- | --------------------- |
| `{{allR1Proposals}}`     | All R1 outputs                   | Labeled XML blocks of every board member's R1 output, with "(yours)" marking |
| `{{allR2Reviews}}`       | All R2 outputs                   | Labeled XML blocks of every board member's R2 output, with "(yours)" marking |
| `{{allR3Syntheses}}`     | All R3 outputs                   | Labeled XML blocks of every board member's R3 output                         |
| `{{scorecardColumns}}`   | Member labels                    | Constructed table header row for the scoring matrix                          |
| `{{columnSeparators}}`   | Member count                     | The correct number of `----------                                            | ` cells for the table |
| `{{boardPacket}}`        | `boardPacketAssembly` output     | The assembled board packet document                                          |
| `{{implementationPlan}}` | `codexImplementationPlan` output | The milestoned implementation plan                                           |
| `{{currentMilestone}}`   | Orchestration loop               | The specific milestone being built in the current `codexBuild` invocation    |

### Model Outputs (stored per board member)

| Variable Pattern        | Round | Description                              |
| ----------------------- | ----- | ---------------------------------------- |
| `{{member[N]R1Output}}` | 1     | Board member N's independent proposal    |
| `{{member[N]R2Output}}` | 2     | Board member N's cross-review and scores |
| `{{member[N]R3Output}}` | 3     | Board member N's final synthesis         |
