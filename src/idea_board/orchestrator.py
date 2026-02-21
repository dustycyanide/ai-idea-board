from __future__ import annotations

import asyncio
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

from .config import count_word
from .prompt_library import load_prompt_library
from .providers import CompletionResult, ProviderRouter
from .quality import OutputValidation, validate_required_headings, validate_round2_quality
from .render import render_template
from .types import BoardConfig, BoardMemberConfig, MemberOutput, PromptLibrary

_R1_HEADINGS = [
    "Thesis",
    "Approach",
    "Why This Can Win",
    "Risks and Failure Modes",
    "Assumptions to Validate",
]
_R2_HEADINGS = [
    "What I Learned From Peers",
    "How I Updated My Approach",
    "Score Highlights",
    "Scorecard",
    "Rankings",
]
_R3_HEADINGS = [
    "Updated Recommendation",
    "What Changed Since Round 1",
    "Final Ranked Approaches",
    "Consensus Points",
    "Disagreement Points",
    "Implementation Handoff",
]
_BOARD_PACKET_HEADINGS = [
    "Idea Summary",
    "Board Consensus",
    "Board Disagreements",
    "Recommended Direction",
    "Implementation Handoff",
]
_IMPLEMENTATION_PLAN_HEADINGS = [
    "Direction Commitment",
    "Milestones",
    "Dependencies and Sequencing",
    "Open Questions",
]


@dataclass(frozen=True)
class RunResult:
    run_dir: Path
    board_packet_path: Path
    implementation_plan_path: Path
    milestone_paths: list[Path]


class IdeaBoardOrchestrator:
    def __init__(
        self,
        config: BoardConfig,
        prompt_library: PromptLibrary,
        output_root: Path,
        provider_router: ProviderRouter | None = None,
    ) -> None:
        self.config = config
        self.prompts = prompt_library
        self.output_root = output_root
        self.provider_router = provider_router or ProviderRouter()
        self._quality_records: list[dict[str, Any]] = []

    async def run(self, idea_brief: str, execute_build: bool = True) -> RunResult:
        run_dir = self._create_run_dir()
        self._quality_records = []

        try:
            prompt_source_path = _sanitize_source_path(self.prompts.source_path)
            self._write_text(run_dir / "idea_brief.md", idea_brief)
            self._write_text(run_dir / "prompt_source_path.txt", prompt_source_path)
            self._write_json(run_dir / "manifest.json", self._build_manifest())

            members = self.config.board_members

            # Round 1
            r1_outputs = await self._run_round_1(members, idea_brief, run_dir)
            all_r1_no_yours = _format_r1_or_r2_bundle(
                tag="proposal",
                item_prefix="Proposal",
                outputs=r1_outputs,
                reviewer_label=None,
            )
            self._write_text(run_dir / "r1Bundle.xml", all_r1_no_yours)

            # Round 2
            scorecard_columns = _build_scorecard_columns(members)
            column_separators = _build_column_separators(members)
            r2_outputs = await self._run_round_2(
                members,
                idea_brief,
                r1_outputs,
                scorecard_columns,
                column_separators,
                run_dir,
            )
            all_r2_no_yours = _format_r1_or_r2_bundle(
                tag="review",
                item_prefix="Review",
                outputs=r2_outputs,
                reviewer_label=None,
            )
            self._write_text(
                run_dir / "r2Bundle.xml", _compose_r2_bundle(all_r1_no_yours, all_r2_no_yours)
            )

            # Round 3
            r3_outputs = await self._run_round_3(
                members,
                idea_brief,
                r1_outputs,
                r2_outputs,
                run_dir,
            )
            all_r3 = _format_r3_bundle(r3_outputs)
            self._write_text(
                run_dir / "r3Bundle.xml",
                _compose_r3_bundle(all_r1_no_yours, all_r2_no_yours, all_r3),
            )

            synthesizer = self._member_by_label(
                self.config.synthesizer_label or self.config.implementer_label
            )
            board_packet = await self._run_board_packet_assembly(
                synthesizer,
                idea_brief,
                r3_outputs,
                run_dir,
            )
            board_packet_path = run_dir / "board_packet.md"
            self._write_text(board_packet_path, board_packet)

            implementer = self._member_by_label(self.config.implementer_label)
            implementation_plan = await self._run_implementation_plan(
                implementer,
                board_packet,
                run_dir,
            )
            implementation_plan_path = run_dir / "implementation_plan.md"
            self._write_text(implementation_plan_path, implementation_plan)

            milestone_paths: list[Path] = []
            if execute_build:
                milestones = _extract_milestones(implementation_plan)
                milestone_dir = run_dir / "milestones"
                milestone_dir.mkdir(parents=True, exist_ok=True)
                for idx, milestone in enumerate(milestones, start=1):
                    output = await self._run_milestone_build(
                        implementer=implementer,
                        board_packet=board_packet,
                        implementation_plan=implementation_plan,
                        current_milestone=milestone,
                        run_dir=run_dir,
                        milestone_index=idx,
                    )
                    milestone_path = milestone_dir / f"milestone-{idx:02d}.md"
                    self._write_text(milestone_path, output)
                    milestone_paths.append(milestone_path)

            return RunResult(
                run_dir=run_dir,
                board_packet_path=board_packet_path,
                implementation_plan_path=implementation_plan_path,
                milestone_paths=milestone_paths,
            )
        finally:
            self._write_json(
                run_dir / "quality_report.json",
                {"calls": self._quality_records},
            )
            await self.provider_router.close()

    async def _run_round_1(
        self,
        members: list[BoardMemberConfig],
        idea_brief: str,
        run_dir: Path,
    ) -> list[MemberOutput]:
        round_dir = run_dir / "round1"
        round_dir.mkdir(parents=True, exist_ok=True)

        async def task(member: BoardMemberConfig) -> MemberOutput:
            prompt = render_template(
                self.prompts.templates["r1Proposal"],
                {
                    "ideaBrief": idea_brief,
                    "roleFraming": self._role_framing(member),
                    "memberLabel": member.label or member.key,
                },
            )
            text = await self._complete_with_hardening(
                stage="round1",
                member=member,
                prompt=prompt,
                call_root=run_dir / "calls" / "round1" / member.key,
                required_headings=_R1_HEADINGS,
            )
            output = MemberOutput(
                member_label=member.label or member.key,
                member_key=member.key,
                text=text,
            )
            self._write_text(round_dir / f"{member.key}.md", text)
            return output

        return await _gather_in_member_order(members, task)

    async def _run_round_2(
        self,
        members: list[BoardMemberConfig],
        idea_brief: str,
        r1_outputs: list[MemberOutput],
        scorecard_columns: str,
        column_separators: str,
        run_dir: Path,
    ) -> list[MemberOutput]:
        round_dir = run_dir / "round2"
        round_dir.mkdir(parents=True, exist_ok=True)

        async def task(member: BoardMemberConfig) -> MemberOutput:
            all_r1 = _format_r1_or_r2_bundle(
                tag="proposal",
                item_prefix="Proposal",
                outputs=r1_outputs,
                reviewer_label=member.label or member.key,
            )
            prompt = render_template(
                self.prompts.templates["r2Review"],
                {
                    "ideaBrief": idea_brief,
                    "roleFraming": self._role_framing(member),
                    "memberLabel": member.label or member.key,
                    "allR1Proposals": all_r1,
                    "scorecardColumns": scorecard_columns,
                    "columnSeparators": column_separators,
                },
            )
            text = await self._complete_with_hardening(
                stage="round2",
                member=member,
                prompt=prompt,
                call_root=run_dir / "calls" / "round2" / member.key,
                required_headings=_R2_HEADINGS,
                run_round2_quality_gate=True,
            )
            output = MemberOutput(
                member_label=member.label or member.key,
                member_key=member.key,
                text=text,
            )
            self._write_text(round_dir / f"{member.key}.md", text)
            return output

        return await _gather_in_member_order(members, task)

    async def _run_round_3(
        self,
        members: list[BoardMemberConfig],
        idea_brief: str,
        r1_outputs: list[MemberOutput],
        r2_outputs: list[MemberOutput],
        run_dir: Path,
    ) -> list[MemberOutput]:
        round_dir = run_dir / "round3"
        round_dir.mkdir(parents=True, exist_ok=True)

        async def task(member: BoardMemberConfig) -> MemberOutput:
            all_r1 = _format_r1_or_r2_bundle(
                tag="proposal",
                item_prefix="Proposal",
                outputs=r1_outputs,
                reviewer_label=member.label or member.key,
            )
            all_r2 = _format_r1_or_r2_bundle(
                tag="review",
                item_prefix="Review",
                outputs=r2_outputs,
                reviewer_label=member.label or member.key,
            )

            is_implementer = (
                "After this round concludes, you will be the one implementing the chosen "
                "direction. Your recommendation should be something you are prepared to build."
                if (member.label or member.key) == self.config.implementer_label
                else ""
            )

            prompt = render_template(
                self.prompts.templates["r3Synthesis"],
                {
                    "ideaBrief": idea_brief,
                    "roleFraming": self._role_framing(member),
                    "memberLabel": member.label or member.key,
                    "allR1Proposals": all_r1,
                    "allR2Reviews": all_r2,
                    "isImplementer": is_implementer,
                },
            )
            text = await self._complete_with_hardening(
                stage="round3",
                member=member,
                prompt=prompt,
                call_root=run_dir / "calls" / "round3" / member.key,
                required_headings=_R3_HEADINGS,
            )
            output = MemberOutput(
                member_label=member.label or member.key,
                member_key=member.key,
                text=text,
            )
            self._write_text(round_dir / f"{member.key}.md", text)
            return output

        return await _gather_in_member_order(members, task)

    async def _run_board_packet_assembly(
        self,
        synthesizer: BoardMemberConfig,
        idea_brief: str,
        r3_outputs: list[MemberOutput],
        run_dir: Path,
    ) -> str:
        prompt = render_template(
            self.prompts.templates["boardPacketAssembly"],
            {
                "ideaBrief": idea_brief,
                "allR3Syntheses": _format_r3_bundle(r3_outputs),
                "boardMemberCount": count_word(len(self.config.board_members)),
            },
        )
        return await self._complete_with_hardening(
            stage="boardPacketAssembly",
            member=synthesizer,
            prompt=prompt,
            call_root=run_dir / "calls" / "board_packet" / synthesizer.key,
            required_headings=_BOARD_PACKET_HEADINGS,
        )

    async def _run_implementation_plan(
        self,
        implementer: BoardMemberConfig,
        board_packet: str,
        run_dir: Path,
    ) -> str:
        prompt = render_template(
            self.prompts.templates["codexImplementationPlan"],
            {
                "boardPacket": board_packet,
            },
        )
        return await self._complete_with_hardening(
            stage="codexImplementationPlan",
            member=implementer,
            prompt=prompt,
            call_root=run_dir / "calls" / "implementation_plan" / implementer.key,
            required_headings=_IMPLEMENTATION_PLAN_HEADINGS,
        )

    async def _run_milestone_build(
        self,
        implementer: BoardMemberConfig,
        board_packet: str,
        implementation_plan: str,
        current_milestone: str,
        run_dir: Path,
        milestone_index: int,
    ) -> str:
        prompt = render_template(
            self.prompts.templates["codexBuild"],
            {
                "boardPacket": board_packet,
                "implementationPlan": implementation_plan,
                "currentMilestone": current_milestone,
            },
        )
        return await self._complete_with_hardening(
            stage="codexBuild",
            member=implementer,
            prompt=prompt,
            call_root=run_dir
            / "calls"
            / "milestones"
            / f"milestone-{milestone_index:02d}"
            / implementer.key,
            required_headings=None,
            enforce_status_footer=True,
        )

    async def _complete_with_hardening(
        self,
        *,
        stage: str,
        member: BoardMemberConfig,
        prompt: str,
        call_root: Path,
        required_headings: list[str] | None,
        run_round2_quality_gate: bool = False,
        enforce_status_footer: bool = False,
    ) -> str:
        call_root.mkdir(parents=True, exist_ok=True)
        self._write_text(call_root / "prompt.txt", prompt)

        retry_reasons: list[str] = []
        final_warnings: list[str] = []
        attempt_count = 0

        for attempt in range(1, 3):
            attempt_count = attempt
            completion = await self.provider_router.complete(member, prompt)
            attempt_dir = call_root / f"attempt-{attempt:02d}"
            self._write_completion_artifacts(attempt_dir, completion)

            if member.provider == "mock":
                validation = OutputValidation()
            else:
                validation = self._validate_output(
                    text=completion.text,
                    required_headings=required_headings,
                    run_round2_quality_gate=run_round2_quality_gate,
                    enforce_status_footer=enforce_status_footer,
                )

            if validation.blocking_errors:
                self._write_text(
                    attempt_dir / "validation_errors.txt",
                    "\n".join(validation.blocking_errors),
                )
                retry_reasons.extend(validation.blocking_errors)
                if attempt == 2:
                    raise ValueError(
                        f"{stage} output for member '{member.key}' failed hard validation "
                        f"after 2 attempts: {'; '.join(validation.blocking_errors)}"
                    )
                continue

            if validation.retry_warnings and attempt == 1:
                self._write_text(
                    attempt_dir / "retry_warnings.txt",
                    "\n".join(validation.retry_warnings),
                )
                retry_reasons.extend(validation.retry_warnings)
                continue

            if validation.retry_warnings:
                final_warnings.extend(validation.retry_warnings)
                self._write_text(
                    attempt_dir / "retry_warnings.txt",
                    "\n".join(validation.retry_warnings),
                )

            self._quality_records.append(
                {
                    "stage": stage,
                    "member": member.key,
                    "label": member.label or member.key,
                    "attempts": attempt_count,
                    "retry_reasons": retry_reasons,
                    "warnings": final_warnings,
                    "accepted_attempt": attempt,
                }
            )
            return completion.text

        raise RuntimeError(
            f"Unexpected validation state in stage '{stage}' for member '{member.key}'."
        )

    def _validate_output(
        self,
        *,
        text: str,
        required_headings: list[str] | None,
        run_round2_quality_gate: bool,
        enforce_status_footer: bool,
    ) -> OutputValidation:
        blocking: list[str] = []
        retry_warnings: list[str] = []

        if required_headings:
            blocking.extend(validate_required_headings(text, required_headings))

        if run_round2_quality_gate:
            quality = validate_round2_quality(text)
            blocking.extend(quality.blocking_errors)
            retry_warnings.extend(quality.retry_warnings)

        if enforce_status_footer:
            has_status = re.search(r"(?im)^##?\s*status\b", text) is not None
            if not has_status:
                retry_warnings.append(
                    "Milestone build output missing explicit status section heading."
                )

        return OutputValidation(
            blocking_errors=blocking,
            retry_warnings=retry_warnings,
        )

    def _build_manifest(self) -> dict[str, Any]:
        return {
            "created_at_utc": datetime.now(tz=UTC).isoformat(),
            "prompt_source_path": _sanitize_source_path(self.prompts.source_path),
            "template_hashes": {
                key: _sha256_text(value)
                for key, value in sorted(self.prompts.templates.items())
            },
            "role_framing_hashes": {
                key: _sha256_text(value)
                for key, value in sorted(self.prompts.role_framings.items())
            },
            "board": {
                "implementer_label": self.config.implementer_label,
                "synthesizer_label": self.config.synthesizer_label,
                "members": [
                    {
                        "key": member.key,
                        "label": member.label,
                        "provider": member.provider,
                        "model": member.model,
                        "roleFraming": member.role_framing,
                        "temperature": member.temperature,
                        "maxOutputTokens": member.max_output_tokens,
                    }
                    for member in self.config.board_members
                ],
            },
            "hardening_policy": {
                "max_validation_attempts_per_call": 2,
                "round2_quality_gate": "retry once on weak-critique heuristics",
                "provider_retries": {
                    "max_retries": self.provider_router.max_retries,
                    "retry_backoff_seconds": self.provider_router.retry_backoff_seconds,
                },
            },
        }

    def _write_completion_artifacts(self, attempt_dir: Path, completion: CompletionResult) -> None:
        attempt_dir.mkdir(parents=True, exist_ok=True)
        self._write_json(attempt_dir / "request.json", completion.request_payload)
        self._write_json(attempt_dir / "response.json", completion.response_payload)
        self._write_json(
            attempt_dir / "meta.json",
            {
                "provider": completion.provider,
                "model": completion.model,
                "endpoint": completion.endpoint,
                "status_code": completion.status_code,
            },
        )
        self._write_text(attempt_dir / "output.md", completion.text)

    def _role_framing(self, member: BoardMemberConfig) -> str:
        try:
            return self.prompts.role_framings[member.role_framing]
        except KeyError as exc:
            available = ", ".join(sorted(self.prompts.role_framings))
            raise ValueError(
                f"Unknown role framing '{member.role_framing}' for {member.key}. "
                f"Available framings: {available}"
            ) from exc

    def _member_by_label(self, label: str) -> BoardMemberConfig:
        for member in self.config.board_members:
            if (member.label or member.key) == label:
                return member
        raise ValueError(f"No board member found for label '{label}'")

    def _create_run_dir(self) -> Path:
        for attempt in range(1000):
            stamp = datetime.now(tz=UTC).strftime("%Y%m%d-%H%M%SZ")
            suffix = f"-{attempt}" if attempt else ""
            run_dir = self.output_root / f"{stamp}{suffix}"
            try:
                run_dir.mkdir(parents=True, exist_ok=False)
                return run_dir
            except FileExistsError:
                continue
        raise RuntimeError("Unable to allocate unique run directory name.")

    @staticmethod
    def _write_text(path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content.rstrip() + "\n", encoding="utf-8")

    @staticmethod
    def _write_json(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True, default=str)
            + "\n",
            encoding="utf-8",
        )


async def _gather_in_member_order(
    members: Iterable[BoardMemberConfig],
    coro_factory,
) -> list[MemberOutput]:
    tasks = [asyncio.create_task(coro_factory(member)) for member in members]
    return list(await asyncio.gather(*tasks))


def _build_scorecard_columns(members: list[BoardMemberConfig]) -> str:
    columns = ["Criterion"]
    for index, member in enumerate(members):
        alpha = chr(ord("A") + index)
        columns.append(f"{member.label or member.key} ({alpha})")
    return "| " + " | ".join(columns) + " |"


def _build_column_separators(members: list[BoardMemberConfig]) -> str:
    return "|".join(["-----------" for _ in members])


def _format_r1_or_r2_bundle(
    *,
    tag: str,
    item_prefix: str,
    outputs: list[MemberOutput],
    reviewer_label: str | None,
) -> str:
    chunks: list[str] = []
    for index, output in enumerate(outputs):
        alpha = chr(ord("A") + index)
        suffix = ""
        if reviewer_label and output.member_label == reviewer_label:
            suffix = " (yours)"
        label = f"{item_prefix} {alpha} — {output.member_label}{suffix}"
        chunks.append(
            f'<{tag} label="{label}">\n{output.text}\n</{tag}>'
        )
    return "\n\n".join(chunks)


def _format_r3_bundle(outputs: list[MemberOutput]) -> str:
    chunks: list[str] = []
    for output in outputs:
        chunks.append(
            f'<final_synthesis label="{output.member_label}">\n{output.text}\n</final_synthesis>'
        )
    return "\n\n".join(chunks)


def _compose_r2_bundle(all_r1: str, all_r2: str) -> str:
    return "\n\n".join(
        [
            "<round_1_proposals>",
            all_r1,
            "</round_1_proposals>",
            "<round_2_reviews>",
            all_r2,
            "</round_2_reviews>",
        ]
    )


def _compose_r3_bundle(all_r1: str, all_r2: str, all_r3: str) -> str:
    return "\n\n".join(
        [
            "<round_1_proposals>",
            all_r1,
            "</round_1_proposals>",
            "<round_2_reviews>",
            all_r2,
            "</round_2_reviews>",
            "<round_3_outputs>",
            all_r3,
            "</round_3_outputs>",
        ]
    )


def _extract_milestones(implementation_plan: str) -> list[str]:
    lines = implementation_plan.splitlines()
    milestones_section: list[str] = []
    in_section = False

    for line in lines:
        if line.strip() == "## Milestones":
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if in_section:
            milestones_section.append(line)

    text = "\n".join(milestones_section).strip()
    if not text:
        return [implementation_plan.strip()]

    heading_style = _split_milestones_by_heading(text)
    if heading_style:
        return heading_style

    name_style = _split_milestones_by_name_bullet(text)
    if name_style:
        return name_style

    return [text]


def _split_milestones_by_heading(text: str) -> list[str]:
    lines = text.splitlines()
    chunks: list[str] = []
    current: list[str] = []

    for line in lines:
        if re.match(r"^###\s+Milestone\b", line):
            if current:
                chunk = "\n".join(current).strip()
                if chunk:
                    chunks.append(chunk)
            current = [line]
            continue

        if current:
            current.append(line)

    if current:
        chunk = "\n".join(current).strip()
        if chunk:
            chunks.append(chunk)

    return chunks


def _split_milestones_by_name_bullet(text: str) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []

    for line in text.splitlines():
        if line.startswith("- **Name**"):
            if current:
                chunk = "\n".join(current).strip()
                if chunk:
                    chunks.append(chunk)
            current = [line]
            continue

        if current:
            current.append(line)

    if current:
        chunk = "\n".join(current).strip()
        if chunk:
            chunks.append(chunk)

    return chunks


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sanitize_source_path(path: Path, *, cwd: Path | None = None) -> str:
    if not path.is_absolute():
        return path.as_posix()

    cwd = cwd or Path.cwd()
    try:
        relative = path.resolve().relative_to(cwd.resolve())
    except ValueError:
        return path.name or path.as_posix()

    return relative.as_posix()


def build_orchestrator(
    *,
    config_path: Path,
    prompts_path: Path,
    output_root: Path,
) -> IdeaBoardOrchestrator:
    from .config import load_board_config

    config = load_board_config(config_path)
    prompts = load_prompt_library(prompts_path)
    return IdeaBoardOrchestrator(
        config=config,
        prompt_library=prompts,
        output_root=output_root,
    )
