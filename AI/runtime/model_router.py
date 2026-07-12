"""AI Framework Model Router Subsystem.

Provides dynamic, configuration-driven routing for LLM providers, contexts, 
and hyper-parameters based on localized agent roles to completely bypass hardcoded configurations.
"""

import logging
from pathlib import Path
from typing import Any, Dict, Union
import yaml

# Initialize structured logging
logger = logging.getLogger("AI.Runtime.ModelRouter")


class ModelRouterError(Exception):
    """Base exception for all model routing failures and configuration syntax errors."""
    pass


class ModelRouter:
    """Parses config.yaml to map, route, and deliver backend model hyperparameters per role."""

    def __init__(self, config_path: Union[Path, str, None] = None) -> None:
        """Initializes the router configuration layer by reading the targeted yaml configuration.

        Args:
            config_path: Explicit file path to config.yaml. Defaults to parent of runtime folder.
        """
        if config_path:
            self._config_file = Path(config_path).resolve()
        else:
            # config.yaml lives beside the runtime directory
            self._config_file = Path(__file__).resolve().parent / "config.yaml"

        self._config_cache: Dict[str, Any] = {}
        self.load_config()

    def load_config(self) -> None:
        """Loads and extracts serializable model configurations from the static file target.

        Raises:
            ModelRouterError: If file permissions, access validation, or YAML parsing breaks.
        """
        try:
            if not self._config_file.exists():
                raise FileNotFoundError(f"Configuration profile not found at coordinate: {self._config_file}")
                
            raw_content = self._config_file.read_text(encoding="utf-8")
            parsed_data = yaml.safe_load(raw_content)
            
            if not isinstance(parsed_data, dict):
                raise ValueError("Parsed YAML root node configuration must form a structured mapping dictionary.")
                
            self._config_cache = parsed_data
            logger.info(f"ModelRouter successfully synchronized routing profiles from: {self._config_file}")
            
        except Exception as e:
            err_msg = f"Critical integration framework interruption while loading config mapping: {str(e)}"
            logger.error(err_msg)
            raise ModelRouterError(err_msg)

    def _get_role_config(self, role: str) -> Dict[str, Any]:
        """Defensive internal helper to safely extract fallback fallback configurations for an agent role.

        Args:
            role: Target designation framework identifier (e.g., 'architect', 'backend').
        """
        roles_matrix = self._config_cache.get("roles", {})
        role_key = role.strip().lower()
        
        if role_key in roles_matrix:
            return roles_matrix[role_key]
            
        # Global fallback safeguard parameterization if explicit role overrides are unmapped
        default_config = self._config_cache.get("default_model_fallback", {})
        if not default_config:
            raise ModelRouterError(f"Routing mapping error: No explicit configuration or default fallback for role '{role}'.")
            
        logger.warning(f"Requested role '{role}' is unmapped. Applying standard fallback model routing parameters.")
        return default_config

    def get_model(self, role: str) -> str:
        """Extracts the deployment string name identifier mapped to the target framework agent.

        Args:
            role: Worker role identifier profile matching the targets configuration layout.
        """
        config = self._get_role_config(role)
        model_name = config.get("model")
        if not model_name:
            raise ModelRouterError(f"Configuration validation constraint violation: 'model' key missing for role '{role}'.")
        return str(model_name)

    def get_temperature(self, role: str) -> float:
        """Extracts generation creativity variables from the specific agent role configuration.

        Args:
            role: Targeted runtime execution framework agent identifier.
        """
        config = self._get_role_config(role)
        # Default behavior safe fallbacks if the hyperparameter node is missing
        return float(config.get("temperature", 0.2))

    def get_context_size(self, role: str) -> int:
        """Extracts the maximum permissible context window size constraints matching the specified role.

        Args:
            role: Targeted runtime execution framework agent identifier.
        """
        config = self._get_role_config(role)
        return int(config.get("context_size", 4096))

    def get_parameters(self, role: str) -> Dict[str, Any]:
        """Gathers all provider parameters, connection secrets keys, and configurations matching the role.

        Args:
            role: Targeted runtime execution framework agent identifier.
            
        Returns:
            A clean structural mapping dataset dictionary containing model hyper-properties.
        """
        config = self._get_role_config(role)
        # Isolate complete meta mappings supporting expandable provider additions
        return {k: v for k, v in config.items() if k not in ["model", "temperature", "context_size"]}
