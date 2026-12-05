# Example Plots

These are actual outputs from `GBM_v3.py` using NVIDIA (NVDA).

Sample settings:

- Stock: NVDA
- Historical start: December 5, 2021
- Future horizon: 30 days
- Simulations: 1,000
- Drift interval: daily
- Step frequency: daily
- Inflation adjustment: off

Files:

- `nvda_merton_paths.png` — GBM with Merton jumps enabled
- `nvda_gbm_only_paths.png` — standard GBM with Merton jumps disabled
- `nvda_final_price_distribution.png` — final-price distribution from the simulation
- `nvda_simulation_settings.png` — simulation settings used for the example runs
- `nvda_price_history_line.png` — NVDA price history displayed as a line chart
- `nvda_price_history_candles.png` — NVDA price history displayed as a candlestick chart

The first two simulation-path examples use the same general settings so the effect of enabling or disabling Merton jumps can be compared directly.
