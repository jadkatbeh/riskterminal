# Portfolio Risk Terminal

A Streamlit app for comparing historical and Gaussian Value at Risk (VaR). You can change portfolio weights, backtest both models, and see how the portfolio performed during past market declines.

## Sample results

I used equal weights for IBM, AAPL, MSFT and ADBE. Each forecast used the previous 60 months of returns. At 95% confidence, I expected losses to exceed VaR in about 16 of the 323 months tested.

| Model | Months above VaR | Breach rate |
| --- | ---: | ---: |
| Historical | 25 | 7.74% |
| Gaussian | 26 | 8.05% |

![Monthly losses and 95% VaR forecasts](dashboard.png)

Red dots mark losses above historical VaR. Both models underestimated how often large losses occurred in this sample. Only one month separated their breach counts.

## Setup

Use Python 3.12. From the project folder, run

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Run the tests with `python -m unittest -v`.

## Data

The default portfolio uses monthly prices from Matplotlib's `Stocks.csv` sample, January 1990 through December 2021. These four stocks were chosen after the fact, so the results are subject to selection bias.

For daily prices, select Yahoo Finance and enter up to ten tickers. The app requests adjusted prices from 2007 onward and keeps dates shared by all holdings. Use assets with the same currency and trading calendar.

## Methods

**Backtest.** Each forecast uses the prior 60 months or 252 trading sessions. Historical VaR uses the sample loss percentile. Gaussian VaR uses the mean loss plus the corresponding normal quantile times the sample standard deviation. The CSV includes each forecast and the loss that followed.

**Expected shortfall.** The app averages losses at or above historical VaR. At 99% confidence, a 60-month window leaves just one observation in that average.

**Stress tests.** The app compounds returns over September 2008 through February 2009, February through March 2020 and the first half of 2022 when the data cover those periods. It rebalances every period and excludes fees and taxes. The sample portfolio lost 43.20% and 14.09% in the first two periods.

**Monte Carlo.** The simulation generates 10,000 one-year paths from independent normally distributed log returns fitted to the full sample. The chart shows the 5th, 50th and 95th percentiles at each step. The simulation uses a fixed seed of 42 and runs separately from the backtest.
