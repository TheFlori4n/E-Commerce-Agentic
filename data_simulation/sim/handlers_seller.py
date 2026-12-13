"""Seller catalog, inventory, and customer onboarding handlers powered by LLM (no admin actions)."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

from sim.generators import CATEGORY_META

if TYPE_CHECKING:
    from sim.handlers import SimContext


def handle_publish_product(ctx: SimContext) -> str:
    category_num = ctx.rng.randint(1, len(CATEGORY_META))
    cat_name = CATEGORY_META[category_num][1]
    if ctx.config.dry_run:
        return f"[dry-run] publish_product (LLM product for '{cat_name}' -> seller API submit pending)"
    item = ctx.llm.generate_product(category_num, avoid_names=ctx.state.published_product_names)
    seller_token = ctx.ensure_seller_token(item.shop_id)
    short_id = uuid4().hex[:8]
    prod = ctx.client.create_seller_product(
        seller_token,
        {
            "shop_id": item.shop_id,
            "category_id": item.category_id,
            "brand_id": item.brand_id,
            "name": item.name,
            "slug": f"{item.slug_base}-{short_id}",
            "description": item.description,
        },
    )
    pid = str(prod["id"])
    sku_prefix = f"NAOH-LIVE-{short_id.upper()}"
    v1 = ctx.client.add_variant(
        seller_token,
        pid,
        {"sku": f"{sku_prefix}-1", "price": str(item.price), "attributes": item.attr_v1, "stock": 40},
    )
    ctx.client.add_variant(
        seller_token,
        pid,
        {"sku": f"{sku_prefix}-2", "price": str(item.price_v2), "attributes": item.attr_v2, "stock": 35},
    )
    ctx.client.add_image(seller_token, pid, item.image_url, variant_id=str(v1["id"]))
    ctx.client.submit_product(seller_token, pid)
    ctx.state.published_product_names.append(item.name)
    return f"submitted LLM product (pending review): {item.name[:50]}"


def handle_restock_low_inventory(ctx: SimContext) -> str:
    shop_id = ctx.rng.choice(list(ctx.shop_seller_emails.keys()))
    if ctx.config.dry_run:
        return f"[dry-run] restock_low_inventory shop={shop_id[-4:]}"
    seller_token = ctx.ensure_seller_token(shop_id)
    low_items = ctx.client.list_low_stock(seller_token, shop_id)
    if not low_items:
        return f"restock check shop={shop_id[-4:]}: stock healthy"
    target = low_items[0]
    ctx.client.adjust_stock(seller_token, str(target["variant_id"]), delta=40, reason="Nhập bổ sung tồn kho định kỳ")
    return f"restocked +40 units for SKU {target['sku']}"


def handle_seller_application(ctx: SimContext) -> str:
    if ctx.config.dry_run:
        return "[dry-run] seller_application (LLM shop name -> submit pending)"
    customer = ctx.ensure_customer()
    if customer.email in ctx.state.seller_applied_emails:
        return f"seller_application skipped: {customer.email} already applied"
    assert customer.access_token is not None
    payload = ctx.llm.generate_shop_application(ctx.rng.randint(100, 999))
    ctx.client.apply_seller(customer.access_token, payload)
    ctx.state.seller_applied_emails.append(customer.email)
    return f"submitted seller application (pending review): {payload['shop_name']}"
