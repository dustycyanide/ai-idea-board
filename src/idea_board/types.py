from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

ProviderKind = Literal["openai", "anthropic", "gemini", "openrouter", "mock"]


@dataclass(frozen=True)
class BoardMemberConfig:
    key: str
    provider: ProviderKind
    model: str
    role_framing: str
    label: str | None = None
    api_key_env: str | None = None
    base_url: str | None = None
    temperature: float | None = None
    max_output_tokens: int | None = None


@dataclass(frozen=True)
class BoardConfig:
    board_members: list[BoardMemberConfig]
    implementer_label: str
    synthesizer_label: str | None = None


@dataclass(frozen=True)
class PromptLibrary:
    source_path: Path
    role_framings: dict[str, str]
    templates: dict[str, str]


@dataclass(frozen=True)
class MemberOutput:
    member_label: str
    member_key: str
    text: str


@dataclass(frozen=True)
class RoundBundle:
    r1_outputs: list[MemberOutput]
    r2_outputs: list[MemberOutput]
    r3_outputs: list[MemberOutput]
