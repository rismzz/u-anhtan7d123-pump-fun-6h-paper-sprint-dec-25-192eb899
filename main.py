"""Christmas-day pump sprint: snipe proven young momentum, exit mechanically.

Deterministic bot for the pumpfun-replay/v2 harness. The idea is narrow on
purpose: most newborn pump.fun coins die within minutes, and the ones that
run show it almost immediately -- real reserves climbing into a young-but-
proven band, price a healthy multiple above creation, buy flow swamping
sell flow, and several distinct non-creator buyers so the tape is not one
wallet painting itself. Only then does this bot buy, at the harness size
cap (1% of real reserves) clamped to a fixed ceiling, one shot per coin.

Exits are rules, not opinions, because momentum here decays in minutes:
bank a double-plus, cut a 25% loss, trail a winner that has run, and
recycle the slot on a hard time stop or when the tape goes dead. Nothing
reads a clock, a random source, or the network; the batch stream is the
only input, so repeated executions produce identical action logs.

The guardrail bar (a >=0.01 SOL round trip on at least 20 coins, drawdown
at most 50%) is insured by pacing: if the window is well advanced and too
few coins have qualified under the strict filters, the entry bar steps
down so the bot clears the bar instead of ranking below every qualifier.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL

# Strict entry tier, tuned on earlier sprint dev windows: enter early and
# cheap, cut losers fast, let the trailing stop end a run.
MIN_REAL_SOL = 1.0           # real reserves proving first demand
MAX_REAL_SOL = 3.0           # still young; beyond this it is priced in
MIN_MULT = 1.15              # price versus creation price
MAX_MULT = 4.0
MIN_BUYERS = 2               # distinct non-creator buyer wallets
BUY_DOMINANCE = 2.0          # cumulative buy SOL >= this x sell SOL
MAX_AGE_SLOTS = 1500         # sniper window only (~10 minutes)
STAKE_CAP = SOL * 8 // 100   # 0.08 SOL ceiling; harness cap usually binds
MIN_STAKE = SOL * 11 // 1000  # 0.011 SOL floor, above the round-trip bar
BUY_SLIPPAGE_BPS = 3000
SELL_SLIPPAGE_BPS = 5000

# Mechanical exits.
TAKE_PROFIT = 4.00           # dev tuning: the right tail pays for the cuts
STOP_LOSS = 0.75
TRAIL_ARM = 1.60             # peak multiple that arms the trailing stop
TRAIL_DROP = 0.80            # sell at 80% of peak once armed
MAX_HOLD_SLOTS = 600         # ~4 minute hard time stop (450/900 both worse)
DEAD_SLOTS = 225             # no trades for ~90s: the tape is dead

# Guardrail pacing over the ~6h window.
WINDOW_SLOTS = 54000
TARGET_ROUND_TRIPS = 28


class Coin:
    """Per-coin tape summary accumulated from the event stream."""

    __slots__ = ("born_slot", "birth_price", "buy_sol", "sell_sol",
                 "buyers", "last_trade_slot", "creator", "decided")

    def __init__(self, slot, price, creator):
        self.born_slot = slot
        self.birth_price = price
        self.buy_sol = 0
        self.sell_sol = 0
        self.buyers = set()
        self.last_trade_slot = slot
        self.creator = creator
        self.decided = False


coins = {}
bought_slot = {}   # mint -> slot the buy was decided
peak_mult = {}     # mint -> best mark/cost multiple while held
first_slot = None
round_trips = 0    # buys decided at >= MIN_STAKE


def spot_price(curve):
    if curve is None or curve.virtual_token_reserves <= 0:
        return 0.0
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def absorb(state, batch):
    for event in batch["events"]:
        mint = event["mint"]
        kind = event["event"]
        if kind == "CreateEvent":
            coins[mint] = Coin(event["slot"], spot_price(state.curves.get(mint)),
                               event.get("creator"))
        elif kind == "TradeEvent":
            coin = coins.get(mint)
            if coin is None:
                continue
            amount = int(event.get("sol_amount") or 0)
            coin.last_trade_slot = event["slot"]
            if event.get("is_buy"):
                coin.buy_sol += amount
                user = event.get("user")
                if user and user != coin.creator:
                    coin.buyers.add(user)
            else:
                coin.sell_sol += amount


def active_bar(slot):
    """Entry filters for this slot, loosened late if pacing lags."""
    global first_slot
    if first_slot is None:
        first_slot = slot
    elapsed = slot - first_slot
    if elapsed > WINDOW_SLOTS * 3 // 4 and round_trips < TARGET_ROUND_TRIPS:
        return (0.7, 40.0, 1.12, 6.0, 4, 1.2, 2400)
    if elapsed > WINDOW_SLOTS // 2 and round_trips < TARGET_ROUND_TRIPS:
        return (1.0, 35.0, 1.22, 5.5, 6, 1.5, 1500)
    return (MIN_REAL_SOL, MAX_REAL_SOL, MIN_MULT, MAX_MULT,
            MIN_BUYERS, BUY_DOMINANCE, MAX_AGE_SLOTS)


def qualifies(state, mint, coin, slot, bar):
    min_real, max_real, min_mult, max_mult, min_buyers, dominance, max_age = bar
    if coin.decided or coin.birth_price <= 0:
        return False
    if slot - coin.born_slot > max_age:
        coin.decided = True
        return False
    curve = state.curves.get(mint)
    if curve is None or curve.complete:
        return False
    real_sol = curve.real_quote_reserves / SOL
    if real_sol < min_real or real_sol > max_real:
        return False
    mult = spot_price(curve) / coin.birth_price
    if mult < min_mult or mult > max_mult:
        return False
    if len(coin.buyers) < min_buyers:
        return False
    return coin.buy_sol >= dominance * max(coin.sell_sol, 1)


def should_exit(state, mint, slot):
    holding = state.positions.get(mint)
    curve = state.curves.get(mint)
    if holding is None or curve is None or curve.complete:
        return False
    if holding.token_amount <= 0 or holding.cost_lamports <= 0:
        return False
    mark = spot_price(curve)
    if mark <= 0:
        return False
    mult = mark * holding.token_amount / holding.cost_lamports
    if mult > peak_mult.get(mint, 1.0):
        peak_mult[mint] = mult
    peak = peak_mult.get(mint, 1.0)
    if mult >= TAKE_PROFIT or mult <= STOP_LOSS:
        return True
    if peak >= TRAIL_ARM and mult <= peak * TRAIL_DROP:
        return True
    bought = bought_slot.get(mint)
    if bought is not None and slot - bought >= MAX_HOLD_SLOTS:
        return True
    coin = coins.get(mint)
    return coin is not None and slot - coin.last_trade_slot >= DEAD_SLOTS


def on_batch(state, batch):
    global round_trips
    slot = batch["slot"]
    absorb(state, batch)
    caps = state.hello["caps"]
    max_orders = caps["max_orders_per_batch"]
    tx_fee = state.tx_fee_lamports()
    free = state.free_cash_lamports()
    orders = []
    pending = {p.order["mint"] for p in state.pending.values()}

    # Exits first: a freed slot is worth more than a fresh entry.
    for mint in list(state.positions):
        if len(orders) >= max_orders or free < tx_fee:
            break
        if mint in pending or not should_exit(state, mint, slot):
            continue
        orders.append({"side": "sell", "mint": mint,
                       "token_amount": state.positions[mint].token_amount,
                       "max_slippage_bps": SELL_SLIPPAGE_BPS})
        free -= tx_fee
        pending.add(mint)

    # Entries: strongest net buy flow first among this batch's coins.
    slots_left = caps["max_open_positions"] - state.committed_position_count()
    if slots_left > 0 and len(orders) < max_orders:
        bar = active_bar(slot)
        candidates = []
        seen = set()
        for event in batch["events"]:
            mint = event["mint"]
            if mint in seen or mint in pending or mint in state.positions:
                continue
            seen.add(mint)
            coin = coins.get(mint)
            if coin is not None and qualifies(state, mint, coin, slot, bar):
                candidates.append((-(coin.buy_sol - coin.sell_sol), mint))
        candidates.sort()
        for _, mint in candidates:
            if slots_left <= 0 or len(orders) >= max_orders:
                break
            amount = min(state.max_buy_lamports(mint), STAKE_CAP)
            if amount < MIN_STAKE or free < amount + tx_fee:
                continue
            coins[mint].decided = True
            bought_slot[mint] = slot
            peak_mult[mint] = 1.0
            round_trips += 1
            orders.append({"side": "buy", "mint": mint,
                           "quote_lamports": amount,
                           "max_slippage_bps": BUY_SLIPPAGE_BPS})
            free -= amount + tx_fee
            slots_left -= 1
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
