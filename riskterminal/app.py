import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from risk import sample, portfolio, forecasts, simulate, stress

st.set_page_config(
    page_title="Risk Terminal", layout="wide", initial_sidebar_state="expanded"
)


@st.cache_data(ttl=3600)
def market(names):
    import yfinance as yf

    px = yf.download(
        list(names),
        start="2007-01-01",
        auto_adjust=True,
        multi_level_index=True,
        progress=False,
    )["Close"]
    return px.loc[:, list(names)].dropna()


st.sidebar.header("Portfolio")
offline = (
    st.sidebar.radio("Price history", ["Monthly sample", "Yahoo Finance (daily)"])
    == "Monthly sample"
)
if offline:
    px = sample()
else:
    names = tuple(
        dict.fromkeys(
            st.sidebar.text_input("Symbols", "SPY TLT GLD")
            .upper()
            .replace(",", " ")
            .split()
        )
    )
    try:
        if not 1 <= len(names) <= 10:
            raise ValueError()
        px = market(names)
        if px.empty:
            raise ValueError()
    except Exception:
        st.error(
            "No common prices. Check connectivity and enter 1–10 valid tickers or select the sample."
        )
        st.stop()
capital = st.sidebar.number_input(
    "Portfolio value (USD)", 1000, 1000000000, 1000000, 10000
)
conf = st.sidebar.select_slider("Confidence (%)", [90, 95, 97.5, 99], value=95) / 100
unit, annual, window = ("month", 12, 60) if offline else ("session", 252, 252)
weights = np.ones(len(px.columns)) / len(px.columns)
if st.sidebar.checkbox("Custom weights"):
    weights = (
        np.array([st.sidebar.number_input(f"{s} (%)", 0.0, 100.0, 0.0) for s in px])
        / 100
    )
try:
    r = portfolio(px, weights)
    b, latest = forecasts(r, window, conf)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

st.title("Portfolio Risk Terminal")
st.caption(
    "   •   ".join(f"{s} {w:.1%}" for s, w in zip(px, weights))
    + f"   |   {px.index[0]:%b %Y} to {px.index[-1]:%b %Y}   |   {window}-{unit} lookback"
)
models = ["Historical", "Gaussian"]
hits = b[models].lt(b.Loss, axis=0)
for col, name in zip(st.columns(4), [*models, "Historical ES", "Expected breach rate"]):
    if name in models:
        col.metric(name + " breaches", f"{hits[name].mean():.2%}")
        col.caption(f"{hits[name].sum()} of {len(b)} observations")
    elif name in latest:
        col.metric(name, f"${capital*latest[name]:,.0f}")
        col.caption(f"{conf:.1%} expected shortfall, next {unit}")
    else:
        col.metric(name, f"{1-conf:.2%}")
        col.caption(f"{len(b)*(1-conf):.1f} expected")
check, history, future = st.tabs(
    ["VaR backtest", "Performance & stress", "Monte Carlo"]
)
with check:
    st.subheader(f"Portfolio losses and {conf:.1%} VaR")
    fig, ax = plt.subplots(figsize=(12, 3.6), layout="constrained")
    fig.patch.set_facecolor("#101c2c")
    ax.set_facecolor("#101c2c")
    ax.fill_between(
        b.index, 0, b.Loss, color="#466383", alpha=0.75, label="Loss (+) / gain (−)"
    )
    for name, color in zip(models, ["#54e6c1", "#ffc76b"]):
        ax.plot(b.index, b[name], color=color, lw=1.45, label=name)
    out = b[hits.Historical]
    ax.scatter(
        out.index, out.Loss, s=18, color="#ff7889", label="Historical breach", zorder=4
    )
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.tick_params(colors="#c8d5e8")
    ax.grid(axis="y", alpha=0.12)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.legend(ncol=4, frameon=False, labelcolor="white", loc="upper center")
    ax.margins(y=0.22, x=0.01)
    st.pyplot(fig)
    plt.close(fig)
    st.write(
        f"VaR for the next {unit} is USD {capital*latest.Historical:,.0f} under the historical model and USD {capital*latest.Gaussian:,.0f} under the Gaussian model."
    )
    st.caption(
        "Each forecast uses only prior observations. A breach means the realized loss exceeded the forecast. ES averages losses at or above historical VaR."
    )
    st.download_button("Export forecasts (CSV)", b.to_csv(), "backtest.csv")
with history:
    wealth = (1 + r).cumprod()
    drawdown = wealth / wealth.cummax().clip(lower=1) - 1
    a, c, d, e = st.columns(4)
    a.metric("CAGR", f"{wealth.iloc[-1]**(annual/len(r))-1:.2%}")
    c.metric("Annual volatility", f"{r.std()*np.sqrt(annual):.2%}")
    d.metric(
        "Sharpe ratio (0% risk-free rate)",
        f"{r.mean()/r.std()*np.sqrt(annual):.2f}" if r.std() else "N/A",
    )
    e.metric("Max drawdown", f"{drawdown.min():.2%}")
    st.line_chart(wealth * capital, y_label="USD")
    st.area_chart(drawdown * 100, y_label="Drawdown (%)")
    st.subheader("Stress tests")
    for name, change in stress(r).items():
        st.write(f"{name}   |   {change:+.2%}   |   USD {change*capital:+,.0f}")
    st.caption("Returns assume rebalancing each period and exclude trading costs.")
with future:
    st.subheader("One-year simulation (10,000 paths)")
    paths = simulate(r, annual) * capital

    bands = pd.DataFrame(
        np.percentile(paths, [5, 50, 95], axis=0).T,
        columns=["P05", "Median", "P95"],
        index=range(1, annual + 1),
    )
    bands.loc[0] = capital
    st.line_chart(bands.sort_index(), x_label=unit.title(), y_label="USD")
    st.write(
        f"{(paths[:,-1]<capital).mean():.1%} of paths ended below the initial investment."
    )
    st.caption(
        "Independent normal log returns fitted to full history. Constant parameters can understate extreme losses."
    )
