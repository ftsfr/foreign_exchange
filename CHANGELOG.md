# Changelog

## December 2026

Data built before December 2026 was wrong and should be rebuilt.

1. **The values were interest-rate levels.** The original code multiplied the spot ratio by the annual rate in percent. AUD averaged 3.4 *per day*. The formula was corrected in the code in June 2026, but the data was not rebuilt until December 2026.

The June 2026 code still had these errors, fixed in December 2026:

2. **Weekends and holidays earned one day of interest**, which lost about 29% of all interest.
3. **The EUR rate stayed at its last quote, -0.487%, from January 2022 to February 2025.** Forwards imply an average of about 3.3% in 2023 and 3.5% in 2024. The 824 rows affected are gone.
4. **The rate was read at the end of the holding period**, not at the start. The effect is at most 0.3 basis points in a day.
5. **All currencies used a 360-day year.** The effect is at most about 0.05 percentage points a year.

| Series | Average `y` in the old file | June 2026 code, % a year | Now, % a year | Rows before | Rows now |
|---|---|---|---|---|---|
| AUD | 3.402 | 3.36 | 4.36 | 6,094 | 6,093 |
| CAD | 1.923 | 1.75 | 2.30 | 5,956 | 5,955 |
| CHF | -0.218 | 0.71 | 0.59 | 4,029 | 4,028 |
| EUR | 1.143 | 0.49 | 1.39 | 6,789 | 5,965 |
| GBP | 2.253 | 1.03 | 1.62 | 6,313 | 6,312 |
| JPY | 0.071 | -0.62 | -0.60 | 5,991 | 5,990 |
| NZD | 3.725 | 3.57 | 4.65 | 5,868 | 5,867 |
| SEK | 1.247 | -0.75 | -0.42 | 5,369 | 5,368 |
| USD | 1.716 | 1.25 | 1.76 | 6,064 | 6,063 |

The percentages are compound annual total returns over each series' own sample. All columns of this table stop at the end of February 2025, where the old file ended. The EUR sample now ends in January 2022.
