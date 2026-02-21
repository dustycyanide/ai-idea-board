from idea_board.quality import validate_required_headings, validate_round2_quality


def test_validate_required_headings_detects_missing() -> None:
    text = "## A\ncontent\n\n## C\ncontent"
    errors = validate_required_headings(text, ["A", "B", "C"])
    assert len(errors) == 1
    assert "## B" in errors[0]


def test_validate_round2_quality_flags_uniform_high_scores() -> None:
    text = """
## What I Learned From Peers
Mostly strong and impressive work overall.

## How I Updated My Approach
Minor edits.

## Score Highlights
High marks throughout.

## Scorecard
| Criterion | A | B | C |
|---|---|---|---|
| Problem Fit | 9 | 9 | 9 |
| Feasibility | 9 | 9 | 9 |
| Risk Profile | 9 | 9 | 9 |

## Rankings
1. A
2. B
3. C
""".strip()

    validation = validate_round2_quality(text)
    assert not validation.blocking_errors
    assert validation.retry_warnings


def test_validate_round2_quality_allows_specific_critical_output() -> None:
    text = """
## What I Learned From Peers
Proposal B has a weak risk section and a major feasibility gap.

## How I Updated My Approach
I changed the rollout sequence after seeing a failure mode.

## Score Highlights
Higher scores required concrete mitigations.

## Scorecard
| Criterion | A | B | C |
|---|---|---|---|
| Problem Fit | 7 | 5 | 8 |
| Feasibility | 6 | 4 | 8 |
| Risk Profile | 6 | 5 | 9 |

## Rankings
1. C
2. A
3. B
""".strip()

    validation = validate_round2_quality(text)
    assert not validation.blocking_errors
    assert not validation.retry_warnings
