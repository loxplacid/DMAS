"""DatabaseAgent — designs and implements database schemas."""

from AI.runtime.agents.base import BaseAgent
from AI.runtime.providers.base import BaseProvider


class DatabaseAgent(BaseAgent):
    """Agent responsible for database schema and migrations."""

    @property
    def role(self) -> str:
        return "database"
