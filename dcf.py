import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import yfinance as yf

YEARS = 5
TERMINAL_GROWTH = 0.025
EQUITY_RISK_PREMIUM = 0.055
DEFAULT_RISK_FREE = 0.043
GROWTH_CAP = (0.0, 0.15)


def row(df, *names):
    for n in names:
        if n in df.index:
            return df.loc[n].dropna().sort_index()
    return pd.Series(dtype=float)


def risk_free_rate():
    try:
        return yf.Ticker("^TNX").history(period="5d")["Close"].iloc[-1] / 100
    except Exception:
        return DEFAULT_RISK_FREE


def load(ticker):
    t = yf.Ticker(ticker)
    info, cf, inc = t.info, t.cashflow, t.income_stmt
    fcf = row(cf, "Free Cash Flow")
    if fcf.empty:
        fcf = row(cf, "Operating Cash Flow") + row(cf, "Capital Expenditure")
    pretax, tax = row(inc, "Pretax Income"), row(inc, "Tax Provision")
    return {
        "name": info.get("shortName", ticker),
        "price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "shares": info["sharesOutstanding"],
        "beta": info.get("beta") or 1.0,
        "market_cap": info["marketCap"],
        "debt": info.get("totalDebt") or 0,
        "cash": info.get("totalCash") or 0,
        "fcf": fcf,
        "revenue": row(inc, "Total Revenue"),
        "interest": row(inc, "Interest Expense").abs(),
        "tax_rate": float(np.clip(tax.iloc[-1] / pretax.iloc[-1], 0, 0.35)) if len(pretax) and pretax.iloc[-1] > 0 else 0.21,
        "rf": risk_free_rate(),
    }


def wacc(d):
    cost_equity = d["rf"] + d["beta"] * EQUITY_RISK_PREMIUM
    cost_debt = d["interest"].iloc[-1] / d["debt"] if d["debt"] and len(d["interest"]) else d["rf"] + 0.015
    cost_debt = min(max(cost_debt, d["rf"]), 0.12)
    total = d["market_cap"] + d["debt"]
    return d["market_cap"] / total * cost_equity + d["debt"] / total * cost_debt * (1 - d["tax_rate"]), cost_equity, cost_debt


def growth_rate(revenue):
    years = len(revenue) - 1
    cagr = (revenue.iloc[-1] / revenue.iloc[0]) ** (1 / years) - 1 if years > 0 and revenue.iloc[0] > 0 else 0.05
    return float(np.clip(cagr, *GROWTH_CAP))


def project(base_fcf, g0, gt=TERMINAL_GROWTH):
    rates = np.linspace(g0, gt, YEARS + 1)[1:]
    return base_fcf * np.cumprod(1 + rates), rates


def value(d, r, gt, g0):
    fcfs, _ = project(d["base_fcf"], g0, gt)
    disc = (1 + r) ** np.arange(1, YEARS + 1)
    pv_fcf = (fcfs / disc).sum()
    tv = fcfs[-1] * (1 + gt) / (r - gt)
    pv_tv = tv / disc[-1]
    ev = pv_fcf + pv_tv
    equity = ev - d["debt"] + d["cash"]
    return {"pv_fcf": pv_fcf, "pv_tv": pv_tv, "ev": ev, "equity": equity, "per_share": equity / d["shares"]}


def sensitivity(d, r, g0):
    waccs = r + np.array([-0.01, -0.005, 0, 0.005, 0.01])
    growths = np.array([0.015, 0.02, 0.025, 0.03, 0.035])
    grid = [[value(d, w, g, g0)["per_share"] for g in growths] for w in waccs]
    return pd.DataFrame(grid, index=[f"{w:.1%}" for w in waccs], columns=[f"{g:.1%}" for g in growths])


def plot(ticker, d, fcfs, sens, path):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1, 1.1]})
    hist = d["fcf"] / 1e9
    a1.bar([str(i.year) for i in hist.index], hist.values, color="#b8bcc4", label="Historical")
    last = hist.index[-1].year
    a1.bar([f"{last + i}E" for i in range(1, YEARS + 1)], fcfs / 1e9, color="#2a6fdb", label="Projected")
    a1.set_title("Free cash flow ($B)", loc="left", fontweight="bold")
    a1.set_ylim(0, max(hist.max(), (fcfs / 1e9).max()) * 1.2)
    a1.legend(frameon=False, loc="upper left", ncol=2)
    a1.spines[["top", "right"]].set_visible(False)
    a1.tick_params(axis="x", rotation=45)

    vals = sens.values
    upside = vals / d["price"] - 1
    a2.imshow(upside, cmap="RdYlGn", vmin=-0.6, vmax=0.6, alpha=0.55, aspect="auto")
    a2.set_xticks(range(len(sens.columns)), sens.columns)
    a2.set_yticks(range(len(sens.index)), sens.index)
    a2.set_xlabel("Terminal growth rate")
    a2.set_ylabel("WACC")
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            a2.text(j, i, f"${vals[i, j]:,.0f}\n{upside[i, j]:+.0%}", ha="center", va="center", fontsize=10,
                    fontweight="bold" if (i, j) == (2, 2) else "normal")
    a2.set_title(f"Implied share price vs. current ${d['price']:,.2f}", loc="left", fontweight="bold")
    fig.suptitle(f"{d['name']} ({ticker}) — DCF Valuation", x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=150, facecolor="white")
    return path


def run(ticker, d):
    d["base_fcf"] = d["fcf"].iloc[-1]
    g0 = growth_rate(d["revenue"])
    r, ke, kd = wacc(d)
    if r <= TERMINAL_GROWTH + 0.01:
        r = TERMINAL_GROWTH + 0.01
    fcfs, rates = project(d["base_fcf"], g0)
    v = value(d, r, TERMINAL_GROWTH, g0)
    sens = sensitivity(d, r, g0)
    upside = v["per_share"] / d["price"] - 1

    b = lambda x: f"{'-' if x < 0 else ''}${abs(x) / 1e9:,.1f}B"
    print(f"\n{d['name']} ({ticker})\n")
    print("Assumptions")
    print(f"  Risk-free rate           {d['rf']:.2%}")
    print(f"  Beta                     {d['beta']:.2f}")
    print(f"  Cost of equity           {ke:.2%}")
    print(f"  After-tax cost of debt   {kd * (1 - d['tax_rate']):.2%}")
    print(f"  WACC                     {r:.2%}")
    print(f"  Starting FCF growth      {g0:.1%} (revenue CAGR), fading to {TERMINAL_GROWTH:.1%}\n")
    print("Projected free cash flow")
    for i, (f, g) in enumerate(zip(fcfs, rates), 1):
        print(f"  Year {i}   {b(f):>10}   ({g:.1%} growth)")
    print(f"\nPV of projected FCF    {b(v['pv_fcf'])}")
    print(f"PV of terminal value   {b(v['pv_tv'])}  ({v['pv_tv'] / v['ev']:.0%} of EV)")
    print(f"Enterprise value       {b(v['ev'])}")
    print(f"Plus net cash (debt)   {b(d['cash'] - d['debt'])}")
    print(f"Equity value           {b(v['equity'])}\n")
    print(f"Implied share price    ${v['per_share']:,.2f}")
    print(f"Current share price    ${d['price']:,.2f}")
    print(f"Upside / downside      {upside:+.1%}  →  {'UNDERVALUED' if upside > 0.1 else 'OVERVALUED' if upside < -0.1 else 'FAIRLY VALUED'}\n")
    print("Sensitivity (implied price; rows = WACC, cols = terminal growth)")
    print(sens.map(lambda x: f"${x:,.0f}").to_string(), "\n")
    print(f"Chart saved to {plot(ticker, d, fcfs, sens, f'{ticker}_dcf.png')}")
    return v


if __name__ == "__main__":
    for tk in (sys.argv[1:] or ["AAPL"]):
        tk = tk.upper()
        run(tk, load(tk))
