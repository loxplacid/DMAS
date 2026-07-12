"""MergeAgent — verifies merge readiness and finalises tasks."""

from AI.runtime.agents.base import BaseAgent
from AI.runtime.providers.base import BaseProvider


class MergeAgent(BaseAgent):
    """Agent responsible for merge verification and task closure."""

    @property
    def role(self) -> str:
        return "merge"
