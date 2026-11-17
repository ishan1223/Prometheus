"""
Maps tool name -> instance for the current DB session. Tools that touch
the database (ArtifactTool) need a session; tools that don't (WebFetchTool)
just ignore it. Centralizing this is what lets orchestration ask for
"the artifact tool" without knowing how it's constructed.
"""
from sqlalchemy.orm import Session

from app.services.tools.artifact_tool import ArtifactTool
from app.services.tools.base import Tool
from app.services.tools.web_fetch_tool import WebFetchTool


def get_available_tools(db: Session) -> dict[str, Tool]:
    return {
        "create_artifact": ArtifactTool(db),
        "web_fetch": WebFetchTool(),
    }


def get_tool(db: Session, name: str) -> Tool | None:
    return get_available_tools(db).get(name)
