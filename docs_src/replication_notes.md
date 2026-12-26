# Replication notes: foreign exchange returns

The method in detail, comparisons with the papers, and limits of the data. For how to get the data, see the [README](../README.md).

## Method

A dollar is converted to currency *i* at the close of row *t-1*, earns that currency's interest until row *t*, and is converted back to dollars:

```
ret_{t,i} = (spot_{t-1,i} / spot_{t,i}) × (1 + rate_{t-1,i} / 100 × days_t / basis_i) - 1
```

- `spot` is the price of 1 USD in the foreign currency. Bloomberg quotes AUD, EUR, GBP and NZD the other way round, so those are inverted.
- `rate` is the 3-month OIS rate in percent a year. It is the one quoted at *t-1*, when the position is opened.
- `days` is the number of calendar days from *t-1* to *t*: three from Friday to Monday.
- `basis` is 365 for AUD, CAD, GBP, JPY and NZD, and 360 for CHF, EUR, SEK and USD (OpenGamma, *Interest Rate Instruments and Market Conventions Guide*, 2013, Tables 5.1 and 5.2).

`USD_return` is the same calculation without the spot ratio.

The rate is a proxy. It is the fixed rate of a 3-month overnight index swap, not a rate at which money was lent overnight, and changes in the value of a 3-month position are ignored. For USD it averages 0.04 percentage points a year above the shortest OIS we have (one week).

Missing quotes inside a series are filled with the last one. Nothing is filled after a series' final quote. The first row of each series has no return, because there is no earlier rate.

### Sample

| Series | First return | Last return | Rows |
|---|---|---|---|
| AUD | 2001-10-24 | 2025-06-17 | 6,170 |
| CAD | 2002-05-06 | 2025-06-17 | 6,032 |
| CHF | 2009-09-23 | 2025-06-17 | 4,105 |
| EUR | 1999-02-09 | 2022-01-03 | 5,965 |
| GBP | 2000-12-15 | 2025-06-17 | 6,389 |
| JPY | 2002-03-18 | 2025-06-17 | 6,067 |
| NZD | 2002-09-05 | 2025-06-17 | 5,944 |
| SEK | 2004-08-04 | 2025-06-17 | 5,445 |
| USD | 2001-12-05 | 2025-06-17 | 6,140 |

- **EUR.** The rate is `EUSWEC`, the EONIA swap, whose last quote is 2021-12-31. Extending EUR needs a 3-month OIS series on ESTR, the rate that replaced EONIA, added to `src/pull_bbg_foreign_exchange.py` and joined to the old one. Rates implied by FX forwards would also fill the gap, but they include the cross-currency basis, so we do not use them.
- **CHF.** The rate is `SFSNTC`, the SARON swap. Until 1 August 2017 its history is exactly 0.18 percentage points below the TOIS swap (`SFSOC`), the market's rate at the time, in the rates that Siriwardane, Sunderam and Wallen post with "Segmented Arbitrage". So CHF earns about 0.18 percentage points a year too little here until the end of 2017, or about 0.0005% a day. Using TOIS through 2017 needs a new Bloomberg pull. The [notes of the `cip` pipeline](https://github.com/ftsfr/cip/blob/main/docs_src/replication_notes.md#the-change-that-would-fix-both), which uses the same quotes, describe it.
- **End date.** The sample ends with the quotes on disk, pulled in June 2025. To stop earlier, set `SAMPLE_END` in `src/calc_fx.py`.

## Relation to the papers

The return follows the definition in Menkhoff, Sarno, Schmeling and Schrimpf (2012, eq. 3) and Lettau, Maggiori and Weber (2014, eq. 3): the excess return of a currency is the interest differential known at the start of the period minus the change in the log spot rate, in foreign currency per USD. Here that is a currency's return minus `USD_return`, up to the difference between simple and log returns.

**This is not a replication of the papers' portfolios.** What differs:

| | Papers | Here |
|---|---|---|
| Assets | 5 or 6 portfolios sorted on interest rates | 8 single currencies |
| Currencies | 48 (Menkhoff et al.) and 53 (Lettau et al.), with emerging markets | AUD, CAD, CHF, EUR, GBP, JPY, NZD, SEK |
| Frequency | Monthly | Daily |
| Return | Excess, log | Total, simple |
| Interest | 1-month forward discounts (Menkhoff et al.), interest differentials (Lettau et al.) | 3-month OIS rates |
| Trading costs | Deducted (Menkhoff et al.) | None |
| Sample | 1983-2009 and 1974-2010 | From 1999-2009, by currency, to 2025 |

As a check, the average excess return of our currencies has a correlation of 0.91 with the average of the six interest-rate-sorted currency portfolios posted by He, Kelly and Manela (2017), monthly from 2002 to January 2010. The excess returns also agree with those implied by 3-month FX forwards: the monthly correlations are 0.999 or higher.

### What the papers find

These are the papers' results. This pipeline does not test them.

- Menkhoff et al.: high interest rate currencies do badly when global FX volatility rises unexpectedly, and carry trade returns compensate for that risk.
- Lettau et al.: high-yield currencies move more with the stock market in downturns, and a downside-risk CAPM prices currencies along with other asset classes.

## References

- Menkhoff, L., L. Sarno, M. Schmeling, and A. Schrimpf (2012). "Carry Trades and Global Foreign Exchange Volatility." *Journal of Finance* 67(2), 681-718.
- Lettau, M., M. Maggiori, and M. Weber (2014). "Conditional Risk Premia in Currency Markets and Other Asset Classes." *Journal of Financial Economics* 114(2), 197-225.
- He, Z., B. Kelly, and A. Manela (2017). "Intermediary Asset Pricing: New Evidence from Many Asset Classes." *Journal of Financial Economics* 126(1), 1-35.
- Menkhoff, L., L. Sarno, M. Schmeling, and A. Schrimpf (2012). "Currency Momentum Strategies." *Journal of Financial Economics* 106(3), 660-684. Six currency portfolios sorted on past returns, 1976-2010. Not used here.
