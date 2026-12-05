'''
GBM v3 - stock price simulator UI

Desktop UI built around the mathematics from GBM_v2:
- Geometric Brownian Motion
- Merton-style jump diffusion
- optional inflation adjustment

Includes:
- a large quick-pick ticker selection
- Yahoo Finance ticker/company-name search
- selected-stock Yahoo price chart with 1D-1Y interval controls and line/candlestick view
- embedded Matplotlib simulation plots
- a vertically scrollable simulator page so all controls and results remain accessible
'''

#imports / dependency check
import importlib.util
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date


def _ensure_dependencies():
    """Offer to install missing third-party packages before the app starts."""
    required_packages = {
        "numpy": "numpy",
        "pandas": "pandas",
        "matplotlib": "matplotlib",
        "yfinance": "yfinance",
    }

    missing = [
        package_name
        for module_name, package_name in required_packages.items()
        if importlib.util.find_spec(module_name) is None
    ]

    if not missing:
        return

    popup_root = tk.Tk()
    popup_root.withdraw()

    package_list = "\n".join(f"  - {package}" for package in missing)
    install = messagebox.askyesno(
        "GBM v3 - Install Required Packages",
        "GBM v3 needs the following Python packages before it can run:\n\n"
        f"{package_list}\n\n"
        "Would you like GBM v3 to install them now?\n\n"
        "An internet connection is required.",
        parent=popup_root,
    )

    if not install:
        messagebox.showinfo(
            "GBM v3",
            "Installation was cancelled. GBM v3 cannot start until the required packages are installed.",
            parent=popup_root,
        )
        popup_root.destroy()
        raise SystemExit(0)

    install_window = tk.Toplevel(popup_root)
    install_window.title("GBM v3 - Installing Packages")
    install_window.resizable(False, False)
    install_window.protocol("WM_DELETE_WINDOW", lambda: None)

    ttk.Label(
        install_window,
        text="Installing required packages...\nThis may take a moment.",
        justify="center",
        padding=18,
    ).pack()
    progress = ttk.Progressbar(install_window, mode="indeterminate", length=280)
    progress.pack(padx=18, pady=(0, 18))
    progress.start(10)
    install_window.update_idletasks()
    install_window.update()

    try:
        completed = subprocess.run(
            [sys.executable, "-m", "pip", "install", *missing],
            capture_output=True,
            text=True,
            check=False,
        )
    except Exception as exc:
        completed = None
        install_error = str(exc)
    else:
        install_error = completed.stderr.strip() if completed.returncode != 0 else ""

    progress.stop()
    install_window.destroy()

    if completed is None or completed.returncode != 0:
        details = install_error[-1500:] if install_error else "Unknown pip installation error."
        messagebox.showerror(
            "GBM v3 - Installation Failed",
            "The required packages could not be installed automatically.\n\n"
            f"{details}\n\n"
            "You can also install them manually with:\n"
            f"{sys.executable} -m pip install {' '.join(missing)}",
            parent=popup_root,
        )
        popup_root.destroy()
        raise SystemExit(1)

    messagebox.showinfo(
        "GBM v3",
        "Required packages installed successfully. GBM v3 will now open.",
        parent=popup_root,
    )
    popup_root.destroy()


_ensure_dependencies()

import pandas as pd
import numpy as np
import yfinance as yf

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib import cm
from matplotlib import colors as mcolors
from matplotlib.patches import Rectangle


#larger set of quick-pick tickers; search can still find stocks not listed here
TICKER_GROUPS = {
    "Mega Cap / Tech": [
        "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "AVGO",
        "ORCL", "CRM", "ADBE", "NFLX", "PLTR", "UBER", "ABNB", "SHOP"
    ],
    "Semiconductors": [
        "AMD", "INTC", "QCOM", "MU", "ARM", "TSM", "ASML", "TXN",
        "AMAT", "LRCX", "KLAC", "MRVL"
    ],
    "Finance": [
        "JPM", "BAC", "WFC", "GS", "MS", "C", "V", "MA", "AXP", "SCHW",
        "BLK", "COIN", "HOOD"
    ],
    "Consumer / Industrial": [
        "WMT", "COST", "HD", "LOW", "NKE", "MCD", "SBUX", "KO", "PEP",
        "DIS", "F", "GM", "CAT", "BA", "GE", "DE"
    ],
    "Energy / Health": [
        "XOM", "CVX", "COP", "SLB", "LLY", "NVO", "JNJ", "UNH", "PFE",
        "MRK", "ABBV", "TMO"
    ],
    "ETFs": [
        "SPY", "QQQ", "DIA", "IWM", "VTI", "VOO", "XLK", "XLF", "XLE",
        "XLV", "SMH", "SOXX", "TLT", "GLD", "SLV"
    ]
}


#names for built-in quick picks; Yahoo search supplies names for searched symbols
COMPANY_NAMES = {
    "AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "NVIDIA", "GOOGL": "Alphabet",
    "AMZN": "Amazon", "META": "Meta Platforms", "TSLA": "Tesla", "AVGO": "Broadcom",
    "ORCL": "Oracle", "CRM": "Salesforce", "ADBE": "Adobe", "NFLX": "Netflix",
    "PLTR": "Palantir", "UBER": "Uber", "ABNB": "Airbnb", "SHOP": "Shopify",
    "AMD": "AMD", "INTC": "Intel", "QCOM": "Qualcomm", "MU": "Micron",
    "ARM": "Arm", "TSM": "TSMC", "ASML": "ASML", "TXN": "Texas Instruments",
    "AMAT": "Applied Materials", "LRCX": "Lam Research", "KLAC": "KLA", "MRVL": "Marvell",
    "JPM": "JPMorgan Chase", "BAC": "Bank of America", "WFC": "Wells Fargo",
    "GS": "Goldman Sachs", "MS": "Morgan Stanley", "C": "Citigroup", "V": "Visa",
    "MA": "Mastercard", "AXP": "American Express", "SCHW": "Charles Schwab",
    "BLK": "BlackRock", "COIN": "Coinbase", "HOOD": "Robinhood",
    "WMT": "Walmart", "COST": "Costco", "HD": "Home Depot", "LOW": "Lowe's",
    "NKE": "Nike", "MCD": "McDonald's", "SBUX": "Starbucks", "KO": "Coca-Cola",
    "PEP": "PepsiCo", "DIS": "Disney", "F": "Ford", "GM": "General Motors",
    "CAT": "Caterpillar", "BA": "Boeing", "GE": "GE Aerospace", "DE": "Deere",
    "XOM": "Exxon Mobil", "CVX": "Chevron", "COP": "ConocoPhillips", "SLB": "SLB",
    "LLY": "Eli Lilly", "NVO": "Novo Nordisk", "JNJ": "Johnson & Johnson",
    "UNH": "UnitedHealth", "PFE": "Pfizer", "MRK": "Merck", "ABBV": "AbbVie",
    "TMO": "Thermo Fisher", "SPY": "S&P 500 ETF", "QQQ": "Nasdaq-100 ETF",
    "DIA": "Dow ETF", "IWM": "Russell 2000 ETF", "VTI": "Total Stock Market ETF",
    "VOO": "Vanguard S&P 500 ETF", "XLK": "Technology Select Sector ETF",
    "XLF": "Financial Select Sector ETF", "XLE": "Energy Select Sector ETF",
    "XLV": "Health Care Select Sector ETF", "SMH": "Semiconductor ETF",
    "SOXX": "iShares Semiconductor ETF", "TLT": "20+ Year Treasury ETF",
    "GLD": "Gold Shares ETF", "SLV": "Silver Trust ETF"
}

#Yahoo period/interval pairs used by the selected-stock price chart
PRICE_INTERVALS = {
    "1D": ("1d", "5m"),
    "5D": ("5d", "15m"),
    "1M": ("1mo", "1h"),
    "3M": ("3mo", "1d"),
    "6M": ("6mo", "1d"),
    "1Y": ("1y", "1d")
}

UP_COLOR = "#35c46a"
DOWN_COLOR = "#ef5b5b"
BG = "#111318"
CARD = "#1b1f27"
CARD_ALT = "#171b22"
TEXT = "#e7ebf2"
MUTED = "#9aa5b5"
BORDER = "#303744"
ACCENT = "#4f8cff"


def _single_ticker_frame(df, ticker_symbol=None):
    """Normalize yfinance output to ordinary OHLC columns for one ticker."""
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()

    if isinstance(out.columns, pd.MultiIndex):
        #group_by='ticker' usually places ticker in level 0
        if ticker_symbol is not None and ticker_symbol in out.columns.get_level_values(0):
            out = out[ticker_symbol].copy()
        #download(..., group_by='column') may place ticker in level 1
        elif ticker_symbol is not None and ticker_symbol in out.columns.get_level_values(1):
            out = out.xs(ticker_symbol, axis=1, level=1).copy()
        #single-ticker fallback
        elif len(set(out.columns.get_level_values(0))) == 1:
            out.columns = out.columns.get_level_values(1)
        elif len(set(out.columns.get_level_values(1))) == 1:
            out.columns = out.columns.get_level_values(0)

    out = out.dropna(how="all")
    return out


def simulate_stock(ticker_symbol, start_date, choice, length, num_sim,
                   time_interval_unadjusted, N_input,
                   use_inflation, annual_inflation_rate, use_merton_jumps):
    """v2 GBM + Merton jump diffusion mathematics, moved behind the UI."""

    #future time horizon
    if choice == "minutes":
        T = length / (252 * 6.5 * 60)
    elif choice == "days":
        T = length / 252
    elif choice == "years":
        T = length
    else:
        raise ValueError("Invalid future time unit.")

    #historical data interval used for drift and volatility
    if time_interval_unadjusted == "daily":
        time = "1d"; mu_time = 252
    elif time_interval_unadjusted == "monthly":
        time = "1mo"; mu_time = 12
    elif time_interval_unadjusted == "yearly":
        #Yahoo has no 1y history interval; use monthly data and resample to year-end
        time = "1mo"; mu_time = 1
    elif time_interval_unadjusted == "minutes":
        time = "1m"; mu_time = 252 * 6.5 * 60
    elif time_interval_unadjusted == "hourly":
        time = "1h"; mu_time = 252 * 6.5
    else:
        raise ValueError("Invalid drift interval.")

    #simulation step frequency
    freq_map = {
        "yearly": 1,
        "monthly": 12,
        "daily": 252,
        "hourly": 252 * 6.5,
        "minutes": 252 * 6.5 * 60
    }

    if N_input in freq_map:
        N = int(freq_map[N_input] * T)
    else:
        N = 1
    if N < 1:
        N = 1

    #inflation
    if use_inflation:
        inflation_factor = (1 + annual_inflation_rate) ** T
    else:
        inflation_factor = 1.0

    #historical calculations
    df = yf.download(
        ticker_symbol,
        start=start_date,
        interval=time,
        auto_adjust=True,
        multi_level_index=False,
        progress=False
    )
    df = _single_ticker_frame(df, ticker_symbol)

    if df.empty:
        raise ValueError(
            "No price data returned. Check the ticker, start date, and selected drift interval."
        )

    if time_interval_unadjusted == "yearly":
        df = df.resample("YE").last()

    if len(df) < 2 or "Close" not in df.columns:
        raise ValueError("Not enough price data returned to calculate drift and volatility.")

    df["Log_Return"] = np.log(df["Close"] / df["Close"].shift(1))
    return_series = df["Log_Return"].dropna()

    if len(return_series) < 2:
        raise ValueError("Not enough return observations to calculate drift and volatility.")

    daily_mean = return_series.mean()
    daily_var = return_series.var()
    mu = (daily_mean + 0.5 * daily_var) * mu_time
    sigma = return_series.std() * np.sqrt(mu_time)
    S0 = float(df["Close"].iloc[-1])
    dt = T / N if N > 0 else 0

    #optional Merton jump parameters from v2
    lambda_jump = 0.5
    mu_jump = 0.0
    sigma_jump = 0.1

    #Merton drift compensation applies only when jumps are enabled
    if use_merton_jumps:
        k = np.exp(mu_jump + 0.5 * sigma_jump**2) - 1
        mu = mu - lambda_jump * k

    #simulations
    paths = np.zeros((N + 1, num_sim))
    paths[0] = S0

    for t in range(1, N + 1):
        #normal GBM component
        Z = np.random.standard_normal(num_sim)
        diffusion = np.exp(
            (mu - 0.5 * sigma**2) * dt +
            sigma * np.sqrt(dt) * Z
        )

        if use_merton_jumps:
            #poisson jump component; multiple jumps retain independent jump variance
            poisson_jumps = np.random.poisson(lambda_jump * dt, num_sim)
            jump_component = np.exp(
                poisson_jumps * mu_jump +
                sigma_jump * np.sqrt(poisson_jumps) *
                np.random.standard_normal(num_sim)
            )
        else:
            #pure GBM: no discrete jump process
            jump_component = 1.0

        #combine
        paths[t] = paths[t - 1] * diffusion * jump_component

    #inflation adjustment for plots/results
    if use_inflation:
        step_fractions = np.linspace(0, T, N + 1).reshape(-1, 1)
        deflator = (1 + annual_inflation_rate) ** step_fractions
        real_paths = paths / deflator
    else:
        real_paths = paths

    final_prices = real_paths[-1]
    nominal_final = paths[-1]

    return {
        "ticker": ticker_symbol,
        "T": T,
        "N": N,
        "N_input": N_input,
        "S0": S0,
        "real_paths": real_paths,
        "final_prices": final_prices,
        "nominal_final": nominal_final,
        "use_inflation": use_inflation,
        "annual_inflation_rate": annual_inflation_rate,
        "inflation_factor": inflation_factor,
        "use_merton_jumps": use_merton_jumps
    }


def simulation_metrics(result):
    final_prices = result["final_prices"]
    return (
        float(np.mean(final_prices)),
        float(np.percentile(final_prices, 5)),
        float(np.percentile(final_prices, 95))
    )


def build_path_figure(result):
    ticker_symbol = result["ticker"]
    S0 = result["S0"]
    real_paths = result["real_paths"]
    use_inflation = result["use_inflation"]
    annual_inflation_rate = result["annual_inflation_rate"]
    N_input = result["N_input"]

    price_label = "Real Price ($)" if use_inflation else "Price ($)"
    model_label = "GBM + Merton jumps" if result.get("use_merton_jumps", True) else "GBM only"
    title_suffix = (
        f" | inflation {annual_inflation_rate * 100:.1f}%/yr"
        if use_inflation else ""
    )

    fig = Figure(figsize=(6.2, 4.0), dpi=100, facecolor=BG)
    ax = fig.add_subplot(111)
    ax.set_facecolor(BG)

    num_paths_to_plot = min(100, real_paths.shape[1])
    final_prices_subset = real_paths[-1, :num_paths_to_plot]
    v_min = min(float(final_prices_subset.min()), S0 - 1e-5)
    v_max = max(float(final_prices_subset.max()), S0 + 1e-5)
    norm = mcolors.TwoSlopeNorm(vmin=v_min, vcenter=S0, vmax=v_max)
    cmap = cm.RdYlGn

    for i in range(num_paths_to_plot):
        path_color = cmap(norm(real_paths[-1, i]))
        ax.plot(real_paths[:, i], color=path_color, linewidth=0.8, alpha=0.34)

    # Keep a few extreme jump-diffusion paths from controlling the whole
    # chart, but leave enough vertical range for the simulation fan to remain
    # visually useful. Use the central 90% of displayed values, add padding,
    # and always show at least about +/-8% around the starting price.
    # The minimum range prevents over-zooming, while the 5th/95th percentile
    # keeps persistent jump outliers from dominating the scale.
    displayed_values = real_paths[:, :num_paths_to_plot].ravel()
    central_low = float(np.percentile(displayed_values, 5))
    central_high = float(np.percentile(displayed_values, 95))
    central_low = min(central_low, S0)
    central_high = max(central_high, S0)

    central_range = central_high - central_low
    if central_range <= 0:
        central_range = max(abs(S0) * 0.02, 1.0)
    y_padding = central_range * 0.15
    view_low = central_low - y_padding
    view_high = central_high + y_padding

    minimum_half_range = max(abs(S0) * 0.08, 1.0)
    view_low = min(view_low, S0 - minimum_half_range)
    view_high = max(view_high, S0 + minimum_half_range)
    ax.set_ylim(view_low, view_high)

    ax.axhline(
        S0, color="#8b6cff", linestyle="--", linewidth=1,
        alpha=0.85, label=f"Start ${S0:.2f}"
    )
    ax.set_title(f"Monte Carlo paths — {ticker_symbol}{title_suffix}", color=TEXT, fontsize=11)
    ax.set_xlabel(f"Steps ({N_input})", color=MUTED, fontsize=9)
    ax.set_ylabel(price_label, color=MUTED, fontsize=9)
    # Pin the Monte Carlo time axis exactly to the simulated step range.
    # Matplotlib otherwise adds a default horizontal margin, which makes
    # step 0 appear to begin after the left edge and leaves empty space
    # after the final simulated step.
    ax.set_xlim(0, max(real_paths.shape[0] - 1, 1))
    ax.margins(x=0)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(True, color="#38404d", alpha=0.22)
    ax.legend(facecolor=CARD_ALT, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)
    for spine in ax.spines.values():
        spine.set_color(BORDER)

    fig.tight_layout(pad=1.2)
    return fig


def build_histogram_figure(result):
    ticker_symbol = result["ticker"]
    final_prices = result["final_prices"]
    nominal_final = result["nominal_final"]
    use_inflation = result["use_inflation"]
    annual_inflation_rate = result["annual_inflation_rate"]

    mean_price, p5_price, p95_price = simulation_metrics(result)

    fig = Figure(figsize=(6.2, 4.0), dpi=100, facecolor=BG)
    ax = fig.add_subplot(111)
    ax.set_facecolor(BG)

    ax.hist(final_prices, bins=100, color="#2aa7c9", edgecolor="#15566b", alpha=0.85)
    ax.axvline(mean_price, color="white", linestyle="--", linewidth=1.6,
               label=f"Mean ${mean_price:.2f}")
    ax.axvline(p5_price, color=DOWN_COLOR, linestyle=":", linewidth=1.5,
               label=f"5th ${p5_price:.2f}")
    ax.axvline(p95_price, color=UP_COLOR, linestyle=":", linewidth=1.5,
               label=f"95th ${p95_price:.2f}")

    if use_inflation:
        nominal_mean = float(np.mean(nominal_final))
        ax.axvline(nominal_mean, color="#f0a24a", linestyle="--", linewidth=1.2,
                   label=f"Nominal mean ${nominal_mean:.2f}")
        title = (
            f"Final-price distribution — {ticker_symbol} | "
            f"inflation {annual_inflation_rate * 100:.1f}%/yr"
        )
        xlabel = "Inflation-adjusted final price ($)"
    else:
        title = f"Final-price distribution — {ticker_symbol}"
        xlabel = "Final price ($)"

    ax.set_title(title, color=TEXT, fontsize=11)
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    ax.set_ylabel("Frequency", color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="y", color="#38404d", alpha=0.2)
    ax.legend(facecolor=CARD_ALT, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)
    for spine in ax.spines.values():
        spine.set_color(BORDER)

    fig.tight_layout(pad=1.2)
    return fig



def build_price_figure(ticker_symbol, df, chart_type, interval_label, company_name=""):
    """Build the selected stock's line or candlestick Yahoo price chart."""
    work = _single_ticker_frame(df, ticker_symbol)
    if "Close" not in work.columns:
        raise ValueError(f"No usable price data returned for {ticker_symbol}.")

    work = work.dropna(subset=["Close"]).copy()
    if work.empty:
        raise ValueError(f"No usable price data returned for {ticker_symbol}.")

    first_price = float(work["Close"].iloc[0])
    last_price = float(work["Close"].iloc[-1])
    pct_change = ((last_price / first_price) - 1) * 100 if first_price else 0.0
    overall_color = UP_COLOR if pct_change >= 0 else DOWN_COLOR

    fig = Figure(figsize=(11.8, 4.5), dpi=100, facecolor=BG)
    ax = fig.add_subplot(111)
    ax.set_facecolor(BG)

    #Keep dense intraday candle views readable.
    max_points = 220
    if len(work) > max_points:
        work = work.tail(max_points)

    x = np.arange(len(work))

    if chart_type == "candles" and all(c in work.columns for c in ["Open", "High", "Low", "Close"]):
        width = 0.62
        price_low = float(work["Low"].min())
        price_high = float(work["High"].max())
        price_span = max(price_high - price_low, max(abs(last_price) * 0.002, 0.01))
        padding = price_span * 0.08
        min_body = price_span * 0.0015

        for i, (_, row) in enumerate(work.iterrows()):
            o = float(row["Open"])
            h = float(row["High"])
            low = float(row["Low"])
            c = float(row["Close"])
            candle_color = UP_COLOR if c >= o else DOWN_COLOR
            ax.vlines(i, low, h, color=candle_color, linewidth=0.9, alpha=0.95)
            body_low = min(o, c)
            body_height = max(abs(c - o), min_body)
            rect = Rectangle(
                (i - width / 2, body_low), width, body_height,
                facecolor=candle_color, edgecolor=candle_color, linewidth=0.7
            )
            ax.add_patch(rect)
        ax.set_xlim(-1, len(work))
        ax.set_ylim(price_low - padding, price_high + padding)
    else:
        closes = work["Close"].to_numpy(dtype=float)
        price_low = float(np.min(closes))
        price_high = float(np.max(closes))
        price_span = max(price_high - price_low, max(abs(last_price) * 0.002, 0.01))
        padding = price_span * 0.08
        lower_bound = price_low - padding
        upper_bound = price_high + padding

        ax.plot(x, closes, color=overall_color, linewidth=2.0)
        ax.fill_between(x, closes, lower_bound, alpha=0.08, color=overall_color)
        ax.set_xlim(0, max(len(work) - 1, 1))
        ax.set_ylim(lower_bound, upper_bound)

    #Human-readable date labels without depending on matplotlib date conversion.
    tick_count = min(7, len(work))
    tick_positions = (
        np.linspace(0, len(work) - 1, tick_count, dtype=int)
        if tick_count > 1 else np.array([0])
    )
    labels = []
    for p in tick_positions:
        idx = work.index[p]
        try:
            if interval_label in ("1D", "5D", "1M"):
                labels.append(idx.strftime("%b %d\n%H:%M"))
            else:
                labels.append(idx.strftime("%b %d\n%Y"))
        except Exception:
            labels.append(str(idx))
    ax.set_xticks(tick_positions)
    ax.set_xticklabels(labels)

    title_name = company_name or COMPANY_NAMES.get(ticker_symbol, ticker_symbol)
    ax.set_title(
        f"{ticker_symbol} — {title_name}\n"
        f"${last_price:,.2f}   {pct_change:+.2f}% over {interval_label}",
        color=overall_color, fontsize=13, loc="left"
    )
    ax.set_ylabel("Price ($)", color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(True, color="#38404d", alpha=0.2)
    for spine in ax.spines.values():
        spine.set_color(BORDER)

    fig.tight_layout(pad=1.3)
    return fig, last_price, pct_change


def fetch_price_history(ticker_symbol, period, interval):
    """Fetch price history for the selected stock."""
    kwargs = dict(
        tickers=ticker_symbol,
        period=period,
        interval=interval,
        auto_adjust=False,
        progress=False
    )
    try:
        raw = yf.download(multi_level_index=False, **kwargs)
    except TypeError:
        #Compatibility with older yfinance versions that predate multi_level_index.
        raw = yf.download(**kwargs)
    return _single_ticker_frame(raw, ticker_symbol)

def yahoo_search(query_text):
    """Search Yahoo by ticker or company name and return stock/ETF matches."""
    query_text = query_text.strip()
    if not query_text:
        return []

    try:
        search = yf.Search(
            query_text,
            max_results=10,
            news_count=0,
            lists_count=0,
            include_cb=False,
            enable_fuzzy_query=True,
            timeout=15
        )
    except TypeError:
        #compatibility fallback for slightly older yfinance Search signatures
        search = yf.Search(query_text, max_results=10, news_count=0)

    quotes = getattr(search, "quotes", []) or []
    results = []
    seen = set()

    for quote in quotes:
        symbol = str(quote.get("symbol", "")).strip().upper()
        quote_type = str(quote.get("quoteType", "")).upper()
        if not symbol or symbol in seen:
            continue
        #keep the UI focused on stocks/ETFs, as requested
        if quote_type and quote_type not in {"EQUITY", "ETF"}:
            continue

        name = (
            quote.get("longname") or quote.get("shortname") or
            quote.get("displayName") or symbol
        )
        exchange = quote.get("exchDisp") or quote.get("exchange") or ""
        results.append({
            "symbol": symbol,
            "name": str(name),
            "exchange": str(exchange),
            "quote_type": quote_type or "EQUITY"
        })
        seen.add(symbol)

    #if Yahoo search returns nothing for a ticker-looking query, allow an exact ticker attempt
    if not results and query_text.replace("-", "").replace(".", "").isalnum():
        symbol = query_text.upper()
        results.append({"symbol": symbol, "name": symbol, "exchange": "", "quote_type": "EQUITY"})

    return results[:8]


class ScrollableFrame(ttk.Frame):
    """Small reusable vertical scroll area for the quick ticker list."""
    def __init__(self, parent, height=260, **kwargs):
        super().__init__(parent, **kwargs)
        self.canvas = tk.Canvas(
            self, bg=CARD, highlightthickness=0,
            height=height, bd=0
        )
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, style="Card.TFrame")
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.inner.bind("<Configure>", self._sync_scrollregion)
        self.canvas.bind("<Configure>", self._sync_width)

    def _sync_scrollregion(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _sync_width(self, event):
        self.canvas.itemconfigure(self.window, width=event.width)


class ScrollablePage(ttk.Frame):
    """Full-page vertical scroller so large embedded plots never hide controls/results."""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, style="Main.TFrame")
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.inner.bind("<Configure>", self._sync_scrollregion)
        self.canvas.bind("<Configure>", self._sync_width)

    def _sync_scrollregion(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _sync_width(self, event):
        self.canvas.itemconfigure(self.window, width=event.width)

    def scroll_mousewheel(self, event):
        if event.delta == 0:
            return
        amount = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(amount * 3, "units")


class PlotPanel(ttk.Frame):
    """Embedded Matplotlib plot panel."""
    def __init__(self, parent, title, placeholder_text="Run a simulation to display this plot.", **kwargs):
        super().__init__(parent, style="Plot.TFrame", padding=8, **kwargs)
        self.figure = None
        self.canvas = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        ttk.Label(self, text=title, style="PlotTitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 5)
        )
        self.body = ttk.Frame(self, style="Plot.TFrame")
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.columnconfigure(0, weight=1)
        self.body.rowconfigure(0, weight=1)

        self.placeholder = ttk.Label(
            self.body,
            text=placeholder_text,
            style="PlotMuted.TLabel",
            anchor="center"
        )
        self.placeholder.grid(row=0, column=0, sticky="nsew", padx=20, pady=40)

    def set_figure(self, figure):
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
        if self.placeholder is not None:
            self.placeholder.destroy()
            self.placeholder = None

        self.figure = figure
        self.canvas = FigureCanvasTkAgg(figure, master=self.body)
        widget = self.canvas.get_tk_widget()
        widget.configure(bg=BG, highlightthickness=0)
        widget.grid(row=0, column=0, sticky="nsew")
        self.canvas.draw_idle()


class GBMApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GBM v3 - Stock Price Simulator")
        self.root.geometry("1280x900")
        self.root.minsize(1050, 760)
        self.root.configure(bg=BG)

        self.worker_queue = queue.Queue()
        self.simulation_running = False
        self.price_request_id = 0
        self.price_refresh_after_id = None
        self.selected_price_ticker = None
        self.selected_price_name = ""
        self.selected_price_frame = None
        self.price_loaded_interval = None

        self.configure_style()
        self.create_variables()
        self.create_shell()
        self.create_simulator_screen()
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)

        self.root.after(100, self.poll_worker_queue)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Main.TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD)
        style.configure("Plot.TFrame", background=BG, relief="solid", borderwidth=1)

        style.configure(
            "Title.TLabel", background=BG, foreground=TEXT,
            font=("Segoe UI", 19, "bold")
        )
        style.configure(
            "Sub.TLabel", background=BG, foreground=MUTED,
            font=("Segoe UI", 9)
        )
        style.configure(
            "CardTitle.TLabel", background=CARD, foreground=TEXT,
            font=("Segoe UI", 11, "bold")
        )
        style.configure(
            "Field.TLabel", background=CARD, foreground="#d8dde8",
            font=("Segoe UI", 9)
        )
        style.configure(
            "Muted.TLabel", background=CARD, foreground=MUTED,
            font=("Segoe UI", 8)
        )
        style.configure(
            "PlotTitle.TLabel", background=BG, foreground=TEXT,
            font=("Segoe UI", 10, "bold")
        )
        style.configure(
            "PlotMuted.TLabel", background=BG, foreground=MUTED,
            font=("Segoe UI", 9)
        )
        style.configure(
            "Ticker.TButton", font=("Segoe UI", 9, "bold"), padding=(10, 8)
        )
        style.configure(
            "Search.TButton", font=("Segoe UI", 9, "bold"), padding=(10, 6)
        )
        style.configure(
            "TCheckbutton", background=CARD, foreground="#d8dde8"
        )
        style.map(
            "TCheckbutton",
            background=[("active", CARD)], foreground=[("active", "white")]
        )

    def create_variables(self):
        today = date.today()
        default_year = max(1980, today.year - 5)

        self.start_year = tk.IntVar(value=default_year)
        self.start_month = tk.IntVar(value=today.month)
        self.start_day = tk.IntVar(value=today.day)
        self.future_unit = tk.StringVar(value="days")
        self.future_length = tk.IntVar(value=30)
        self.num_sim = tk.IntVar(value=1000)
        self.drift_interval = tk.StringVar(value="daily")
        self.step_frequency = tk.StringVar(value="daily")
        self.use_inflation = tk.BooleanVar(value=False)
        self.use_merton_jumps = tk.BooleanVar(value=True)
        self.inflation_percent = tk.DoubleVar(value=3.0)
        self.status_text = tk.StringVar(value="Set the options, then choose or search for a ticker.")

        self.sim_search_query = tk.StringVar()
        self.price_interval = tk.StringVar(value="1D")
        self.price_candles = tk.BooleanVar(value=False)
        self.price_status_text = tk.StringVar(value="Select a stock to display its Yahoo price chart.")

    def create_shell(self):
        self.shell = ttk.Frame(self.root, style="Main.TFrame")
        self.shell.pack(fill="both", expand=True)
        self.shell.rowconfigure(0, weight=1)
        self.shell.columnconfigure(0, weight=1)

        self.screen_host = ttk.Frame(self.shell, style="Main.TFrame")
        self.screen_host.grid(row=0, column=0, sticky="nsew")
        self.screen_host.rowconfigure(0, weight=1)
        self.screen_host.columnconfigure(0, weight=1)

    def create_simulator_screen(self):
        self.simulator_scroll = ScrollablePage(self.screen_host, style="Main.TFrame")
        self.simulator_scroll.grid(row=0, column=0, sticky="nsew")
        self.simulator_scroll.inner.columnconfigure(0, weight=1)

        screen = ttk.Frame(self.simulator_scroll.inner, style="Main.TFrame", padding=16)
        screen.grid(row=0, column=0, sticky="ew")
        screen.columnconfigure(0, weight=3)
        screen.columnconfigure(1, weight=2)
        self.simulator_screen = screen

        ttk.Label(screen, text="Stock Price Simulator", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        ttk.Label(
            screen,
            text="GBM with optional Merton jump diffusion + optional inflation adjustment",
            style="Sub.TLabel"
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 12))

        settings = ttk.Frame(screen, style="Card.TFrame", padding=14)
        settings.grid(row=2, column=0, sticky="nsew", padx=(0, 8), pady=(0, 10))
        settings.columnconfigure(1, weight=1)

        ttk.Label(settings, text="Simulation Settings", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 10)
        )

        ttk.Label(settings, text="Historical start", style="Field.TLabel").grid(
            row=1, column=0, sticky="w", pady=6
        )
        date_frame = ttk.Frame(settings, style="Card.TFrame")
        date_frame.grid(row=1, column=1, columnspan=2, sticky="w", pady=6)
        current_year = date.today().year
        ttk.Combobox(
            date_frame, textvariable=self.start_year,
            values=list(range(current_year, 1979, -1)), state="readonly", width=7
        ).pack(side="left", padx=(0, 5))
        ttk.Combobox(
            date_frame, textvariable=self.start_month,
            values=list(range(1, 13)), state="readonly", width=4
        ).pack(side="left", padx=5)
        ttk.Combobox(
            date_frame, textvariable=self.start_day,
            values=list(range(1, 32)), state="readonly", width=4
        ).pack(side="left", padx=5)

        ttk.Label(settings, text="Future horizon", style="Field.TLabel").grid(
            row=2, column=0, sticky="w", pady=6
        )
        horizon_frame = ttk.Frame(settings, style="Card.TFrame")
        horizon_frame.grid(row=2, column=1, columnspan=2, sticky="w", pady=6)
        ttk.Spinbox(
            horizon_frame, from_=1, to=10000,
            textvariable=self.future_length, width=9
        ).pack(side="left", padx=(0, 6))
        ttk.Combobox(
            horizon_frame, textvariable=self.future_unit,
            values=["minutes", "days", "years"], state="readonly", width=10
        ).pack(side="left")

        ttk.Label(settings, text="Simulations", style="Field.TLabel").grid(
            row=3, column=0, sticky="w", pady=6
        )
        sim_scale = tk.Scale(
            settings, from_=1, to=100000, resolution=1, orient="horizontal",
            variable=self.num_sim, bg=CARD, fg="#d8dde8", troughcolor=BORDER,
            highlightthickness=0, length=330
        )
        sim_scale.grid(row=3, column=1, columnspan=2, sticky="ew", pady=4)

        ttk.Label(settings, text="Drift interval", style="Field.TLabel").grid(
            row=4, column=0, sticky="w", pady=6
        )
        ttk.Combobox(
            settings, textvariable=self.drift_interval,
            values=["yearly", "monthly", "daily", "hourly", "minutes"],
            state="readonly", width=17
        ).grid(row=4, column=1, columnspan=2, sticky="w", pady=6)

        ttk.Label(settings, text="Step frequency", style="Field.TLabel").grid(
            row=5, column=0, sticky="w", pady=6
        )
        ttk.Combobox(
            settings, textvariable=self.step_frequency,
            values=["yearly", "monthly", "daily", "hourly", "minutes"],
            state="readonly", width=17
        ).grid(row=5, column=1, columnspan=2, sticky="w", pady=6)

        ttk.Checkbutton(
            settings, text="Enable Merton jumps",
            variable=self.use_merton_jumps
        ).grid(row=6, column=0, columnspan=3, sticky="w", pady=(10, 3))

        ttk.Checkbutton(
            settings, text="Apply inflation adjustment",
            variable=self.use_inflation, command=self.update_inflation_state
        ).grid(row=7, column=0, columnspan=3, sticky="w", pady=(6, 3))

        ttk.Label(settings, text="Annual inflation (%)", style="Field.TLabel").grid(