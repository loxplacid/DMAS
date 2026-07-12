"""AI Framework Orchestrator Subsystem.

Coordinates the multi-agent workflow by synchronizing state management, 
task tracking, model routing, and prompt synthesis into a single, 
deterministic execution pipeline.
"""

import logging
import re
import sys
from pathlib import Path
from typing import Optional

# Ensure the project root is on sys.path so package imports resolve correctly.
# When run as `python AI/runtime/orchestrator.py`, Python adds AI/runtime/ to
# the path, not the project root — breaking `from AI.runtime...` imports.
_proj_root = Path(__file__).resolve().parent.parent.parent
if str(_proj_root) not in sys.path:
    sys.path.insert(0, str(_proj_root))

from AI.runtime.file_loader import FileLoader
from AI.runtime.state_manager import StateManager
from AI.runtime.task_manager import TaskManager
from AI.runtime.model_router import ModelRouter
from AI.runtime.prompt_builder import PromptBuilder

# Initialize structured logging
logger = logging.getLogger("AI.Runtime.Orchestrator")


class Orchestrator:
    """Central coordination node for the AI framework runtime environment."""

    def __init__(self) -> None:
        """Initializes all framework runtime controllers."""
        self._loader = FileLoader()
        self._state_manager = StateManager(self._loader)
        self._task_manager = TaskManager(self._loader)
        self._model_router = ModelRouter()
        self._prompt_builder = PromptBuilder(self._loader)

    @staticmethod
    def _resolve_agent_role(raw: str) -> str:
        """Normalise a task agent string to a config role key.

        Handles formats like:
          "** UI Engineer (`AGENTS/frontend.md`)"
          "UI Engineer"
          "frontend"
          "* architect"
        Extracts the first known role key found or falls back to the lowest common config name.
        """
        known_roles = {
            "architect", "backend", "frontend", "database",
            "reviewer", "qa", "docs", "merge",
        }
        # Try to extract the filename from a backticked path: AGENTS/frontend.md -> frontend
        m = re.search(r"`[^`/]+/(\w+)\.md`", raw)
        if m and m.group(1) in known_roles:
            return m.group(1)
        # Try stripping markdown bold/italic markers and parentheticals
        cleaned = re.sub(r"[*_`()]", "", raw).strip().lower()
        # Check if cleaned is already a known role
        if cleaned in known_roles:
            return cleaned
        # Fallback: take the first word that matches a known role
        for word in cleaned.split():
            if word in known_roles:
                return word
        # Last-resort fallback
        logger.warning("Could not resolve agent role from '%s', falling back to 'architect'", raw)
        return "architect"

    def execute_coordination_cycle(self) -> None:
        """Triggers the full orchestration sequence without model invocation."""
        try:
            # 1. Sync state and task
            self._state_manager.load()
            self._task_manager.load()

            # 2. Extract operational parameters
            current_owner = self._state_manager.owner()
            current_task = self._task_manager.task_id()
            raw_agent = self._task_manager.assigned_agent()
            # Normalise: "** UI Engineer (`AGENTS/frontend.md`)" -> "frontend"
            assigned_agent = self._resolve_agent_role(raw_agent)

            logger.info("--- Orchestration Execution Summary ---")
            logger.info(f"Active Task: {current_task}")
            logger.info(f"Current State: {self._state_manager.current_state()}")
            logger.info(f"System Owner: {current_owner}")
            logger.info(f"Assigned Agent: {assigned_agent}")

            # 3. Router selection (Non-invasive lookup)
            model = self._model_router.get_model(assigned_agent)
            temp = self._model_router.get_temperature(assigned_agent)
            logger.info(f"Model Selected: {model} (Temp: {temp})")

            # 4. Prompt synthesis
            prompt = self._prompt_builder.build(assigned_agent)
            
            logger.info("Successfully synthesized and persisted instruction set.")
            logger.info("Orchestration Cycle Complete.")

        except Exception as e:
            logger.error(f"Critical orchestration failure: {str(e)}")
            raise


def main() -> None:
    """Entry point: configures logging and runs a single orchestration cycle."""
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    orchestrator = Orchestrator()
    orchestrator.execute_coordination_cycle()


if __name__ == "__main__":
    main()
