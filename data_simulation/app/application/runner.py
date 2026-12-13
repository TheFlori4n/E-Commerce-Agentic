"""Simulation runner orchestrating weighted realtime/burst execution via pure ports."""

from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable

from app.application.ports import EventUseCase, StateRepository
from app.core.config import SimulationConfig
from app.domain.errors import SimulationError
from app.domain.models import SimulationState

logger = logging.getLogger(__name__)


class SimulationRunner:
    """Executes weighted simulation use cases without knowing concrete I/O adapters."""

    def __init__(
        self,
        config: SimulationConfig,
        use_cases: dict[str, EventUseCase],
        state: SimulationState,
        state_repo: StateRepository,
        rng: random.Random,
        *,
        sleep_fn: Callable[[float], None] = time.sleep,
        monotonic_fn: Callable[[], float] = time.monotonic,
        on_close: Callable[[], None] | None = None,
    ) -> None:
        config.validate()
        self._config = config
        self._use_cases = use_cases
        self._state = state
        self._state_repo = state_repo
        self._rng = rng
        self._sleep = sleep_fn
        self._monotonic = monotonic_fn
        self._on_close = on_close

    def _pick_use_case(self) -> EventUseCase:
        names = [k for k, w in self._config.event_weights.items() if k in self._use_cases and w > 0]
        weights = [self._config.event_weights[k] for k in names]
        return self._use_cases[self._rng.choices(names, weights=weights, k=1)[0]]

    def _should_stop(self, executed: int, max_events: int | None, start_time: float) -> bool:
        if max_events is not None and executed >= max_events:
            return True
        return (
            self._config.duration_seconds is not None
            and (self._monotonic() - start_time) >= self._config.duration_seconds
        )

    def run(self) -> dict[str, object]:
        start_time = self._monotonic()
        executed = 0
        errors = 0
        max_events = self._config.max_events or (25 if self._config.mode == "burst" else None)

        logger.info(
            "Starting simulation mode=%s model=%s dry_run=%s max_events=%s duration=%s",
            self._config.mode,
            self._config.llm_model,
            self._config.dry_run,
            max_events,
            self._config.duration_seconds,
        )

        try:
            while not self._should_stop(executed, max_events, start_time):
                use_case = self._pick_use_case()
                try:
                    result = use_case.execute(dry_run=self._config.dry_run)
                    self._state.record_event(result.event_name)
                    executed += 1
                    logger.info("[%d] %s -> %s", executed, result.event_name, result.summary)
                except SimulationError as exc:
                    errors += 1
                    logger.warning("[%d] %s domain/gateway error: %s", executed + 1, use_case.name, exc)
                except Exception as exc:  # noqa: BLE001
                    errors += 1
                    logger.warning("[%d] %s unexpected error: %s", executed + 1, use_case.name, exc)

                if self._config.mode == "realtime" and not self._should_stop(executed, max_events, start_time):
                    delay = self._rng.uniform(self._config.interval_min_seconds, self._config.interval_max_seconds)
                    if delay > 0:
                        self._sleep(delay)
        except KeyboardInterrupt:
            logger.info("Received KeyboardInterrupt, stopping simulation gracefully...")
        finally:
            if not self._config.dry_run:
                self._state_repo.save(self._state)
            if self._on_close is not None:
                self._on_close()

        summary: dict[str, object] = {
            "mode": self._config.mode,
            "dry_run": self._config.dry_run,
            "executed_events": executed,
            "errors": errors,
            "elapsed_seconds": round(self._monotonic() - start_time, 2),
            **self._state.summary_dict(),
        }
        logger.info("Simulation finished: %s", summary)
        return summary
