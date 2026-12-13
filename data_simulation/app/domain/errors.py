"""Domain exceptions for marketplace simulation."""

from __future__ import annotations


class SimulationError(Exception):
    """Base domain error for the simulation package."""


class MissingConfigError(SimulationError, ValueError):
    """Raised when required runtime configuration (such as an API key) is missing."""


class ContentValidationError(SimulationError, ValueError):
    """Raised when generated content violates e-commerce quality or schema constraints."""


class GatewayError(SimulationError):
    """Raised when a backend or LLM external service call fails."""
