# Strategy

The bot holds at most one asset position, buys 20% of marked book value after 60 warm-up candles when EMA12 is above EMA48 and rising and price is at least 2% above its close 24 candles earlier. It exits on a 2.5% trailing close stop, bearish EMA crossover, or after 24 candles if the position has gained less than 1%. A marked-book decline greater than 1.5% from its peak triggers a full exit and pauses entries until the book returns to its peak.

Signals are issued on a candle and fill at the next open for that asset. Internal accounting uses integer pBTC for cash and Decimal asset quantities/prices; buys lose 0.3% of cost to fees and sells lose 0.3% of proceeds. Marked positions use each asset's latest close. This is a deterministic, single-position rule set, not a guarantee of profit. Stops can gap through their signal price, prices may behave differently out of sample, and fees plus delayed fills can turn small moves into losses.
