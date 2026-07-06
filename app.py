"""
app.py — "529 Plans at 25: Twenty-Four Years of Saving for College"
A public data story published by The 529 Network.

Run:  streamlit run app.py
Data: 529_history.csv  (regenerate with build_data.py when the workbook updates)
"""
import streamlit as st
import analysis as A
import ml as ML
import theme as T

st.set_page_config(page_title="529 Plans: The Modern Record 2001–2025 · The 529 Network",
                   page_icon="●", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown(T.css(), unsafe_allow_html=True)
st.markdown(T.masthead_html(), unsafe_allow_html=True)
df = A.load()
H = A.headline_stats(df)
PLOT = dict(use_container_width=True, config={"displayModeBar": False})


def eyebrow(num, span, note):
    return (f'<div class="eyebrow"><span class="num">{num}</span>'
            f'<span class="dot"></span><span>{span}</span>'
            f'<span class="dot"></span><span>{note}</span></div>')


def block(html):
    st.markdown(T._flat(f'<div class="wrap">{html}</div>'), unsafe_allow_html=True)


def section_intro(num, span, note, html):
    st.markdown(T._flat(f'<div class="wrap sec"><hr class="rule">'
                        f'{eyebrow(num, span, note)}{html}</div>'),
                unsafe_allow_html=True)


# ─────────────────────────────  HERO  ──────────────────────────────────────
g = A.industry_series(df)
pts = list(zip(g.t, g.AUM))
spark = T.spark_svg(pts, shocks=list(A.SHOCKS.keys()))
st.markdown(
    T.hero_html(spark, T.usd_short(H["aum_last"]),
                "held in state 529 plans<br>at the close of 2025"),
    unsafe_allow_html=True)

# ── historical context (the plans predate the record) ──────────────────────
st.markdown(T._flat("""
<div class="contextnote"><div class="wrap"><div class="inner">
  <div>
    <div class="k">Where the record begins</div>
    <p class="body-copy" style="margin-top:14px;">These plans are older than this
    story. State prepaid-tuition programs date to <strong>1986</strong>, and
    Section&nbsp;529 entered the tax code in <strong>1996</strong>; by 2000 some thirty
    states had launched a plan. What changed in <strong>2001</strong> was the law: the
    Economic Growth and Tax Relief Reconciliation Act made qualified withdrawals
    federally tax-free, and 529 plans entered the era of growth this record captures.
    The continuous quarterly data begins here, at the end of 2001.</p>
  </div>
  <div class="timeline">
    <p class="body-copy" style="margin:0;">
    <b>1986</b> &nbsp;First state prepaid-tuition program (Michigan).<br>
    <b>1996</b> &nbsp;Section 529 added to the Internal Revenue Code.<br>
    <b>2001</b> &nbsp;Withdrawals made federally tax-free. The record opens.<br>
    <b>2009</b> &nbsp;Reporting moves from state level to plan level.<br>
    <b>2025</b> &nbsp;The record stands at more than $600 billion.</p>
  </div>
</div></div></div>"""), unsafe_allow_html=True)

# ─────────────────────────────  01 · THE ARC  ──────────────────────────────
section_intro("01", "2001–2025 · 64 quarters", "The arc", """
  <h2>An industry that multiplied forty-fold in a single generation.</h2>
  <p class="lede">At the end of 2001, families held about $13.6&nbsp;billion in
  state-sponsored 529 plans. Twenty-four years later that figure has grown to
  more than $600&nbsp;billion — a compound rate near 17% a year, sustained
  across two recessions, a pandemic, and a bear market.</p>
""")
st.plotly_chart(A.fig_arc(df), **PLOT)
block(f"""
  <p class="caption">Total assets under management across all reporting state
  529 plans. Amber marks the three market shocks of the period.</p>
  <div class="stats">
    <div class="stat"><div class="v">{T.usd_short(H['aum_last'])}</div>
      <div class="k">Assets, 2025 Q4</div></div>
    <div class="stat"><div class="v">{H['mult']:.0f}×</div>
      <div class="k">Growth since 2001</div></div>
    <div class="stat"><div class="v">{H['cagr']*100:.0f}%</div>
      <div class="k">Compound annual rate</div></div>
    <div class="stat"><div class="v">{T.num_short(H['acct_last'])}</div>
      <div class="k">Open accounts</div></div>
  </div>
  <div class="pull">The number on the wall is $600&nbsp;billion. The story is
  how it got there — and who it was for.</div>
""")
st.plotly_chart(A.fig_accounts(df), **PLOT)
block('<p class="caption">Open accounts have climbed past 17 million, a truer '
      'measure of reach than assets alone.</p>')

# ────────────────────  EIGHT ERAS  ─────────────────────────────────────────
section_intro("·", "2001–2025 · eight eras", "Reading the record", """
  <h2>The same line, read as eight eras.</h2>
  <p class="lede">One continuous climb hides its own chapters. Divided into eras,
  the record shows where growth accelerated, where it stalled, and how each stretch
  set up the next. The 2022 correction sits in the one year the data does not cover.</p>
""")
st.plotly_chart(A.fig_arc_eras(df), **PLOT)
_edot = {"grow": T.GREEN, "shock": T.AMBER, "calm": T.STEEL}
def _eyears(t0, t1):
    a = int(t0); b = int(min(t1, 2026)) - 1
    return f"{a}" if a == b else f"{a}–{b}"
ecards = "".join(
    f'<div class="ecard"><div class="etag"><span class="edot" '
    f'style="background:{_edot[tone]}"></span>{name}</div>'
    f'<div class="eyears">{_eyears(t0, t1)}</div>'
    f'<div class="enote">{A.ERA_NOTE[name]}</div></div>'
    for name, t0, t1, tone in A.ERAS)
block(f'<p class="caption">Total assets, with the eras shaded behind the line.</p>'
      f'<div class="eragrid">{ecards}</div>')

# ────────────────────  02 · THE PREPAID SUNSET  ────────────────────────────
P = A.prepaid_stats(df)
section_intro("02", "2001–2025 · by plan structure", "The prepaid sunset", f"""
  <h2>The quiet retreat of the guaranteed-tuition promise.</h2>
  <p class="lede">Two kinds of plan have always shared this market. Savings
  plans invest your contributions in the market. Prepaid plans sell tomorrow's
  tuition at today's price. In 2001, prepaid plans held
  <strong>{P['share0']:.0f}%</strong> of all 529 assets. By 2025 that share had
  fallen to <strong>{P['share1']:.0f}%</strong>.</p>
""")
st.plotly_chart(A.fig_prepaid_vs_savings(df), **PLOT)
block(f"""
  <p class="caption">Assets by plan structure. Savings plans in green,
  prepaid plans in amber.</p>
  <div class="pull">Prepaid did not collapse. It was outgrown — the savings side
  expanded so fast that a healthy segment became a rounding error.</div>
  <p class="body-copy">The absolute story is gentler than the share story.
  Prepaid assets actually <strong>held roughly steady to modestly higher</strong>
  in dollar terms across the period; several programs closed to new enrollment,
  a few froze, but the segment did not vanish. What changed is the denominator.
  As market-based savings plans compounded, the guaranteed-tuition model shrank
  as a <em>proportion</em> of the whole — from roughly one dollar in five to one
  in twenty-five.</p>
""")
st.plotly_chart(A.fig_prepaid_share(df), **PLOT)
block('<p class="caption">Prepaid plans as a share of total 529 assets, '
      'every reporting quarter from 2001 to 2025.</p>')

# ──────────────  03 · WHAT A SINGLE NUMBER HIDES  ──────────────────────────
B = A.balance_stats(df)
section_intro("03", "2025 Q4 · 51 states &amp; D.C.", "What a number hides", f"""
  <h2>Two ways to be a big 529 state.</h2>
  <p class="lede">Rank states by assets and you reward two very different things:
  many families saving modest amounts, or fewer families holding large balances.
  Plotting participation against average balance separates them — and it reframes
  what "success" looks like for a plan whose mission is reach, not size.</p>
""")
st.plotly_chart(A.fig_participation_scatter(df), **PLOT)
block(f"""
  <p class="caption">Each bubble is a state at 2025 Q4. Horizontal: open accounts
  (log scale). Vertical: average account balance. Bubble size: total assets.
  Dotted lines mark the medians.</p>
  <div class="stats">
    <div class="stat"><div class="v">{T.usd_short(B['hi'])}</div>
      <div class="k">Highest avg · {B['hi_state']}</div></div>
    <div class="stat"><div class="v">{T.usd_short(B['lo'])}</div>
      <div class="k">Lowest avg · {B['lo_state']}</div></div>
    <div class="stat"><div class="v">{B['spread']:.1f}×</div>
      <div class="k">Spread, high to low</div></div>
    <div class="stat"><div class="v">{T.usd_short(B['median'])}</div>
      <div class="k">Median state balance</div></div>
  </div>
  <p class="body-copy">The average account in one state can hold several times
  what it holds in another. A high average is not automatically a better plan;
  it often signals a plan drawing affluent or out-of-state savers. A low average
  paired with a high account count can mean something a mission-first organization
  values more: <strong>a plan reaching ordinary families.</strong></p>
""")
st.plotly_chart(A.fig_balance_map(df), **PLOT)
block('<p class="caption">Average account balance by state, 2025 Q4. Darker is '
      'higher. Geography of balance is not geography of participation.</p>')

# ────────────────────  04 · THROUGH THE STORMS  ────────────────────────────
C = A.crisis_stats(df)
section_intro("04", "2007 Q4 – 2009 · indexed to 100", "Through the storms", f"""
  <h2>What structure does in a downturn.</h2>
  <p class="lede">The 2008 crisis is the cleanest natural experiment in the
  record, reported every quarter. Indexed to their pre-crisis peak, the two plan
  types diverge sharply: market-based savings assets fell about
  <strong>{C['savings_drop']:.0f}%</strong> into {C['trough_q']}, while
  guaranteed prepaid assets moved barely <strong>{C['prepaid_drop']:.0f}%</strong>.</p>
""")
st.plotly_chart(A.fig_crisis_index(df), **PLOT)
block(f"""
  <p class="caption">Assets by plan type, indexed to 2007 Q4 = 100.</p>
  <div class="pull">Resilience here is a property of design, not of management.
  A guarantee does exactly what it promises when markets fall — and gives up the
  upside when they rise.</div>
  <p class="body-copy">This is the trade the two structures make, drawn in one
  picture. The prepaid line holds its floor through the crash; the savings line
  falls hard and then compounds past it. Neither is "better." They answer
  different questions a family might ask — and the record shows families
  increasingly choosing the market's question.</p>
""")

# ──────────────  05 · THE SHAPE OF THE INDUSTRY  ───────────────────────────
CC = A.concentration_stats(df)
section_intro("05", "2001–2025 · assets across states", "The shape", f"""
  <h2>More competitive than it looks from the top.</h2>
  <p class="lede">A handful of large plans dominate the headlines, so it is easy
  to assume the industry is concentrating. The data says the opposite. The share
  of assets held by the five largest states fell from
  <strong>{CC['top5_0']:.0f}%</strong> to <strong>{CC['top5_1']:.0f}%</strong>,
  and the Gini coefficient across states eased from
  {CC['gini_0']:.2f} to {CC['gini_1']:.2f}.</p>
""")
st.plotly_chart(A.fig_concentration(df), **PLOT)
block('<p class="caption">Share of total assets held by the top 5 and top 10 '
      'states, each reporting quarter.</p>')
st.plotly_chart(A.fig_gini(df), **PLOT)
block("""
  <p class="caption">Gini coefficient of assets across states. Lower means a
  more even distribution.</p>
  <p class="body-copy">The market did not consolidate around a few giants. As new
  direct-sold plans matured and mid-sized states grew, assets spread out. For an
  organization that represents every member equally, that is arguably the most
  encouraging line in the whole record.</p>
""")

# ────────────────────  06 · YOUR STATE  ────────────────────────────────────
section_intro("06", "Pick a state · 2001–2025", "Explore", """
  <h2>Every state has its own line.</h2>
  <p class="lede">The national arc is made of fifty-one smaller ones. Choose a
  state to see its assets over the full period, its balance of savings and
  prepaid plans, and how it stands today.</p>
""")
c1, c2 = st.columns([1, 2])
with c1:
    state = st.selectbox("State", A.state_options(df),
                         index=A.state_options(df).index("Virginia"))
    card = A.state_card(df, state)
    st.markdown(T._flat(f"""
      <div style="border-top:1px solid var(--line); margin-top:8px;">
        <div class="stat" style="border:0; padding-left:0;">
          <div class="v">{T.usd_short(card['aum'])}</div>
          <div class="k">Assets · 2025 Q4</div></div>
        <div class="stat" style="border:0; padding-left:0;">
          <div class="v">{T.num_short(card['acct'])}</div>
          <div class="k">Open accounts</div></div>
        <div class="stat" style="border:0; padding-left:0;">
          <div class="v">{T.usd_short(card['avg'])}</div>
          <div class="k">Average balance</div></div>
      </div>"""), unsafe_allow_html=True)
with c2:
    st.plotly_chart(A.fig_state_aum(df, state), **PLOT)
    st.markdown('<p class="caption" style="padding-left:8px;">Total assets, '
                'all plans in the state.</p>', unsafe_allow_html=True)
    st.plotly_chart(A.fig_state_mix(df, state), **PLOT)
    st.markdown('<p class="caption" style="padding-left:8px;">Assets by plan '
                'structure, latest quarter. Savings in green, prepaid in amber.</p>',
                unsafe_allow_html=True)
    st.plotly_chart(ML.fig_fingerprint(df, state), **PLOT)
    st.markdown('<p class="caption" style="padding-left:8px;">The state\'s profile '
                'across five traits, each shown as its position in the range across '
                'all states. A description, not a rating.</p>', unsafe_allow_html=True)

# ────────────────────  07 · STATE ARCHETYPES (ML)  ─────────────────────────
CL, CLMETA = ML.cluster_summary(df)
section_intro("07", "Unsupervised learning · 50 states", "State archetypes", f"""
  <h2>Let the data sort the states, not a ranking.</h2>
  <p class="lede">Give a clustering algorithm seven facts about each state — scale,
  participation, average balance, long-run growth, prepaid mix, recent momentum, and
  how hard 2008 hit it — and ask it to find natural groups. It settles on four. None
  is "better"; each is a different way to run a 529 program.</p>
""")
st.plotly_chart(ML.fig_cluster_scatter(df), **PLOT)
block(f'<p class="caption">Each state by total assets and five-year growth, coloured '
      f'by archetype. Bubble size is account count. K-Means, silhouette '
      f'{CLMETA["silhouette"]:.2f}.</p>')
cards = "".join(
    f'<div class="acard"><div class="atag"><span class="adot" '
    f'style="background:{c["color"]}"></span>{c["archetype"]}</div>'
    f'<div class="an">{c["n"]} states · median {T.usd_short(c["aum"])} · '
    f'{c["cagr"]*100:.0f}% CAGR · {c["pshare"]*100:.0f}% prepaid</div>'
    f'<div class="ablurb">{c["blurb"]}</div>'
    f'<div class="amem">{c["members"]}</div></div>' for c in CL)
block(f'<div class="archgrid">{cards}</div>')
st.plotly_chart(ML.fig_cluster_map(df), **PLOT)
block('<p class="caption">The same four archetypes on the map. Structure and '
      'trajectory decide the group, not geography.</p>'
      '<div class="fnote">Method: seven standardized features per state, K-Means '
      'with k chosen by silhouette. Clusters are labelled from their own centroids, '
      'so the names describe the group rather than rank it.</div>')

# ────────────────────  08 · FORECAST SCENARIOS (ML)  ───────────────────────
FCS = ML.forecast_scenarios(df)
section_intro("08", "Trend model · three paths", "Where the line points", f"""
  <h2>Three ways the next five years could run.</h2>
  <p class="lede">A trend fit to the post-2009 record grows about
  <strong>{FCS['g_exp']*100:.0f}% a year</strong> and explains
  <strong>{FCS['r2']*100:.0f}%</strong> of the variation in it. Carried forward on an
  expected, a conservative, and an optimistic path, it points to somewhere between
  <strong>{T.usd_short(FCS['p_lo'])}</strong> and <strong>{T.usd_short(FCS['p_hi'])}</strong>
  by 2030.</p>
""")
st.plotly_chart(ML.fig_forecast_scenarios(df), **PLOT)
block(f"""
  <p class="caption">Reported assets in green; dashed line is the expected trend, the
  dotted lines the conservative and optimistic paths. The band is the 80% prediction
  interval and widens with distance.</p>
  <div class="stats">
    <div class="stat"><div class="v">{T.usd_short(FCS['p_lo'])}</div><div class="k">Conservative · 2030</div></div>
    <div class="stat"><div class="v">{T.usd_short(FCS['p_exp'])}</div><div class="k">Expected · 2030</div></div>
    <div class="stat"><div class="v">{T.usd_short(FCS['p_hi'])}</div><div class="k">Optimistic · 2030</div></div>
    <div class="stat"><div class="v">{FCS['g_exp']*100:.0f}%</div><div class="k">Expected annual growth</div></div>
  </div>
  <div class="fnote">This is an illustration of a trend, not a prediction. It assumes
  conditions like the last fifteen years and cannot see policy changes or market
  shocks. Log-linear model on 2010–2025; the paths and band come from the Student-t
  prediction interval of its residuals.</div>
""")

# ────────────────────  09 · HOW WE KNOW THIS  ──────────────────────────────
st.markdown(T._flat('<div class="band-ink section"><div class="wrap">' + eyebrow(
    "09", "Provenance · every figure", "How we know this") + f"""
  <h2>The record, and its seams.</h2>
  <p class="lede">These figures come from data that states themselves submit and
  The 529 Network consolidates and publishes each quarter. Authority means
  showing the seams, not hiding them.</p>
  <p class="body-copy">
  <strong>Source.</strong> Every value traces to the quarterly program statistics
  published at 529network.org, spanning 2001 through 2025 — {df.Quarter.nunique()}
  reporting periods and {H['states']} states plus the District of Columbia.<br><br>
  <strong>A note on comparability.</strong> Account-counting methodology changed
  in 2009; figures before and after are not perfectly comparable, and reporting
  before 2009 was collected at the state level rather than plan by plan.<br><br>
  <strong>One gap.</strong> The 2022 reporting files published to the archive
  duplicate the 2023 releases; genuine 2022 quarters were not recoverable and are
  omitted rather than estimated.<br><br>
  <strong>Prepaid vs savings.</strong> Plans are classified by structure from
  their published names; guaranteed-tuition and prepaid contracts are counted as
  prepaid, all market-based plans as savings.<br><br>
  <strong>The independent plan.</strong> The multi-state Private College 529 Plan
  is included in national totals but sits outside any single state.</p>
  <p class="mark" style="margin-top:48px;">THE&nbsp;<b>529</b>&nbsp;NETWORK
  &nbsp;·&nbsp; A DATA STORY &nbsp;·&nbsp; DRAFT FOR REVIEW</p>
  </div></div>"""), unsafe_allow_html=True)

st.markdown(T.footer_html(), unsafe_allow_html=True)
