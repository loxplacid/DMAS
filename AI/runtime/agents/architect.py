"""ArchitectAgent — produces architecture plans and design documents."""

from AI.runtime.agents.base import BaseAgent
from AI.runtime.providers.base import BaseProvider
from AI.runtime.validators.base import ValidatorChain
from AI.runtime.validators.role_validators import ArchitectValidator


class ArchitectAgent(BaseAgent):
    """Agent responsible for architecture planning and design."""

    def __init__(self, provider: BaseProvider) -> None:
        super().__init__(provider, validators=ValidatorChain([ArchitectValidator()]))

    @property
    def role(self) -> str:
        return "architect"
