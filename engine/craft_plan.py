# SPDX-License-Identifier: GPL-3.0-only
"""Pure batch-crafting estimates using already fetched, world-specific quotes.

No network or game access. Quantities are materials for whole crafts; revenue
assumes the entire production (including surplus) sells at the quoted estimate.
Owned quantities are manually supplied NQ stock, not read from the game.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ShoppingLine:
    item: int
    required: int
    owned: int
    to_buy: int
    unit_price: float | None
    status: str
    tradeable: bool
    subtotal: float | None
    estimated_cost: float | None
    material_value: float | None


@dataclass(frozen=True)
class CraftPlan:
    recipe_id: int
    result: int
    result_quality: str
    desired_quantity: int
    crafts: int
    produced: int
    surplus: int
    lines: tuple[ShoppingLine, ...]
    cash_cost: float | None
    material_value: float | None
    gross_revenue: float | None
    net_revenue: float | None
    cash_margin: float | None
    economic_margin: float | None
    known_cash_cost: float
    buy_fee: float | None
    sell_fee: float | None
    buy_finished_cost: float | None
    result_status: str


def _units(value, label, minimum=0):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")
    return value


def _fee(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not 0 <= value <= 1:
        raise ValueError("fee must be a fraction between 0 and 1")
    return value


def _quote(prices, item, quality, untradeable):
    if item in untradeable:
        return None
    price = prices.get((item, quality))
    if isinstance(price, bool) or not isinstance(price, (int, float)) or not isfinite(price) or price <= 0:
        return None
    return price


def _total(values):
    values = tuple(values)
    return sum(values) if all(value is not None for value in values) else None


def build_plan(recipe, catalog, prices, desired_quantity, owned=None,
               result_quality="NQ", buyer_fee=0.05, seller_fee=0.05):
    """Plan whole crafts of a Catalog Recipe.

    ``prices`` maps (item id, "NQ" or "HQ") to unit price or None, already
    scoped to the chosen world. Components use NQ (like recipes.value);
    finished HQ is never silently replaced by NQ. Fee fractions are editable
    estimates, not actual in-game tax amounts. ``cash_margin`` excludes owned
    stock; ``economic_margin`` includes its estimated replacement value.
    An unpriced/untradeable required purchase leaves cash_cost unknown, not
    zero. Fully owned items incur no cash expense, even if not marketable.
    """
    desired_quantity = _units(desired_quantity, "desired quantity", 1)
    yield_per_craft = _units(recipe.quantity, "recipe output", 1)
    buyer_fee, seller_fee = _fee(buyer_fee), _fee(seller_fee)
    if result_quality not in ("NQ", "HQ") or (result_quality == "HQ" and not recipe.hq):
        raise ValueError("unsupported result quality")
    crafts = (desired_quantity + yield_per_craft - 1) // yield_per_craft
    produced = crafts * yield_per_craft
    owned = {} if owned is None else owned
    untradeable = catalog.untradeable
    requirements = {}
    for item, amount in recipe.ingredients:
        amount = _units(amount, "ingredient quantity", 1)
        requirements[item] = requirements.get(item, 0) + amount * crafts
    lines = []
    for item, required in requirements.items():
        used = min(required, _units(owned.get(item, 0), "owned quantity"))
        remaining = required - used
        price = _quote(prices, item, "NQ", untradeable)
        tradeable = item not in untradeable
        status = ("owned" if not remaining else "untradeable" if not tradeable
                  else "unpriced" if price is None else "priced")
        subtotal = 0 if not remaining else None if price is None else price * remaining
        estimated_cost = None if subtotal is None else subtotal * (1 + buyer_fee)
        material_value = None if price is None else price * required * (1 + buyer_fee)
        lines.append(ShoppingLine(item, required, used, remaining, price, status,
                                  tradeable, subtotal, estimated_cost, material_value))
    base_cost = _total(line.subtotal for line in lines)
    cash_cost = _total(line.estimated_cost for line in lines)
    material_value = _total(line.material_value for line in lines)
    known_cash_cost = sum(line.estimated_cost for line in lines if line.estimated_cost is not None)
    output_price = _quote(prices, recipe.result, result_quality, untradeable)
    result_status = ("untradeable" if recipe.result in untradeable else "unpriced" if output_price is None else "priced")
    gross_revenue = None if output_price is None else output_price * produced
    net_revenue = None if gross_revenue is None else gross_revenue * (1 - seller_fee)
    cash_margin = None if cash_cost is None or net_revenue is None else net_revenue - cash_cost
    economic_margin = None if material_value is None or net_revenue is None else net_revenue - material_value
    buy_finished_cost = None if output_price is None else output_price * desired_quantity * (1 + buyer_fee)
    return CraftPlan(recipe.id, recipe.result, result_quality, desired_quantity, crafts,
                     produced, produced - desired_quantity, tuple(lines), cash_cost,
                     material_value, gross_revenue, net_revenue, cash_margin, economic_margin,
                     known_cash_cost, None if base_cost is None else base_cost * buyer_fee,
                     None if gross_revenue is None else gross_revenue * seller_fee,
                     buy_finished_cost, result_status)
