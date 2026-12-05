import os
os.environ["MPLBACKEND"] = "Agg"

from pathlib import Path
import numpy as np
import yfinance as yf

import GBM_v3 as gbm

TICKER = "NVDA"
START = "2026-03-26"
END = "2026-09-26"
HORIZON_DAYS = 30
NUM_SIMULATIONS = 1000
SEED = 246

OUT = Path(__file__).resolve().parent

# Download the fixed historical window used for the repository examples.
history = yf.download(
    TICKER,
    start=START,
    end=END,
    interval="1d",
    auto_adjust=True,
    multi_level_index=False,
    progress=False,
)
history = gbm._single_ticker_frame(history, TICKER)
if history.empty:
    raise RuntimeError("No NVDA historical data returned for the example window.")

# simulate_stock normally downloads from the selected start date through the
# current date. For reproducible repository examples, feed it this fixed
# Mar 26-Sep 25, 2026 history instead.
original_download = gbm.yf.download

def fixed_download(*args, **kwargs):
    return history.copy()

gbm.yf.download = fixed_download

try:
    np.random.seed(SEED)
    merton = gbm.simulate_stock(
        TICKER, START, "days", HORIZON_DAYS, NUM_SIMULATIONS,
        "daily", "daily", False, 0.03, True,
    )

    fig = gbm.build_path_figure(merton)
    fig.savefig(OUT / "nvda_monte_carlo_paths.png", dpi=160, bbox_inches="tight")
    fig.clear()

    fig = gbm.build_histogram_figure(merton)
    fig.savefig(OUT / "nvda_final_price_distribution.png", dpi=160, bbox_inches="tight")
    fig.clear()

    # Reset the random seed so the GBM-only plot is directly comparable.
    np.random.seed(SEED)
    gbm_only = gbm.simulate_stock(
        TICKER, START, "days", HORIZON_DAYS, NUM_SIMULATIONS,
        "daily", "daily", False, 0.03, False,
    )

    fig = gbm.build_path_figure(gbm_only)
    fig.savefig(OUT / "nvda_gbm_only_paths.png", dpi=160, bbox_inches="tight")
    fig.clear()
finally:
    gbm.yf.download = original_download

print("Generated actual GBM_v3 NVDA example plots.")

# Triggered from repository maintenance to refresh the published examples.
