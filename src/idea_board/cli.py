from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from .orchestrator import build_orchestrator


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="idea-board",
        description="Run the multi-model idea board workflow.",
    )
    parser.add_argument(
        "--idea-file",
        type=Path,
        help="Path to a file containing the idea brief.",
    )
    parser.add_argument(
        "--idea",
        type=str,
        help="Idea brief text passed directly on the command line.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("board_config.example.json"),
        help="Path to board JSON configuration.",
    )
    parser.add_argument(
        "--prompts",
        type=Path,
        default=Path("prompts.md"),
        help="Path to prompts markdown source.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("runs"),
        help="Directory where run artifacts are written.",
    )
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="Run through board packet + implementation plan only.",
    )

    args = parser.parse_args()

    if bool(args.idea_file) == bool(args.idea):
        parser.error("Provide exactly one of --idea-file or --idea")

    try:
        idea_brief = (
            args.idea_file.read_text(encoding="utf-8") if args.idea_file else str(args.idea)
        )
        orchestrator = build_orchestrator(
            config_path=args.config,
            prompts_path=args.prompts,
            output_root=args.output_root,
        )
        result = asyncio.run(
            orchestrator.run(idea_brief=idea_brief, execute_build=not args.skip_build)
        )
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    print(f"run_dir: {result.run_dir}")
    print(f"board_packet: {result.board_packet_path}")
    print(f"implementation_plan: {result.implementation_plan_path}")
    if result.milestone_paths:
        print("milestones:")
        for path in result.milestone_paths:
            print(f"- {path}")


if __name__ == "__main__":
    main()
