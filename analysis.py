"""
analysis.py — all data loading, statistics, and figures for "529 Plans at 25".

Shared by the Streamlit app (app.py) and the static preview (build_preview.py)
so a chart is defined exactly once. Every figure is returned styled and ready.
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from theme import (style, GREEN, GREEN_DARK, AMBER, AMBER_SOFT, STEEL, MIST,
                   INK, LINE_SOFT, usd_short, num_short)
from classify import classify_type, classify_channel
from statemap import USPS

# Canonical data file: one long table (Year,Period,Date,State,PlanName,Accounts,
# AUM,Note). Everything else is derived here at load time, so refreshing the data
# is a one-file operation with no build step.
DATA = "529_data.csv"

SHOCKS = {2008.9: "Global financial crisis", 2020.2: "COVID-19 crash",
          2022.5: "2022 bear market"}

# Named eras of the record. Descriptive of the industry timeline (not a ranking):
# label, start t, end t, tone. Tone drives a faint background tint only.
ERAS = [
    ("Foundation",    2001.0, 2005.0, "calm"),
    ("Expansion",     2005.0, 2008.0, "grow"),
    ("Financial crisis", 2008.0, 2010.0, "shock"),
    ("Recovery",      2010.0, 2016.0, "grow"),
    ("Acceleration",  2016.0, 2020.0, "grow"),
    ("Pandemic boom", 2020.0, 2022.0, "grow"),
    ("Correction",    2022.0, 2023.0, "shock"),
    ("Normalization", 2023.0, 2026.0, "calm"),
]
ERA_FILL = {"grow": "rgba(58,137,22,0.06)", "shock": "rgba(196,116,27,0.10)",
            "calm": "rgba(112,134,134,0.05)"}
ERA_NOTE = {
    "Foundation": "Tax-free withdrawals arrive; the market takes shape.",
    "Expansion": "Steady pre-crisis growth across savings plans.",
    "Financial crisis": "Markets fall; savings plans drop, prepaid holds.",
    "Recovery": "Assets climb back and past the prior peak.",
    "Acceleration": "The fastest sustained stretch of the record.",
    "Pandemic boom": "Balances surge alongside the market rebound.",
    "Correction": "The 2022 downturn (no data collected this year).",
    "Normalization": "Growth resumes at a steadier pace.",
}


def add_era_bands(fig, labels=True, ytop=1.0):
    for name, t0, t1, tone in ERAS:
        fig.add_vrect(x0=t0, x1=t1, fillcolor=ERA_FILL[tone], line_width=0,
                      layer="below")
        if labels:
            fig.add_annotation(x=(t0 + min(t1, 2026)) / 2, y=ytop, yref="paper",
                               text=name.upper(), showarrow=False, yanchor="bottom",
                               font=dict(family="'IBM Plex Mono', monospace",
                                         size=9, color=STEEL))
    return fig


def load():
    df = pd.read_csv(DATA)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")
    for c in ("Accounts", "AUM"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    # derive structure/channel/balance if not already present
    if "PlanType" not in df.columns:
        df["PlanType"] = df["PlanName"].map(classify_type)
    if "Channel" not in df.columns:
        df["Channel"] = [classify_channel(n, t, int(y)) for n, t, y
                         in zip(df.PlanName, df.PlanType, df.Year.fillna(0))]
    df["AvgBalance"] = np.where(df.Accounts.gt(0), df.AUM / df.Accounts, np.nan)
    df["Quarter"] = df.Year.astype(str) + " " + df.Period.astype(str)
    df["t"] = df.Year.astype(float) + (df.Period.str[1].astype(int) - 1) / 4.0
    return df


def quarters_sorted(df):
    q = df[["Quarter", "t"]].drop_duplicates().sort_values("t")
    return q["Quarter"].tolist(), q["t"].tolist()


# --------------------------------------------------------------------------- #
#  Headline statistics                                                        #
# --------------------------------------------------------------------------- #
def headline_stats(df):
    first = df[df.Quarter == "2001 Q4"]
    last = df[df.Quarter == "2025 Q4"]
    a0, a1 = first.AUM.sum(), last.AUM.sum()
    n0, n1 = first.Accounts.sum(), last.Accounts.sum()
    yrs = 24
    cagr = (a1 / a0) ** (1 / yrs) - 1
    return {
        "aum_last": a1, "aum_first": a0,
        "acct_last": n1, "acct_first": n0,
        "cagr": cagr,
        "mult": a1 / a0,
        "avg_last": a1 / n1,
        "plans_last": last.PlanName.nunique(),
        "states": df[df.State != "PRIVATE"].State.nunique(),
    }


# --------------------------------------------------------------------------- #
#  01 · The arc                                                               #
# --------------------------------------------------------------------------- #
def industry_series(df):
    g = df.groupby(["Quarter", "t"]).agg(AUM=("AUM", "sum"),
                                         Accounts=("Accounts", "sum")).reset_index()
    return g.sort_values("t")


def fig_arc(df):
    g = industry_series(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=g.t, y=g.AUM, name="Assets under management",
        mode="lines", line=dict(color=GREEN, width=3),
        fill="tozeroy", fillcolor="rgba(58,137,22,0.10)",
        hovertemplate="%{customdata}<br>%{text}<extra></extra>",
        customdata=g.Quarter, text=[usd_short(v) for v in g.AUM]))
    # shock markers
    for sx, label in SHOCKS.items():
        near = g.iloc[(g.t - sx).abs().argmin()]
        fig.add_trace(go.Scatter(
            x=[near.t], y=[near.AUM], mode="markers",
            marker=dict(color=AMBER, size=9, line=dict(color="white", width=1.5)),
            hovertemplate=f"{label}<extra></extra>", showlegend=False))
        fig.add_annotation(x=near.t, y=near.AUM, text=label, showarrow=True,
                           arrowhead=0, arrowcolor=STEEL, ax=0, ay=-34,
                           font=dict(family="'IBM Plex Mono', monospace",
                                     size=10.5, color=STEEL))
    fig.update_yaxes(tickprefix="$", tickformat=".2s")
    fig.update_xaxes(dtick=4, tickformat="d")
    fig.update_layout(showlegend=False)
    return style(fig, 460)


def fig_arc_eras(df):
    """The arc, read through the eight named eras of the record."""
    g = industry_series(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=g.t, y=g.AUM, mode="lines", line=dict(color=GREEN_DARK, width=3),
        fill="tozeroy", fillcolor="rgba(58,137,22,0.06)",
        hovertemplate="%{customdata}<br>%{text}<extra></extra>",
        customdata=g.Quarter, text=[usd_short(v) for v in g.AUM]))
    add_era_bands(fig, labels=True, ytop=1.0)
    fig.update_yaxes(tickprefix="$", tickformat=".2s")
    fig.update_xaxes(dtick=4, tickformat="d", range=[2001, 2026])
    fig.update_layout(showlegend=False, margin=dict(l=64, r=24, t=42, b=44))
    return style(fig, 470)


def fig_accounts(df):
    g = industry_series(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=g.t, y=g.Accounts, mode="lines",
        line=dict(color=STEEL, width=2.5),
        hovertemplate="%{customdata}<br>%{text} accounts<extra></extra>",
        customdata=g.Quarter, text=[num_short(v) for v in g.Accounts]))
    fig.update_yaxes(tickformat=".2s")
    fig.update_xaxes(dtick=8, tickformat="d")
    return style(fig, 300)


# --------------------------------------------------------------------------- #
#  02 · The prepaid sunset                                                    #
# --------------------------------------------------------------------------- #
def type_series(df):
    g = (df.groupby(["Quarter", "t", "PlanType"]).AUM.sum()
           .reset_index().pivot(index=["Quarter", "t"], columns="PlanType",
                                values="AUM").reset_index().sort_values("t"))
    for c in ("Prepaid", "Savings"):
        if c not in g: g[c] = 0
    g = g.fillna(0)
    g["total"] = g.Prepaid + g.Savings
    g["prepaid_share"] = g.Prepaid / g.total * 100
    return g


def fig_prepaid_share(df):
    g = type_series(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=g.t, y=g.prepaid_share, mode="lines",
        line=dict(color=AMBER, width=3),
        fill="tozeroy", fillcolor="rgba(196,116,27,0.12)",
        hovertemplate="%{customdata}<br>Prepaid = %{y:.1f}% of assets<extra></extra>",
        customdata=g.Quarter))
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    fig.update_xaxes(dtick=4, tickformat="d")
    return style(fig, 420)


def fig_prepaid_vs_savings(df):
    g = type_series(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=g.t, y=g.Savings, name="Savings (investment) plans",
        mode="lines", line=dict(color=GREEN, width=3), fill="tozeroy",
        fillcolor="rgba(58,137,22,0.08)",
        customdata=g.Quarter, hovertemplate="%{customdata}<br>Savings %{text}<extra></extra>",
        text=[usd_short(v) for v in g.Savings]))
    fig.add_trace(go.Scatter(x=g.t, y=g.Prepaid, name="Prepaid (guaranteed-tuition) plans",
        mode="lines", line=dict(color=AMBER, width=3), fill="tozeroy",
        fillcolor="rgba(196,116,27,0.10)",
        customdata=g.Quarter, hovertemplate="%{customdata}<br>Prepaid %{text}<extra></extra>",
        text=[usd_short(v) for v in g.Prepaid]))
    fig.update_yaxes(tickprefix="$", tickformat=".2s")
    fig.update_xaxes(dtick=4, tickformat="d")
    return style(fig, 440)


def prepaid_stats(df):
    g = type_series(df)
    f = g[g.Quarter == "2001 Q4"].iloc[0]
    l = g[g.Quarter == "2025 Q4"].iloc[0]
    return {"share0": f.prepaid_share, "share1": l.prepaid_share,
            "prepaid0": f.Prepaid, "prepaid1": l.Prepaid,
            "savings0": f.Savings, "savings1": l.Savings}


# --------------------------------------------------------------------------- #
#  03 · What a single number hides  (participation vs balance)                #
# --------------------------------------------------------------------------- #
def state_latest(df, quarter="2025 Q4"):
    d = df[(df.Quarter == quarter) & (df.State != "PRIVATE")]
    g = d.groupby("State").agg(AUM=("AUM", "sum"),
                               Accounts=("Accounts", "sum")).reset_index()
    g["Avg"] = g.AUM / g.Accounts
    g["code"] = g.State.map(USPS)
    return g


def fig_participation_scatter(df):
    g = state_latest(df)
    med_a = g.Accounts.median()
    med_b = g.Avg.median()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=g.Accounts, y=g.Avg, mode="markers+text",
        text=g.code, textposition="top center",
        textfont=dict(family="'IBM Plex Mono', monospace", size=10, color=STEEL),
        marker=dict(size=(g.AUM / g.AUM.max() * 46 + 8), color=GREEN,
                    opacity=0.55, line=dict(color=GREEN_DARK, width=1)),
        customdata=np.stack([g.State, [usd_short(v) for v in g.AUM]], axis=-1),
        hovertemplate="<b>%{customdata[0]}</b><br>%{x:,.0f} accounts<br>"
                      "avg %{y:$,.0f}<br>total %{customdata[1]}<extra></extra>"))
    fig.add_hline(y=med_b, line=dict(color=LINE_SOFT, width=1, dash="dot"))
    fig.add_vline(x=med_a, line=dict(color=LINE_SOFT, width=1, dash="dot"))
    fig.update_xaxes(title="Open accounts  (log)", type="log", tickformat=".0s")
    fig.update_yaxes(title="Average account balance", tickprefix="$", tickformat=",.0f")
    fig.update_layout(margin=dict(l=70, r=30, t=30, b=56))
    return style(fig, 520)


def fig_balance_map(df):
    g = state_latest(df)
    fig = go.Figure(go.Choropleth(
        locations=g.code, z=g.Avg, locationmode="USA-states",
        colorscale=[[0, "#EAF1E4"], [0.5, MIST], [1, GREEN_DARK]],
        marker_line_color="white", marker_line_width=0.6,
        colorbar=dict(title=dict(text="Avg balance",
                      font=dict(family="'IBM Plex Mono', monospace", size=11,
                                color=STEEL)),
                      tickprefix="$", tickformat=".2s", thickness=12, len=0.7,
                      tickfont=dict(family="'IBM Plex Mono', monospace", size=10)),
        customdata=g.State,
        hovertemplate="<b>%{customdata}</b><br>avg %{z:$,.0f}<extra></extra>"))
    fig.update_geos(scope="usa", bgcolor="rgba(0,0,0,0)",
                    lakecolor="rgba(0,0,0,0)", landcolor="#F2F4EE")
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), geo=dict(bgcolor="rgba(0,0,0,0)"))
    return style(fig, 460)


def balance_stats(df):
    g = state_latest(df)
    hi = g.loc[g.Avg.idxmax()]; lo = g.loc[g.Avg.idxmin()]
    big = g.loc[g.Accounts.idxmax()]
    return {"hi_state": hi.State, "hi": hi.Avg, "lo_state": lo.State, "lo": lo.Avg,
            "spread": hi.Avg / lo.Avg, "big_state": big.State, "big_n": big.Accounts,
            "median": g.Avg.median()}


# --------------------------------------------------------------------------- #
#  04 · Through the storms  (2008 resilience, indexed)                        #
# --------------------------------------------------------------------------- #
def fig_crisis_index(df):
    g = type_series(df)
    win = g[(g.t >= 2007.7) & (g.t <= 2010.0)].copy()
    base = win.iloc[0]
    win["p_idx"] = win.Prepaid / base.Prepaid * 100
    win["s_idx"] = win.Savings / base.Savings * 100
    fig = go.Figure()
    fig.add_hline(y=100, line=dict(color=LINE_SOFT, width=1))
    fig.add_trace(go.Scatter(x=win.t, y=win.s_idx, name="Savings plans",
        mode="lines+markers", line=dict(color=GREEN, width=3),
        marker=dict(size=6), customdata=win.Quarter,
        hovertemplate="%{customdata}<br>Savings at %{y:.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=win.t, y=win.p_idx, name="Prepaid plans",
        mode="lines+markers", line=dict(color=AMBER, width=3),
        marker=dict(size=6), customdata=win.Quarter,
        hovertemplate="%{customdata}<br>Prepaid at %{y:.0f}<extra></extra>"))
    fig.update_yaxes(title="Assets, indexed (2007 Q4 = 100)")
    fig.update_xaxes(dtick=0.5, tickformat=".0f")
    return style(fig, 440)


def crisis_stats(df):
    g = type_series(df)
    base = g[g.Quarter == "2007 Q4"].iloc[0]
    trough = g[(g.t >= 2008.0) & (g.t <= 2009.0)]
    s_tr = trough.loc[trough.Savings.idxmin()]
    return {"savings_drop": (1 - s_tr.Savings / base.Savings) * 100,
            "prepaid_drop": (1 - g[(g.t >= 2008) & (g.t <= 2009)].Prepaid.min()
                             / base.Prepaid) * 100,
            "trough_q": s_tr.Quarter}


# --------------------------------------------------------------------------- #
#  05 · The shape of the industry  (concentration)                            #
# --------------------------------------------------------------------------- #
def _gini(x):
    x = np.sort(np.array(x, float)); n = len(x)
    if n == 0 or x.sum() == 0: return np.nan
    return (2 * np.sum((np.arange(1, n + 1)) * x) / (n * x.sum())) - (n + 1) / n


def concentration_series(df):
    d = df[df.State != "PRIVATE"]
    rows = []
    for (q, t), grp in d.groupby(["Quarter", "t"]):
        st = grp.groupby("State").AUM.sum().sort_values(ascending=False)
        tot = st.sum()
        if tot <= 0: continue
        rows.append({"Quarter": q, "t": t,
                     "gini": _gini(st.values),
                     "top5": st.head(5).sum() / tot * 100,
                     "top10": st.head(10).sum() / tot * 100})
    return pd.DataFrame(rows).sort_values("t")


def fig_concentration(df):
    c = concentration_series(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=c.t, y=c.top5, name="Top 5 states",
        mode="lines", line=dict(color=GREEN_DARK, width=3), customdata=c.Quarter,
        hovertemplate="%{customdata}<br>Top 5 = %{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=c.t, y=c.top10, name="Top 10 states",
        mode="lines", line=dict(color=GREEN, width=2.5, dash="dot"),
        customdata=c.Quarter,
        hovertemplate="%{customdata}<br>Top 10 = %{y:.1f}%<extra></extra>"))
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_xaxes(dtick=4, tickformat="d")
    return style(fig, 420)


def fig_gini(df):
    c = concentration_series(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=c.t, y=c.gini, mode="lines",
        line=dict(color=STEEL, width=3), customdata=c.Quarter,
        hovertemplate="%{customdata}<br>Gini = %{y:.3f}<extra></extra>"))
    fig.update_yaxes(title="Gini coefficient (assets across states)")
    fig.update_xaxes(dtick=8, tickformat="d")
    return style(fig, 300)


def concentration_stats(df):
    c = concentration_series(df)
    f = c.iloc[0]; l = c.iloc[-1]
    return {"top5_0": f.top5, "top5_1": l.top5,
            "gini_0": f.gini, "gini_1": l.gini}


# --------------------------------------------------------------------------- #
#  06 · State explorer                                                        #
# --------------------------------------------------------------------------- #
def state_options(df):
    return sorted(df[df.State != "PRIVATE"].State.unique())


def fig_state_aum(df, state):
    d = df[df.State == state].groupby(["Quarter", "t"]).AUM.sum().reset_index().sort_values("t")
    nat = industry_series(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d.t, y=d.AUM, mode="lines",
        line=dict(color=GREEN, width=3), fill="tozeroy",
        fillcolor="rgba(58,137,22,0.10)", customdata=d.Quarter,
        text=[usd_short(v) for v in d.AUM],
        hovertemplate="%{customdata}<br>%{text}<extra></extra>"))
    fig.update_yaxes(tickprefix="$", tickformat=".2s")
    fig.update_xaxes(dtick=4, tickformat="d")
    return style(fig, 380)


def fig_state_mix(df, state):
    d = df[(df.State == state)]
    latest = d[d.Quarter == d.sort_values("t").Quarter.iloc[-1]]
    g = latest.groupby("PlanType").AUM.sum()
    fig = go.Figure(go.Bar(
        x=g.values, y=g.index, orientation="h",
        marker=dict(color=[GREEN if i == "Savings" else AMBER for i in g.index]),
        text=[usd_short(v) for v in g.values], textposition="outside",
        textfont=dict(family="'IBM Plex Mono', monospace", size=12)))
    fig.update_xaxes(tickprefix="$", tickformat=".2s", showticklabels=False)
    fig.update_layout(margin=dict(l=90, r=40, t=10, b=10))
    return style(fig, 200)


def state_card(df, state):
    d = df[df.State == state]
    last_q = d.sort_values("t").Quarter.iloc[-1]
    l = d[d.Quarter == last_q]
    first_q = d.sort_values("t").Quarter.iloc[0]
    f = d[d.Quarter == first_q]
    aum = l.AUM.sum(); acct = l.Accounts.sum()
    return {"aum": aum, "acct": acct, "avg": aum / acct if acct else None,
            "plans": l.PlanName.nunique(), "since": first_q,
            "mult": aum / f.AUM.sum() if f.AUM.sum() else None}
