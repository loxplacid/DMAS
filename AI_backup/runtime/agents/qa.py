"""QAAgent — verifies quality and runs tests."""

from AI.runtime.agents.base import BaseAgent
from AI.runtime.providers.base import BaseProvider
from AI.runtime.validators.base import ValidatorChain
from AI.runtime.validators.role_validators import QAValidator


class QAAgent(BaseAgent):
    """Agent responsible for quality assurance and testing."""

    def __init__(self, provider: BaseProvider) -> None:
        super().__init__(provider, validators=ValidatorChain([QAValidator()]))

    @property
    def role(self) -> str:
        return "qa"
