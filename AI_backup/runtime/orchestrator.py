"""AI Framework Orchestrator Subsystem.

Thin wrapper around the data-driven Pipeline engine.  The pipeline stages,
transitions, entry/exit actions, and validators are defined entirely in
config.yaml — no Python changes needed to add, remove, or reorder a stage.
"""

import logging
import sys
from pathlib import Path

# Ensure the project root is on sys.path so package imports resolve correctly.
_proj_root = Path(__file__).resolve().parent.parent.parent
if str(_proj_root) not in sys.path:
    sys.path.insert(0, str(_proj_root))

from AI.runtime.pipeline import Pipeline, PipelineError

logger = logging.getLogger("AI.Runtime.Orchestrator")


class Orchestrator:
    """Central coordination node that delegates to the config-driven Pipeline."""

    def __init__(self) -> None:
        self._pipeline = Pipeline()

    def execute_coordination_cycle(self) -> list[str]:
        """Run the pipeline from its current stage until completion.

        Returns:
            List of every stage visited in order.
        """
        logger.info("Orchestrator — starting pipeline cycle")
        visited = self._pipeline.run_all()
        logger.info("Orchestrator — pipeline finished. Visited: %s", visited)
        return visited


def main() -> None:
    """Entry point: configures logging and runs the pipeline."""
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    orch = Orchestrator()
    orch.execute_coordination_cycle()


if __name__ == "__main__":
    main()
