"""AI Framework File Loading and Data Persistence Utility.

Provides robust, production-grade storage interfaces for loading multi-agent roles,
reading/writing project configurations, managing system states, and updating active tasks.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, Union

# Instantiate a dedicated logger for the runtime subsystem
logger = logging.getLogger("AI.Runtime.FileLoader")


class FileLoaderError(Exception):
    """Base exception class for all AI framework file system operations."""
    pass


class FileLoader:
    """Encapsulates layout-aware file interaction logic for the AI ecosystem."""

    def __init__(self, base_dir: Union[Path, str, None] = None) -> None:
        """Initializes the loader workspace root mapping layout dynamically.

        Args:
            base_dir: Optional root path of the framework workspace. 
                      Defaults to the calculated parent of the runtime directory.
        """
        if base_dir:
            self.base_path = Path(base_dir).resolve()
        else:
            # Fallback calculations to automatically map the standard 'AI/' repository root
            self.base_path = Path(__file__).resolve().parent.parent

        logger.info(f"FileLoader running with root workspace coordinate mapped to: {self.base_path}")

    def _resolve_path(self, path: Union[Path, str]) -> Path:
        """Helper to safely resolve inputs to localized or absolute paths."""
        p = Path(path)
        return p if p.is_absolute() else (self.base_path / p).resolve()

    def read(self, path: Union[Path, str]) -> str:
        """Reads a text file's layout contents enforcing strict UTF-8 decoding maps.

        Args:
            path: Target filesystem path coordinates.

        Returns:
            The complete uncompressed file string data.

        Raises:
            FileLoaderError: If file permissions or existence validations fail.
        """
        target = self._resolve_path(path)
        try:
            logger.debug(f"Executing explicit text stream fetch at path: {target}")
            return target.read_text(encoding="utf-8")
        except FileNotFoundError:
            msg = f"Target workspace text reference missing at coordinate: {target}"
            logger.error(msg)
            raise FileLoaderError(msg)
        except Exception as e:
            msg = f"Failed to successfully parse or decode file contents at {target}: {str(e)}"
            logger.error(msg)
            raise FileLoaderError(msg)

    def write(self, path: Union[Path, str], content: str) -> None:
        """Committed writes of raw data blocks to designated file targets safely.

        Args:
            path: Target write layout path location.
            content: Text block to overwrite or create.
        """
        target = self._resolve_path(path)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            logger.info(f"Successfully serialized plaintext file footprint update to: {target}")
        except Exception as e:
            msg = f"Critical file transaction interruption on execution path {target}: {str(e)}"
            logger.error(msg)
            raise FileLoaderError(msg)

    def read_json(self, path: Union[Path, str]) -> Dict[str, Any]:
        """Loads and converts serializable configurations from storage files.

        Args:
            path: Input path target mapping file location.
        """
        raw_text = self.read(path)
        try:
            data = json.loads(raw_text)
            if not isinstance(data, dict):
                raise ValueError("Parsed JSON root node configuration must form a mapping dictionary object.")
            return data
        except (json.JSONDecodeError, ValueError) as e:
            msg = f"Structural syntax violation detected while reading configuration layout data {path}: {str(e)}"
            logger.error(msg)
            raise FileLoaderError(msg)

    def write_json(self, path: Union[Path, str], data: Dict[str, Any]) -> None:
        """Formats and saves target runtime configurations to structural data keys.

        Args:
            path: Target JSON output serialization path.
            data: Mapping dataset dictionary to persist.
        """
        try:
            serialized_data = json.dumps(data, indent=4, ensure_ascii=False)
            self.write(path, serialized_data)
        except TypeError as e:
            msg = f"Supplied dataset formatting failed validation constraint profiles for JSON conversion: {str(e)}"
            logger.error(msg)
            raise FileLoaderError(msg)

    def load_agent(self, role: str) -> str:
        """Fetches systemic system rules defined for a given worker module framework role.

        Args:
            role: Worker role profile identifier string matching the target file layout.
        """
        agent_target = Path("AGENTS") / f"{role}.md"
        return self.read(agent_target)

    def load_context(self, filename: str) -> str:
        """Extracts contextual parameters, specification maps, or rulebooks from reference volumes.

        Args:
            filename: The target filename string (e.g., 'project.md' or 'architecture.md').
        """
        context_target = Path("CONTEXT") / filename
        return self.read(context_target)

    def load_task(self) -> str:
        """Loads the current task context tracking system layout blueprint."""
        return self.read(Path("TASKS") / "current_task.md")

    def load_state(self) -> Dict[str, Any]:
        """Extracts structural application state tracks directly from the local matrix configuration."""
        return self.read_json(Path("STATE MACHINE") / "state.json")

    def save_prompt(self, prompt: str) -> None:
        """Saves generated execution prompts safely out to persistent tracking files.

        Args:
            prompt: Completely assembled instruction parameters prepared for prompt pipeline delivery.
        """
        log_path = Path("runtime") / "generated_prompt.cache"
        self.write(log_path, prompt)
