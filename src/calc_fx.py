"""
Calculate daily returns, in US dollars, of holding foreign currencies.

A dollar is converted to currency i at the close of one row of the data, earns that
currency's interest rate until the next row, and is converted back to dollars there:

    ret_{t,i} = (spot_{t-1,i} / spot_{t,i}) * (1 + rate_{t-1,i} / 100 * days_t / basis_i) - 1

Where:
    - t-1 is the row (weekday) before t
    - spot is the price of 1 USD in the foreign currency
    - rate is the 3-month OIS rate, in percent a year, quoted at t-1. It stands in for the
      short rate, so the return is a proxy: it is not an overnight or repo rate
    - days_t is the number of calendar days from t-1 to t (three from Friday to Monday)
    - basis_i is 360 or 365, see DAY_COUNT_BASIS

The USD series is the same calculation without the spot ratio: cash earning the USD rate.

Returns are total returns, as daily decimals. The excess return of Menkhoff et al. (2012,
eq. 3) and Lettau et al. (2014, eq. 3), i*_t - i_t - (s_{t+1} - s_t), is the currency's
return minus USD_return, up to the difference between simple and log returns. As in those
papers, the interest rate is the one known when the position is opened.

Data Sources:
    - Bloomberg FX spot rates
    - Bloomberg interest rates (3-month OIS)

Code adapted with permission from https://github.com/Kunj121/CIP
"""

import sys
from pathlib import Path

sys.path.insert(0, "./src")

import pandas as pd
import matplotlib.pyplot as plt

import chartbook
import pull_bbg_foreign_exchange

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"

CURRENCIES = ["AUD", "CAD", "CHF", "EUR", "GBP", "JPY", "NZD", "SEK", "USD"]

# Days in the year over which each currency's overnight index swaps accrue interest: ACT/365
# or ACT/360. Source: OpenGamma, "Interest Rate Instruments and Market Conventions Guide",
# edition 2.0 (December 2013), Tables 5.1 and 5.2. That guide lists CHF under TOIS. SARON,
# its successor, also uses ACT/360.
DAY_COUNT_BASIS = {
    "AUD": 365,
    "CAD": 365,
    "CHF": 360,
    "EUR": 360,
    "GBP": 365,
    "JPY": 365,
    "NZD": 365,
    "SEK": 360,
    "USD": 360,
}

# Last date of the sample. None: the sample ends with the quotes on disk, as in the cip pipeline.
SAMPLE_END = None


def fill_gaps(df):
    """
    Carry each column's last quote over its gaps, but never past the column's final quote.

    A plain forward fill would keep using the last quote of a series that has ended.
    """
    return df.ffill().where(df.bfill().notna())


def prepare_fx_data(spot_rates, interest_rates):
    """
    Prepare foreign exchange data for calculations.

    This function:
    1. Sets Date as index for all dataframes
    2. Standardizes column names
    3. Merges all data into a single DataFrame
    4. Converts certain currencies to reciprocals (EUR, GBP, AUD, NZD)
    5. Fills gaps inside each series
    """
    # Set Date as index
    spot_rates = (
        spot_rates.set_index("index") if "index" in spot_rates.columns else spot_rates
    )
    interest_rates = (
        interest_rates.set_index("index")
        if "index" in interest_rates.columns
        else interest_rates
    )

    # Standard column names for currencies
    cols = ["AUD", "CAD", "CHF", "EUR", "GBP", "JPY", "NZD", "SEK", "USD"]
    int_cols = ["ADS", "CDS", "SFS", "EUS", "BPS", "JYS", "NDS", "SKS", "USS"]

    # Clean up column names - extract currency codes from Bloomberg tickers if needed
    def clean_columns(df, suffix="", interest_rate=False):
        new_cols = []
        for col in df.columns:
            # Extract currency code from Bloomberg ticker format
            if "_PX_LAST" in col:
                currency = col.split()[0][:3]
                new_cols.append(currency)
            else:
                new_cols.append(col)

        df.columns = new_cols
        return df

    # Clean and rename columns
    spot_rates = clean_columns(spot_rates)
    interest_rates = clean_columns(interest_rates, interest_rate=True)

    # Map interest rate columns from int_cols to cols
    ir_mapping = dict(zip(int_cols, cols))
    interest_rates = interest_rates.rename(columns=ir_mapping)

    # Rename columns to keep track
    spot_rates.columns = [f"{name}_spot" for name in spot_rates.columns]
    interest_rates.columns = [f"{name}_ir" for name in interest_rates.columns]

    # Merge all dataframes
    df_merged = spot_rates.merge(
        interest_rates, left_index=True, right_index=True, how="inner"
    )

    # These four are quoted as USD per unit of foreign currency. Take the reciprocal, so that
    # every spot is foreign currency per USD.
    reciprocal_currencies = ["EUR", "GBP", "AUD", "NZD"]
    for ccy in reciprocal_currencies:
        if f"{ccy}_spot" in df_merged.columns:
            df_merged[f"{ccy}_spot"] = 1.0 / df_merged[f"{ccy}_spot"]

    return fill_gaps(df_merged)


def implied_daily_fx_returns(fx_data, currency_list):
    """
    Calculate the daily return, in USD, of holding each currency and earning its interest.

    See the module docstring for the formula. `fx_data` comes from prepare_fx_data. A return
    is missing if the rate or the spot of the row before, or the spot of the row itself, is
    missing. So the first row of each series is missing, not zero.
    """
    fx_df = fx_data.copy()

    # Calendar days since the previous row: interest accrues over weekends too.
    days = pd.to_datetime(fx_df.index).to_series().diff().dt.days.to_numpy()

    # tracking returns columns
    ret_cols = ["USD_return"]

    for curr_name in currency_list:
        # The rate is the one quoted at the previous row, when the position is opened.
        interest = (
            fx_df[f"{curr_name}_ir"].shift(1)
            / 100.0
            * days
            / DAY_COUNT_BASIS[curr_name]
        )

        if curr_name == "USD":
            # USD cash: no spot leg.
            fx_df["USD_return"] = interest
            continue

        # spot_{t-1} / spot_t, with spot quoted foreign-per-USD.
        spot = fx_df[f"{curr_name}_spot"]
        curr_ret_col = f"{curr_name}_return"
        fx_df[curr_ret_col] = spot.shift(1) / spot * (1.0 + interest) - 1.0
        ret_cols.append(curr_ret_col)

    # filter just for returns
    fx_df = fx_df[ret_cols]
    return fx_df


def calculate_fx(end_date=SAMPLE_END, data_dir=DATA_DIR):
    """
    Load the Bloomberg data and calculate the daily returns.

    Parameters
    ----------
    end_date : str, optional
        Last date to use. By default, all the quotes on disk.
    data_dir : Path, optional
        Directory containing the FX data files.

    Returns
    -------
    pd.DataFrame
        DataFrame with FX returns for each currency in long format
    """
    data_dir = Path(data_dir)
    # Load data
    spot_rates = pull_bbg_foreign_exchange.load_fx_spot_rates(data_dir=data_dir)
    interest_rates = pull_bbg_foreign_exchange.load_fx_interest_rates(data_dir=data_dir)

    # Prepare data
    df_merged = prepare_fx_data(spot_rates, interest_rates)
    # Filter by end date
    if end_date:
        date = pd.Timestamp(end_date).date()
        df_merged = df_merged.loc[:date]

    # Compute FX
    df_merged = implied_daily_fx_returns(df_merged, CURRENCIES)

    # Change things up
    df_merged = df_merged.reset_index().rename(columns={"index": "date"})
    df_long = df_merged.melt(
        id_vars=["date"],
        var_name="currency",
        value_name="returns",
    )
    # specified unique_id, ds, y ordering
    df_long = df_long[["currency", "date", "returns"]]

    return df_long


def load_fx_returns(data_dir=DATA_DIR):
    """Load calculated FX returns from parquet file."""
    path = data_dir / "fx_returns.parquet"
    return pd.read_parquet(path)


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print(">> Calculating FX returns...")
    fx_returns = calculate_fx(data_dir=DATA_DIR)
    print(f">> Records: {len(fx_returns):,}")

    # Save to parquet
    fx_returns.to_parquet(DATA_DIR / "fx_returns.parquet", index=False)
    print(">> Saved fx_returns.parquet")


if __name__ == "__main__":
    main()
