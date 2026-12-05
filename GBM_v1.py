'''
Geometric Brownian Motion for stock of choice, basic
'''


#imports
import pandas as pd
import numpy as np
import yfinance as yf
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import matplotlib.colors as mcolors

#input variables
ticker_symbol = input("Type ticker symbol:\n")

print("Type start date of stock; use a recent date for minutes and hourly data")
start_date = input("Format: YEAR-MM-DD\n")

choice = input("How far in the future? (minutes, days, years): \n").lower()
length = float(input("Enter the number of "+choice+": \n"))

if choice == "minutes":
    T = length / (252 * 6.5 * 60)
elif choice == "days":
    T = length / 252
elif choice == "years":
    T = length
else:
    T = 0; print("Invalid input.")

num_sim = int(input("How many simulations would you like? 1-100000: \n"))

time_interval_unadjusted = input("Input your desired time interval for drift; yearly, monthly, daily, hourly or minutes. \n").lower()

if time_interval_unadjusted == "daily":
    time = "1d"; mu_time = 252
elif time_interval_unadjusted == "monthly":
    time = "1mo"; mu_time = 12
elif time_interval_unadjusted == "yearly":
    time = "1mo"; mu_time = 1
elif time_interval_unadjusted == "minutes":
    time = "1m"; mu_time = 252*6.5*60
elif time_interval_unadjusted == "hourly":
    time = "1h"; mu_time = 252*6.5
else:
    print("Improper input. Restart.")

N_input = input("Step frequency? (yearly, monthly, daily, hourly, minutes): \n").lower()
freq_map = {
    "yearly": 1, "monthly": 12, "daily": 252, 
    "hourly": 252 * 6.5, "minutes": 252 * 6.5 * 60
}

if N_input in freq_map:
    N = int(freq_map[N_input] * T)
else:
    N = 1; print("Defaulting to 1 step.")
if N < 1:
    N = 1

#calculations
df = yf.download(ticker_symbol, start=start_date, interval=time, auto_adjust=True, multi_level_index=False)
if df.empty:
    raise ValueError("No price data returned. Check the ticker, start date, and selected drift interval.")
if time_interval_unadjusted == "yearly":
    df = df.resample("YE").last()
if len(df) < 2:
    raise ValueError("Not enough price data returned to calculate drift and volatility.")
df['Log_Return'] = np.log(df['Close'] / df['Close'].shift(1))
daily_mean = df['Log_Return'].mean()
daily_var = df['Log_Return'].var()
mu = (daily_mean + 0.5 * daily_var) * (mu_time)
sigma = df['Log_Return'].std() * np.sqrt(mu_time)
S0 = float(df['Close'].iloc[-1])
dt = T/N if N > 0 else 0

#simulations
Z = np.random.standard_normal((N, num_sim))
growth_factors = np.exp((mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * Z)
paths = np.zeros((N + 1, num_sim))
paths[0] = S0 
paths[1:] = S0 * np.cumprod(growth_factors, axis=0)
final_prices = paths[-1]

#plots
plt.style.use('dark_background')
plt.figure(figsize=(12, 7))
ax = plt.gca()
num_paths_to_plot = min(100, num_sim)
final_prices_subset = paths[-1, :num_paths_to_plot]
v_min = min(final_prices_subset.min(), S0 - 1e-5)
v_max = max(final_prices_subset.max(), S0 + 1e-5)
norm = mcolors.TwoSlopeNorm(vmin=v_min, vcenter=S0, vmax=v_max)
cmap = cm.RdYlGn 
for i in range(num_paths_to_plot):
    path_color = cmap(norm(paths[-1, i]))
    plt.plot(paths[:, i], color=path_color, linewidth=1, alpha=0.35)
plt.axhline(S0, color='cyan', linestyle='--', linewidth=1, alpha=0.7, label=f'Starting Price: ${S0:.2f}')
plt.title(f"Monte Carlo GBM: {ticker_symbol}\n(Color Intensity = Distance from Start Price)", fontsize=14, color='white')
plt.xlabel(f"Steps ({N_input})", fontsize=12, color='gray')
plt.ylabel("Price ($)", fontsize=12, color='gray')
plt.grid(True, color='gray', alpha=0.2)
plt.legend()
sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
sm.set_array([])
plt.colorbar(sm, ax=ax, label="Final Price Scale")
plt.show()

#histogram
plt.figure(figsize=(10, 6))
plt.hist(final_prices, bins=100, color='#00d4ff', edgecolor='#005f73', alpha=0.8)
plt.axvline(np.mean(final_prices), color='white', linestyle='dashed', linewidth=2, label=f'Mean: ${np.mean(final_prices):.2f}')
plt.axvline(np.percentile(final_prices, 5), color='#ff4d4d', linestyle='dotted', label='5th Percentile (Risk)')
plt.axvline(np.percentile(final_prices, 95), color='#00ff41', linestyle='dotted', label='95th Percentile (Reward)')
plt.title(f"Distribution of Final Prices for {ticker_symbol}", fontsize=14)
plt.xlabel("Final Price ($)")
plt.ylabel("Frequency")
plt.grid(axis='y', alpha=0.1)
plt.legend()
plt.show()
