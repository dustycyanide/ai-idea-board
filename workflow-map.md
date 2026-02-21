# Multi-Model Idea Board — Workflow Map

---

## Legend

| Symbol | Meaning                               |
| ------ | ------------------------------------- |
| 👤     | User action                           |
| ⚙️     | Programmatic / orchestration logic    |
| 🧠     | AI / LLM call (prompt variable noted) |

---

## Step-by-Step Workflow

### 1. Idea Input — 👤 User

User writes an idea brief and manually invokes the system.

**Input:** free-text idea brief
**Output:** `ideaBrief` string passed into the pipeline

---

### 2. Round 1 Dispatch — ⚙️ Programmatic

Fan out the idea brief to three parallel, independent LLM calls. No model sees another's output. This is a simple parallel invocation — same input, three separate calls.

**Input:** `ideaBrief`
**Output:** three requests fired simultaneously

---

### 3. Round 1 Proposals — 🧠 AI (×3 parallel)

Each model receives only the idea brief and produces a structured proposal (thesis, approach, risks, assumptions).

| Call | Model  | Prompt Variable    |
| ---- | ------ | ------------------ |
| 3a   | Gemini | `geminiR1Proposal` |
| 3b   | Opus   | `opusR1Proposal`   |
| 3c   | Codex  | `codexR1Proposal`  |

**Input to each:** `ideaBrief`
**Output from each:** structured proposal document

---

### 4. Round 1 Collection — ⚙️ Programmatic

Wait for all three Round 1 calls to complete. Bundle the three outputs into a single context payload.

**Input:** three R1 proposal outputs
**Output:** `r1Bundle` (all three proposals packaged together)

---

### 5. Round 2 Dispatch — ⚙️ Programmatic

Fan out `r1Bundle` to three parallel LLM calls. Each model receives all three proposals (including its own).

**Input:** `r1Bundle`
**Output:** three requests fired simultaneously

---

### 6. Round 2 Cross-Review — 🧠 AI (×3 parallel)

Each model reads all three R1 proposals, reflects on what it learned, updates its thinking, and scores all three approaches.

| Call | Model  | Prompt Variable  |
| ---- | ------ | ---------------- |
| 6a   | Gemini | `geminiR2Review` |
| 6b   | Opus   | `opusR2Review`   |
| 6c   | Codex  | `codexR2Review`  |

**Input to each:** `r1Bundle` (+ prompt-specific instruction for cross-review format)
**Output from each:** review with updated thinking, scorecard, and rankings

---

### 7. Round 2 Collection — ⚙️ Programmatic

Wait for all three Round 2 calls to complete. Bundle all R1 and R2 outputs into a full context payload.

**Input:** three R2 review outputs + `r1Bundle`
**Output:** `r2Bundle` (all R1 and R2 outputs packaged together)

---

### 8. Round 3 Dispatch — ⚙️ Programmatic

Fan out `r2Bundle` to three parallel LLM calls.

**Input:** `r2Bundle`
**Output:** three requests fired simultaneously

---

### 9. Round 3 Final Synthesis — 🧠 AI (×3 parallel)

Each model reads all R1 and R2 outputs and produces a final recommendation, consensus/disagreement points, and implementation handoff.

| Call | Model  | Prompt Variable     |
| ---- | ------ | ------------------- |
| 9a   | Gemini | `geminiR3Synthesis` |
| 9b   | Opus   | `opusR3Synthesis`   |
| 9c   | Codex  | `codexR3Synthesis`  |

**Input to each:** `r2Bundle`
**Output from each:** final recommendation, ranked approaches, consensus, disagreements, handoff actions

---

### 10. Round 3 Collection — ⚙️ Programmatic

Wait for all three Round 3 calls to complete. Bundle all outputs.

**Input:** three R3 synthesis outputs + `r2Bundle`
**Output:** `r3Bundle`

---

### 11. Board Packet Assembly — 🧠 AI (×1)

A single LLM call synthesizes all three R3 outputs into one coherent board packet: agreements, disagreements, final direction, and implementation handoff.

| Call | Model                             | Prompt Variable       |
| ---- | --------------------------------- | --------------------- |
| 11   | Codex (or designated synthesizer) | `boardPacketAssembly` |

**Input:** `r3Bundle`
**Output:** `boardPacket` — single coherent document

---

### 12. Implementation Plan — 🧠 AI (×1)

Codex reads the board packet and produces a concrete implementation plan with milestones (first milestone = validate highest-risk assumption).

| Call | Model | Prompt Variable           |
| ---- | ----- | ------------------------- |
| 12   | Codex | `codexImplementationPlan` |

**Input:** `boardPacket`
**Output:** `implementationPlan` — milestoned plan document

---

### 13. Implementation — 🧠 AI (×1+)

Codex executes the plan, building working code milestone by milestone. This may be a single call or an agentic loop depending on complexity.

| Call | Model | Prompt Variable |
| ---- | ----- | --------------- |
| 13   | Codex | `codexBuild`    |

**Input:** `boardPacket` + `implementationPlan`
**Output:** working implementation artifacts

---

### 14. Delivery — 👤 User

User receives the board packet and the implementation output.

---

## Summary: Prompt Variable Index

| #   | Variable Name             | Type           | Description                             |
| --- | ------------------------- | -------------- | --------------------------------------- |
| 1   | `geminiR1Proposal`        | 🧠 Gemini      | Independent proposal from idea brief    |
| 2   | `opusR1Proposal`          | 🧠 Opus        | Independent proposal from idea brief    |
| 3   | `codexR1Proposal`         | 🧠 Codex       | Independent proposal from idea brief    |
| 4   | `geminiR2Review`          | 🧠 Gemini      | Cross-review, scoring, updated thinking |
| 5   | `opusR2Review`            | 🧠 Opus        | Cross-review, scoring, updated thinking |
| 6   | `codexR2Review`           | 🧠 Codex       | Cross-review, scoring, updated thinking |
| 7   | `geminiR3Synthesis`       | 🧠 Gemini      | Final recommendation and handoff        |
| 8   | `opusR3Synthesis`         | 🧠 Opus        | Final recommendation and handoff        |
| 9   | `codexR3Synthesis`        | 🧠 Codex       | Final recommendation and handoff        |
| 10  | `boardPacketAssembly`     | 🧠 Synthesizer | Merge R3 outputs into single packet     |
| 11  | `codexImplementationPlan` | 🧠 Codex       | Milestoned build plan                   |
| 12  | `codexBuild`              | 🧠 Codex       | Execution / code generation             |

---

## Data Flow Diagram (simplified)

```
👤 ideaBrief
    │
    ├──⚙️ fan out──┬──────────────┬──────────────┐
    │              │              │              │
    🧠 geminiR1   🧠 opusR1      🧠 codexR1
    │              │              │
    └──⚙️ collect──┴──────────────┴──→ r1Bundle
                                          │
    ├──⚙️ fan out──┬──────────────┬──────────────┐
    │              │              │              │
    🧠 geminiR2   🧠 opusR2      🧠 codexR2
    │              │              │
    └──⚙️ collect──┴──────────────┴──→ r2Bundle
                                          │
    ├──⚙️ fan out──┬──────────────┬──────────────┐
    │              │              │              │
    🧠 geminiR3   🧠 opusR3      🧠 codexR3
    │              │              │
    └──⚙️ collect──┴──────────────┴──→ r3Bundle
                                          │
                                   🧠 boardPacketAssembly
                                          │
                                      boardPacket
                                          │
                                   🧠 codexImplementationPlan
                                          │
                                   🧠 codexBuild
                                          │
                                     👤 delivery
```
