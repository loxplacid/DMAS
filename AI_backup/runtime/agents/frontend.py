"""FrontendAgent — implements UI components."""

from AI.runtime.agents.base import BaseAgent
from AI.runtime.providers.base import BaseProvider


class FrontendAgent(BaseAgent):
    """Agent responsible for frontend / UI implementation."""

    @property
    def role(self) -> str:
        return "frontend"
