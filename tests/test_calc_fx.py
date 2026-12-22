"""Tests of the return calculation on synthetic quotes. They need no Bloomberg data."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR / "src"))

import calc_fx  # noqa: E402
import create_ftsfr_datasets  # noqa: E402

RATE_TICKERS = {
    "AUD": "ADSOC CMPN Curncy",
    "CAD": "CDSOC CMPN Curncy",
    "CHF": "SFSNTC CMPN Curncy",
    "EUR": "EUSWEC CMPN Curncy",
    "GBP": "BPSWSC CMPN Curncy",
    "JPY": "JYSOC CMPN Curncy",
    "NZD": "NDSOC CMPN Curncy",
    "SEK": "SKSWTNC BGN Curncy",
    "USD": "USSOC CMPN Curncy",
}
FOREIGN = [ccy for ccy in calc_fx.CURRENCIES if ccy != "USD"]

# Wednesday to Tuesday, with one weekend
DATES = pd.bdate_range("2024-01-03", "2024-01-09")
FRIDAY, MONDAY, TUESDAY = DATES[2], DATES[3], DATES[4]


def quotes(spots=None, rates=None):
    """Raw frames as pulled from Bloomberg: spots of 1 and rates of 0 unless given."""
    spots, rates = spots or {}, rates or {}
    index = pd.Index(DATES.date, name="index")
    n = len(DATES)
    spot = {
        f"{ccy} CMPN Curncy_PX_LAST": spots.get(ccy, [1.0] * n) for ccy in FOREIGN
    }
    rate = {
        f"{ticker}_PX_LAST": rates.get(ccy, [0.0] * n)
        for ccy, ticker in RATE_TICKERS.items()
    }
    return (
        pd.DataFrame(spot, index=index, dtype=float).reset_index(),
        pd.DataFrame(rate, index=index, dtype=float).reset_index(),
    )


def returns(spots=None, rates=None):
    data = calc_fx.prepare_fx_data(*quotes(spots, rates))
    out = calc_fx.implied_daily_fx_returns(data, calc_fx.CURRENCIES)
    out.index = pd.to_datetime(out.index)
    return out


@pytest.mark.parametrize("ccy", calc_fx.CURRENCIES)
def test_interest_accrues_over_calendar_days(ccy):
    r = returns(rates={ccy: [3.65] * 5})[f"{ccy}_return"]
    one_day = 0.0365 / calc_fx.DAY_COUNT_BASIS[ccy]
    assert r[FRIDAY] == pytest.approx(one_day)
    assert r[MONDAY] == pytest.approx(3 * one_day)
    assert r[TUESDAY] == pytest.approx(one_day)


def test_day_count_basis():
    basis = calc_fx.DAY_COUNT_BASIS
    assert {ccy for ccy in basis if basis[ccy] == 365} == {
        "AUD",
        "CAD",
        "GBP",
        "JPY",
        "NZD",
    }
    assert {ccy for ccy in basis if basis[ccy] == 360} == {"CHF", "EUR", "SEK", "USD"}


@pytest.mark.parametrize("ccy", ["AUD", "USD"])
def test_rate_is_the_one_known_at_the_previous_row(ccy):
    # The rate jumps on Friday, so it first matters for Monday's return.
    r = returns(rates={ccy: [0.0, 0.0, 10.0, 0.0, 0.0]})[f"{ccy}_return"]
    assert r[FRIDAY] == pytest.approx(0.0)
    assert r[MONDAY] == pytest.approx(0.10 * 3 / calc_fx.DAY_COUNT_BASIS[ccy])
    assert r[TUESDAY] == pytest.approx(0.0)


@pytest.mark.parametrize("ccy", ["AUD", "EUR", "GBP", "NZD"])
def test_usd_per_foreign_quotes(ccy):
    # The quote rises 10%: the foreign currency gains 10% against the dollar.
    r = returns(spots={ccy: [1.0, 1.0, 1.1, 1.1, 1.1]})[f"{ccy}_return"]
    assert r[FRIDAY] == pytest.approx(0.10)


@pytest.mark.parametrize("ccy", ["CAD", "CHF", "JPY", "SEK"])
def test_foreign_per_usd_quotes(ccy):
    # The quote rises 10%: the dollar gains, and the foreign currency loses 1 - 1/1.1.
    r = returns(spots={ccy: [1.0, 1.0, 1.1, 1.1, 1.1]})[f"{ccy}_return"]
    assert r[FRIDAY] == pytest.approx(1 / 1.1 - 1)


def test_spot_and_interest_compound():
    r = returns(
        spots={"JPY": [100.0, 100.0, 100.0, 80.0, 80.0]}, rates={"JPY": [36.5] * 5}
    )
    assert r["JPY_return"][MONDAY] == pytest.approx(1.25 * 1.003 - 1)


def test_first_row_is_missing_not_zero():
    r = returns(rates={"SEK": [np.nan, 2.0, 2.0, 2.0, 2.0]})
    assert r.iloc[0].isna().all()
    assert r["SEK_return"].first_valid_index() == FRIDAY
    assert r["USD_return"].first_valid_index() == DATES[1]


def test_series_that_ends_is_not_extended():
    # The last rate is Friday's. It pays for Friday to Monday, and nothing after that.
    r = returns(rates={"EUR": [2.0, 2.0, 2.0, np.nan, np.nan]})["EUR_return"]
    assert r[MONDAY] == pytest.approx(0.02 * 3 / 360)
    assert np.isnan(r[TUESDAY])

    r = returns(spots={"EUR": [1.0, 1.0, 1.0, np.nan, np.nan]})["EUR_return"]
    assert r[FRIDAY] == pytest.approx(0.0)
    assert r[[MONDAY, TUESDAY]].isna().all()


def test_gap_inside_a_series_is_filled():
    r = returns(
        spots={"CAD": [1.0, 1.0, np.nan, 0.5, 0.5]},
        rates={"CAD": [3.65, 3.65, np.nan, 3.65, 3.65]},
    )["CAD_return"]
    assert r[FRIDAY] == pytest.approx(0.0001)
    assert r[MONDAY] == pytest.approx(2 * 1.0003 - 1)


def test_rate_that_ends_after_the_sample_is_kept(tmp_path):
    # The sample is cut after the gaps are filled, so a missing quote on the last day of
    # the sample is still filled if the series goes on.
    spot, rate = quotes(rates={"GBP": [1.0, 1.0, np.nan, np.nan, 1.0]})
    spot.to_parquet(tmp_path / "fx_spot_rates.parquet")
    rate.to_parquet(tmp_path / "fx_interest_rates.parquet")
    out = calc_fx.calculate_fx(end_date=str(MONDAY.date()), data_dir=tmp_path)
    gbp = out[out["currency"] == "GBP_return"].set_index("date")["returns"]
    assert gbp.index.max() == MONDAY.date()
    assert gbp[MONDAY.date()] == pytest.approx(0.01 * 3 / 365)


def test_output_file(tmp_path, monkeypatch):
    spot, rate = quotes()
    spot.to_parquet(tmp_path / "fx_spot_rates.parquet")
    rate.to_parquet(tmp_path / "fx_interest_rates.parquet")
    monkeypatch.setattr(create_ftsfr_datasets, "DATA_DIR", tmp_path)
    create_ftsfr_datasets.main()
    df = pd.read_parquet(tmp_path / "ftsfr_fx_returns.parquet")
    assert list(df.columns) == ["unique_id", "ds", "y"]
    assert set(df["unique_id"]) == {f"{ccy}_return" for ccy in calc_fx.CURRENCIES}
    assert df["ds"].dtype == "datetime64[ns]"
    assert not df["y"].isna().any()
    assert len(df) == 9 * (len(DATES) - 1)
