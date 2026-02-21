from pathlib import Path

from idea_board.prompt_library import load_prompt_library


def test_loads_required_templates() -> None:
    prompts = load_prompt_library(Path("prompts.md"))

    assert "r1Proposal" in prompts.templates
    assert "r2Review" in prompts.templates
    assert "r3Synthesis" in prompts.templates
    assert "boardPacketAssembly" in prompts.templates
    assert "codexImplementationPlan" in prompts.templates
    assert "codexBuild" in prompts.templates


def test_loads_default_role_framings() -> None:
    prompts = load_prompt_library(Path("prompts.md"))

    assert "independentThinker" in prompts.role_framings
    assert "analyticalReasoner" in prompts.role_framings
    assert "builder" in prompts.role_framings


def test_r2_template_uses_prompt_block_not_construction_example() -> None:
    prompts = load_prompt_library(Path("prompts.md"))
    r2 = prompts.templates["r2Review"]

    assert "{{allR1Proposals}}" in r2
    assert "{{memberALabel}}" not in r2
