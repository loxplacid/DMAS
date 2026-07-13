"""AI Framework Data-Driven Pipeline Engine.

Drives the multi-agent workflow from config.yaml.  Stages, transitions,
entry/exit actions, and validators are entirely data-defined — no Python
changes needed to add, remove, or reorder a stage.
"""

from __future__ import annotations

import hashlib
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

# Ensure project root on sys.path when run directly
_proj_root = Path(__file__).resolve().parent.parent.parent
if str(_proj_root) not in sys.path:
    sys.path.insert(0, str(_proj_root))

from AI.runtime.file_loader import FileLoader
from AI.runtime.state_manager import StateManager
from AI.runtime.task_manager import TaskManager
from AI.runtime.model_router import ModelRouter
from AI.runtime.prompt_builder import PromptBuilder
from AI.runtime.cache.context_cache import ContextCache
from AI.runtime.providers.base import get_provider
from AI.runtime.agents.architect import ArchitectAgent
from AI.runtime.agents.backend import BackendAgent
from AI.runtime.agents.frontend import FrontendAgent
from AI.runtime.agents.database import DatabaseAgent
from AI.runtime.agents.reviewer import ReviewerAgent
from AI.runtime.agents.qa import QAAgent
from AI.runtime.agents.docs import DocsAgent
from AI.runtime.agents.merge import MergeAgent
from AI.runtime.agents.base import AgentRegistry
from AI.runtime.storage.history_store import HistoryStore
from AI.runtime.reports.report_generator import ReportGenerator

logger = logging.getLogger("AI.Runtime.Pipeline")


class PipelineError(Exception):
    """Base exception for all pipeline execution failures."""


class StageNotFoundError(PipelineError):
    """Raised when a referenced stage is not defined in the pipeline config."""


class UnknownActionError(PipelineError):
    """Raised when an action name has no definition in config.yaml."""


class Pipeline:
    """Config-driven state machine that walks stages defined in config.yaml."""

    def __init__(
        self,
        config_path: Optional[Path] = None,
        loader: Optional[FileLoader] = None,
    ) -> None:
        self._loader = loader or FileLoader()
        self._config_path = config_path or (
            Path(__file__).resolve().parent / "config.yaml"
        )

        # Load raw config
        with open(self._config_path, encoding="utf-8") as f:
            self._raw_config: Dict[str, Any] = yaml.safe_load(f) or {}

        # ── Services ──────────────────────────────────────────────────────────
        self._services: Dict[str, Any] = {}

        # Core services (existing)
        self._services["state_manager"] = StateManager(self._loader)
        self._services["task_manager"] = TaskManager(self._loader)
        self._services["model_router"] = ModelRouter()
        self._services["prompt_builder"] = PromptBuilder(self._loader)

        # Cache
        self._services["context_cache"] = ContextCache(self._loader)

        # Provider + Agent Registry
        self._agent_registry = AgentRegistry()
        self._init_provider_and_agents()

        # History + Reports
        self._services["history_store"] = HistoryStore()
        self._services["report_generator"] = ReportGenerator(
            self._services["history_store"], self._loader
        )

        # Self-reference (for actions that need pipeline internals)
        self._services["pipeline"] = self

        # Pipeline stage config
        self._stages: Dict[str, Dict[str, Any]] = self._raw_config.get("pipeline", {})
        self._actions_config: Dict[str, Dict[str, Any]] = self._raw_config.get("actions", {})

        # Current tick state
        self._current_stage: Optional[str] = None

    def _init_provider_and_agents(self) -> None:
        """Initialise the active LLM provider and register all agents."""
        providers_cfg = self._raw_config.get("providers", {})
        active = self._raw_config.get("active_provider", "lmstudio")
        provider_cfg = providers_cfg.get(active, providers_cfg.get("lmstudio", {}))

        # Resolve env vars in config values
        resolved_cfg: Dict[str, Any] = {}
        for k, v in provider_cfg.items():
            if isinstance(v, str) and v.startswith("${") and v.endswith("}"):
                env_key = v[2:-1]
                v = os.environ.get(env_key, "")
            resolved_cfg[k] = v

        provider = get_provider(active, resolved_cfg)
        logger.info("Active provider: %s (%s)", active, provider.model_name())

        # Register all agents
        self._agent_registry.register("architect", ArchitectAgent(provider))
        self._agent_registry.register("backend", BackendAgent(provider))
        self._agent_registry.register("frontend", FrontendAgent(provider))
        self._agent_registry.register("database", DatabaseAgent(provider))
        self._agent_registry.register("reviewer", ReviewerAgent(provider))
        self._agent_registry.register("qa", QAAgent(provider))
        self._agent_registry.register("docs", DocsAgent(provider))
        self._agent_registry.register("merge", MergeAgent(provider))

        self._services["agent_registry"] = self._agent_registry

    # ── Public API ──────────────────────────────────────────────────────────

    @property
    def current_stage(self) -> str:
        if self._current_stage is None:
            self._current_stage = self._read_state_stage()
        return self._current_stage

    def tick(self, condition: Optional[str] = None) -> str:
        stage = self.current_stage
        definition = self._get_stage(stage)

        logger.info("=== Pipeline stage: %s ===", stage)

        self._run_actions(definition.get("entry", []))

        next_stage = self._resolve_next(definition, condition)

        if next_stage is None:
            logger.info("Pipeline terminal stage reached: %s", stage)
            return stage

        self._run_actions(definition.get("exit", []))

        self._write_state_stage(next_stage)
        self._current_stage = next_stage

        logger.info("  -> %s", next_stage)
        return next_stage

    def run_all(self, max_ticks: Optional[int] = None) -> List[str]:
        max_ticks = max_ticks or self._raw_config.get("execution", {}).get("max_ticks", 50)
        visited: List[str] = []
        for _ in range(max_ticks):
            stage = self.current_stage
            visited.append(stage)
            definition = self._get_stage(stage)
            if definition.get("next") is None:
                break
            self.tick()
        else:
            logger.warning("Pipeline hit max_ticks=%d; may be looping", max_ticks)
        return visited

    # ── Agent Execution (used via action dispatch) ─────────────────────────

    def _run_current_agent(self) -> None:
        """Execute the agent associated with the current stage.

        This is called from the ``agent_execute`` action in config.yaml.
        """
        stage = self.current_stage
        definition = self._get_stage(stage)
        agent_role = definition.get("agent")
        if not agent_role:
            logger.info("Stage '%s' has no agent; skipping execution", stage)
            return

        # Load task details for context
        task = self._services["task_manager"]
        try:
            task.load()
            task_text = (
                f"Task: {task.title()}\n\n"
                f"Objective: {task.description()}\n\n"
                f"Requirements:\n" + "\n".join(f"- {r}" for r in task.requirements())
            )
        except Exception:
            task_text = f"Execute stage: {stage}"

        # Build context dict
        context: Dict[str, Any] = {
            "stage": stage,
            "task_id": task.task_id() if hasattr(task, "task_id") else "UNKNOWN",
            "agent_role": agent_role,
            "cached_docs": self._services["context_cache"].get_all(),
            "agent_prompt": self._loader.load_agent(agent_role),
        }

        agent = self._agent_registry.get(agent_role)
        logger.info("Running agent: %s for stage: %s", agent_role, stage)
        response = agent.execute(task_text, context)

        # Record in history
        prompt_hash = hashlib.md5(task_text.encode()).hexdigest()[:12]
        self._services["history_store"].record_execution(
            task_id=context["task_id"],
            stage=stage,
            state="valid" if response.valid else "invalid",
            duration_ms=0,  # real timing is inside agent.execute
            prompt_hash=prompt_hash,
            provider=self._services.get("model_router", None) and "config-driven" or "unknown",
            model="",
            token_usage=response.token_usage,
            files=response.schema.files,
            summary=response.schema.summary,
        )

        logger.info(
            "Agent %s completed: valid=%s, files=%s, summary=%.80s",
            agent_role, response.valid, response.schema.files,
            response.schema.summary,
        )

        # Signal condition for branching transitions
        if not response.valid and response.errors:
            # Store on self so tick() can pick it up
            self._last_condition = "fail"
        else:
            self._last_condition = "pass"

    # ── Config Accessors ────────────────────────────────────────────────────

    def _get_stage(self, name: str) -> Dict[str, Any]:
        definition = self._stages.get(name)
        if definition is None:
            raise StageNotFoundError(
                f"Stage '{name}' is not defined in config.yaml pipeline section"
            )
        return definition

    def _get_action_cfg(self, name: str) -> Dict[str, Any]:
        action = self._actions_config.get(name)
        if action is None:
            raise UnknownActionError(
                f"Action '{name}' is not defined in config.yaml actions section"
            )
        return action

    # ── Stage Resolution ────────────────────────────────────────────────────

    def _resolve_next(
        self, definition: Dict[str, Any], condition: Optional[str]
    ) -> Optional[str]:
        raw_next = definition.get("next")

        if raw_next is None:
            return None

        if isinstance(raw_next, str):
            return raw_next

        if isinstance(raw_next, dict):
            # Use the condition stored by _run_current_agent, or override
            c = condition or getattr(self, "_last_condition", None)
            if c and c in raw_next:
                target = raw_next[c]
            else:
                target = next(iter(raw_next.values()))
            if isinstance(target, list):
                return target[0] if target else None
            return str(target)

        raise PipelineError(
            f"Unsupported 'next' type for stage '{self._current_stage}': "
            f"{type(raw_next).__name__}"
        )

    # ── Action Dispatch ─────────────────────────────────────────────────────

    def _run_actions(self, action_names: List[str]) -> None:
        for action_name in action_names:
            cfg = self._get_action_cfg(action_name)
            self._dispatch(action_name, cfg)

    def _dispatch(self, action_name: str, cfg: Dict[str, Any]) -> None:
        service_name = cfg.get("service")
        method_name = cfg.get("method")
        raw_args = cfg.get("args", {})

        if not service_name or not method_name:
            logger.warning("Action '%s' missing service/method; skipped", action_name)
            return

        service = self._services.get(service_name)
        if service is None:
            # Try creating on-the-fly for known patterns
            logger.warning(
                "Action '%s' references unknown service '%s'. Known: %s",
                action_name, service_name, list(self._services)
            )
            return

        method = getattr(service, method_name, None)
        if method is None:
            logger.warning(
                "Service '%s' has no method '%s' (action '%s')",
                service_name, method_name, action_name
            )
            return

        resolved_args = self._substitute_args(raw_args)

        logger.debug("Action: %s -> %s.%s(%s)", action_name, service_name, method_name, resolved_args)
        try:
            method(**resolved_args)
        except Exception as exc:
            raise PipelineError(
                f"Action '{action_name}' ({service_name}.{method_name}) failed: {exc}"
            ) from exc

    def _substitute_args(self, args: Dict[str, Any]) -> Dict[str, Any]:
        stage = self.current_stage
        definition = self._get_stage(stage)
        agent = definition.get("agent", "")

        resolved: Dict[str, Any] = {}
        for key, value in args.items():
            if isinstance(value, str):
                value = value.replace("{stage}", stage).replace("{agent}", agent or "")
            resolved[key] = value
        return resolved

    # ── State Persistence ───────────────────────────────────────────────────

    def _read_state_stage(self) -> str:
        try:
            state = self._loader.load_state()
            return str(state.get("pipeline_stage", "new")).lower()
        except Exception:
            return "new"

    def _write_state_stage(self, stage: str) -> None:
        try:
            state = self._loader.load_state()
        except Exception:
            state = {}
        state["pipeline_stage"] = stage
        try:
            self._loader.write_json(Path("STATE MACHINE") / "state.json", state)
        except Exception as exc:
            raise PipelineError(f"Failed to persist pipeline stage: {exc}") from exc
