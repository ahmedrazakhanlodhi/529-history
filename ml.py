"""
ml.py — the machine-learning layer for "529 Plans at 25".

Two models, both chosen to fit what this data can honestly support and to stay
within an authoritative-but-neutral publication (segments and trends, never a
league table that steers families):

  1. STATE ARCHETYPES — unsupervised K-Means over a seven-feature behavioral
     fingerprint per state (scale, participation, average balance, growth,
     prepaid mix, recent momentum, 2008 sensitivity). Groups the 50 reporting
     states into four archetypes. k chosen by silhouette; clusters are labelled
     from their own centroids, so the names are descriptive, not ranked.

  2. AUM TREND FORECAST — a log-linear trend fit on the post-2009 era with
     genuine prediction intervals (Student-t), projected to 2030. Illustrative,
     with the uncertainty band shown and widening by construction.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

import analysis as A
from theme import (style, GREEN, GREEN_DARK, AMBER, STEEL, MIST, INK,
                   LINE_SOFT, usd_short)

FEATURES = ["log_aum", "log_acct", "avg", "pshare", "cagr", "recent", "dd08"]

ARCH_ORDER = ["Established & large", "Rising mid-size",
              "Prepaid-anchored", "Smaller & steady"]
ARCH_COLOR = {"Established & large": GREEN_DARK, "Rising mid-size": GREEN,
              "Prepaid-anchored": AMBER, "Smaller & steady": STEEL}
ARCH_BLURB = {
    "Established & large": "Big, market-based savings plans. Large balances, "
        "steady double-digit growth, and full exposure to the market's swings.",
    "Rising mid-size": "The fastest recent growers. Mid-sized today, but adding "
        "assets quickly and barely touched by the 2008 crash they were too young to feel.",
    "Prepaid-anchored": "States where guaranteed-tuition prepaid plans still hold "
        "most of the assets. Slower-growing by design, and largely insulated from markets.",
    "Smaller & steady": "Compact programs. Modest scale and slower recent growth, "
        "several sitting below an earlier peak.",
}


# --------------------------------------------------------------------------- #
#  Feature engineering                                                        #
# --------------------------------------------------------------------------- #
def _val(df, st, q):
    d = df[(df.State == st) & (df.Quarter == q)]
    return d.AUM.sum() if len(d) else np.nan


def state_features(df):
    states = sorted(df[df.State != "PRIVATE"].State.unique())
    rows = []
    for st in states:
        latest = df[(df.State == st) & (df.Quarter == "2025 Q4")]
        aum = latest.AUM.sum()
        if aum <= 0 or latest.empty:
            continue
        acct = latest.Accounts.sum()
        avg = aum / acct if acct else np.nan
        pshare = latest[latest.PlanType == "Prepaid"].AUM.sum() / aum if aum else 0
        a09, a19 = _val(df, st, "2009 Q4"), _val(df, st, "2019 Q4")
        a07, a08 = _val(df, st, "2007 Q4"), _val(df, st, "2008 Q4")
        cagr = (aum / a09) ** (1 / 16) - 1 if a09 and a09 > 0 else np.nan
        recent = aum / a19 if a19 and a19 > 0 else np.nan
        dd08 = 1 - (a08 / a07) if a07 and a07 > 0 and not np.isnan(a08) else np.nan
        rows.append(dict(State=st, aum=aum, acct=acct, avg=avg, pshare=pshare,
                         cagr=cagr, recent=recent, dd08=dd08,
                         code=A.USPS.get(st)))
    F = pd.DataFrame(rows).set_index("State")
    for c in ("cagr", "recent", "dd08", "avg"):
        F[c] = F[c].fillna(F[c].median())
    F["log_aum"] = np.log(F["aum"])
    F["log_acct"] = np.log(F["acct"])
    return F


def _label_clusters(F, km):
    """Map arbitrary cluster ids to descriptive archetypes from centroid traits."""
    F = F.copy()
    F["cl"] = km.labels_
    prof = F.groupby("cl").agg(aum=("aum", "median"), pshare=("pshare", "median"),
                               recent=("recent", "median"))
    names = {}
    # 1) highest prepaid share -> Prepaid-anchored
    pre = prof.pshare.idxmax()
    names[pre] = "Prepaid-anchored"
    rest = prof.drop(index=pre)
    # 2) largest median AUM among the rest -> Established & large
    est = rest.aum.idxmax(); names[est] = "Established & large"
    rest = rest.drop(index=est)
    # 3) highest recent growth -> Rising mid-size ; 4) remaining -> Smaller & steady
    rise = rest.recent.idxmax(); names[rise] = "Rising mid-size"
    for cl in prof.index:
        names.setdefault(cl, "Smaller & steady")
    F["archetype"] = F.cl.map(names)
    return F


def cluster_states(df, k=4):
    F = state_features(df)
    X = StandardScaler().fit_transform(F[FEATURES].values)
    km = KMeans(k, n_init=10, random_state=42).fit(X)
    sil = silhouette_score(X, km.labels_)
    F = _label_clusters(F, km)
    F["color"] = F.archetype.map(ARCH_COLOR)
    return F, {"silhouette": sil, "k": k}


# --------------------------------------------------------------------------- #
#  Cluster figures                                                            #
# --------------------------------------------------------------------------- #
def fig_cluster_scatter(df):
    F, meta = cluster_states(df)
    fig = go.Figure()
    for arch in ARCH_ORDER:
        g = F[F.archetype == arch]
        fig.add_trace(go.Scatter(
            x=g.aum, y=(g.recent - 1) * 100, mode="markers+text",
            name=arch, text=g.code, textposition="top center",
            textfont=dict(family="'IBM Plex Mono', monospace", size=9, color=STEEL),
            marker=dict(size=(np.log(g.acct) - 8) * 4 + 8, color=ARCH_COLOR[arch],
                        opacity=0.75, line=dict(color="white", width=1)),
            customdata=np.stack([g.index, [usd_short(v) for v in g.aum]], axis=-1),
            hovertemplate="<b>%{customdata[0]}</b> · " + arch +
                          "<br>%{customdata[1]} · +%{y:.0f}% over 5yr<extra></extra>"))
    fig.update_xaxes(title="Total assets (log)", type="log", tickprefix="$",
                     tickformat=".2s")
    fig.update_yaxes(title="Growth over the last five years", ticksuffix="%")
    fig.update_layout(margin=dict(l=64, r=24, t=54, b=56))
    return style(fig, 540)


def fig_cluster_map(df):
    F, meta = cluster_states(df)
    fig = go.Figure()
    for arch in ARCH_ORDER:
        g = F[F.archetype == arch]
        fig.add_trace(go.Choropleth(
            locations=g.code, z=[list(ARCH_ORDER).index(arch)] * len(g),
            locationmode="USA-states", name=arch,
            colorscale=[[0, ARCH_COLOR[arch]], [1, ARCH_COLOR[arch]]],
            showscale=False, marker_line_color="white", marker_line_width=0.6,
            customdata=g.index,
            hovertemplate="<b>%{customdata}</b><br>" + arch + "<extra></extra>"))
    fig.update_geos(scope="usa", bgcolor="rgba(0,0,0,0)", landcolor="#F2F4EE",
                    lakecolor="rgba(0,0,0,0)")
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0),
                      geo=dict(bgcolor="rgba(0,0,0,0)"))
    return style(fig, 470)


def cluster_summary(df):
    F, meta = cluster_states(df)
    out = []
    for arch in ARCH_ORDER:
        g = F[F.archetype == arch]
        out.append({"archetype": arch, "n": len(g), "color": ARCH_COLOR[arch],
                    "blurb": ARCH_BLURB[arch],
                    "aum": g.aum.median(), "cagr": g.cagr.median(),
                    "recent": g.recent.median(), "pshare": g.pshare.median(),
                    "members": ", ".join(g.code)})
    return out, meta


# --------------------------------------------------------------------------- #
#  State fingerprint (idea #2) — a neutral per-state profile, not a score      #
# --------------------------------------------------------------------------- #
# Five descriptive dimensions, each scaled to where the state sits in the range
# across all states. No composite index and no ordered leaderboard: this is a
# profile shown on its own dimensions, the same descriptive stance as the
# clustering above.
FP_DIMS = [("Size", "log_aum"), ("Growth", "cagr"), ("Avg. balance", "avg"),
           ("Stability", "stability"), ("Momentum", "recent")]


def fingerprint_frame(df):
    F, _ = cluster_states(df)
    F = F.copy()
    F["stability"] = 1 - F["dd08"]          # higher = milder 2008 drawdown
    out = pd.DataFrame(index=F.index)
    for label, col in FP_DIMS:
        v = F[col].astype(float)
        lo, hi = v.min(), v.max()
        out[label] = 0.5 if hi == lo else (v - lo) / (hi - lo)
    out["archetype"] = F["archetype"]
    out["color"] = F["color"]
    out["code"] = F["code"]
    return out


def representative_states(df):
    """One recognizable example per archetype (largest by assets), for display."""
    F, _ = cluster_states(df)
    reps = {}
    for arch in ARCH_ORDER:
        g = F[F.archetype == arch]
        if len(g):
            reps[arch] = g.aum.idxmax()
    return reps


def fig_fingerprint(df, state):
    fp = fingerprint_frame(df)
    if state not in fp.index:
        state = fp.index[0]
    row = fp.loc[state]
    dims = [d[0] for d in FP_DIMS]
    vals = [float(row[d]) for d in dims]
    color = row["color"]
    fig = go.Figure(go.Bar(
        x=vals, y=dims, orientation="h",
        marker=dict(color=color), width=0.6,
        hovertemplate="%{y}: %{x:.0%} of the range<extra></extra>"))
    # faint track to 1.0 so each bar reads as position-in-range
    fig.add_trace(go.Bar(x=[1 - v for v in vals], y=dims, orientation="h",
                         marker=dict(color="rgba(0,0,0,0.04)"), width=0.6,
                         hoverinfo="skip", showlegend=False))
    fig.update_layout(barmode="stack", showlegend=False,
                      margin=dict(l=96, r=20, t=10, b=20))
    fig.update_xaxes(range=[0, 1], showticklabels=False, showgrid=False)
    fig.update_yaxes(autorange="reversed",
                     tickfont=dict(family="'IBM Plex Mono', monospace",
                                   size=12, color=INK))
    return style(fig, 230)


# --------------------------------------------------------------------------- #
#  Forecast                                                                   #
# --------------------------------------------------------------------------- #
def forecast_aum(df, to_year=2030, pi=0.80, train_from=2010.0):
    g = A.industry_series(df)
    m = g[g.t >= train_from]
    x = m.t.values; y = np.log(m.AUM.values)
    n = len(x); xbar = x.mean()
    b1, b0 = np.polyfit(x, y, 1)
    resid = y - (b0 + b1 * x)
    dof = n - 2
    s = np.sqrt((resid ** 2).sum() / dof)
    Sxx = ((x - xbar) ** 2).sum()
    r2 = 1 - (resid ** 2).sum() / ((y - y.mean()) ** 2).sum()
    tcrit = stats.t.ppf(0.5 + pi / 2, dof)
    fut = np.arange(2026.0, to_year + 0.01, 0.25)
    fut = np.concatenate([[x[-1]], fut])  # start band at last actual
    yf = b0 + b1 * fut
    se = s * np.sqrt(1 + 1 / n + (fut - xbar) ** 2 / Sxx)
    return {
        "hist_t": g.t.values, "hist_aum": g.AUM.values,
        "f_t": fut, "f_p": np.exp(yf),
        "f_lo": np.exp(yf - tcrit * se), "f_hi": np.exp(yf + tcrit * se),
        "growth": np.exp(b1) - 1, "r2": r2, "pi": pi,
        "p2030": np.exp(b0 + b1 * (to_year + 0.75)),
        "lo2030": np.exp(b0 + b1 * (to_year + 0.75)
                         - tcrit * s * np.sqrt(1 + 1 / n + (to_year + 0.75 - xbar) ** 2 / Sxx)),
        "hi2030": np.exp(b0 + b1 * (to_year + 0.75)
                         + tcrit * s * np.sqrt(1 + 1 / n + (to_year + 0.75 - xbar) ** 2 / Sxx)),
    }


def fig_forecast(df):
    f = forecast_aum(df)
    fig = go.Figure()
    # PI band
    fig.add_trace(go.Scatter(x=np.concatenate([f["f_t"], f["f_t"][::-1]]),
        y=np.concatenate([f["f_hi"], f["f_lo"][::-1]]),
        fill="toself", fillcolor="rgba(58,137,22,0.12)",
        line=dict(width=0), hoverinfo="skip", showlegend=False))
    # history
    fig.add_trace(go.Scatter(x=f["hist_t"], y=f["hist_aum"], mode="lines",
        line=dict(color=GREEN, width=3), name="Reported",
        hovertemplate="%{x:.0f}<br>%{y:$.3s}<extra></extra>"))
    # forecast
    fig.add_trace(go.Scatter(x=f["f_t"], y=f["f_p"], mode="lines",
        line=dict(color=GREEN_DARK, width=2.5, dash="dash"), name="Trend projection",
        hovertemplate="%{x:.0f}<br>%{y:$.3s} projected<extra></extra>"))
    fig.add_vline(x=2025.75, line=dict(color=LINE_SOFT, width=1, dash="dot"))
    fig.update_yaxes(tickprefix="$", tickformat=".2s")
    fig.update_xaxes(dtick=4, tickformat="d")
    return style(fig, 460)


# --------------------------------------------------------------------------- #
#  Forecast scenarios (idea #9) — three paths, not one line                    #
# --------------------------------------------------------------------------- #
# The three paths are the expected trend and the edges of its 80% prediction
# interval, which widen with the horizon. Basing the spread on the prediction
# interval (which includes real quarter-to-quarter scatter) rather than the very
# tight slope confidence interval gives an honest, visibly different range of
# outcomes instead of three lines that falsely appear near-certain.
def forecast_scenarios(df, to_year=2030):
    f = forecast_aum(df, to_year=to_year)
    return {
        "hist_t": f["hist_t"], "hist_aum": f["hist_aum"], "f_t": f["f_t"],
        "expected": f["f_p"], "low": f["f_lo"], "high": f["f_hi"],
        "p_exp": f["p2030"], "p_lo": f["lo2030"], "p_hi": f["hi2030"],
        "g_exp": f["growth"], "r2": f["r2"], "pi": f["pi"], "to_year": to_year,
    }


def fig_forecast_scenarios(df):
    f = forecast_scenarios(df)
    fig = go.Figure()
    # band between conservative and optimistic
    fig.add_trace(go.Scatter(x=np.concatenate([f["f_t"], f["f_t"][::-1]]),
        y=np.concatenate([f["high"], f["low"][::-1]]),
        fill="toself", fillcolor="rgba(58,137,22,0.10)", line=dict(width=0),
        hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=f["hist_t"], y=f["hist_aum"], mode="lines",
        line=dict(color=GREEN, width=3), name="Reported",
        hovertemplate="%{x:.0f}<br>%{y:$.3s}<extra></extra>"))
    for key, nm, col, dash in [
        ("high", "Optimistic", GREEN, "dot"),
        ("expected", "Expected", GREEN_DARK, "dash"),
        ("low", "Conservative", STEEL, "dot")]:
        fig.add_trace(go.Scatter(x=f["f_t"], y=f[key], mode="lines", name=nm,
            line=dict(color=col, width=2.5, dash=dash),
            hovertemplate=nm + " %{x:.0f}<br>%{y:$.3s}<extra></extra>"))
    fig.add_vline(x=2025.75, line=dict(color=LINE_SOFT, width=1, dash="dot"))
    fig.update_yaxes(tickprefix="$", tickformat=".2s")
    fig.update_xaxes(dtick=4, tickformat="d")
    return style(fig, 470)
