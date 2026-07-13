"""AI Framework State Machine Manager Subsystem.

Provides strict, deterministic state machine enforcement, preventing structural
race conditions or illegal runtime transition loops across the multi-agent framework.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from AI.runtime.file_loader import FileLoader, FileLoaderError

# Initialize structured logging
logger = logging.getLogger("AI.Runtime.StateManager")


class StateMachineError(Exception):
    """Base architectural error for all invalid state transitions and operations."""
    pass


class InvalidTransitionError(StateMachineError):
    """Raised explicitly when an unmapped or illegal state transition is attempted."""
    pass


class StateManager:
    """Manages structural runtime states by parsing valid boundaries from transitions.md."""

    def __init__(self, file_loader: FileLoader) -> None:
        """Initializes the state engine with an injected storage file loader component.

        Args:
            file_loader: An operational instance of the core FileLoader utility.
        """
        self._loader = file_loader
        self._state_cache: Dict[str, Any] = {}
        self._allowed_transitions: Dict[str, List[str]] = {}
        
        # Load constraints immediately upon instantiation to guarantee absolute system readiness
        self._parse_transitions_rulebook()
        self.load()

    def _parse_transitions_rulebook(self) -> None:
        """Parses transitions.md to map legitimate directional state routes."""
        try:
            content = self._loader.read(Path("STATE MACHINE") / "transitions.md")
            
            current_source: Optional[str] = None
            for line in content.splitlines():
                line = line.strip()
                if not line:
                    continue
                
                # Check for state definitions matching Markdown header hierarchies or lists
                if line.startswith("##") or line.endswith(":"):
                    current_source = line.replace("##", "").replace(":", "").strip().upper()
                    if current_source not in self._allowed_transitions:
                        self._allowed_transitions[current_source] = []
                elif line.startswith("-") and current_source:
                    target_state = line.replace("-", "").strip().upper()
                    self._allowed_transitions[current_source].append(target_state)
                    
            logger.info(f"State machine transitions validation matrix initialized with {len(self._allowed_transitions)} states.")
        except FileLoaderError as e:
            err_msg = f"Critical dependency transitions.md is completely inaccessible: {str(e)}"
            logger.error(err_msg)
            raise StateMachineError(err_msg)

    def load(self) -> Dict[str, Any]:
        """Synchronizes local runtime memory cache with active state matrix files."""
        try:
            self._state_cache = self._loader.load_state()
            logger.debug("State machine configuration trace synchronized successfully.")
            return self._state_cache
        except FileLoaderError as e:
            err_msg = f"Failed to successfully fetch runtime state cache layers: {str(e)}"
            logger.error(err_msg)
            raise StateMachineError(err_msg)

    def save(self) -> None:
        """Serializes current runtime memory cache layers safely back into file blocks."""
        try:
            self._loader.write_json(Path("STATE MACHINE") / "state.json", self._state_cache)
            logger.debug("Local memory state trace flushed successfully to state.json.")
        except FileLoaderError as e:
            err_msg = f"Critical serialization write interruption back to state.json: {str(e)}"
            logger.error(err_msg)
            raise StateMachineError(err_msg)

    def current_state(self) -> str:
        """Returns the current state upper-cased key string."""
        state = self._state_cache.get("current_state")
        if not state:
            raise StateMachineError("State tracking error: 'current_state' variable key node is unmapped.")
        return str(state).upper()

    def owner(self) -> str:
        """Returns the current structural agent owner string value assigned to the loop."""
        return str(self._state_cache.get("owner", "UNKNOWN"))

    def task_id(self) -> str:
        """Returns the specific active tracking task configuration ID sequence."""
        return str(self._state_cache.get("task_id", "UNKNOWN"))

    def validate_transition(self, next_state: str) -> bool:
        """Verifies if a specific target coordinate forms a legal transition vector.

        Args:
            next_state: The uppercase target state identifier string to evaluate.
        """
        current = self.current_state()
        target = next_state.strip().upper()
        
        # Validates target states cleanly against structural definitions parsed from transitions.md
        valid_targets = self._allowed_transitions.get(current, [])
        return target in valid_targets

    def move_to(self, next_state: str) -> None:
        """Executes a validated structural state change operation.

        Args:
            next_state: Target destination state key string to step into.

        Raises:
            InvalidTransitionError: If the operational step violates rule configurations.
        """
        target = next_state.strip().upper()
        current = self.current_state()
        
        if not self.validate_transition(target):
            err_msg = f"Illegal State System Shift Intercepted: Outbound transition from '{current}' to '{target}' is unauthorized."
            logger.error(err_msg)
            raise InvalidTransitionError(err_msg)
            
        logger.info(f"Executing explicit framework state modification: {current} -> {target}")
        self._state_cache["current_state"] = target
        self.save()
