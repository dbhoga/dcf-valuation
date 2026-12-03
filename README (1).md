# DCF Valuation Tool

A Python tool that values any public company with a discounted cash flow (DCF) model. It pulls live financials from Yahoo Finance, builds a 5-year free cash flow projection, calculates WACC from scratch, and compares the implied share price with the current market price.

![DCF output](AAPL_dcf.png)

## Results

<!-- Fill in after running -->
| Company | Implied price | Market price | Upside | Verdict |
|---|---|---|---|---|
| Apple (AAPL) | $X | $X | X% | X |
| Microsoft (MSFT) | $X | $X | X% | X |
| Ford (F) | $X | $X | X% | X |

## How it works

1. **Free cash flow.** Pulls up to 4 years of historical FCF (operating cash flow minus capex).
2. **Growth.** Starts at the company's historical revenue CAGR (capped at 15%) and fades linearly to a 2.5% terminal rate over 5 years.
3. **WACC.**
   - Cost of equity uses CAPM: live 10-year Treasury yield + beta × 5.5% equity risk premium.
   - Cost of debt is interest expense divided by total debt, adjusted for the company's effective tax rate.
   - The two are weighted by market value of equity and debt.
4. **Terminal value.** Gordon Growth Model applied to year-5 FCF.
5. **Equity value.** Enterprise value minus debt plus cash, divided by shares outstanding.
6. **Sensitivity table.** Implied share price across ±1% WACC and 1.5–3.5% terminal growth.

## Run it

```bash
pip install -r requirements.txt
python dcf.py AAPL
python dcf.py MSFT NVDA F
```

Assumptions like the equity risk premium, terminal growth, and projection years are constants at the top of `dcf.py` and are easy to change.

## Limitations

- Terminal value usually makes up 60–80% of the valuation, so small changes to WACC or terminal growth move the result a lot. That's why the sensitivity table is there.
- Mechanical growth assumptions undervalue high-growth companies whose prices reflect expected future growth beyond their historical revenue.
- Doesn't work well for banks or companies with negative free cash flow, which need different valuation methods.

## Tools

Python, pandas, NumPy, matplotlib, yfinance
