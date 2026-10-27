"""
Runs a mission from "pending" to "completed" (or "failed"), end to end:

    Board strategy -> Organization Builder -> Task execution -> Review -> Reflection

This runs as a FastAPI background task, dispatched right after the
mission is created (see `api/v1/endpoints/missions.py`). Because it
executes after the HTTP response has already been sent, it can't reuse
the request-scoped DB session (that's already closed) — it opens its
own via `SessionLocal()` and is responsible for committing and closing
it. Every stage commits its own progress so a client polling
`GET /missions/{id}` sees live status changes, and so a failure partway
through leaves a legible trail instead of losing everything.
"""
import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging_config import get_logger
from app.db.session import SessionLocal
from app.models.agent import Agent, AgentRole, AgentStatus
from app.models.department import Department, DepartmentStatus
from app.models.mission import Mission, MissionStatus
from app.models.task import Task, TaskStatus
from app.repositories.memory_repository import MemoryRepository
from app.services.llm import get_llm_provider
from app.services.llm.base import LLMError
from app.services.memory_service import MemoryService
from app.services.realtime import get_connection_manager
from app.services.tools import get_available_tools

logger = get_logger(__name__)

BOARD_TITLES = ["CEO", "CTO", "Chief Architect", "COO", "Chief Scientist"]


async def run_mission_pipeline(mission_id: uuid.UUID) -> None:
    db = SessionLocal()
    manager = get_connection_manager()
    try:
        try:
            mission = db.get(Mission, mission_id)
            if mission is None:
                logger.error("orchestration.mission_not_found", mission_id=str(mission_id))
                return

            log = logger.bind(mission_id=str(mission_id))
            provider = get_llm_provider()

            await _run_board_stage(db, mission, provider, log)
            await manager.broadcast(mission_id, {"type": "status", "status": mission.status.value})
            if mission.status == MissionStatus.FAILED:
                return

            await _run_organization_stage(db, mission, provider, log)
            await manager.broadcast(mission_id, {"type": "status", "status": mission.status.value})

            await _run_execution_stage(db, mission, provider, log, manager)
            await manager.broadcast(mission_id, {"type": "status", "status": mission.status.value})

            await _run_review_stage(db, mission, provider, log)
            await manager.broadcast(mission_id, {"type": "status", "status": mission.status.value})

            await _run_reflection_stage(db, mission, provider, log)

            mission.status = MissionStatus.COMPLETED
            db.commit()
            log.info("orchestration.mission_completed")
            await manager.broadcast(mission_id, {"type": "status", "status": mission.status.value})

        except Exception as exc:  # noqa: BLE001 — a background task must never raise
            logger.error("orchestration.mission_failed", mission_id=str(mission_id), error=str(exc))
            db.rollback()
            mission = db.get(Mission, mission_id)
            if mission is not None:
                mission.status = MissionStatus.FAILED
                mission.error_message = str(exc)[:2000]
                db.commit()
                await manager.broadcast(mission_id, {"type": "status", "status": mission.status.value})
    finally:
        db.close()


async def _run_board_stage(db: Session, mission: Mission, provider, log) -> None:
    mission.status = MissionStatus.PLANNING
    db.commit()

    prompt = (
        f'The mission objective is: "{mission.objective}"\n\n'
        'As the Executive Board, decide whether to approve this mission and give a '
        'one to two sentence strategic note on how the organization should approach it. '
        'Respond as JSON: {"approved": true|false, "strategy_note": "..."}'
    )
    try:
        result = await provider.complete_json(
            system="You are the Executive Board (CEO, CTO, Chief Architect, COO, Chief Scientist) "
            "of an autonomous cognitive enterprise, jointly deciding whether to greenlight a mission.",
            prompt=prompt,
            max_tokens=settings.LLM_MAX_TOKENS,
            stage="board_strategy",
        )
    except LLMError as exc:
        log.error("orchestration.board_stage_failed", error=str(exc))
        mission.status = MissionStatus.FAILED
        mission.error_message = f"Board strategy stage failed: {exc}"
        db.commit()
        return

    mission.strategy_note = result.get("strategy_note", "")

    for title in BOARD_TITLES:
        db.add(
            Agent(
                mission_id=mission.id,
                department_id=None,
                role=AgentRole.BOARD,
                title=title,
                responsibilities="Approves mission strategy and allocates resources.",
                status=AgentStatus.DONE,
            )
        )

    if not result.get("approved", True):
        mission.status = MissionStatus.FAILED
        mission.error_message = "The Executive Board did not approve this mission."
        db.commit()
        return

    db.commit()
    log.info("orchestration.board_approved")


async def _run_organization_stage(db: Session, mission: Mission, provider, log) -> None:
    mission.status = MissionStatus.ORGANIZING
    db.commit()

    memory_service = MemoryService(MemoryRepository(db))
    relevant_memories = memory_service.search(mission.objective)
    memory_context = ""
    if relevant_memories:
        lessons_text = "\n".join(f"- {m.content}" for m in relevant_memories)
        memory_context = (
            f"\nRelevant lessons from past missions (apply these if useful, ignore if not):\n"
            f"{lessons_text}\n"
        )
        log.info("orchestration.memory_consulted", count=len(relevant_memories))

    prompt = (
        f'Mission objective: "{mission.objective}"\n'
        f'Board strategy note: "{mission.strategy_note}"\n'
        f"{memory_context}\n"
        f"Design an organization to complete this mission. Propose at most "
        f"{settings.MAX_DEPARTMENTS_PER_MISSION} departments. Each department gets a name, "
        f"a one-sentence purpose, at most 2 workers (each with a title and one-sentence "
        f"responsibilities), and at most {settings.MAX_TASKS_PER_DEPARTMENT} concrete tasks "
        f"(each with a title and one-sentence description) that together accomplish the "
        f"department's purpose.\n\n"
        'Respond as JSON: {"title": "short mission title", "summary": "one sentence plan summary", '
        '"departments": [{"name": "...", "purpose": "...", '
        '"workers": [{"title": "...", "responsibilities": "..."}], '
        '"tasks": [{"title": "...", "description": "..."}]}]}'
    )
    plan = await provider.complete_json(
        system="You are the Organization Builder for an autonomous cognitive enterprise. "
        "You design the minimum viable organization needed to complete a mission.",
        prompt=prompt,
        max_tokens=settings.LLM_MAX_TOKENS,
        stage="mission_plan",
    )

    mission.title = plan.get("title") or mission.objective[:80]
    mission.execution_plan = plan
    db.commit()

    departments = plan.get("departments", [])[: settings.MAX_DEPARTMENTS_PER_MISSION]
    for dept_data in departments:
        department = Department(
            mission_id=mission.id,
            name=dept_data.get("name", "General"),
            purpose=dept_data.get("purpose", ""),
            status=DepartmentStatus.PENDING,
        )
        db.add(department)
        db.flush()  # assigns department.id without a full commit

        manager = Agent(
            mission_id=mission.id,
            department_id=department.id,
            role=AgentRole.MANAGER,
            title=f"{department.name} Manager",
            responsibilities=f"Coordinates the {department.name} department toward: {department.purpose}",
            status=AgentStatus.IDLE,
        )
        db.add(manager)

        workers = []
        for worker_data in dept_data.get("workers", [])[:2]:
            worker = Agent(
                mission_id=mission.id,
                department_id=department.id,
                role=AgentRole.WORKER,
                title=worker_data.get("title", "Worker"),
                responsibilities=worker_data.get("responsibilities", ""),
                status=AgentStatus.IDLE,
            )
            db.add(worker)
            workers.append(worker)

        reviewer = Agent(
            mission_id=mission.id,
            department_id=department.id,
            role=AgentRole.REVIEWER,
            title=f"{department.name} Reviewer",
            responsibilities=f"Reviews completed work for the {department.name} department.",
            status=AgentStatus.IDLE,
        )
        db.add(reviewer)
        db.flush()

        tasks_data = dept_data.get("tasks", [])[: settings.MAX_TASKS_PER_DEPARTMENT]
        for i, task_data in enumerate(tasks_data):
            assigned_worker = workers[i % len(workers)] if workers else None
            db.add(
                Task(
                    mission_id=mission.id,
                    department_id=department.id,
                    agent_id=assigned_worker.id if assigned_worker else None,
                    title=task_data.get("title", "Untitled task"),
                    description=task_data.get("description", ""),
                    sequence=i,
                    status=TaskStatus.PENDING,
                )
            )

    db.commit()
    log.info("orchestration.organization_built", departments=len(departments))


async def _run_execution_stage(db: Session, mission: Mission, provider, log, manager) -> None:
    mission.status = MissionStatus.EXECUTING
    db.commit()

    tools = get_available_tools(db)
    tool_descriptions = "\n".join(f'- "{t.name}": {t.description}' for t in tools.values())

    departments = db.query(Department).filter(Department.mission_id == mission.id).all()

    for department in departments:
        department.status = DepartmentStatus.ACTIVE
        db.commit()

        tasks = (
            db.query(Task)
            .filter(Task.department_id == department.id)
            .order_by(Task.sequence)
            .all()
        )
        for task in tasks:
            task.status = TaskStatus.IN_PROGRESS
            db.commit()
            await manager.broadcast(
                mission.id, {"type": "task_update", "task_id": str(task.id), "status": task.status.value}
            )

            agent_title = task_agent_title(db, task)
            try:
                await _execute_task(db, mission, department, task, provider, tools, tool_descriptions, agent_title)
                task.status = TaskStatus.COMPLETED
            except LLMError as exc:
                task.status = TaskStatus.FAILED
                task.result = f"Task failed: {exc}"
                log.error("orchestration.task_failed", task_id=str(task.id), error=str(exc))

            db.commit()
            await manager.broadcast(
                mission.id, {"type": "task_update", "task_id": str(task.id), "status": task.status.value}
            )

    log.info("orchestration.execution_complete")


async def _execute_task(db, mission, department, task, provider, tools, tool_descriptions, agent_title) -> None:
    """
    Two-phase execution: first ask whether the task needs a tool (and
    which one), actually run that tool if so, then produce the task's
    final result — informed by the tool's real output, not a guess at
    what it might return.
    """
    decision_prompt = (
        f'Mission objective: "{mission.objective}"\n'
        f'Your task: "{task.title}" — {task.description}\n\n'
        f"Available tools:\n{tool_descriptions}\n\n"
        "Decide whether completing this task well requires using one of these tools. "
        'Respond as JSON: {"use_tool": "web_fetch"|"create_artifact"|null, "tool_input": {...}}\n'
        'For "web_fetch", tool_input is {"url": "..."}.\n'
        'For "create_artifact", tool_input is {"filename": "...", "content": "...", "content_type": "..."}.\n'
        "If no tool is needed, use_tool must be null."
    )
    decision = await provider.complete_json(
        system=f"You are a {agent_title} deciding how to approach a task.",
        prompt=decision_prompt,
        max_tokens=settings.LLM_MAX_TOKENS,
        stage="task_tool_decision",
    )

    tool_output_text = ""
    tool_name = decision.get("use_tool")
    if tool_name and tool_name in tools:
        tool_input = decision.get("tool_input") or {}
        if tool_name == "create_artifact":
            tool_input = {
                **tool_input,
                "mission_id": mission.id,
                "task_id": task.id,
            }
        result = await tools[tool_name].run(**tool_input)
        tool_output_text = (
            f'\nYou used the "{tool_name}" tool. '
            f"{'Result: ' + result.output if result.success else 'It failed: ' + (result.error or 'unknown error')}\n"
        )

    result_prompt = (
        f'Mission objective: "{mission.objective}"\n'
        f'Department: {department.name} — {department.purpose}\n'
        f'Your task: "{task.title}" — {task.description}\n'
        f"{tool_output_text}\n"
        "Produce the deliverable for this task directly (the actual output, not a "
        "description of what you would do). Keep it concise (a few sentences to a "
        "short paragraph).\n\n"
        'Respond as JSON: {"result": "the actual deliverable text", "status": "completed"}'
    )
    outcome = await provider.complete_json(
        system=f"You are a {agent_title} working on an autonomous mission team. "
        "You do the work directly and report a concrete result.",
        prompt=result_prompt,
        max_tokens=settings.LLM_MAX_TOKENS,
        stage="task_execution",
    )
    task.result = outcome.get("result", "")


def task_agent_title(db: Session, task: Task) -> str:
    if task.agent_id:
        agent = db.get(Agent, task.agent_id)
        if agent:
            return agent.title
    return "specialist"


async def _run_review_stage(db: Session, mission: Mission, provider, log) -> None:
    mission.status = MissionStatus.REVIEWING
    db.commit()

    departments = db.query(Department).filter(Department.mission_id == mission.id).all()
    for department in departments:
        tasks = db.query(Task).filter(Task.department_id == department.id).all()
        results_summary = "\n".join(f"- {t.title}: {t.result or '(no result)'}" for t in tasks)

        prompt = (
            f"Department: {department.name} — {department.purpose}\n"
            f"Completed work:\n{results_summary}\n\n"
            "As the department reviewer, assess whether this work satisfies the department's "
            "purpose. Give a one-sentence review note.\n\n"
            'Respond as JSON: {"approved": true|false, "review_note": "..."}'
        )
        review = await provider.complete_json(
            system="You are a department reviewer verifying completed work meets the bar "
            "before it's reported back to the mission.",
            prompt=prompt,
            max_tokens=settings.LLM_MAX_TOKENS,
            stage="department_review",
        )
        department.review_note = review.get("review_note", "")
        department.status = DepartmentStatus.COMPLETED
        db.commit()

    log.info("orchestration.review_complete")


async def _run_reflection_stage(db: Session, mission: Mission, provider, log) -> None:
    departments = db.query(Department).filter(Department.mission_id == mission.id).all()
    dept_summary = "\n".join(f"- {d.name}: {d.review_note or '(no review)'}" for d in departments)

    prompt = (
        f'Mission objective: "{mission.objective}"\n'
        f"Department outcomes:\n{dept_summary}\n\n"
        "Write a short mission summary and one key lesson learned for future missions.\n\n"
        'Respond as JSON: {"summary": "...", "lessons_learned": ["..."]}'
    )
    reflection = await provider.complete_json(
        system="You are the Reflection Engine, producing a closing summary and lessons "
        "learned after a mission completes.",
        prompt=prompt,
        max_tokens=settings.LLM_MAX_TOKENS,
        stage="reflection",
    )
    mission.summary = reflection.get("summary", "")
    db.commit()

    memory_service = MemoryService(MemoryRepository(db))
    lessons = reflection.get("lessons_learned", [])
    for lesson in lessons:
        if not lesson or not isinstance(lesson, str):
            continue
        memory_service.record(
            title=f"Lesson from: {mission.title or mission.objective[:60]}",
            content=lesson,
            source_mission_id=mission.id,
        )

    log.info("orchestration.reflection_complete", lessons_recorded=len(lessons))
