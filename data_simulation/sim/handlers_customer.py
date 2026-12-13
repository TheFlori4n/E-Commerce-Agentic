"""Customer-facing event handlers using LLM-generated profiles, reviews, and chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sim.state import SimCustomer

if TYPE_CHECKING:
    from sim.handlers import SimContext


def handle_register_customer(ctx: SimContext) -> str:
    idx = len(ctx.state.customers) + 1
    suffix = ctx.rng.randint(1000, 9999)
    email = f"khachhang.{idx}.{suffix}@naoh-sim.vn"
    cohort = ctx.rng.randint(1, 10)
    if ctx.config.dry_run:
        return f"[dry-run] register_customer (LLM profile -> register & address) email={email} cohort={cohort}"
    full_name, address_payload = ctx.llm.generate_customer_profile()
    ctx.client.register(email, full_name, ctx.config.customer_password)
    token = ctx.client.login(email, ctx.config.customer_password)
    addr = ctx.client.create_address(token, address_payload)
    ctx.state.customers.append(
        SimCustomer(
            email=email,
            full_name=full_name,
            password=ctx.config.customer_password,
            cohort_category_num=cohort,
            address_id=str(addr["id"]),
            access_token=token,
        )
    )
    return f"registered customer {email} ({full_name})"


def handle_browse_and_engage(ctx: SimContext) -> str:
    if ctx.config.dry_run:
        return "[dry-run] browse_and_engage (search -> view -> wishlist/follow/cart)"
    customer = ctx.ensure_customer()
    assert customer.access_token is not None
    product = ctx.pick_product_for_cohort(customer.cohort_category_num)
    if not product:
        return "browse skipped: no approved products available"
    pid = str(product["id"])
    shop_id = str(product["shop_id"])
    ctx.client.get_product(pid)
    actions = ["viewed"]
    if ctx.rng.random() < 0.65:
        ctx.client.add_wishlist(customer.access_token, pid)
        actions.append("wishlisted")
    if ctx.rng.random() < 0.40:
        ctx.client.follow_shop(customer.access_token, shop_id)
        actions.append("followed_shop")
    variant = product.get("selected_variant") or {}
    if ctx.rng.random() < 0.45 and variant.get("id") and int(variant.get("available_quantity", 0)) > 0:
        ctx.client.add_cart_item(customer.access_token, str(variant["id"]), quantity=1)
        actions.append("added_to_cart")
    return f"{customer.email} {'/'.join(actions)} product={pid[:8]}"


def handle_place_and_progress_order(ctx: SimContext) -> str:
    if ctx.config.dry_run:
        return "[dry-run] place_and_progress_order (quote -> direct checkout -> fulfill/cancel)"
    customer = ctx.ensure_customer()
    assert customer.access_token is not None and customer.address_id is not None
    product = ctx.pick_product_for_cohort(customer.cohort_category_num)
    if not product:
        return "order skipped: no approved products"
    variant = product.get("selected_variant") or {}
    variant_id = str(variant.get("id", ""))
    shop_id = str(product["shop_id"])
    if not variant_id or int(variant.get("available_quantity", 0)) < 1:
        return "order skipped: selected variant out of stock"
    quote = ctx.client.direct_checkout_quote(customer.access_token, customer.address_id, variant_id, 1)
    order = ctx.client.direct_checkout(customer.access_token, customer.address_id, variant_id, 1, quote)
    detail = ctx.client.get_order_detail(customer.access_token, str(order["id"]))
    shop_orders = detail.get("shop_orders") or []
    if not shop_orders:
        return f"order {order['order_number']} created (no shop_orders)"
    part_id = str(shop_orders[0]["id"])
    outcome = ctx.rng.random()
    if outcome < 0.10:
        ctx.client.cancel_shop_order_as_customer(customer.access_token, part_id)
        return f"order {order['order_number']} created then CANCELLED"
    if outcome < 0.25:
        return f"order {order['order_number']} left PENDING for seller dashboard"
    seller_token = ctx.ensure_seller_token(shop_id)
    for _ in range(3):
        ctx.client.advance_shop_order(seller_token, part_id)
    ctx.client.mark_shop_order_received(customer.access_token, part_id)
    return f"order {order['order_number']} completed end-to-end (DELIVERED)"


def handle_post_review(ctx: SimContext) -> str:
    if ctx.config.dry_run:
        return "[dry-run] post_review (LLM review -> POST /reviews)"
    customer = ctx.ensure_customer()
    assert customer.access_token is not None
    candidates = (ctx.client.list_review_candidates(customer.access_token)).get("items") or []
    if not candidates:
        return f"review skipped: no delivered candidates for {customer.email}"
    target = ctx.rng.choice(candidates)
    rating = ctx.rng.choices((5, 4, 3), weights=(0.68, 0.24, 0.08), k=1)[0]
    comment = ctx.llm.generate_review(str(target["product_name"]), rating)
    ctx.client.create_review(customer.access_token, str(target["id"]), rating, comment)
    return f"{customer.email} posted LLM {rating}* review on {target['product_name'][:40]}"


def handle_shop_message(ctx: SimContext) -> str:
    if ctx.config.dry_run:
        return "[dry-run] shop_message (LLM Q&A -> shop conversation)"
    customer = ctx.ensure_customer()
    assert customer.access_token is not None
    shop_id = ctx.rng.choice(list(ctx.shop_seller_emails.keys()))
    shop_name = ctx.shop_names.get(shop_id, "Gian hàng NAOH")
    product = ctx.pick_product_for_cohort(customer.cohort_category_num)
    product_name = str(product["name"]) if product else None
    customer_msg, seller_reply = ctx.llm.generate_shop_chat(shop_name, product_name)
    conv = ctx.client.open_shop_conversation(customer.access_token, shop_id)
    conv_id = str(conv["id"])
    ctx.client.send_shop_message(customer.access_token, conv_id, customer_msg)
    if ctx.rng.random() < 0.80:
        ctx.client.send_shop_message(ctx.ensure_seller_token(shop_id), conv_id, seller_reply)
    return f"{customer.email} messaged {shop_name}"
