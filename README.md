[README (1) (1).md](https://github.com/user-attachments/files/35834465/README.1.1.md)
# DCF Valuation Tool

A Python tool that values any public company with a discounted cash flow (DCF) model. It pulls live financials from Yahoo Finance, builds a 5-year free cash flow projection, calculates WACC from scratch, and compares the implied share price with the current market price.


## Results

| Company | Implied price | Market price | Upside | WACC | Verdict |
|---|---|---|---|---|---|
| Apple (AAPL) | $122.32 | $346.12 | -64.7% | 10.9% | Overvalued |
| Microsoft (MSFT) | $133.45 | $467.84 | -71.5% | 10.6% | Overvalued |
| Ford (F) | $51.68 | $11.20 | +361.7% | 6.5% | Model breaks down (see below) |

**What the results show:**

- **Apple and Microsoft** come out 65–70% below market price. That doesn't mean the market is wrong. It means investors are pricing in growth well beyond what historical revenue and a 2.5% terminal rate assume. Working backward, the market is implying either much faster long-run growth or a much lower discount rate than CAPM gives.
- **Ford** shows how a mechanical DCF can fail. Most of Ford's ~$140B of debt belongs to Ford Credit, its auto-lending arm. That cheap financing debt pulls WACC down to 6.5% even though Ford's cost of equity is 15.6%. Lending businesses should be valued separately, so this result isn't a real buy signal.
- Terminal value makes up 68–83% of enterprise value in all three, which is why the sensitivity table matters more than any single number.

## Charts

<img width="1950" height="750" alt="AAPL_dcf" src="https://github.com/user-attachments/assets/0eb78af4-3733-450d-8aa1-3a2ede68a929" />
<img width="1950" height="750" alt="F_dcf" src="https://github.com/user-attachments/assets/f91a2abd-c58d-425c-9042-b8b44a7ee34d" />
<img width="1950" height="750" alt="MSFT_dcf" src="https://github.com/user-attachments/assets/9bdc74d1-a56c-4ba3-a206-492fb1a5856e" />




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
