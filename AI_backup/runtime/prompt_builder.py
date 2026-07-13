"""AI Framework Prompt Builder Subsystem.

Synthesizes high-leverage context volumes, system role guidelines, and active task states
into a single, structured instruction block for LLM inference delivery.
"""

import logging
from pathlib import Path
from typing import Dict, Any
from AI.runtime.file_loader import FileLoader, FileLoaderError

# Initialize structured logging
logger = logging.getLogger("AI.Runtime.PromptBuilder")


class PromptBuilderError(Exception):
    """Base exception for all prompt synthesis and template mapping failures."""
    pass


class PromptBuilder:
    """Aggregates multi-source framework intelligence into a unified delivery prompt."""

    def __init__(self, file_loader: FileLoader) -> None:
        """Initializes the prompt synthesizer with the framework file loading utility.

        Args:
            file_loader: An operational instance of the core FileLoader utility.
        """
        self._loader = file_loader

    def build(self, role: str) -> str:
        """Constructs the comprehensive system prompt by stitching localized framework documents.

        Args:
            role: Worker role identifier (e.g., 'architect', 'backend') to fetch system instructions.
        """
        try:
            logger.info(f"Synthesizing unified instruction payload for role: {role}")
            
            prompt_sections = {
                "SYSTEM": self._loader.load_agent(role),
                "PROJECT": self._loader.load_context("project.md"),
                "ARCHITECTURE": self._loader.load_context("architecture.md"),
                "DATABASE": self._loader.load_context("database.md"),
                "UI": self._loader.load_context("ui_guidelines.md"),
                "CODING RULES": self._loader.load_context("coding_rules.md"),
                "DECISIONS": self._loader.load_context("decisions.md"),
                "CURRENT TASK": self._loader.load_task(),
                "CURRENT STATE": self._format_state(self._loader.load_state()),
                "USER OBJECTIVE": self._loader.read(Path("TASKS") / "user_objective.txt")
            }

            full_prompt = self._assemble_sections(prompt_sections)
            
            # Persist the final synthesized instruction set out to the framework outbox
            self._loader.write(Path("runtime") / "outbox" / "prompt.md", full_prompt)
            self._last_prompt = full_prompt
            
            return full_prompt

        except FileLoaderError as e:
            err_msg = f"Critical framework synthesis interruption: {str(e)}"
            logger.error(err_msg)
            raise PromptBuilderError(err_msg)

    def save_last_prompt(self) -> None:
        """Persist the most recently built prompt to the framework outbox.

        This is used as an exit action in config.yaml pipeline stages.
        If no prompt has been built yet, this is a no-op.
        """
        if hasattr(self, "_last_prompt") and self._last_prompt:
            self._loader.write(Path("runtime") / "outbox" / "prompt.md", self._last_prompt)
            logger.info("Saved last prompt to runtime/outbox/prompt.md")

    def _assemble_sections(self, sections: Dict[str, str]) -> str:
        """Helper method to format and encapsulate structural headers for prompt delivery."""
        output = []
        for header, content in sections.items():
            output.append(f"# {header}\n\n{content}\n")
        return "\n---".join(output)

    def _format_state(self, state: Dict[str, Any]) -> str:
        """Flattens raw JSON state dictionaries into human-readable instruction lines."""
        lines = [f"{key}: {value}" for key, value in state.items()]
        return "\n".join(lines)

#
