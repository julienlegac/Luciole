"""Bounded, asynchronous market opportunity sampling for the selected world.

Aggregate prices are screening evidence only. Two independent 7-day history
windows confirm demand for the exact output quality. Results are market-wide
observations, not predictions of a player's sales. No personal data is retained.
"""
# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import dataclass, replace
from threading import Event, Thread, Lock
import math
import time
from urllib.parse import quote, urlencode
from urllib.error import HTTPError

from .gathering import api_get

WEEK = 7 * 86400
SCREEN_LIMIT = 2000
PRESELECT_LIMIT = 60
VERIFY_LIMIT = 24
HISTORY_LIMIT = 100
REQUEST_PAUSE = 0.35


@dataclass(frozen=True)
class Opportunity:
    recipe_id: int
    item: int
    quality: str
    level: int
    quantity: int
    unit_price: float
    cost: float
    revenue: float
    margin: float
    sales_week: int
    previous_week: int
    units_week: int
    units_previous_week: int
    partial: bool
    score: float


@dataclass(frozen=True)
class OpportunityProgress:
    phase: str = "idle"
    screened: int = 0
    eligible: int = 0
    checked: int = 0
    shortlisted: int = 0
    failed: int = 0
    rows: tuple = ()
    done: bool = True
    message: str = ""


def _positive(value):
    try:
        n = float(value)
        return n if math.isfinite(n) and n > 0 else None
    except (ValueError, TypeError):
        return None


def _aggregate(data):
    """Only world-level results, never a data-center/region fallback."""
    result = {}
    for entry in data.get("results", []):
        try:
            item = int(entry["itemId"])
            for quality in ("NQ", "HQ"):
                row = entry.get(quality.lower()) or {}
                def field(key, name):
                    return _positive(((row.get(key) or {}).get("world") or {}).get(name))
                result[item, quality] = (
                    field("averageSalePrice", "price"),
                    field("dailySaleVelocity", "quantity"),
                    field("minListing", "price"),
                    field("medianListing", "price"),
                )
        except (ValueError, TypeError, KeyError, AttributeError):
            continue
    return result


def _candidate_rows(catalog, job, level, quality):
    rows = []
    for r in catalog.by_job.get(job, []):
        if not (0 < r.level <= level and r.quantity > 0) or r.result in catalog.untradeable:
            continue
        if any(q <= 0 or i in catalog.untradeable for i, q in r.ingredients):
            continue
        for q in ("NQ", "HQ"):
            if q == "HQ" and not r.hq:
                continue
            if quality not in ("AUTO", q):
                continue
            rows.append((r, q))
    return sorted(rows, key=lambda rq: (rq[0].result, rq[0].id, rq[1]))


def _weeks(entries, start, end, quality):
    """Conservative observed counts and the same latest-50 weighted mean as catalog."""
    valid = []
    for row in entries:
        try:
            t, p, q = int(row["timestamp"]), int(row["pricePerUnit"]), int(row["quantity"])
            if start < t <= end and p > 0 and q > 0 and bool(row.get("hq", False)) == (quality == "HQ"):
                valid.append((t, p, q))
        except (ValueError, TypeError, KeyError):
            continue
    chosen = sorted(valid, reverse=True)[:50]
    mean = sum(p * q for _, p, q in chosen) / sum(q for _, _, q in chosen) if chosen else None
    return len(valid), sum(q for _, _, q in valid), mean


def _cost(recipe, prices):
    """Per craft; NQ materials, conservative observed unit-cost estimate.
    Missing ingredient evidence is unknown, never free. Listing depth, vendor
    alternatives, materia, tax, gathering time and HQ success are not modelled.
    """
    total = 0.
    for item, amount in recipe.ingredients:
        price, _, ask, median = prices.get((item, "NQ"), (None,) * 4)
        prices_known = [p for p in (price, ask, median) if p is not None]
        if not prices_known:
            return None
        total += amount * max(prices_known)
    return total


def _rank(rows, aggregate):
    # Include candidates both for substantial unit revenue and high turnover.
    # This heuristic selects candidates; verified histories drive final ranking.
    scored = []
    for r, q in rows:
        price, velocity, _, _ = aggregate.get((r.result, q), (None,) * 4)
        if price is None or velocity is None:
            continue
        scored.append((price * r.quantity * math.log1p(velocity), r, q))
    return [(r, q) for _, r, q in sorted(scored, key=lambda x: (-x[0], x[1].id, x[2]))]


def _unique_items(rows, cap):
    chosen, items = [], set()
    for r, q in rows:
        if r.result not in items and len(items) >= cap:
            continue
        chosen.append((r, q))
        items.add(r.result)
    return chosen


class OpportunityScanner:
    """One explicit, cancellable scan. Start/poll/cancel are GUI-thread safe.
    Call poll periodically; no network calls or waiting on the UI thread.
    Rows are partial until done and may change order as data arrives.
    """
    def __init__(self, fetch=api_get, *, now=time.time, pause=REQUEST_PAUSE, verify_limit=VERIFY_LIMIT):
        self._fetch = fetch
        self._now = now
        self._pause = max(0., pause)
        self._verify_limit = max(1, min(VERIFY_LIMIT, verify_limit))
        self._lock = Lock()
        self._state = OpportunityProgress()
        self._stop = Event()
        self._worker = None

    def poll(self):
        with self._lock:
            return self._state

    def cancel(self):
        self._stop.set()

    def start(self, world, job, level, catalog, min_sales=5, quality="AUTO"):
        """Return False if an earlier worker is still ending or inputs are invalid."""
        if self._worker and self._worker.is_alive():
            return False
        try:
            world = str(world or "").strip()
            job, level, min_sales = int(job), int(level), int(min_sales)
            if not world or not 8 <= job <= 18 or not 1 <= level <= 100 or not 1 <= min_sales <= HISTORY_LIMIT or quality not in ("AUTO", "NQ", "HQ"):
                return False
        except (ValueError, TypeError):
            return False
        self._stop = Event()
        with self._lock:
            self._state = OpportunityProgress("screening", done=False)
        self._worker = Thread(target=self._run, args=(world, job, level, catalog, min_sales, quality), daemon=True)
        self._worker.start()
        return True

    def _update(self, **kw):
        with self._lock:
            self._state = replace(self._state, **kw)

    def _request(self, path):
        if self._stop.is_set():
            raise InterruptedError()
        # One request at a time; stop without hammering a rate-limited service.
        try:
            data = self._fetch(path)
            if not isinstance(data, dict):
                raise ValueError("Malformed market response")
            return data
        finally:
            self._stop.wait(self._pause)

    def _aggregates(self, world, items):
        res = {}
        for start in range(0, len(items), 100):
            batch = items[start:start + 100]
            data = self._request("aggregated/" + world + "/" + ",".join(map(str, batch)))
            res.update(_aggregate(data))
            yield len(batch), res

    def _history(self, world, item, end):
        params = urlencode(dict(entriesToReturn=HISTORY_LIMIT, entriesWithin=WEEK, entriesUntil=end))
        data = self._request(f"history/{world}/{item}?{params}")
        entries = data.get("entries")
        if not isinstance(entries, list):
            raise ValueError("Missing sale history")
        return entries

    def _run(self, world, job, level, catalog, minimum, quality):
        rows = []
        failed = checked = screened = 0
        try:
            world = quote(world, safe="")
            now = int(self._now())
            candidates = _candidate_rows(catalog, job, level, quality)
            all_ids = sorted({r.result for r, _ in candidates})
            self._update(eligible=len(all_ids))
            # Even sampling across item IDs rather than only the earliest content.
            if len(all_ids) > SCREEN_LIMIT:
                ids = [all_ids[i * len(all_ids) // SCREEN_LIMIT] for i in range(SCREEN_LIMIT)]
            else:
                ids = all_ids
            prices = {}
            for count, prices in self._aggregates(world, ids):
                screened += count
                self._update(screened=screened)
            shortlist = _unique_items(_rank(candidates, prices), PRESELECT_LIMIT)
            self._update(phase="costing")
            ingredients = sorted({i for r, _ in shortlist for i, _ in r.ingredients if (i, "NQ") not in prices})
            for _, extra in self._aggregates(world, ingredients):
                prices.update(extra)
            ranked = []
            for r, q in shortlist:
                cost = _cost(r, prices)
                if cost is None:
                    failed += 1
                    continue
                unit_price, velocity, _, _ = prices[r.result, q]
                est_margin = unit_price * r.quantity - cost
                if est_margin > 0:
                    ranked.append((est_margin * math.log1p(velocity), r, q, cost))
            ranked.sort(key=lambda x: (-x[0], x[1].id, x[2]))
            selected = _unique_items([(r, q) for _, r, q, _ in ranked], self._verify_limit)
            ids = list(dict.fromkeys(r.result for r, _ in selected))
            cost_by_recipe = {r.id: c for _, r, _, c in ranked}
            self._update(phase="verifying", shortlisted=len(ids), failed=failed)
            for item in ids:
                if self._stop.is_set():
                    raise InterruptedError()
                try:
                    current = self._history(world, item, now)
                    previous = self._history(world, item, now - WEEK)
                    partial = len(current) >= HISTORY_LIMIT or len(previous) >= HISTORY_LIMIT
                    for r, q in selected:
                        if r.result != item:
                            continue
                        count, units, price = _weeks(current, now-WEEK, now, q)
                        older_count, older_units, _ = _weeks(previous, now-2*WEEK, now-WEEK, q)
                        if count < minimum or older_count < minimum or price is None:
                            continue
                        cost = cost_by_recipe[r.id]
                        revenue = price * r.quantity
                        margin = revenue - cost
                        if margin <= 0:
                            continue
                        # Log weighting rewards sustained transaction activity but
                        # deliberately does not pretend the player captures all demand.
                        score = margin * math.log1p(min(count, older_count))
                        rows.append(Opportunity(r.id, r.result, q, r.level, r.quantity, price,
                                                cost, revenue, margin, count, older_count,
                                                units, older_units, partial, score))
                except HTTPError as exc:
                    if exc.code in (429, 503):
                        raise
                    failed += 1
                except (OSError, ValueError, TypeError, KeyError):
                    failed += 1
                checked += 1
                rows.sort(key=lambda r: (-r.score, -r.margin, r.item, r.quality, r.recipe_id))
                self._update(rows=tuple(rows), checked=checked, failed=failed)
            if self._stop.is_set():
                raise InterruptedError()
            self._update(phase="done", done=True)
        except InterruptedError:
            self._update(phase="cancelled", done=True, message="cancelled")
        except HTTPError as exc:
            self._update(phase="error", done=True, failed=failed+1,
                         message="rate_limited" if exc.code in (429, 503) else "market_unavailable")
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            self._update(phase="error", done=True, failed=failed+1, message="market_unavailable")
