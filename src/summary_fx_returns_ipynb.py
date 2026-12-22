# %% [markdown]
"""
# Foreign Exchange Daily Returns Summary

Daily total returns, in US dollars, of holding a foreign currency and earning its 3-month
OIS rate, a proxy for the short rate.
"""

# %%
import sys
sys.path.insert(0, "./src")

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

import chartbook

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"

# %% [markdown]
"""
## Methodology

A dollar is converted to currency $i$ at the close of row $t-1$, earns that currency's
interest rate until row $t$, and is converted back to dollars.

$$
ret_{t,i} = \frac{spot_{t-1,i}}{spot_{t,i}} \left(1 + \frac{rate_{t-1,i}}{100} \frac{days_t}{basis_i}\right) - 1
$$

Where:
- $spot$ is the price of 1 USD in the foreign currency
- $rate$ is the 3-month OIS rate, in percent a year, known at $t-1$
- $days_t$ is the number of calendar days from $t-1$ to $t$ (three from Friday to Monday)
- $basis_i$ is 365 for AUD, CAD, GBP, JPY and NZD, and 360 for CHF, EUR, SEK and USD

`USD_return` is cash earning the USD rate, with no spot leg. Subtract it from a currency's
return to get the excess return.

### Data Sources

- Bloomberg FX spot rates
- Bloomberg interest rates (3-month OIS)
"""

# %% [markdown]
"""
## Data Overview
"""

# %%
df = pd.read_parquet(DATA_DIR / "ftsfr_fx_returns.parquet")
print(f"Shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")
print(f"\nDate range: {df['ds'].min()} to {df['ds'].max()}")
print(f"Number of series: {df['unique_id'].nunique()} (8 currencies and USD cash)")

# %%
# Dates covered by each series. EUR ends when its rate series (EONIA) does.
print(df.groupby('unique_id')['ds'].agg(['min', 'max', 'count']).to_string())

# %% [markdown]
"""
### Summary Statistics

Daily returns, as decimals.
"""

# %%
# Pivot to wide format for analysis
fx_wide = df.pivot(index='ds', columns='unique_id', values='y')
fx_stats = fx_wide.describe().T
fx_stats['skewness'] = fx_wide.skew()
fx_stats['kurtosis'] = fx_wide.kurtosis()
print(fx_stats[['mean', 'std', 'min', 'max', 'skewness', 'kurtosis']].round(5).to_string())

# %% [markdown]
"""
Average returns in percent a year. The excess return is the currency's return minus
`USD_return`, over the days that have both.
"""

# %%
WEEKDAYS_PER_YEAR = 365.25 * 5 / 7
excess = fx_wide.sub(fx_wide['USD_return'], axis=0)
annual = pd.DataFrame({
    'total return': fx_wide.mean() * WEEKDAYS_PER_YEAR,
    'excess return': excess.mean() * WEEKDAYS_PER_YEAR,
    'volatility': fx_wide.std() * WEEKDAYS_PER_YEAR ** 0.5,
})
print((100 * annual).round(2).to_string())

# %% [markdown]
"""
### FX Returns Time Series
"""

# %%
# Plot returns by currency group
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Major currencies
major = ['EUR_return', 'GBP_return', 'JPY_return']
axes[0, 0].set_title('Major Currencies')
for ccy in major:
    if ccy in fx_wide.columns:
        axes[0, 0].plot(fx_wide.index, fx_wide[ccy], label=ccy.replace('_return', ''), alpha=0.7)
axes[0, 0].legend()
axes[0, 0].grid(True, alpha=0.3)

# Commodity currencies
commodity = ['AUD_return', 'CAD_return', 'NZD_return']
axes[0, 1].set_title('Commodity Currencies')
for ccy in commodity:
    if ccy in fx_wide.columns:
        axes[0, 1].plot(fx_wide.index, fx_wide[ccy], label=ccy.replace('_return', ''), alpha=0.7)
axes[0, 1].legend()
axes[0, 1].grid(True, alpha=0.3)

# European currencies
european = ['CHF_return', 'SEK_return', 'EUR_return']
axes[1, 0].set_title('European Currencies')
for ccy in european:
    if ccy in fx_wide.columns:
        axes[1, 0].plot(fx_wide.index, fx_wide[ccy], label=ccy.replace('_return', ''), alpha=0.7)
axes[1, 0].legend()
axes[1, 0].grid(True, alpha=0.3)

# USD reference
axes[1, 1].set_title('USD Return (Reference)')
if 'USD_return' in fx_wide.columns:
    axes[1, 1].plot(fx_wide.index, fx_wide['USD_return'], alpha=0.7)
axes[1, 1].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(DATA_DIR.parent / "_output" / "fx_returns.png", dpi=150, bbox_inches='tight')
plt.show()

# %% [markdown]
"""
### Correlation Matrix
"""

# %%
fig, ax = plt.subplots(figsize=(10, 8))
corr = fx_wide.corr()
sns.heatmap(corr, annot=True, fmt='.2f', cmap='RdBu_r', center=0, ax=ax)
ax.set_title('FX Returns Correlations')
plt.tight_layout()
plt.savefig(DATA_DIR.parent / "_output" / "fx_correlation.png", dpi=150, bbox_inches='tight')
plt.show()

# %% [markdown]
"""
## Data Definitions

### FX Returns (ftsfr_fx_returns)

| Variable | Description |
|----------|-------------|
| unique_id | Currency identifier (e.g., EUR_return, GBP_return) |
| ds | Date |
| y | Daily total return in USD, as a decimal (0.01 is 1%) |

### Currency Codes

| Code | Currency |
|------|----------|
| AUD | Australian Dollar |
| CAD | Canadian Dollar |
| CHF | Swiss Franc |
| EUR | Euro |
| GBP | British Pound |
| JPY | Japanese Yen |
| NZD | New Zealand Dollar |
| SEK | Swedish Krona |
| USD | US Dollar (cash leg) |
"""
