import json
from pathlib import Path

import pytest

from idea_board.config import load_board_config


def test_load_config_accepts_openrouter_provider(tmp_path: Path) -> None:
    config_path = tmp_path / "board.json"
    config_path.write_text(
        json.dumps(
            {
                "boardMembers": [
                    {
                        "key": "gemini",
                        "provider": "openrouter",
                        "model": "google/gemini-2.5-pro",
                        "roleFraming": "independentThinker",
                        "label": "Gemini",
                    },
                    {
                        "key": "opus",
                        "provider": "openrouter",
                        "model": "anthropic/claude-opus-4.1",
                        "roleFraming": "analyticalReasoner",
                        "label": "Opus",
                    },
                    {
                        "key": "codex",
                        "provider": "openrouter",
                        "model": "openai/gpt-5.2",
                        "roleFraming": "builder",
                        "label": "Codex",
                    },
                ],
                "implementerLabel": "Codex",
            }
        ),
        encoding="utf-8",
    )

    cfg = load_board_config(config_path)
    assert len(cfg.board_members) == 3
    assert all(member.provider == "openrouter" for member in cfg.board_members)


def test_load_config_rejects_unknown_provider(tmp_path: Path) -> None:
    config_path = tmp_path / "board.json"
    config_path.write_text(
        json.dumps(
            {
                "boardMembers": [
                    {
                        "key": "x",
                        "provider": "unknown",
                        "model": "foo",
                        "roleFraming": "independentThinker",
                    }
                ],
                "implementerLabel": "X",
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="unsupported provider"):
        load_board_config(config_path)
