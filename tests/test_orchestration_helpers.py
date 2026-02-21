from pathlib import Path

from idea_board.orchestrator import (
    _build_column_separators,
    _build_scorecard_columns,
    _extract_milestones,
    _sanitize_source_path,
)
from idea_board.types import BoardMemberConfig


MEMBERS = [
    BoardMemberConfig(
        key="gemini",
        provider="mock",
        model="a",
        role_framing="independentThinker",
        label="Gemini",
    ),
    BoardMemberConfig(
        key="opus",
        provider="mock",
        model="b",
        role_framing="analyticalReasoner",
        label="Opus",
    ),
    BoardMemberConfig(
        key="codex",
        provider="mock",
        model="c",
        role_framing="builder",
        label="Codex",
    ),
]


def test_scorecard_columns_shape() -> None:
    header = _build_scorecard_columns(MEMBERS)
    assert header == "| Criterion | Gemini (A) | Opus (B) | Codex (C) |"


def test_column_separator_count_matches_members() -> None:
    separators = _build_column_separators(MEMBERS)
    assert separators == "-----------|-----------|-----------"


def test_extract_milestones_from_plan() -> None:
    plan = """
## Direction Commitment

x

## Milestones
- **Name** — Validate assumption
- **Goal** — test risk

- **Name** — Build MVP
- **Goal** — shipping

## Dependencies and Sequencing
x
""".strip()

    milestones = _extract_milestones(plan)
    assert len(milestones) == 2
    assert milestones[0].startswith("- **Name**")
    assert milestones[1].startswith("- **Name**")


def test_extract_milestones_from_heading_style_plan() -> None:
    plan = """
## Direction Commitment

x

## Milestones
### Milestone 1 — Validate assumption
**Goal** — test risk

### Milestone 2 — Build MVP
**Goal** — shipping

## Dependencies and Sequencing
x
""".strip()

    milestones = _extract_milestones(plan)
    assert len(milestones) == 2
    assert milestones[0].startswith("### Milestone 1")
    assert milestones[1].startswith("### Milestone 2")


def test_sanitize_source_path_keeps_relative_path() -> None:
    assert _sanitize_source_path(Path("prompts.md"), cwd=Path("/repo")) == "prompts.md"


def test_sanitize_source_path_relativizes_absolute_path_in_repo() -> None:
    assert _sanitize_source_path(Path("/repo/prompts.md"), cwd=Path("/repo")) == "prompts.md"


def test_sanitize_source_path_redacts_path_outside_repo() -> None:
    assert _sanitize_source_path(Path("/outside/prompts.md"), cwd=Path("/repo")) == "prompts.md"
