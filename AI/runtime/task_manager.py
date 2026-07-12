"""AI Framework Task Manager Subsystem.

Provides structural parsing, modification, and persistence validation mechanisms for
handling the framework's active operational task configuration (current_task.md).
"""

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
from AI.runtime.file_loader import FileLoader, FileLoaderError

# Initialize structured logging
logger = logging.getLogger("AI.Runtime.TaskManager")


class TaskManagerError(Exception):
    """Base exception for all configuration extraction and task formatting failures."""
    pass


@dataclass
class ActiveTask:
    """Represents a strongly typed structural map of the active system task context parameters."""
    task_id: str = "UNKNOWN"
    title: str = "UNKNOWN"
    objective: str = "UNKNOWN"
    background: str = "UNKNOWN"
    requirements: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    files_affected: List[str] = field(default_factory=list)
    acceptance_criteria: List[str] = field(default_factory=list)
    assigned_agent: str = "UNKNOWN"
    status: str = "OPEN"
    notes: str = ""


class TaskManager:
    """Manages structural task data boundaries by parsing and writing current_task.md."""

    def __init__(self, file_loader: FileLoader) -> None:
        """Initializes the task manager tracking engine with a decoupled FileLoader instance.

        Args:
            file_loader: An operational instance of the core FileLoader utility.
        """
        self._loader = file_loader
        self._current_task: Optional[ActiveTask] = None
        self._relative_task_path = Path("TASKS") / "current_task.md"
        
        # Load immediately to populate operational caching states
        self.load()

    def load(self) -> ActiveTask:
        """Loads and compiles raw Markdown blocks into a strongly typed ActiveTask cache layer.

        Raises:
            TaskManagerError: If formatting syntax structures prevent consistent attribute mapping.
        """
        try:
            content = self._loader.read(self._relative_task_path)
            self._current_task = self._parse_markdown_to_dataclass(content)
            logger.debug(f"Active task configuration [{self._current_task.task_id}] synchronized successfully.")
            return self._current_task
        except FileLoaderError as e:
            err_msg = f"Failed to access active task blueprint file: {str(e)}"
            logger.error(err_msg)
            raise TaskManagerError(err_msg)

    def save(self) -> None:
        """Serializes current active task properties cleanly back into current_task.md markdown structure."""
        if not self._current_task:
            raise TaskManagerError("Cannot execute write sequence: No active runtime task trace loaded in memory.")
        
        try:
            markdown_content = self._parse_dataclass_to_markdown(self._current_task)
            self._loader.write(self._relative_task_path, markdown_content)
            logger.info(f"Successfully flushed active task updates for [{self._current_task.task_id}] back to disk.")
        except FileLoaderError as e:
            err_msg = f"Critical file transaction tracking interruption while writing active task changes: {str(e)}"
            logger.error(err_msg)
            raise TaskManagerError(err_msg)

    # --- Property Accessor Layers ---

    def task_id(self) -> str:
        """Returns the unique alpha-numeric tracker identifier matching the current task profile."""
        return self._get_active_task().task_id

    def title(self) -> str:
        """Returns the active descriptive title string of the loaded workspace operation."""
        return self._get_active_task().title

    def description(self) -> str:
        """Alias for the core project Objective statement parameter mapping layout."""
        return self._get_active_task().objective

    def requirements(self) -> List[str]:
        """Returns the isolated collection of specific engineering system delivery requirements."""
        return self._get_active_task().requirements

    def acceptance(self) -> List[str]:
        """Returns the concrete list of system validation metrics required to close the task block."""
        return self._get_active_task().acceptance_criteria

    def priority(self) -> str:
        """Extracts task execution priority tiering indices from metadata tags if present, or defaults to normal."""
        match = re.search(r"\[(P\d+)\]", self.task_id())
        return match.group(1) if match else "NORMAL"

    def assigned_agent(self) -> str:
        """Returns the system file mapping label indicating which agent is responsible for execution."""
        return self._get_active_task().assigned_agent

    def status(self) -> str:
        """Returns the active workflow checkpoint state tracker configuration loop value."""
        return self._get_active_task().status

    def set_status(self, new_status: str) -> None:
        """Updates internal status tracks safely prior to triggering serialization saves."""
        task = self._get_active_task()
        task.status = new_status.strip().upper()

    # --- Structural Internal Helper Methods ---

    def _get_active_task(self) -> ActiveTask:
        """Defensive tracking fallback helper to guarantee valid state initialization before returns."""
        if not self._current_task:
            raise TaskManagerError("Active runtime data trace context requested before calling load().")
        return self._current_task

    def _parse_markdown_to_dataclass(self, content: str) -> ActiveTask:
        """Applies explicit key token regex segment scans to decouple plain markdown logs to structures."""
        task = ActiveTask()
        
        # Internal regex dictionary capturing field lines matching custom task layouts
        meta_patterns = {
            "task_id": r"\*\s*Task ID:\s*(.*)",
            "title": r"\*\s*Title:\s*(.*)",
            "objective": r"\*\s*Objective:\s*(.*)",
            "background": r"\*\s*Background:\s*(.*)",
            "assigned_agent": r"\*\s*Assigned Agent:\s*(.*)",
            "status": r"\*\s*Status:\s*(.*)",
            "notes": r"\*\s*Notes:\s*(.*)"
        }
        
        for field_key, regex_str in meta_patterns.items():
            match = re.search(regex_str, content, re.IGNORECASE)
            if match:
                setattr(task, field_key, match.group(1).strip())

        # Multiline array section parsing
        task.requirements = self._extract_markdown_list_section(content, "Requirements")
        task.constraints = self._extract_markdown_list_section(content, "Constraints")
        task.files_affected = self._extract_markdown_list_section(content, "Files Affected")
        task.acceptance_criteria = self._extract_markdown_list_section(content, "Acceptance Criteria")

        return task

    def _extract_markdown_list_section(self, content: str, section_header: str) -> List[str]:
        """Extracts bulleted lines falling directly under specified markdown section block anchors."""
        lines = content.splitlines()
        extracted_elements: List[str] = []
        in_target_block = False
        
        for line in lines:
            cleaned = line.strip()
            if not cleaned:
                continue
                
            if cleaned.startswith(f"* **{section_header}:**") or cleaned.startswith(f"### {section_header}") or cleaned.startswith(f"## {section_header}"):
                in_target_block = True
                continue
            elif in_target_block and (cleaned.startswith("* **") or cleaned.startswith("###") or cleaned.startswith("##")):
                # Hit next operational header section block boundary context sequence
                break
                
            if in_target_block:
                # Catch standardized dash or list bullet markers clean values
                item_match = re.match(r"^[-*+]\s+(.*)", cleaned)
                if item_match:
                    extracted_elements.append(item_match.group(1).strip())
                elif cleaned and cleaned[0].isdigit():
                    item_match_numeric = re.match(r"^\d+[\).]\s+(.*)", cleaned)
                    if item_match_numeric:
                        extracted_elements.append(item_match_numeric.group(1).strip())
                        
        return extracted_elements

    def _parse_dataclass_to_markdown(self, task: ActiveTask) -> str:
        """Assembles internal data parameters back into high-leverage production markdown footprints."""
        sb = []
        sb.append("# Active Project Task\n")
        sb.append(f"* **Task ID:** {task.task_id}")
        sb.append(f"* **Title:** {task.title}")
        sb.append(f"* **Objective:** {task.objective}")
        sb.append(f"* **Background:** {task.background}\n")
        
        sb.append("* **Requirements:**")
        for req in task.requirements:
            sb.append(f"    - {req}")
            
        sb.append("\n* **Constraints:**")
        for const in task.constraints:
            sb.append(f"    - {const}")
            
        sb.append("\n* **Files Affected:**")
        for f in task.files_affected:
            sb.append(f"    - {f}")
            
        sb.append("\n* **Acceptance Criteria:**")
        for ac in task.acceptance_criteria:
            sb.append(f"    - {ac}")
            
        sb.append(f"\n* **Assigned Agent:** {task.assigned_agent}")
        sb.append(f"* **Status:** {task.status}")
        sb.append(f"* **Notes:** {task.notes}")
        
        return "\n".join(sb) + "\n"
