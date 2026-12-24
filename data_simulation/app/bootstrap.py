"""Composition root wiring configuration, infrastructure adapters, use cases, and runner."""

from __future__ import annotations

import random
import time
from collections.abc import Callable

from app.application.customer_use_cases import (
    BrowseAndEngageUseCase,
    PlaceAndProgressOrderUseCase,
    PostReviewUseCase,
    RegisterCustomerUseCase,
    ShopMessageUseCase,
)
from app.application.ports import ContentGenerator, EventUseCase, MarketplaceGateway, StateRepository
from app.application.runner import SimulationRunner
from app.application.seller_use_cases import (
    PublishProductUseCase,
    RestockLowInventoryUseCase,
    SubmitSellerApplicationUseCase,
)
from app.application.session_manager import SessionManager
from app.core.config import SimulationConfig
from app.infrastructure.backend_gateway import HttpxMarketplaceGateway
from app.infrastructure.json_state_repository import JsonFileStateRepository
from app.infrastructure.llm_generator import OpenAICompatibleContentGenerator


def build_runner(
    config: SimulationConfig,
    *,
    gateway: MarketplaceGateway | None = None,
    content_gen: ContentGenerator | None = None,
    state_repo: StateRepository | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
) -> SimulationRunner:
    """Assemble the complete simulation graph with explicit dependency injection."""
    config.validate()
    rng = random.Random(config.seed)

    owned_closables: list[Callable[[], None]] = []
    if gateway is None:
        http_gw = HttpxMarketplaceGateway(config.base_url, timeout=config.request_timeout_seconds)
        owned_closables.append(http_gw.close)
        gateway = http_gw

    if content_gen is None:
        llm_gen = OpenAICompatibleContentGenerator(
            config.llm_api_base,
            config.llm_api_key,
            config.llm_model,
            timeout=config.llm_timeout_seconds,
        )
        owned_closables.append(llm_gen.close)
        content_gen = llm_gen

    repo = state_repo or JsonFileStateRepository(config.state_path)
    state = repo.load()
    sessions = SessionManager(config, gateway, content_gen, state, rng)

    use_case_list: tuple[EventUseCase, ...] = (
        RegisterCustomerUseCase(sessions),
        BrowseAndEngageUseCase(gateway, sessions, config.policies, rng),
        PlaceAndProgressOrderUseCase(gateway, sessions, config.policies, rng),
        PostReviewUseCase(gateway, content_gen, sessions, config.policies, rng),
        ShopMessageUseCase(gateway, content_gen, sessions, config.policies, rng),
        PublishProductUseCase(gateway, content_gen, sessions, state, config.policies, rng),
        RestockLowInventoryUseCase(gateway, sessions, config.policies, rng),
        SubmitSellerApplicationUseCase(gateway, content_gen, sessions, state, rng),
    )
    use_cases = {uc.name: uc for uc in use_case_list}

    def _cleanup() -> None:
        for close_fn in owned_closables:
            close_fn()

    return SimulationRunner(
        config=config,
        use_cases=use_cases,
        state=state,
        state_repo=repo,
        rng=rng,
        sleep_fn=sleep_fn,
        monotonic_fn=monotonic_fn,
        on_close=_cleanup,
    )
