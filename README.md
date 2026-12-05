# GBM Stock Price Simulator


I. Overview

This project simulates possible future stock prices using Geometric Brownian Motion (GBM) and Monte Carlo simulation. Historical stock data are downloaded with yfinance and used to estimate drift and volatility.

The project has three versions. `GBM_v1.py` and `GBM_v2.py` were created in December 2025. `GBM_v3.py` was created in December 2026 after revisiting the project to improve the original implementation and rebuild it using more developed programming and mathematical skills.


II. Versions

### GBM_v1.py — December 2025

The original version. It downloads historical price data, estimates drift and volatility from log returns, runs a standard GBM Monte Carlo simulation, and plots simulated price paths and the final-price distribution.

### GBM_v2.py — December 2025

The second version adds Merton jump diffusion and optional inflation adjustment. Merton jumps allow sudden price changes to occur in addition to the continuous movement produced by GBM.

### GBM_v3.py — December 2026

The current version adds a desktop interface, stock search by ticker or company name, historical price charts, line and candlestick views, adjustable simulation settings, optional inflation adjustment, and a switch between standard GBM and GBM with Merton jumps.

The Merton implementation was also updated so unexpected jumps can occur in either direction rather than being strongly biased downward.


III. Mathematics

The base model is Geometric Brownian Motion:

\[
dS_t = \mu S_t\,dt + \sigma S_t\,dW_t
\]

Equation 1.

The simulation uses the discrete form:

\[
S_{t+\Delta t}
=
S_t
\exp
\left[
\left(\mu-\frac{1}{2}\sigma^2\right)\Delta t
+
\sigma\sqrt{\Delta t}Z
\right]
\]

Equation 2.

Where:

- \(S_t\) is the stock price
- \(\mu\) is estimated drift
- \(\sigma\) is estimated volatility
- \(Z\) is a normally distributed random value
- \(\Delta t\) is the simulation time step

Drift and volatility are estimated from historical log returns.

When Merton jumps are enabled, a Poisson jump process is added to the standard GBM model. This allows occasional sudden price movements to occur in addition to the normal continuous price movement.


IV. Example Results

The following examples use NVIDIA (`NVDA`).

### Simulation Settings

The example simulations use a 30-day future horizon, 1,000 simulations, daily drift, and daily simulation steps.

![NVDA simulation settings](examples/nvda_simulation_settings.png)

### Standard GBM

This simulation uses standard Geometric Brownian Motion with Merton jumps disabled.

![NVDA GBM-only simulation](examples/nvda_gbm_only_paths.png)

### GBM with Merton Jumps

This simulation uses the same settings with Merton jump diffusion enabled.

![NVDA Merton jump simulation](examples/nvda_merton_paths.png)

The occasional sharp movements visible in some paths are produced by the jump component of the model.

### Final-Price Distribution

The final-price distribution shows the range of simulated prices after the 30-day horizon.

![NVDA final-price distribution](examples/nvda_final_price_distribution.png)


V. Historical Price Display

Version 3 also includes an embedded Yahoo Finance price-history display.

The chart can be viewed as a standard line graph:

![NVDA line price history](examples/nvda_price_history_line.png)

Or as a candlestick chart:

![NVDA candlestick price history](examples/nvda_price_history_candles.png)

The displayed interval can be changed from the interface and the chart can be refreshed without restarting the program.


VI. Summary

The three versions show the progression of the project from a basic GBM Monte Carlo simulation, to a Merton jump-diffusion model, and finally to an updated desktop application with improved modeling, adjustable simulation settings, and integrated historical market data.


VII. Running the Program

Required packages are listed in `requirements.txt`.

Install them with:

```bash
pip install -r requirements.txt
```

Run the current version with:

```bash
python GBM_v3.py
```

The earlier versions can also be run directly:

```bash
python GBM_v1.py
```

```bash
python GBM_v2.py
```
