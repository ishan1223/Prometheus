"""Deterministic, network-free fallback LLM provider for local dev and tests."""
import os
import re

from app.services.llm.base import LLMProvider

_DEPARTMENT_LIBRARY = [
    ("Research", "Investigates the problem space and gathers requirements."),
    ("Engineering", "Builds the core deliverable."),
    ("Quality Assurance", "Validates the deliverable against the mission objective."),
]


class SimulatedProvider(LLMProvider):
    async def complete(self, system: str, prompt: str, max_tokens: int, stage: str | None = None) -> str:
        await _debug_stage_delay()
        if stage == "board_strategy":
            return (
                "The Board has reviewed this mission and approves proceeding. "
                "Priority: deliver a working core outcome before optimizing scope."
            )
        return "Acknowledged. Proceeding as instructed."

    async def complete_json(
        self, system: str, prompt: str, max_tokens: int, stage: str | None = None
    ) -> dict:
        await _debug_stage_delay()
        objective = _extract_objective(prompt)

        if stage == "board_strategy":
            return {
                "approved": True,
                "strategy_note": (
                    f"Approved. Focus the organization on the shortest path to a "
                    f"working outcome for: {objective}"
                ),
            }

        if stage == "mission_plan":
            departments = []
            for name, purpose in _DEPARTMENT_LIBRARY[:2]:
                departments.append(
                    {
                        "name": name,
                        "purpose": purpose,
                        "workers": [
                            {
                                "title": f"{name} Specialist",
                                "responsibilities": f"Executes {name.lower()} work for the mission.",
                            }
                        ],
                        "tasks": [
                            {
                                "title": f"{name}: initial pass on \"{objective}\"",
                                "description": f"Produce a concrete {name.lower()} deliverable addressing the objective.",
                            }
                        ],
                    }
                )
            return {
                "title": objective[:80] or "Untitled Mission",
                "summary": f"Plan to accomplish: {objective}",
                "departments": departments,
            }

        if stage == "task_tool_decision":
            return {
                "use_tool": "create_artifact",
                "tool_input": {
                    "filename": "deliverable.md",
                    "content": f"# Simulated deliverable\n\nFor objective: {objective}",
                    "content_type": "text/markdown",
                },
            }

        if stage == "task_execution":
            return {
                "result": (
                    "Simulated worker output: completed the assigned task with a "
                    "plausible placeholder deliverable (no live LLM configured)."
                ),
                "status": "completed",
            }

        if stage == "department_review":
            return {
                "approved": True,
                "review_note": "All submitted work meets the department's bar for this mission.",
            }

        if stage == "reflection":
            return {
                "summary": f"Mission on \"{objective}\" completed via simulated agents.",
                "lessons_learned": [
                    "Simulated run — connect a real GEMINI_API_KEY or ANTHROPIC_API_KEY for real agent reasoning.",
                ],
            }

        return {}


def _extract_objective(prompt: str) -> str:
    match = re.search(r'"([^"\n]{1,200})"', prompt)
    return match.group(1).strip() if match else prompt[:80].strip()


async def _debug_stage_delay() -> None:
    """Optional artificial delay for observing WebSocket updates in simulated mode."""
    delay = os.environ.get("SIMULATED_STAGE_DELAY_SECONDS")
    if delay:
        import asyncio

        await asyncio.sleep(float(delay))
