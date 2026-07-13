"""ReviewerAgent — reviews code and architecture."""

from AI.runtime.agents.base import BaseAgent
from AI.runtime.providers.base import BaseProvider
from AI.runtime.validators.base import ValidatorChain
from AI.runtime.validators.role_validators import ReviewerValidator


class ReviewerAgent(BaseAgent):
    """Agent responsible for reviewing work from other agents."""

    def __init__(self, provider: BaseProvider) -> None:
        super().__init__(provider, validators=ValidatorChain([ReviewerValidator()]))

    @property
    def role(self) -> str:
        return "reviewer"
