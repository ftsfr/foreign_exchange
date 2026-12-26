# Foreign Exchange Returns

Daily returns, in US dollars, of holding each of 8 currencies and earning its short-term interest rate, from as early as 1999 to June 2025.

**Replication.** It follows the return definition of Menkhoff, Sarno, Schmeling and Schrimpf (2012) for single currencies and does not replicate their portfolios; as a check, the average excess return has a correlation of 0.91 with that of the currency portfolios of He, Kelly and Manela (2017) (see the [replication notes](docs_src/replication_notes.md#relation-to-the-papers)).

## What you get

| File in `_data/` | Content |
|---|---|
| `ftsfr_fx_returns.parquet` | Daily total return of AUD, CAD, CHF, EUR, GBP, JPY, NZD and SEK, and of USD cash |

Columns: `unique_id` (for example `AUD_return`), `ds` (date) and `y` (return, as a decimal).

## Quickstart

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and a Bloomberg Terminal, open on the same computer.

```bash
git clone https://github.com/ftsfr/foreign_exchange.git
cd foreign_exchange
BLOOMBERG_TERMINAL_OPEN=1 uv run --extra bloomberg doit
```

In PowerShell, the last line is `$env:BLOOMBERG_TERMINAL_OPEN=1; uv run --extra bloomberg doit`.

The files are written to `_data/`, and a site with charts and documentation to `docs/index.html`.
Later, `uv run doit` rebuilds from the Bloomberg files in `_data/` without a terminal.

### Check that your data match ours

To match the data used on the current version of the FTSFR website, run:

```bash
uv run chartbook lock --check
```

It compares your files with the hashes in `chartbook.lock`. They match if every line has a ✓: `exact match`, or
`rows match through <date>` if your pull has newer rows. A ✗ names the dates that differ, for example because the source
has revised its data.

## Before you use the data

- **Returns are total returns.** For the excess return, subtract `USD_return` on the same date.
- **`USD_return` is cash earning the USD rate,** not a currency return.
- **Monday's return holds three days of interest.**
- **EUR ends on 2022-01-03,** because its rate series does.
- **CHF earns about 0.18 percentage points a year too little until the end of 2017,** because of the history of its rate series.

## Method

```
return = (spot_{t-1} / spot_t) × (1 + rate_{t-1} / 100 × days / basis) - 1
```

A dollar is converted to the currency, earns interest until the next row, and is converted back. `spot` is the price of a dollar in the currency, `rate` its 3-month OIS rate, `days` the calendar days in between and `basis` 360 or 365.

## Data sources

- **Bloomberg:** spot rates and 3-month OIS rates

Code adapted with permission from https://github.com/Kunj121/CIP

## References

- Menkhoff, L., L. Sarno, M. Schmeling, and A. Schrimpf (2012). "Carry Trades and Global Foreign Exchange Volatility." *Journal of Finance* 67(2), 681-718.
- Lettau, M., M. Maggiori, and M. Weber (2014). "Conditional Risk Premia in Currency Markets and Other Asset Classes." *Journal of Financial Economics* 114(2), 197-225.
- He, Z., B. Kelly, and A. Manela (2017). "Intermediary Asset Pricing: New Evidence from Many Asset Classes." *Journal of Financial Economics* 126(1), 1-35.

## More

- [Replication notes](docs_src/replication_notes.md): the method in detail, comparisons with the papers, and limits of the data
- [Changelog](CHANGELOG.md): changes to the data
