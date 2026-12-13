"""Weighted realtime and burst event loop runner powered by LLM + Backend APIs."""

from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable

import httpx

from sim.client import BackendApiClient
from sim.config import SimulationConfig
from sim.handlers import EVENT_HANDLERS, SimContext
from sim.llm_generator import LLMDataGenerator
from sim.state import SimState

logger = logging.getLogger(__name__)


class SimulationRunner:
    def __init__(
        self,
        config: SimulationConfig,
        *,
        client: BackendApiClient | None = None,
        llm: LLMDataGenerator | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        monotonic_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        config.validate()
        self._config = config
        self._client = client
        self._llm = llm
        self._sleep = sleep_fn
        self._monotonic = monotonic_fn
        self._rng = random.Random(config.seed)

    def _pick_event_name(self) -> str:
        names = [k for k in self._config.event_weights if k in EVENT_HANDLERS and self._config.event_weights[k] > 0]
        weights = [self._config.event_weights[k] for k in names]
        return self._rng.choices(names, weights=weights, k=1)[0]

    def run(self) -> dict[str, object]:
        state = SimState.load(self._config.state_path)
        owns_client = self._client is None
        owns_llm = self._llm is None
        client = self._client or BackendApiClient(
            self._config.base_url,
            timeout=self._config.request_timeout_seconds,
        )
        llm = self._llm or LLMDataGenerator(
            self._config.llm_api_base,
            self._config.llm_api_key,
            self._config.llm_model,
            timeout=self._config.llm_timeout_seconds,
        )
        ctx = SimContext(self._config, client, llm, state, self._rng)

        start_time = self._monotonic()
        executed = 0
        errors = 0
        max_events = self._config.max_events or (25 if self._config.mode == "burst" else None)

        logger.info(
            "Starting LLM simulation mode=%s base_url=%s model=%s dry_run=%s max_events=%s duration=%s",
            self._config.mode,
            self._config.base_url,
            self._config.llm_model,
            self._config.dry_run,
            max_events,
            self._config.duration_seconds,
        )

        try:
            while True:
                if max_events is not None and executed >= max_events:
                    break
                if (
                    self._config.duration_seconds is not None
                    and (self._monotonic() - start_time) >= self._config.duration_seconds
                ):
                    break

                event_name = self._pick_event_name()
                handler = EVENT_HANDLERS[event_name]
                try:
                    outcome = handler(ctx)
                    state.record_event(event_name)
                    executed += 1
                    logger.info("[%d] %s -> %s", executed, event_name, outcome)
                except httpx.HTTPError as exc:
                    errors += 1
                    logger.warning("[%d] %s HTTP error: %s", executed + 1, event_name, exc)
                except Exception as exc:  # noqa: BLE001
                    errors += 1
                    logger.warning("[%d] %s failed: %s", executed + 1, event_name, exc)

                if self._config.mode == "realtime":
                    if max_events is not None and executed >= max_events:
                        break
                    delay = self._rng.uniform(self._config.interval_min_seconds, self._config.interval_max_seconds)
                    if delay > 0:
                        self._sleep(delay)
        except KeyboardInterrupt:
            logger.info("Received KeyboardInterrupt, stopping simulation gracefully...")
        finally:
            if not self._config.dry_run:
                state.save(self._config.state_path)
            if owns_client:
                client.close()
            if owns_llm:
                llm.close()

        elapsed = round(self._monotonic() - start_time, 2)
        summary = {
            "mode": self._config.mode,
            "dry_run": self._config.dry_run,
            "executed_events": executed,
            "errors": errors,
            "elapsed_seconds": elapsed,
            **state.summary_dict(),
        }
        logger.info("Simulation finished: %s", summary)
        return summary
