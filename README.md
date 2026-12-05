# GBM Stock Price Simulator


I. Overview

This project simulates possible future stock prices using Geometric Brownian Motion (GBM) and Monte Carlo simulation. Historical stock data are downloaded with yfinance and used to estimate drift and volatility.

The project has three versions. GBM_v1 and GBM_v2 were created in December 2025. GBM_v3 was created in December 2026 after revisiting the project to fix the original code and rebuild it using more developed programming and modeling skills.


II. Versions

GBM_v1.py — December 2025

The original version. It downloads historical price data, estimates drift and volatility from log returns, runs a standard GBM Monte Carlo simulation, and plots simulated paths and the final-price distribution.

GBM_v2.py — December 2025

Adds Merton jump diffusion and optional inflation adjustment. Merton jumps allow sudden price changes to occur in addition to the normal continuous GBM movement.

GBM_v3.py — December 2026

Adds a desktop UI, stock search by ticker or company name, embedded historical price charts, line and candlestick views, adjustable simulation settings, inflation adjustment, and a toggle between standard GBM and GBM with Merton jumps. The jump mathematics were also updated so unexpected jumps can occur in either direction rather than being strongly biased downward.


III. Mathematics

The base model is Geometric Brownian Motion:

$$
dS_t = \mu S_t\,dt + \sigma S_t\,dW_t
$$

The simulation uses the discrete form:

$$
S_{t+\Delta t} = S_t\exp\left[\left(\mu-\frac{1}{2}\sigma^2\right)\Delta t + \sigma\sqrt{\Delta t}Z\right]
$$

where $S_t$ is the stock price, $\mu$ is drift, $\sigma$ is volatility, $Z$ is a standard normal random variable, and $\Delta t$ is the time step.

Drift and volatility are estimated from historical log returns.

When Merton jumps are enabled, a Poisson process determines whether a jump occurs during each step. Jump sizes are sampled from a log-normal distribution and applied on top of the GBM price movement. In v3, the jump distribution is centered so positive and negative unexpected moves are both possible.


IV. Example Results

NVIDIA (NVDA) is used for the sample plots in the examples folder.

GBM with Merton jumps:

![NVDA Monte Carlo paths](examples/nvda_monte_carlo_paths.svg)

Pure GBM:

![NVDA GBM-only paths](examples/nvda_gbm_only_paths.svg)

Final-price distribution:

![NVDA final-price distribution](examples/nvda_final_price_distribution.svg)


V. Running the Program

Run the current version with:

```bash
python GBM_v3.py
```

GBM_v3 checks for NumPy, pandas, Matplotlib, and yfinance on startup. If a required package is missing, the program offers to install it automatically.

Packages can also be installed manually with:

```bash
pip install -r requirements.txt
```

Tkinter is also required for the desktop interface and is included with most standard Python installations on Windows.
