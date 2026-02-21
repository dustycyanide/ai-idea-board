from __future__ import annotations

import json
from pathlib import Path

from .types import BoardConfig, BoardMemberConfig

_ALLOWED_PROVIDERS = {"openai", "anthropic", "gemini", "openrouter", "mock"}
_COUNT_WORDS = {
    0: "Zero",
    1: "One",
    2: "Two",
    3: "Three",
    4: "Four",
    5: "Five",
    6: "Six",
    7: "Seven",
    8: "Eight",
    9: "Nine",
    10: "Ten",
}


def load_board_config(path: Path) -> BoardConfig:
    raw = json.loads(path.read_text(encoding="utf-8"))
    members_raw = raw.get("boardMembers")
    if not isinstance(members_raw, list) or not members_raw:
        raise ValueError("Config must contain a non-empty 'boardMembers' list.")

    seen_model_counts: dict[str, int] = {}
    for item in members_raw:
        model = item.get("model")
        if isinstance(model, str):
            seen_model_counts[model] = seen_model_counts.get(model, 0) + 1

    members: list[BoardMemberConfig] = []
    labels: set[str] = set()

    for idx, item in enumerate(members_raw):
        try:
            key = str(item["key"]).strip()
            provider = str(item["provider"]).strip()
            model = str(item["model"]).strip()
            role_framing = str(item["roleFraming"]).strip()
        except KeyError as exc:
            raise ValueError(
                f"boardMembers[{idx}] is missing required field: {exc}"
            ) from exc

        if provider not in _ALLOWED_PROVIDERS:
            allowed = ", ".join(sorted(_ALLOWED_PROVIDERS))
            raise ValueError(
                f"boardMembers[{idx}] has unsupported provider '{provider}'. "
                f"Expected one of: {allowed}"
            )

        label = item.get("label")
        if label is None:
            if seen_model_counts.get(model, 0) > 1:
                raise ValueError(
                    f"boardMembers[{idx}] must set 'label' because model '{model}' "
                    "appears multiple times."
                )
            label = key[:1].upper() + key[1:]

        if label in labels:
            raise ValueError(f"Duplicate member label: {label}")
        labels.add(label)

        members.append(
            BoardMemberConfig(
                key=key,
                provider=provider,  # type: ignore[arg-type]
                model=model,
                role_framing=role_framing,
                label=label,
                api_key_env=item.get("apiKeyEnv"),
                base_url=item.get("baseUrl"),
                temperature=item.get("temperature"),
                max_output_tokens=item.get("maxOutputTokens"),
            )
        )

    implementer_label = raw.get("implementerLabel", "Codex")
    if implementer_label not in labels:
        raise ValueError(
            f"implementerLabel '{implementer_label}' does not match any board member labels."
        )

    synthesizer_label = raw.get("synthesizerLabel")
    if synthesizer_label is not None and synthesizer_label not in labels:
        raise ValueError(
            f"synthesizerLabel '{synthesizer_label}' does not match any board member labels."
        )

    return BoardConfig(
        board_members=members,
        implementer_label=implementer_label,
        synthesizer_label=synthesizer_label,
    )


def count_word(count: int) -> str:
    return _COUNT_WORDS.get(count, str(count))
