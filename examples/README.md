# Example Plots

These are actual Matplotlib outputs produced by `GBM_v3.py` using NVIDIA (NVDA) price data.

Sample settings:
- Stock: NVDA
- Historical data: March 26, 2026 through September 25, 2026
- Future horizon: 30 trading days
- Simulations: 1,000
- Drift interval: daily
- Step frequency: daily
- Inflation adjustment: off

Files:
- `nvda_monte_carlo_paths.svg` — GBM with Merton jumps enabled
- `nvda_gbm_only_paths.svg` — standard GBM with Merton jumps disabled
- `nvda_final_price_distribution.svg` — final-price distribution from the Merton-enabled run

The two path examples use the same random seed so the effect of enabling or disabling Merton jumps can be compared more directly.
