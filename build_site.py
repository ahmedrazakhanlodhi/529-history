"""
build_site.py — renders the ambitious public publication to a single index.html.

Same data layer as the Streamlit app (analysis.py, theme.py) so nothing can
drift, but the presentation is bespoke: a self-drawing hero line, count-up
statistics, scroll-triggered reveals, a wall of all 51 state trajectories drawn
as small multiples, and the plan birth/closure record. One self-contained file,
deployable anywhere or embeddable in Streamlit.

    python3 build_site.py   ->   index.html
"""
import analysis as A
import theme as T
import ml as ML
import pandas as pd
import numpy as np

df = A.load()
H = A.headline_stats(df)
P = A.prepaid_stats(df)
B = A.balance_stats(df)
C = A.crisis_stats(df)
CC = A.concentration_stats(df)
CLUSTERS, CLMETA = ML.cluster_summary(df)
FC = ML.forecast_aum(df)
FCS = ML.forecast_scenarios(df)
REPS = ML.representative_states(df)
FP = ML.fingerprint_frame(df)

CFG = dict(include_plotlyjs=False, full_html=False,
           config={"displayModeBar": False, "responsive": True},
           default_width="100%")

def chart(fig):
    return f'<div class="chart reveal">{fig.to_html(**CFG)}</div>'

def eyebrow(num, span, note):
    return (f'<div class="eyebrow reveal"><span class="num">{num}</span>'
            f'<span class="dot"></span><span>{span}</span>'
            f'<span class="dot"></span><span>{note}</span></div>')

def countup(value, fmt):
    """A number that animates from 0 when scrolled into view."""
    return f'<span class="countup" data-to="{value}" data-fmt="{fmt}">0</span>'


# --- per-state small-multiple sparklines ------------------------------------
def state_sparklines():
    d = df[(df.State != "PRIVATE") & df.AUM.notna()]
    piv = (d.groupby(["State", "t"]).AUM.sum().reset_index())
    latest = A.state_latest(df).set_index("State")
    order = latest.sort_values("AUM", ascending=False).index.tolist()
    cards = []
    for st in order:
        s = piv[piv.State == st].sort_values("t")
        if len(s) < 2:
            continue
        ys = s.AUM.values
        xs = s.t.values
        peak = ys.max()
        last = ys[-1]
        stressed = last < peak * 0.97
        col = T.AMBER if stressed else T.GREEN
        # normalize to a 100x32 viewBox
        x0, x1 = xs.min(), xs.max()
        y1 = ys.max()
        def X(x): return (x - x0) / (x1 - x0) * 96 + 2
        def Y(y): return 30 - (y / y1) * 28
        pts = " L ".join(f"{X(x):.1f} {Y(y):.1f}" for x, y in zip(xs, ys))
        d_line = "M " + pts
        d_area = d_line + f" L {X(xs[-1]):.1f} 32 L {X(xs[0]):.1f} 32 Z"
        mult = last / ys[0] if ys[0] else 0
        code = latest.loc[st, "code"]
        cards.append(f"""
        <div class="scard reveal" title="{st}">
          <div class="scard-top"><span class="scode">{code}</span>
            <span class="sval">{T.usd_short(last)}</span></div>
          <svg viewBox="0 0 100 32" preserveAspectRatio="none" class="spark">
            <path d="{d_area}" fill="{col}" fill-opacity="0.12"/>
            <path d="{d_line}" fill="none" stroke="{col}" stroke-width="1.6"
                  vector-effect="non-scaling-stroke" stroke-linejoin="round"/>
            <circle cx="{X(xs[-1]):.1f}" cy="{Y(ys[-1]):.1f}" r="2" fill="{col}"/>
          </svg>
          <div class="smult">{mult:.0f}× since {int(x0)}</div>
        </div>""")
    return "\n".join(cards), len(cards)


wall_html, wall_n = state_sparklines()

# --- plan proliferation + closures ------------------------------------------
d09 = df[(df.Year >= 2009) & (df.State != "PRIVATE")]
plan_count = d09.groupby(["Quarter", "t"]).PlanName.nunique().reset_index().sort_values("t")
import plotly.graph_objects as go
def fig_plan_count():
    fig = go.Figure(go.Scatter(
        x=plan_count.t, y=plan_count.PlanName, mode="lines",
        line=dict(color=T.STEEL, width=3), fill="tozeroy",
        fillcolor="rgba(112,134,134,0.10)", customdata=plan_count.Quarter,
        hovertemplate="%{customdata}<br>%{y} plans reporting<extra></extra>"))
    fig.update_yaxes(rangemode="tozero", title="Distinct plans reporting")
    fig.update_xaxes(dtick=4, tickformat="d")
    return T.style(fig, 360)

pc0 = int(plan_count.PlanName.iloc[0]); pc1 = int(plan_count.PlanName.iloc[-1])
pcmax = int(plan_count.PlanName.max())

# self-drawing hero line ------------------------------------------------------
g = A.industry_series(df)
xs = g.t.values; ys = g.AUM.values
x0, x1 = xs.min(), xs.max(); ymax = ys.max()
def HX(x): return (x - x0) / (x1 - x0) * 900 + 6
def HY(y): return 176 - (y / ymax) * 168
hero_path = "M " + " L ".join(f"{HX(x):.1f} {HY(y):.1f}" for x, y in zip(xs, ys))
hero_area = hero_path + f" L {HX(xs[-1]):.1f} 182 L {HX(xs[0]):.1f} 182 Z"
shock_dots = ""
for sx in A.SHOCKS:
    i = int(np.argmin(np.abs(xs - sx)))
    shock_dots += f'<circle class="shock" cx="{HX(xs[i]):.1f}" cy="{HY(ys[i]):.1f}" r="4.5" fill="{T.AMBER}"/>'

arch_cards = "".join(
    f'''<div class="acard reveal">
      <div class="atag"><span class="adot" style="background:{c['color']}"></span>{c['archetype']}</div>
      <div class="an">{c['n']} states · median {T.usd_short(c['aum'])} · {c['cagr']*100:.0f}% CAGR · {c['pshare']*100:.0f}% prepaid</div>
      <div class="ablurb">{c['blurb']}</div>
      <div class="amem">{c['members']}</div>
    </div>''' for c in CLUSTERS)

# era cards (idea #4)
_ERA_DOT = {"grow": T.GREEN, "shock": T.AMBER, "calm": T.STEEL}
def _era_years(t0, t1):
    a = int(t0); b = int(min(t1, 2026)) - 1
    return f"{a}" if a == b else f"{a}–{b}"
era_cards = "".join(
    f'''<div class="ecard reveal">
      <div class="etag"><span class="edot" style="background:{_ERA_DOT[tone]}"></span>{name}</div>
      <div class="eyears">{_era_years(t0, t1)}</div>
      <div class="enote">{A.ERA_NOTE[name]}</div>
    </div>''' for name, t0, t1, tone in A.ERAS)

# fingerprint charts, one representative state per archetype (idea #2)
fp_cards = "".join(
    f'''<div class="fpcard reveal">
      <div class="fptag"><span class="adot" style="background:{FP.loc[st,'color']}"></span>
        {st} <span class="fparch">{arch}</span></div>
      {chart(ML.fig_fingerprint(df, st))}
    </div>''' for arch, st in REPS.items())


HTML = f"""<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>529 Plans: The Modern Record, 2001–2025 · The 529 Network</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
{T.css()}
<style>
  body {{ margin:0; background:{T.PAPER}; }}
  .chart {{ margin:10px 0 4px; }}
  .wrap-pad {{ padding:104px 0 44px; }}
  .wrap-pad .rule {{ margin-bottom:44px; }}
  .contextnote {{ background:{T.BAND}; border-top:1px solid {T.LINE_SOFT};
    border-bottom:1px solid {T.LINE_SOFT}; }}
  .contextnote .inner {{ display:grid; grid-template-columns:1.1fr 1fr; gap:44px;
    padding:64px 0; }}
  .contextnote .k {{ font-family:'{T.MONO}',monospace; font-size:12px; font-weight:600;
    letter-spacing:.16em; text-transform:uppercase; color:{T.GREEN_DARK}; }}
  .timeline b {{ font-family:'{T.MONO}',monospace; color:{T.INK}; }}
  @media (max-width:760px){{ .contextnote .inner {{ grid-template-columns:1fr; gap:20px; }} }}

  /* scroll reveals */
  .js .reveal {{ opacity:0; transform:translateY(18px);
    transition:opacity .7s cubic-bezier(.2,.7,.2,1), transform .7s cubic-bezier(.2,.7,.2,1); }}
  .js .reveal.in {{ opacity:1; transform:none; }}
  @media (prefers-reduced-motion: reduce) {{
    .reveal {{ opacity:1 !important; transform:none !important; transition:none; }}
    .hero-line, .hero-area, .shock {{ animation:none !important; }}
  }}

  /* hero self-draw */
  .hero-svg {{ width:100%; height:190px; display:block; }}
  .hero-line {{ stroke:{T.GREEN}; stroke-width:2.6; fill:none;
    stroke-linejoin:round; stroke-linecap:round;
    stroke-dasharray:1; stroke-dashoffset:1;
    animation:draw 2.6s cubic-bezier(.4,.5,.2,1) .3s forwards; }}
  .hero-area {{ fill:url(#hg); opacity:0; animation:fadein 1.4s ease 1.9s forwards; }}
  .hero-dot {{ opacity:0; animation:fadein .5s ease 2.7s forwards; }}
  .shock {{ opacity:0; animation:pop .5s ease forwards; }}
  .shock:nth-of-type(1){{ animation-delay:2.0s; }}
  .shock:nth-of-type(2){{ animation-delay:2.3s; }}
  .shock:nth-of-type(3){{ animation-delay:2.6s; }}
  @keyframes draw {{ to {{ stroke-dashoffset:0; }} }}
  @keyframes fadein {{ to {{ opacity:1; }} }}
  @keyframes pop {{ 0%{{opacity:0;transform:scale(0)}} 100%{{opacity:1;transform:scale(1)}} }}

  /* wall of states */
  .wall {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr));
    gap:0; border-top:1px solid {T.LINE_SOFT}; border-left:1px solid {T.LINE_SOFT};
    margin-top:8px; }}
  .scard {{ padding:16px 16px 14px; border-right:1px solid {T.LINE_SOFT};
    border-bottom:1px solid {T.LINE_SOFT}; }}
  .scard-top {{ display:flex; justify-content:space-between; align-items:baseline; }}
  .scode {{ font-family:'{T.MONO}',monospace; font-weight:600; font-size:13px;
    letter-spacing:.08em; color:{T.INK}; }}
  .sval {{ font-family:'{T.MONO}',monospace; font-size:11.5px; color:{T.STEEL}; }}
  .spark {{ width:100%; height:32px; margin:8px 0 6px; }}
  .smult {{ font-family:'{T.MONO}',monospace; font-size:10.5px; color:{T.STEEL};
    letter-spacing:.02em; }}

  /* events */
  .events {{ margin-top:28px; border-top:1px solid {T.LINE_SOFT}; }}
  .event {{ display:grid; grid-template-columns:120px 1fr; gap:20px; padding:20px 0;
    border-bottom:1px solid {T.LINE_SOFT}; align-items:baseline; }}
  .event .when {{ font-family:'{T.MONO}',monospace; font-size:13px; font-weight:600;
    color:{T.AMBER}; letter-spacing:.06em; }}
  .event .what {{ font-size:16px; line-height:1.5; color:#2C3A30; }}
  .event .what b {{ color:{T.INK}; font-weight:600; }}

  .countup {{ font-variant-numeric:tabular-nums; }}
  .progress {{ position:fixed; top:0; left:0; height:3px; background:{T.GREEN};
    width:0; z-index:999; }}

  /* archetype cards */
  .archgrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr));
    gap:0; border-top:1px solid {T.LINE_SOFT}; border-left:1px solid {T.LINE_SOFT};
    margin-top:8px; }}
  .acard {{ padding:24px 22px; border-right:1px solid {T.LINE_SOFT};
    border-bottom:1px solid {T.LINE_SOFT}; }}
  .acard .atag {{ display:flex; align-items:center; gap:9px;
    font-family:'{T.DISPLAY}',serif; font-size:19px; font-weight:600; color:{T.INK}; }}
  .acard .adot {{ width:11px; height:11px; border-radius:50%; flex:none; }}
  .acard .an {{ font-family:'{T.MONO}',monospace; font-size:11px; color:{T.STEEL};
    letter-spacing:.12em; text-transform:uppercase; margin:8px 0 12px; }}
  .acard .ablurb {{ font-size:14.5px; line-height:1.55; color:#3A4A3E; }}
  .acard .amem {{ font-family:'{T.MONO}',monospace; font-size:11.5px; color:{T.STEEL};
    letter-spacing:.04em; margin-top:14px; line-height:1.5; }}
  .fnote {{ font-family:'{T.MONO}',monospace; font-size:12.5px; color:{T.STEEL};
    border-left:2px solid {T.AMBER}; padding-left:16px; margin-top:26px; line-height:1.6;
    max-width:62ch; }}
  /* era cards */
  .eragrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr));
    gap:0; border-top:1px solid {T.LINE_SOFT}; border-left:1px solid {T.LINE_SOFT};
    margin-top:26px; }}
  .ecard {{ padding:18px 18px; border-right:1px solid {T.LINE_SOFT};
    border-bottom:1px solid {T.LINE_SOFT}; }}
  .ecard .etag {{ display:flex; align-items:center; gap:8px;
    font-family:'{T.DISPLAY}',serif; font-size:17px; font-weight:600; color:{T.INK}; }}
  .ecard .edot {{ width:9px; height:9px; border-radius:50%; flex:none; }}
  .ecard .eyears {{ font-family:'{T.MONO}',monospace; font-size:11px; color:{T.STEEL};
    letter-spacing:.1em; margin:6px 0 10px; }}
  .ecard .enote {{ font-size:13.5px; line-height:1.5; color:#3A4A3E; }}
  /* fingerprint cards */
  .fpgrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr));
    gap:24px; margin-top:24px; }}
  .fpcard {{ border:1px solid {T.LINE_SOFT}; padding:18px 18px 8px; }}
  .fpcard .fptag {{ display:flex; align-items:center; gap:8px;
    font-family:'{T.MONO}',monospace; font-weight:600; font-size:14px; color:{T.INK};
    letter-spacing:.04em; }}
  .fpcard .fparch {{ color:{T.STEEL}; font-weight:400; font-size:11.5px;
    text-transform:uppercase; letter-spacing:.12em; margin-left:2px; }}
</style>
</head><body>
<script>document.documentElement.className="js";</script>
<div class="progress" id="prog"></div>
{T.masthead_html()}

<!-- HERO -->
<div class="hero-outer"><div class="wrap">
  <div class="hero-eyebrow">THE&nbsp;529&nbsp;NETWORK &nbsp;·&nbsp; DATA&nbsp;STORY &nbsp;·&nbsp; 2001–2025</div>
  <h1 class="hero-h1">Twenty-four years of the<br>529 record, drawn<br>as one line.</h1>
  <div class="hero-figure">
    <svg class="hero-svg" viewBox="0 0 912 190" preserveAspectRatio="none">
      <defs><linearGradient id="hg" x1="0" x2="0" y1="0" y2="1">
        <stop offset="0" stop-color="{T.GREEN}" stop-opacity="0.30"/>
        <stop offset="1" stop-color="{T.GREEN}" stop-opacity="0"/></linearGradient></defs>
      <path class="hero-area" d="{hero_area}"/>
      <path class="hero-line" pathLength="1" d="{hero_path}"/>
      <circle class="hero-dot" cx="{HX(xs[-1]):.1f}" cy="{HY(ys[-1]):.1f}" r="5.5" fill="{T.GREEN}"/>
      {shock_dots}
    </svg>
    <div class="hero-end">
      <div class="hero-end-v">{T.usd_short(H['aum_last'])}</div>
      <div class="hero-end-k">held in state 529 plans<br>at the close of 2025</div>
    </div>
  </div>
  <div class="hero-scroll">SCROLL&nbsp;&nbsp;↓</div>
</div></div>

<!-- HISTORICAL CONTEXT -->
<div class="contextnote"><div class="wrap"><div class="inner">
  <div>
    <div class="k reveal">Where the record begins</div>
    <p class="body-copy reveal" style="margin-top:14px;">These plans are older than
    this story. State prepaid-tuition programs date to <strong>1986</strong>, and
    Section&nbsp;529 entered the tax code in <strong>1996</strong>; by 2000 some
    thirty states had launched a plan. What changed in <strong>2001</strong> was the
    law: the Economic Growth and Tax Relief Reconciliation Act made qualified
    withdrawals federally tax-free, and 529 plans entered the era of growth this
    record captures. The continuous quarterly data begins here, at the end of 2001,
    and runs to the close of 2025.</p>
  </div>
  <div class="timeline reveal">
    <p class="body-copy" style="margin:0;">
    <b>1986</b> &nbsp;First state prepaid-tuition program (Michigan).<br>
    <b>1996</b> &nbsp;Section 529 added to the Internal Revenue Code.<br>
    <b>2001</b> &nbsp;Withdrawals made federally tax-free. The record opens.<br>
    <b>2009</b> &nbsp;Reporting moves from state level to plan level.<br>
    <b>2025</b> &nbsp;The record stands at more than $600 billion.</p>
  </div>
</div></div></div>

<!-- 01 THE ARC -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("01","2001–2025 · 64 quarters","The arc")}
  <h2 class="reveal">An industry that multiplied forty-fold in a single generation.</h2>
  <p class="lede reveal">When the modern record opens at the end of 2001, families held
  about $13.6&nbsp;billion in state-sponsored 529 plans. Twenty-four years later that
  figure has grown past $600&nbsp;billion — a compound rate near 17% a year, sustained
  across two recessions, a pandemic, and a bear market.</p>
  {chart(A.fig_arc(df))}
  <p class="caption reveal">Total assets under management across all reporting state
  529 plans. Amber marks the three market shocks of the period.</p>
  <div class="stats reveal">
    <div class="stat"><div class="v">{countup(H['aum_last'],'usd')}</div><div class="k">Assets, 2025 Q4</div></div>
    <div class="stat"><div class="v">{countup(round(H['mult']),'x')}</div><div class="k">Growth since 2001</div></div>
    <div class="stat"><div class="v">{countup(round(H['cagr']*100),'pct')}</div><div class="k">Compound annual rate</div></div>
    <div class="stat"><div class="v">{countup(H['acct_last'],'num')}</div><div class="k">Open accounts</div></div>
  </div>
  <div class="pull reveal">The number on the wall is $600&nbsp;billion. The story is
  how it got there — and who it was for.</div>
  {chart(A.fig_accounts(df))}
  <p class="caption reveal">Open accounts have climbed past 17 million, a truer
  measure of reach than assets alone.</p>
</div></div>

<!-- EIGHT ERAS -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("·","2001–2025 · eight eras","Reading the record")}
  <h2 class="reveal">The same line, read as eight eras.</h2>
  <p class="lede reveal">One continuous climb hides its own chapters. Divided into
  eras, the record shows where growth accelerated, where it stalled, and how each
  stretch set up the next. The 2022 correction sits in the one year the data does
  not cover.</p>
  {chart(A.fig_arc_eras(df))}
  <p class="caption reveal">Total assets, with the eras of the record shaded behind
  the line. Amber marks the two downturns; green marks the growth stretches.</p>
  <div class="eragrid reveal">{era_cards}</div>
</div></div>

<!-- 02 PREPAID SUNSET -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("02","2001–2025 · by plan structure","The prepaid sunset")}
  <h2 class="reveal">The quiet retreat of the guaranteed-tuition promise.</h2>
  <p class="lede reveal">Savings plans invest your contributions in the market.
  Prepaid plans sell tomorrow's tuition at today's price. In 2001, prepaid plans
  held <strong>{P['share0']:.0f}%</strong> of all 529 assets. By 2025 that share had
  fallen to <strong>{P['share1']:.0f}%</strong>.</p>
  {chart(A.fig_prepaid_vs_savings(df))}
  <p class="caption reveal">Assets by plan structure. Savings in green, prepaid in amber.</p>
  <div class="pull reveal">Prepaid did not collapse. It was outgrown — the savings side
  expanded so fast that a healthy segment became a rounding error.</div>
  {chart(A.fig_prepaid_share(df))}
  <p class="caption reveal">Prepaid plans as a share of total 529 assets, every
  reporting quarter from 2001 to 2025.</p>
</div></div>

<!-- WALL OF STATES -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("·","2001–2025 · every state","Fifty-one trajectories")}
  <h2 class="reveal">The national line is made of fifty-one smaller ones.</h2>
  <p class="lede reveal">Every state and the District of Columbia, drawn to its own
  scale across the full period and ordered by assets today. A few carry an amber
  line — states now sitting below an earlier peak.</p>
</div>
<div class="wrap"><div class="wall">
  {wall_html}
</div></div>
<div class="wrap"><p class="caption reveal" style="margin-top:14px;">Each panel is
  one state's total assets, 2001–2025, on its own vertical scale. Ordered by 2025
  assets. Multiple shown is growth since the state first reported.</p></div></div>

<!-- 03 WHAT A NUMBER HIDES -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("03","2025 Q4 · 51 states &amp; D.C.","What a number hides")}
  <h2 class="reveal">Two ways to be a big 529 state.</h2>
  <p class="lede reveal">Rank states by assets and you reward two very different things:
  many families saving modest amounts, or fewer families holding large balances.
  Plotting participation against average balance separates them.</p>
  {chart(A.fig_participation_scatter(df))}
  <p class="caption reveal">Each bubble is a state at 2025 Q4. Horizontal: open
  accounts (log). Vertical: average balance. Size: total assets. Dotted lines are medians.</p>
  <div class="stats reveal">
    <div class="stat"><div class="v">{countup(round(B['hi']),'usd')}</div><div class="k">Highest avg · {B['hi_state']}</div></div>
    <div class="stat"><div class="v">{countup(round(B['lo']),'usd')}</div><div class="k">Lowest avg · {B['lo_state']}</div></div>
    <div class="stat"><div class="v">{countup(round(B['spread'],1),'x1')}</div><div class="k">Spread, high to low</div></div>
    <div class="stat"><div class="v">{countup(round(B['median']),'usd')}</div><div class="k">Median state balance</div></div>
  </div>
  <p class="body-copy reveal">A high average is not automatically a better plan; it
  often signals a plan drawing affluent or out-of-state savers. A low average paired
  with a high account count can mean something a mission-first organization values
  more: <strong>a plan reaching ordinary families.</strong></p>
  {chart(A.fig_balance_map(df))}
  <p class="caption reveal">Average account balance by state, 2025 Q4. Darker is higher.</p>
</div></div>

<!-- 04 STORMS -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("04","2007 Q4 – 2009 · indexed to 100","Through the storms")}
  <h2 class="reveal">What structure does in a downturn.</h2>
  <p class="lede reveal">The 2008 crisis is the cleanest natural experiment in the
  record. Indexed to their pre-crisis peak, the two plan types diverge sharply:
  savings assets fell about <strong>{C['savings_drop']:.0f}%</strong> into
  {C['trough_q']}, while guaranteed prepaid assets moved barely
  <strong>{C['prepaid_drop']:.0f}%</strong>.</p>
  {chart(A.fig_crisis_index(df))}
  <p class="caption reveal">Assets by plan type, indexed to 2007 Q4 = 100.</p>
  <div class="pull reveal">Resilience here is a property of design, not of management.
  A guarantee does exactly what it promises when markets fall — and gives up the
  upside when they rise.</div>
</div></div>

<!-- PROLIFERATION & CLOSURES -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("·","2009–2025 · the plan-level era","Births and closures")}
  <h2 class="reveal">A crowded, slowly consolidating field.</h2>
  <p class="lede reveal">Since plan-level reporting began in 2009, the number of
  distinct plans on the books rose from <strong>{pc0}</strong> to a peak of
  <strong>{pcmax}</strong>, then eased toward <strong>{pc1}</strong> as states
  merged advisor and direct offerings and a handful of prepaid programs closed.</p>
  {chart(fig_plan_count())}
  <p class="caption reveal">Count of distinct plans reporting each quarter, 2009–2025.
  Name changes and mergers make this a measure of the reported field, not a precise
  census.</p>
  <div class="events reveal">
    <div class="event"><div class="when">2021 Q3</div>
      <div class="what"><b>Tennessee BEST Prepaid Plan</b> closed to the record —
      one of the guaranteed-tuition programs that wound down as the prepaid share faded.</div></div>
    <div class="event"><div class="when">2021 Q3</div>
      <div class="what"><b>West Virginia Prepaid Tuition Plan</b> closed in the same
      quarter, leaving the state's savings plans to carry its 529 assets forward.</div></div>
  </div>
</div></div>

<!-- 05 SHAPE -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("05","2001–2025 · assets across states","The shape")}
  <h2 class="reveal">More competitive than it looks from the top.</h2>
  <p class="lede reveal">It is easy to assume the industry is concentrating. The data
  says the opposite. The share of assets held by the five largest states fell from
  <strong>{CC['top5_0']:.0f}%</strong> to <strong>{CC['top5_1']:.0f}%</strong>, and
  the Gini coefficient across states eased from {CC['gini_0']:.2f} to
  {CC['gini_1']:.2f}.</p>
  {chart(A.fig_concentration(df))}
  <p class="caption reveal">Share of total assets held by the top 5 and top 10 states.</p>
  {chart(A.fig_gini(df))}
  <p class="caption reveal">Gini coefficient of assets across states. Lower means a
  more even distribution.</p>
  <p class="body-copy reveal">The market did not consolidate around a few giants. As
  new direct-sold plans matured and mid-sized states grew, assets spread out. For an
  organization that represents every member equally, that is arguably the most
  encouraging line in the whole record.</p>
</div></div>

<!-- 06 STATE ARCHETYPES (machine learning) -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("06","Unsupervised learning · 50 states","State archetypes")}
  <h2 class="reveal">Let the data sort the states, not a ranking.</h2>
  <p class="lede reveal">Give a clustering algorithm seven facts about each state —
  its scale, participation, average balance, long-run growth, prepaid mix, recent
  momentum, and how hard 2008 hit it — and ask it to find natural groups. It
  settles on four. None is "better"; each is a different way to run a 529 program.</p>
  {chart(ML.fig_cluster_scatter(df))}
  <p class="caption reveal">Each state placed by total assets (horizontal) and
  five-year growth (vertical), coloured by the archetype the algorithm assigned.
  Bubble size is account count. K-Means, silhouette {CLMETA['silhouette']:.2f}.</p>
  <div class="archgrid reveal">{arch_cards}</div>
  {chart(ML.fig_cluster_map(df))}
  <p class="caption reveal">The same four archetypes on the map. Geography does not
  decide the group — structure and trajectory do.</p>
  <div class="fnote reveal">Method: seven standardized features per state, K-Means
  with k chosen by silhouette across k=3–6. Clusters are labelled from their own
  centroids, so the names describe the group rather than rank it. Late-entrant
  states missing a 2007–08 reading take the median for that feature only.</div>

  <h3 class="reveal" style="margin-top:64px; font-size:26px;">The same states, as fingerprints.</h3>
  <p class="lede reveal">Each state also has a profile across five traits, drawn to
  where it sits in the range of all states. Here is one from each archetype. There
  is no overall score and no ranking — a fingerprint describes a state, it does not
  grade it.</p>
  <div class="fpgrid reveal">{fp_cards}</div>
  <p class="caption reveal">Size, growth, average balance, stability through 2008,
  and recent momentum. Each bar shows the state's position within the range across
  all states, not a rating.</p>
</div></div>

<!-- 07 FORECAST -->
<div class="wrap-pad"><div class="wrap"><hr class="rule">
  {eyebrow("07","Trend model · three paths","Where the line points")}
  <h2 class="reveal">Three ways the next five years could run.</h2>
  <p class="lede reveal">A trend fit to the post-2009 record grows about
  <strong>{FCS['g_exp']*100:.0f}% a year</strong> and explains
  <strong>{FCS['r2']*100:.0f}%</strong> of the variation in it. Carried forward on an
  expected, a conservative, and an optimistic path, it points to somewhere between
  <strong>{T.usd_short(FCS['p_lo'])}</strong> and <strong>{T.usd_short(FCS['p_hi'])}</strong>
  by 2030.</p>
  {chart(ML.fig_forecast_scenarios(df))}
  <p class="caption reveal">Reported assets in green; the dashed line is the expected
  trend, the dotted lines the conservative and optimistic paths. The band between
  them is the 80% prediction interval, and it widens with distance, as it should.</p>
  <div class="stats reveal">
    <div class="stat"><div class="v">{countup(round(FCS['p_lo']),'usd')}</div><div class="k">Conservative · 2030</div></div>
    <div class="stat"><div class="v">{countup(round(FCS['p_exp']),'usd')}</div><div class="k">Expected · 2030</div></div>
    <div class="stat"><div class="v">{countup(round(FCS['p_hi']),'usd')}</div><div class="k">Optimistic · 2030</div></div>
    <div class="stat"><div class="v">{countup(round(FCS['g_exp']*100),'pct')}</div><div class="k">Expected annual growth</div></div>
  </div>
  <div class="fnote reveal">This is an illustration of a trend, not a prediction of
  the future. It assumes conditions like the last fifteen years and cannot see policy
  changes, market shocks, or shifts in how families save. A log-linear model fit on
  2010–2025; the paths and band come from the Student-t prediction interval of its
  residuals.</div>
</div></div>

<!-- 08 PROVENANCE -->
<div class="band-ink section"><div class="wrap">
  {eyebrow("08","Provenance · every figure","How we know this")}
  <h2 class="reveal">The record, and its seams.</h2>
  <p class="lede reveal">These figures come from data that states themselves submit and
  The 529 Network consolidates and publishes each quarter. Authority means showing
  the seams, not hiding them.</p>
  <p class="body-copy reveal">
  <strong>Source.</strong> Every value traces to the quarterly program statistics
  published at 529network.org, spanning 2001–2025 — {df.Quarter.nunique()} reporting
  periods, {H['states']} states plus D.C., and {wall_n} state trajectories drawn here.<br><br>
  <strong>Scope.</strong> The plans predate the record. Prepaid programs date to 1986
  and Section 529 to 1996; this account begins in 2001, when withdrawals became
  tax-free and the continuous quarterly data starts.<br><br>
  <strong>Comparability.</strong> Account-counting methodology changed in 2009;
  figures before and after are not perfectly comparable, and pre-2009 reporting was
  collected at the state level rather than plan by plan.<br><br>
  <strong>One gap.</strong> The 2022 files in the archive duplicate the 2023 releases;
  genuine 2022 quarters were not recoverable and are omitted rather than estimated.<br><br>
  <strong>Prepaid vs savings.</strong> Plans are classified by structure from their
  published names; guaranteed-tuition and prepaid contracts count as prepaid.<br><br>
  <strong>The models.</strong> Two are used, both shown with their uncertainty. State
  archetypes come from K-Means clustering over seven standardized features, the number
  of groups chosen by silhouette. The 2030 figure is a log-linear trend fit on
  2010–2025 with an 80% prediction interval — an illustration of a trend, not a
  forecast of events.<br><br>
  <strong>The independent plan.</strong> The multi-state Private College 529 Plan is
  included in national totals but sits outside any single state.</p>
  <p class="mark" style="margin-top:48px;">THE&nbsp;<b>529</b>&nbsp;NETWORK
  &nbsp;·&nbsp; A DATA STORY &nbsp;·&nbsp; DRAFT FOR REVIEW</p>
</div></div>
{T.footer_html()}

<script>
// scroll progress bar
const prog = document.getElementById('prog');
addEventListener('scroll', () => {{
  const h = document.documentElement;
  prog.style.width = (h.scrollTop / (h.scrollHeight - h.clientHeight) * 100) + '%';
}}, {{passive:true}});

// reveal on scroll
const io = new IntersectionObserver((es) => {{
  es.forEach(e => {{ if (e.isIntersecting) {{ e.target.classList.add('in');
    io.unobserve(e.target); if (e.target.querySelector) countIn(e.target); }} }});
}}, {{threshold:0.15}});
if (!("IntersectionObserver" in window)) {{
  document.querySelectorAll(".reveal").forEach(el=>{{el.classList.add("in");countIn(el);}});
}} else {{
  document.querySelectorAll(".reveal").forEach(el => io.observe(el));
}}

// count-up numbers
function fmt(v, f) {{
  if (f==='usd') {{ const a=Math.abs(v);
    if(a>=1e12) return '$'+(v/1e12).toFixed(2)+'T';
    if(a>=1e9) return '$'+(v/1e9).toFixed(1)+'B';
    if(a>=1e6) return '$'+(v/1e6).toFixed(0)+'M';
    if(a>=1e3) return '$'+(v/1e3).toFixed(0)+'K'; return '$'+Math.round(v); }}
  if (f==='num') {{ const a=Math.abs(v);
    if(a>=1e6) return (v/1e6).toFixed(1)+'M'; if(a>=1e3) return (v/1e3).toFixed(0)+'K';
    return Math.round(v); }}
  if (f==='pct') return Math.round(v)+'%';
  if (f==='x')  return Math.round(v)+'×';
  if (f==='x1') return v.toFixed(1)+'×';
  return v;
}}
function countIn(scope) {{
  (scope.querySelectorAll ? scope.querySelectorAll('.countup') : []).forEach(el => {{
    if (el.dataset.done) return; el.dataset.done = 1;
    const to = parseFloat(el.dataset.to), f = el.dataset.fmt;
    const dur = 1400, t0 = performance.now();
    function tick(now) {{
      const p = Math.min((now - t0)/dur, 1);
      const e = 1 - Math.pow(1-p, 3);
      el.textContent = fmt(to*e, f);
      if (p < 1) requestAnimationFrame(tick);
    }}
    requestAnimationFrame(tick);
  }});
}}
</script>
</body></html>"""

with open("index.html", "w") as f:
    f.write(HTML)
print(f"wrote index.html — {wall_n} state panels, plan count {pc0}->{pc1} (peak {pcmax})")
