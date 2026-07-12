"""BackendAgent — implements backend code."""

from AI.runtime.agents.base import BaseAgent
from AI.runtime.providers.base import BaseProvider
from AI.runtime.validators.base import ValidatorChain
from AI.runtime.validators.role_validators import BackendValidator


class BackendAgent(BaseAgent):
    """Agent responsible for backend implementation."""

    def __init__(self, provider: BaseProvider) -> None:
        super().__init__(provider, validators=ValidatorChain([BackendValidator()]))

    @property
    def role(self) -> str:
        return "backend"
