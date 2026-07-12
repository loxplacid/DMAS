"""DocsAgent — writes and updates documentation."""

from AI.runtime.agents.base import BaseAgent
from AI.runtime.providers.base import BaseProvider


class DocsAgent(BaseAgent):
    """Agent responsible for documentation."""

    @property
    def role(self) -> str:
        return "docs"
