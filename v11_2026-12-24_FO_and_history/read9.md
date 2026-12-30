---
license: mit
pretty_name: Indian Stock Market Data (NSE) - Minute & Daily
task_categories:
- time-series-forecasting
- tabular-regression
tags:
- finance
- nse
- india
- stock-market
- quantitative-finance
- upstox
size_categories:
- 100M<n<1B
configs:
- config_name: day
  data_files: day/*.parquet
  default: true
- config_name: minute
  data_files: minute/*.parquet
---

# 🇮🇳 Indian Stock Market Data (NSE): Minute & Daily

Candles for **3,182 NSE stocks, ETFs and indices**, from Upstox's historical candle API.

| | Rows | Coverage |
|---|---|---|
| **Daily** (`day/`) | 7,969,510 | 2000-01-03 → 2026-11-13 |
| **1-minute** (`minute/`) | 968,779,080 | 2022-01-03 → 2026-11-14 |

**Last updated through 2026-11-14.** The dataset is refreshed about once a month.

## Files

| Path | What it is |
|---|---|
| `day/train-00000.parquet` | Daily candles, all symbols |
| `minute/train-000NN.parquet` | 1-minute candles, 10 shards of ~100M rows |
| `symbols.csv` | Every symbol: Upstox instrument key, name, type, whether it is still listed, first/last date and row counts |
| `calendar.csv` | NSE trading sessions in the daily data (special sessions such as Muhurat and Budget-day trading included) |
| `adjustments.csv` | Symbols whose full history was replaced in the latest update because of a split or bonus, with the price factor (old ÷ new) |

Files are sorted by `symbol`, then `timestamp`, so each symbol's rows are contiguous.

## Schema

| Column | Type | Notes |
|---|---|---|
| `symbol` | string | NSE trading symbol (`RELIANCE`), or the index name (`NIFTY`, `NIFTY BANK`) |
| `timestamp` | timestamp (µs, UTC) | Add 5:30 for IST. **Daily bars are stamped 00:00 IST**, which is 18:30 UTC on the previous calendar day |
| `open`, `high`, `low`, `close` | float32 | |
| `volume` | int64 | Shares traded (0 for indices) |
| `oi` | int64 | Always 0 (cash segment) |

## Price adjustments

- Prices are **adjusted for splits and bonuses** as of the last update, and **not adjusted for dividends**.
- When a stock splits or issues bonus shares, Upstox re-adjusts its whole history. Each update detects this (its closes for days already published no longer match) and replaces that symbol's full daily and minute history; those symbols are listed in `adjustments.csv`.
- Raw (unadjusted) prices are in NSE's daily bhavcopy files.

## Gaps and zero-volume candles

Candles are published as the API returned them, with no gap filling and no forward-filled prices. A minute with no candle means the source returned none for it. Zero-volume candles do occur (often the 15:29 candle). Treat both as minutes without trades unless your use needs otherwise.

## Coverage notes

- Symbols are the NSE stocks (EQ, BE and BZ series), ETFs and indices listed by Upstox. Stocks that were delisted or renamed after they entered the dataset are kept with their history up to that point (`listed = no` in `symbols.csv`); a renamed stock may appear again under its new symbol.
- Stocks delisted before the dataset was first built (January 2026) are not included, so the data has survivorship bias.
- Minute data starts in January 2022 (the earliest Upstox provides).

## Usage

```python
from datasets import load_dataset

day = load_dataset("xxparthparekhxx/indian-stock-market-minute-data", "day", split="train")
minute = load_dataset("xxparthparekhxx/indian-stock-market-minute-data", "minute", split="train", streaming=True)
```

One stock-day of minute data without downloading the shards (DuckDB reads only the parts it needs):

```python
import duckdb

con = duckdb.connect()
con.sql("set TimeZone='Asia/Kolkata'")
con.sql("""
    select * from 'hf://datasets/xxparthparekhxx/indian-stock-market-minute-data/minute/*.parquet'
    where symbol = 'RELIANCE'
      and timestamp >= '2024-06-03 09:00:00+05:30' and timestamp < '2024-06-03 16:00:00+05:30'
""").df()
```

With pandas:

```python
import pandas as pd

df = pd.read_parquet("hf://datasets/xxparthparekhxx/indian-stock-market-minute-data/day/train-00000.parquet")
```

## Disclaimer

For research, education and backtesting. It is not a live feed, and it should not be the primary basis for live trading.

## License

The compilation is released under the MIT License. The prices originate from NSE via Upstox; their terms may also apply to your use.
