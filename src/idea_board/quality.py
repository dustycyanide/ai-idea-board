from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class OutputValidation:
    blocking_errors: list[str] = field(default_factory=list)
    retry_warnings: list[str] = field(default_factory=list)


def validate_required_headings(text: str, required_headings: list[str]) -> list[str]:
    errors: list[str] = []
    for heading in required_headings:
        pattern = rf"(?m)^##\s+{re.escape(heading)}\s*$"
        if not re.search(pattern, text):
            errors.append(f"Missing required heading: ## {heading}")
    return errors


def validate_round2_quality(text: str) -> OutputValidation:
    blocking: list[str] = []
    warnings: list[str] = []

    learned = _extract_section(text, "What I Learned From Peers")
    scorecard = _extract_section(text, "Scorecard")
    rankings = _extract_section(text, "Rankings")

    if scorecard is None:
        blocking.append("Round 2 quality check failed: missing Scorecard section.")
        return OutputValidation(blocking_errors=blocking)

    if "|" not in scorecard:
        blocking.append("Round 2 Scorecard section did not contain a markdown table.")

    scores = _extract_score_values(scorecard)
    if len(scores) < 6:
        warnings.append(
            "Round 2 Scorecard does not appear to contain enough numeric scores."
        )
    else:
        if min(scores) >= 8:
            warnings.append(
                "Round 2 scorecard appears uniformly high (all scores >= 8)."
            )
        if len(set(scores)) <= 2:
            warnings.append(
                "Round 2 scorecard shows low score variance across proposals."
            )

    critical_terms = [
        "weak",
        "concern",
        "risk",
        "flaw",
        "issue",
        "failure",
        "missed",
        "gap",
        "brittle",
    ]
    learned_text = (learned or "").lower()
    if not any(term in learned_text for term in critical_terms):
        warnings.append(
            "Round 2 peer-learning section lacks explicit critical language."
        )

    if rankings is not None:
        ranking_items = len(re.findall(r"(?m)^\s*\d+[\.)]\s+", rankings))
        if ranking_items < 2:
            warnings.append("Round 2 Rankings section has too few explicit rank items.")

    return OutputValidation(blocking_errors=blocking, retry_warnings=warnings)


def _extract_section(text: str, heading: str) -> str | None:
    pattern = rf"(?ms)^##\s+{re.escape(heading)}\s*$\n(.*?)(?=^##\s+|\Z)"
    match = re.search(pattern, text)
    if not match:
        return None
    return match.group(1).strip()


def _extract_score_values(scorecard_section: str) -> list[int]:
    values: list[int] = []
    for match in re.finditer(r"\b(10|[1-9])\b", scorecard_section):
        values.append(int(match.group(1)))
    return values
