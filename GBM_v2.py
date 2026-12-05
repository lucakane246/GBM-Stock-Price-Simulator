'''
Snippet from v1: Geometric Brownian Motion for stock of choice, basic
Differs from v1 by including:
Merton Jump Diffusion (sudden random jumps in price due to factors like public controversy, etc)
Inflation expectation adjustment
'''

#imports
import pandas as pd
import numpy as np
import yfinance as yf
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import matplotlib.colors as mcolors

#input variables
ticker_symbol = input("Type ticker symbol:\n") #prompt for specific stock

print("Type start date of stock; use a recent date for minutes and hourly data")
start_date = input("Format: YEAR-MM-DD\n") #prompt for start date

choice = input("How far in the future? (minutes, days, years): \n").lower() #prompt for unit of time
length = float(input("Enter the number of "+choice+": \n")) #prompt for amount of time

if choice == "minutes": #if-elif-else for T value
    T = length / (252 * 6.5 * 60)
elif choice == "days":
    T = length / 252
elif choice == "years":
    T = length
else:
    T = 0; print("Invalid input.")

num_sim = int(input("How many simulations would you like? 1-100000: \n")) #prompt for # of simulations

time_interval_unadjusted = input("Input your desired time interval for drift; yearly, monthly, daily, hourly or minutes. \n").lower() #prompt for drift

if time_interval_unadjusted == "daily": #if-elif-else for drift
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

N_input = input("Step frequency? (yearly, monthly, daily, hourly, minutes): \n").lower() #prompt for delta t input
freq_map = {
    "yearly": 1, "monthly": 12, "daily": 252, 
    "hourly": 252 * 6.5, "minutes": 252 * 6.5 * 60
}

if N_input in freq_map: #if-elif-else for delta t
    N = int(freq_map[N_input] * T)
else:
    N = 1; print("Defaulting to 1 step.")
if N < 1:
    N = 1

use_inflation = input("Apply inflation adjustment to results? (yes/no): \n").lower() #prompt for inflation boolean

annual_inflation_rate = 0.0 #declare variable
if use_inflation == "yes": #if-elif-else statement for inflation
    inflation_input = input(
        "Enter annual inflation rate as a percentage (e.g. 3.0 for 3%), "
        "or press Enter to use the default of 3.0%: \n"
    ).strip()
    if inflation_input == "":
        annual_inflation_rate = 0.03
        print("Using default inflation rate of 3.0%.")
    else:
        annual_inflation_rate = float(inflation_input) / 100.0
        print(f"Using inflation rate of {annual_inflation_rate*100:.2f}% per year.")

    inflation_factor = (1 + annual_inflation_rate) ** T #annualizing inflation
    print(f"Total inflation factor over {T:.4f} years: {inflation_factor:.4f}x  "
          f"(prices deflated by this amount)")
else:
    inflation_factor = 1.0
    print("No inflation adjustment applied.")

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

#jump parameters
lambda_jump = 0.5
mu_jump = -0.2
sigma_jump = 0.1

#drift adjustment for jumps
k = np.exp(mu_jump + 0.5 * sigma_jump**2) - 1
mu = mu - lambda_jump * k

#simulations
paths = np.zeros((N + 1, num_sim))
paths[0] = S0
for t in range(1, N + 1):
    #normal GBM component
    Z = np.random.standard_normal(num_sim)
    diffusion = np.exp((mu - 0.5 * sigma**2) * dt +
                       sigma * np.sqrt(dt) * Z)
    #poisson jump component
    poisson_jumps = np.random.poisson(lambda_jump * dt, num_sim)
    jump_component = np.exp(poisson_jumps * mu_jump +
                            sigma_jump * np.sqrt(poisson_jumps) *
                            np.random.standard_normal(num_sim))
    #combine
    paths[t] = paths[t-1] * diffusion * jump_component

#inflation for plots
if use_inflation == "yes":
    step_fractions = np.linspace(0, T, N + 1).reshape(-1, 1)   # shape (N+1, 1)
    deflator = (1 + annual_inflation_rate) ** step_fractions     # broadcast across sims
    real_paths = paths / deflator
else:
    real_paths = paths

final_prices = real_paths[-1]
nominal_final = paths[-1]


#plots
price_label = "Real Price (Inflation-Adjusted, $)" if use_inflation == "yes" else "Price ($)"
title_suffix = f"\n(Inflation-Adjusted @ {annual_inflation_rate*100:.1f}%/yr)" if use_inflation == "yes" else ""

plt.style.use('dark_background')
plt.figure(figsize=(12, 7))
ax = plt.gca()
num_paths_to_plot = min(100, num_sim)
final_prices_subset = real_paths[-1, :num_paths_to_plot]
v_min = min(final_prices_subset.min(), S0 - 1e-5)
v_max = max(final_prices_subset.max(), S0 + 1e-5)
norm = mcolors.TwoSlopeNorm(vmin=v_min, vcenter=S0, vmax=v_max)
cmap = cm.RdYlGn 
for i in range(num_paths_to_plot):
    path_color = cmap(norm(real_paths[-1, i]))
    plt.plot(real_paths[:, i], color=path_color, linewidth=1, alpha=0.35)
plt.axhline(S0, color='indigo', linestyle='--', linewidth=1, alpha=0.7, label=f'Starting Price: ${S0:.2f}')
plt.title(f"Monte Carlo GBM: {ticker_symbol}\n(Color Intensity = Distance from Start Price){title_suffix}", fontsize=14, color='white')
plt.xlabel(f"Steps ({N_input})", fontsize=12, color='gray')
plt.ylabel(price_label, fontsize=12, color='gray')
plt.grid(True, color='gray', alpha=0.2)
plt.legend()
sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
sm.set_array([])
plt.colorbar(sm, ax=ax, label="Final Price Scale")
plt.show()

#histogram
plt.figure(figsize=(10, 6))
plt.hist(final_prices, bins=100, color='#00d4ff', edgecolor='#005f73', alpha=0.8)
mean_price  = np.mean(final_prices)
p5_price    = np.percentile(final_prices, 5)
p95_price   = np.percentile(final_prices, 95)
plt.axvline(mean_price, color='white',   linestyle='dashed',  linewidth=2, label=f'Mean: ${mean_price:.2f}')
plt.axvline(p5_price,   color='#ff4d4d', linestyle='dotted',              label=f'5th Percentile (Risk): ${p5_price:.2f}')
plt.axvline(p95_price,  color='#00ff41', linestyle='dotted',              label=f'95th Percentile (Reward): ${p95_price:.2f}')
if use_inflation == "yes":
    nominal_mean = np.mean(nominal_final)
    plt.axvline(nominal_mean, color='orange', linestyle='dashed', linewidth=1.5,
                label=f'Nominal Mean: ${nominal_mean:.2f}')
    plt.title(
        f"Distribution of Final Prices for {ticker_symbol}\n"
        f"Real (white) vs Nominal (orange dashed) | Inflation: {annual_inflation_rate*100:.1f}%/yr",
        fontsize=13
    )
else:
    plt.title(f"Distribution of Final Prices for {ticker_symbol}", fontsize=14)

plt.xlabel(price_label)
plt.ylabel("Frequency")
plt.grid(axis='y', alpha=0.1)
plt.legend()
plt.show()

#summary
print(f"\n{'='*45}")
print(f"  Simulation Summary: {ticker_symbol}")
print(f"{'='*45}")
print(f"  Starting Price:          ${S0:.2f}")
if use_inflation == "yes":
    print(f"  Inflation Rate:          {annual_inflation_rate*100:.2f}% / year")
    print(f"  Horizon (years):         {T:.4f}")
    print(f"  Total Deflation Factor:  {inflation_factor:.4f}x")
    print(f"  --- Nominal (Future $) ---")
    print(f"  Mean Final Price:        ${np.mean(nominal_final):.2f}")
    print(f"  --- Real (Inflation-Adjusted) ---")
print(f"  Mean Final Price:        ${mean_price:.2f}")
print(f"  5th Percentile:          ${p5_price:.2f}")
print(f"  95th Percentile:         ${p95_price:.2f}")
print(f"{'='*45}\n")