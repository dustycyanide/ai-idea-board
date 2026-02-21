from __future__ import annotations

import re
from pathlib import Path

from .types import PromptLibrary

_REQUIRED_TEMPLATES = {
    "r1Proposal",
    "r2Review",
    "r3Synthesis",
    "boardPacketAssembly",
    "codexImplementationPlan",
    "codexBuild",
}

_HEADING_RE = re.compile(r"^#{3,4}\s+`([^`]+)`\s*$", re.MULTILINE)
_CODE_BLOCK_RE = re.compile(r"```(?:[a-zA-Z0-9_-]+)?\n(.*?)```", re.DOTALL)


def load_prompt_library(path: Path) -> PromptLibrary:
    text = path.read_text(encoding="utf-8")
    sections = _extract_backticked_heading_code_blocks(text)

    templates: dict[str, str] = {}
    role_framings: dict[str, str] = {}

    for name, code in sections.items():
        cleaned = code.strip("\n")
        if name in _REQUIRED_TEMPLATES:
            templates[name] = cleaned
        else:
            role_framings[name] = cleaned

    missing = _REQUIRED_TEMPLATES - set(templates)
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise ValueError(
            f"Missing required prompt templates in {path}: {missing_list}"
        )

    return PromptLibrary(
        source_path=path,
        role_framings=role_framings,
        templates=templates,
    )


def _extract_backticked_heading_code_blocks(text: str) -> dict[str, str]:
    matches = list(_HEADING_RE.finditer(text))
    blocks: dict[str, str] = {}

    for index, heading in enumerate(matches):
        section_start = heading.end()
        section_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[section_start:section_end]

        name = heading.group(1).strip()
        if name in _REQUIRED_TEMPLATES:
            prompt_marker = section.find("#### Prompt")
            search_scope = section[prompt_marker:] if prompt_marker != -1 else section
            block_match = _CODE_BLOCK_RE.search(search_scope)
        else:
            block_match = _CODE_BLOCK_RE.search(section)
        if not block_match:
            continue

        blocks[name] = block_match.group(1)

    return blocks
