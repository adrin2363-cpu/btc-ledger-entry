#!/usr/bin/env python3
import sys
import json
from decimal import Decimal
from collections import deque

FEE = Decimal('0.003')
START = 1_000_000_000_000
ASSETS = ('ETH', 'SOL', 'RAY')

class Bot:
    def __init__(self):
        self.cash = START
        self.qty = {a: Decimal(0) for a in ASSETS}
        self.prices = {}
        self.hist = {a: deque(maxlen=60) for a in ASSETS}
        self.ema12 = {}
        self.ema48 = {}
        self.count = {a: 0 for a in ASSETS}
        self.position = None
        self.entry_value = None
        self.entry_bar = 0
        self.high_close = None
        self.peak = Decimal(START)
        self.halted = False
        self.pending = {}

    def book(self):
        return Decimal(self.cash) + sum((self.qty[a] * self.prices[a] for a in self.qty if a in self.prices), Decimal(0))

    def close_position(self, asset):
        if self.qty[asset] <= 0:
            self.position = None
            return
        proceeds = int(self.qty[asset] * self.prices[asset] * (Decimal(1) - FEE))
        self.cash += proceeds
        self.qty[asset] = Decimal(0)
        self.position = None
        self.entry_value = None
        self.high_close = None

    def execute_pending(self, asset, op):
        order = self.pending.pop(asset, None)
        if not order:
            return
        action, pct = order
        price = Decimal(op)
        if action == 'buy' and self.position is None:
            amount = self.book() * Decimal(pct) / 100
            cost = min(self.cash, int(amount))
            if cost > 0:
                self.cash -= cost
                self.qty[asset] += Decimal(cost) * (Decimal(1) - FEE) / price
                self.position = asset
                self.entry_value = Decimal(cost)
                self.entry_bar = self.count[asset]
                self.high_close = price
        elif action == 'sell' and self.position == asset:
            self.prices[asset] = price
            self.close_position(asset)

    @staticmethod
    def ema(prev, value, period):
        value = Decimal(value)
        return value if prev is None else prev + (value - prev) * Decimal(2) / Decimal(period + 1)

    def on_candle(self, c):
        a = c['asset']
        close, op = Decimal(c['close']), Decimal(c['open'])
        self.execute_pending(a, op)
        self.prices[a] = close
        self.count[a] += 1
        old12 = self.ema12.get(a)
        e12 = self.ema(old12, close, 12)
        e48 = self.ema(self.ema48.get(a), close, 48)
        self.ema12[a], self.ema48[a] = e12, e48
        history = self.hist[a]
        history.append(close)
        book = self.book()
        self.peak = max(self.peak, book)
        action = 'hold'
        if self.position is not None:
            held = self.position
            if book < self.peak * Decimal('0.9875'):
                self.halted = True
                action = 'sell'
                self.pending[held] = ('sell', 100)
            elif held == a:
                self.high_close = max(self.high_close or close, close)
                bars_held = self.count[a] - self.entry_bar
                stop = close <= self.high_close * Decimal('0.97')
                cross = e12 < e48
                time_exit = bars_held >= 36 and self.entry_value is not None and self.qty[a] * close < self.entry_value * Decimal('1.01')
                if stop or cross or time_exit:
                    action = 'sell'
                    self.pending[a] = ('sell', 100)
        if self.halted and book >= self.peak:
            self.halted = False
        if self.position is None and not self.halted and action == 'hold' and a not in self.pending:
            if self.count[a] > 60 and len(history) >= 25 and old12 is not None:
                momentum = close >= list(history)[-25] * Decimal('1.03')
                if e12 > e48 and e12 > old12 and momentum:
                    action = 'buy'
                    self.pending[a] = ('buy', 20)
        return {'action': action, **({'pct': 20 if action == 'buy' else 100} if action in ('buy', 'sell') else {})}

def main():
    bot = Bot()
    for line in sys.stdin:
        if not line.strip():
            continue
        candle = json.loads(line)
        result = bot.on_candle(candle)
        sys.stdout.write(json.dumps(result, separators=(',', ':')) + '\n')
        sys.stdout.flush()

if __name__ == '__main__':
    main()
