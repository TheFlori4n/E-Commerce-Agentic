"""Pure application-layer unit tests using in-memory fakes (zero HTTP or disk I/O)."""

from __future__ import annotations

import random

import pytest
from fakes import FakeContentGenerator, FakeGateway, InMemoryStateRepository

from app.application.customer_use_cases import (
    BrowseAndEngageUseCase,
    PlaceAndProgressOrderUseCase,
    PostReviewUseCase,
    RegisterCustomerUseCase,
    ShopMessageUseCase,
)
from app.application.seller_use_cases import (
    PublishProductUseCase,
    RestockLowInventoryUseCase,
    SubmitSellerApplicationUseCase,
)
from app.application.session_manager import SessionManager
from app.bootstrap import build_runner
from app.core.config import BehaviorPolicies, SimulationConfig
from app.domain.errors import MissingConfigError
from app.domain.models import SimulationState


@pytest.mark.unit
def test_all_eight_use_cases_execute_expected_customer_and_seller_flows() -> None:
    gw, gen, state, rng = FakeGateway(), FakeContentGenerator(), SimulationState(), random.Random(7)
    cfg = SimulationConfig(llm_api_key="test-key")
    sessions = SessionManager(cfg, gw, gen, state, rng)
    always_on = BehaviorPolicies(
        wishlist_probability=1.0,
        follow_shop_probability=1.0,
        add_to_cart_probability=1.0,
        order_cancel_probability=0.0,
        order_keep_pending_probability=0.0,
        seller_reply_probability=1.0,
    )

    assert RegisterCustomerUseCase(sessions).execute().mutated
    assert len(state.customers) == 1
    assert BrowseAndEngageUseCase(gw, sessions, always_on, rng).execute().mutated
    assert "add_wishlist:prod-11112222" in gw.calls and "add_cart:var-1" in gw.calls

    order_res = PlaceAndProgressOrderUseCase(gw, sessions, always_on, rng).execute()
    assert "DELIVERED" in order_res.summary
    assert gw.calls.count("advance:part-1") == 3 and "received:part-1" in gw.calls

    cancel_policy = BehaviorPolicies(order_cancel_probability=1.0, order_keep_pending_probability=0.0)
    assert "CANCELLED" in PlaceAndProgressOrderUseCase(gw, sessions, cancel_policy, rng).execute().summary
    pending_policy = BehaviorPolicies(order_cancel_probability=0.0, order_keep_pending_probability=1.0)
    assert "PENDING" in PlaceAndProgressOrderUseCase(gw, sessions, pending_policy, rng).execute().summary

    assert PostReviewUseCase(gw, gen, sessions, always_on, rng).execute().mutated
    assert ShopMessageUseCase(gw, gen, sessions, always_on, rng).execute().mutated
    assert gw.calls.count("send_msg:conv-1") == 2

    pub_res = PublishProductUseCase(gw, gen, sessions, state, always_on, rng).execute()
    assert "pending" in pub_res.summary and "submit_product" in gw.calls
    assert len(state.published_product_names) == 1
    assert RestockLowInventoryUseCase(gw, sessions, always_on, rng).execute().mutated
    assert "adjust_stock:v-low:40" in gw.calls

    app_uc = SubmitSellerApplicationUseCase(gw, gen, sessions, state, rng)
    assert app_uc.execute().mutated
    assert not app_uc.execute().mutated  # duplicate customer skipped


@pytest.mark.unit
def test_runner_dry_run_realtime_and_missing_key_validation() -> None:
    with pytest.raises(MissingConfigError):
        SimulationConfig(dry_run=False, llm_api_key="").validate()

    gw, gen, repo = FakeGateway(), FakeContentGenerator(), InMemoryStateRepository()
    dry_summary = build_runner(
        SimulationConfig(mode="burst", max_events=8, dry_run=True),
        gateway=gw,
        content_gen=gen,
        state_repo=repo,
    ).run()
    assert dry_summary["executed_events"] == 8 and dry_summary["errors"] == 0
    assert gw.calls == [] and gen.calls == 0 and repo.save_count == 0

    sleeps: list[float] = []
    rt_summary = build_runner(
        SimulationConfig(
            mode="realtime",
            max_events=4,
            interval_min_seconds=0.5,
            interval_max_seconds=1.5,
            llm_api_key="test-key",
            dry_run=False,
        ),
        gateway=gw,
        content_gen=gen,
        state_repo=repo,
        sleep_fn=sleeps.append,
    ).run()
    assert rt_summary["executed_events"] == 4 and rt_summary["errors"] == 0
    assert len(sleeps) == 3 and all(0.5 <= s <= 1.5 for s in sleeps)
    assert repo.save_count == 1
