"""
theme.py — the visual identity for "529 Plans at 25".

One place for every color, font, chart style, and CSS rule so the Streamlit app
and the static preview render identically. Derived from The 529 Network brand
(primary green #3A8916, dark green #2B650B, steel #708686, mist #C6DDBB) with a
single added accent — a sunset amber — reserved for one idea: the fading of
prepaid tuition plans, and the market shocks that punctuate the story.
"""
import plotly.graph_objects as go
import plotly.io as pio
from brand import LOGO_URI


def _flat(html):
    """Collapse HTML to a single line with no leading indentation or blank lines.
    Streamlit's markdown parser treats 4+ space indentation (which multi-line SVG
    injection introduces) as a code block and dumps the HTML as literal text; a
    flattened string renders correctly."""
    return " ".join(line.strip() for line in html.splitlines() if line.strip())


def masthead_html():
    return _flat(f"""
<div class="masthead"><div class="wrap"><div class="inner">
  <img src="{LOGO_URI}" alt="The 529 Network">
  <span class="tag">Data Story · 2001–2025</span>
</div></div></div>""")


def footer_html():
    return _flat(f"""
<div class="footerbar"><div class="wrap"><div class="inner">
  <img src="{LOGO_URI}" alt="The 529 Network">
  <span class="tag">The National Voice for Education Savings Plans</span>
</div></div></div>""")

# ---- Palette ---------------------------------------------------------------
INK        = "#14251A"   # deep forest ink — body text
PAPER      = "#FBFAF6"   # warm archival paper — page ground
BAND       = "#EEF2E8"   # pale green band — alternating sections
GREEN      = "#3A8916"   # brand primary — growth, savings
GREEN_DARK = "#2B650B"   # brand dark — emphasis
STEEL      = "#708686"   # brand steel — secondary / muted
MIST       = "#C6DDBB"   # brand mist — fills, bands
AMBER      = "#C4741B"   # accent — the prepaid sunset, crisis markers
AMBER_SOFT = "#E6B87A"   # accent light — fills under amber
LINE_SOFT  = "#DCE1D5"   # hairline rules

# ---- Type ------------------------------------------------------------------
DISPLAY = "Fraunces"
BODY    = "IBM Plex Sans"
MONO    = "IBM Plex Mono"

FONT_LINK = (
    "https://fonts.googleapis.com/css2?"
    "family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,700;9..144,900"
    "&family=IBM+Plex+Sans:wght@300;400;500;600"
    "&family=IBM+Plex+Mono:wght@400;500;600&display=swap"
)

# ---- Plotly template -------------------------------------------------------
def _template():
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family=f"'{BODY}', sans-serif", color=INK, size=15),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=[GREEN, AMBER, STEEL, GREEN_DARK, MIST, "#8FA98A"],
        margin=dict(l=64, r=28, t=48, b=48),
        hoverlabel=dict(
            bgcolor=INK, font=dict(family=f"'{MONO}', monospace",
                                   color=PAPER, size=13), bordercolor=INK,
        ),
        xaxis=dict(
            showgrid=False, zeroline=False, showline=True,
            linecolor=LINE_SOFT, linewidth=1, ticks="outside",
            tickcolor=LINE_SOFT, ticklen=5,
            tickfont=dict(family=f"'{MONO}', monospace", size=12, color=STEEL),
        ),
        yaxis=dict(
            showgrid=True, gridcolor=LINE_SOFT, gridwidth=1, zeroline=False,
            showline=False,
            tickfont=dict(family=f"'{MONO}', monospace", size=12, color=STEEL),
        ),
        legend=dict(
            font=dict(family=f"'{MONO}', monospace", size=12, color=INK),
            bgcolor="rgba(0,0,0,0)", orientation="h",
            yanchor="bottom", y=1.02, xanchor="left", x=0,
        ),
        title=dict(font=dict(family=f"'{DISPLAY}', serif", size=20, color=INK)),
    )
    return t

pio.templates["nast"] = _template()
PLOTLY_TEMPLATE = "nast"

def style(fig, height=440):
    fig.update_layout(template=PLOTLY_TEMPLATE, height=height)
    return fig

# ---- Money / number formatting ---------------------------------------------
def usd_short(v):
    if v is None:
        return "—"
    a = abs(v)
    if a >= 1e12: return f"${v/1e12:.2f}T"
    if a >= 1e9:  return f"${v/1e9:.1f}B"
    if a >= 1e6:  return f"${v/1e6:.0f}M"
    if a >= 1e3:  return f"${v/1e3:.0f}K"
    return f"${v:,.0f}"

def num_short(v):
    if v is None:
        return "—"
    a = abs(v)
    if a >= 1e6: return f"{v/1e6:.1f}M"
    if a >= 1e3: return f"{v/1e3:.0f}K"
    return f"{v:,.0f}"

# ---- CSS -------------------------------------------------------------------
def css():
    return f"""
<style>
@import url('{FONT_LINK}');

:root {{
  --ink:{INK}; --paper:{PAPER}; --band:{BAND}; --green:{GREEN};
  --green-dark:{GREEN_DARK}; --steel:{STEEL}; --mist:{MIST};
  --amber:{AMBER}; --line:{LINE_SOFT};
}}

/* strip Streamlit chrome */
#MainMenu, header[data-testid="stHeader"], footer {{ display:none !important; }}
[data-testid="stToolbar"] {{ display:none !important; }}
.block-container {{ padding:0 !important; max-width:100% !important; }}
[data-testid="stAppViewContainer"] {{ background:var(--paper); }}
html, body, [class*="css"] {{ font-family:'{BODY}', sans-serif; color:var(--ink); }}

/* layout rails */
.wrap {{ max-width:1080px; margin:0 auto; padding:0 40px; }}
.band {{ background:var(--band); }}
.band-ink {{ background:var(--ink); color:var(--paper); }}
.rule {{ height:1px; background:var(--line); border:0; margin:0; }}

/* eyebrow — encodes the real data span of each section */
.eyebrow {{
  font-family:'{MONO}', monospace; font-size:12.5px; font-weight:600;
  letter-spacing:.22em; text-transform:uppercase; color:var(--green-dark);
  display:flex; gap:14px; align-items:center; margin-bottom:22px;
}}
.eyebrow .num {{ color:var(--amber); }}
.eyebrow .dot {{ width:4px; height:4px; border-radius:50%; background:var(--steel); }}
.band-ink .eyebrow {{ color:var(--mist); }}
.band-ink .eyebrow .num {{ color:var(--amber); }}

h1, h2, h3 {{ font-family:'{DISPLAY}', serif; font-weight:600; line-height:1.06;
  letter-spacing:-.015em; color:var(--ink); }}
.band-ink h1, .band-ink h2, .band-ink h3 {{ color:var(--paper); }}

.section {{ padding:96px 0; }}
.sec {{ padding-top:94px; }}
.sec > .rule {{ margin-bottom:42px; }}
.section h2, .sec h2 {{ font-size:clamp(30px, 4.2vw, 50px); margin:0 0 20px; max-width:20ch; }}
.lede {{ font-size:20px; line-height:1.55; color:var(--ink); max-width:60ch;
  font-weight:300; }}
.band-ink .lede {{ color:#DCE6DA; }}
.body-copy {{ font-size:17px; line-height:1.68; color:#2C3A30; max-width:64ch;
  margin-top:20px; }}
.band-ink .body-copy {{ color:#C4D2C2; }}
.body-copy strong {{ font-weight:600; color:var(--ink); }}
.band-ink .body-copy strong {{ color:var(--paper); }}

.pull {{ font-family:'{DISPLAY}', serif; font-size:clamp(24px,3vw,34px);
  line-height:1.25; color:var(--green-dark); font-weight:500;
  border-left:3px solid var(--amber); padding-left:26px; margin:44px 0;
  max-width:34ch; }}
.band-ink .pull {{ color:var(--mist); }}

.caption {{ font-family:'{MONO}', monospace; font-size:12.5px; color:var(--steel);
  letter-spacing:.02em; margin-top:14px; }}

/* stat strip */
.stats {{ display:grid; grid-template-columns:repeat(4,1fr); gap:0;
  border-top:1px solid var(--line); margin-top:40px; }}
.stat {{ padding:26px 26px 26px 0; border-right:1px solid var(--line); }}
.stat:last-child {{ border-right:0; }}
.stat .v {{ font-family:'{DISPLAY}', serif; font-size:38px; font-weight:600;
  color:var(--green-dark); line-height:1; }}
.stat .k {{ font-family:'{MONO}', monospace; font-size:11.5px; letter-spacing:.14em;
  text-transform:uppercase; color:var(--steel); margin-top:12px; }}
.band-ink .stat {{ border-color:#33473A; }}
.band-ink .stat .v {{ color:var(--mist); }}

/* selectbox polish for the explorer */
[data-testid="stSelectbox"] label {{ font-family:'{MONO}',monospace;
  font-size:12px; letter-spacing:.14em; text-transform:uppercase; color:var(--steel); }}

/* footer mark */
.mark {{ font-family:'{MONO}',monospace; font-size:12px; letter-spacing:.1em;
  color:var(--steel); }}
.mark b {{ color:var(--mist); font-weight:600; }}

/* archetype cards (ML section) */
.archgrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr));
  gap:0; border-top:1px solid var(--line); border-left:1px solid var(--line);
  margin-top:8px; }}
.acard {{ padding:24px 22px; border-right:1px solid var(--line);
  border-bottom:1px solid var(--line); }}
.acard .atag {{ display:flex; align-items:center; gap:9px;
  font-family:'{DISPLAY}',serif; font-size:19px; font-weight:600; color:var(--ink); }}
.acard .adot {{ width:11px; height:11px; border-radius:50%; flex:none; }}
.acard .an {{ font-family:'{MONO}',monospace; font-size:11px; color:var(--steel);
  letter-spacing:.12em; text-transform:uppercase; margin:8px 0 12px; }}
.acard .ablurb {{ font-size:14.5px; line-height:1.55; color:#3A4A3E; }}
.acard .amem {{ font-family:'{MONO}',monospace; font-size:11.5px; color:var(--steel);
  letter-spacing:.04em; margin-top:14px; line-height:1.5; }}
.fnote {{ font-family:'{MONO}',monospace; font-size:12.5px; color:var(--steel);
  border-left:2px solid var(--amber); padding-left:16px; margin-top:24px;
  line-height:1.6; max-width:62ch; }}

/* masthead + footer bar (brand logo) */
.masthead {{ background:#ffffff; border-bottom:1px solid var(--line); }}
.masthead .inner {{ display:flex; align-items:center; justify-content:space-between;
  padding:16px 0; }}
.masthead img {{ height:40px; width:auto; display:block; }}
.masthead .tag {{ font-family:'{MONO}',monospace; font-size:11px; font-weight:600;
  letter-spacing:.2em; text-transform:uppercase; color:var(--steel); }}
.footerbar {{ background:#ffffff; border-top:1px solid var(--line); }}
.footerbar .inner {{ display:flex; align-items:center; justify-content:space-between;
  padding:30px 0; }}
.footerbar img {{ height:34px; width:auto; display:block; }}
.footerbar .tag {{ font-family:'{MONO}',monospace; font-size:11px; letter-spacing:.14em;
  text-transform:uppercase; color:var(--steel); }}
@media (max-width:600px){{ .masthead .tag, .footerbar .tag {{ display:none; }} }}

/* historical context note */
.contextnote {{ background:var(--band); border-top:1px solid var(--line);
  border-bottom:1px solid var(--line); }}
.contextnote .inner {{ display:grid; grid-template-columns:1.1fr 1fr; gap:44px;
  padding:64px 0; }}
.contextnote .k {{ font-family:'{MONO}',monospace; font-size:12px; font-weight:600;
  letter-spacing:.16em; text-transform:uppercase; color:var(--green-dark); }}
.timeline b {{ font-family:'{MONO}',monospace; color:var(--ink); }}
@media (max-width:760px){{ .contextnote .inner {{ grid-template-columns:1fr; gap:20px; }} }}

/* era cards */
.eragrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr));
  gap:0; border-top:1px solid var(--line); border-left:1px solid var(--line);
  margin-top:24px; }}
.ecard {{ padding:18px; border-right:1px solid var(--line);
  border-bottom:1px solid var(--line); }}
.ecard .etag {{ display:flex; align-items:center; gap:8px;
  font-family:'{DISPLAY}',serif; font-size:17px; font-weight:600; color:var(--ink); }}
.ecard .edot {{ width:9px; height:9px; border-radius:50%; flex:none; }}
.ecard .eyears {{ font-family:'{MONO}',monospace; font-size:11px; color:var(--steel);
  letter-spacing:.1em; margin:6px 0 10px; }}
.ecard .enote {{ font-size:13.5px; line-height:1.5; color:#3A4A3E; }}

/* fingerprint cards */
.fpgrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr));
  gap:24px; margin-top:24px; }}
.fpcard {{ border:1px solid var(--line); padding:18px 18px 8px; }}
.fptag {{ display:flex; align-items:center; gap:8px; font-family:'{MONO}',monospace;
  font-weight:600; font-size:14px; color:var(--ink); letter-spacing:.04em; }}
.fparch {{ color:var(--steel); font-weight:400; font-size:11.5px;
  text-transform:uppercase; letter-spacing:.12em; margin-left:2px; }}

@media (max-width:720px) {{
  .wrap {{ padding:0 22px; }}
  .stats {{ grid-template-columns:repeat(2,1fr); }}
  .section {{ padding:64px 0; }}
}}
</style>
"""

# ---- Hero (the signature element) ------------------------------------------
def hero_html(spark_svg, end_label, sub):
    """The number is the *terminus* of its own 24-year line, not a static figure."""
    return _flat(f"""
<div class="hero-outer">
  <div class="wrap">
    <div class="hero-eyebrow">THE&nbsp;529&nbsp;NETWORK &nbsp;·&nbsp; DATA&nbsp;STORY &nbsp;·&nbsp; 2001–2025</div>
    <h1 class="hero-h1">Twenty-four years of the<br>529 record, drawn<br>as one line.</h1>
    <div class="hero-figure">
      {spark_svg}
      <div class="hero-end">
        <div class="hero-end-v">{end_label}</div>
        <div class="hero-end-k">{sub}</div>
      </div>
    </div>
    <div class="hero-scroll">SCROLL&nbsp;&nbsp;↓</div>
  </div>
</div>
<style>
.hero-outer {{ background:{INK}; color:{PAPER}; padding:120px 0 90px;
  border-bottom:1px solid #33473A; overflow:hidden; }}
.hero-eyebrow {{ font-family:'{MONO}',monospace; font-size:12.5px; font-weight:600;
  letter-spacing:.24em; color:{MIST}; margin-bottom:38px; }}
.hero-h1 {{ font-family:'{DISPLAY}',serif; font-weight:600; color:{PAPER};
  font-size:clamp(40px,7vw,86px); line-height:1.02; letter-spacing:-.02em;
  margin:0 0 54px; }}
.hero-figure {{ position:relative; display:flex; align-items:flex-end; gap:28px; }}
.hero-figure svg {{ flex:1; height:180px; }}
.hero-end-v {{ font-family:'{DISPLAY}',serif; font-weight:700; color:{GREEN};
  font-size:clamp(44px,7vw,80px); line-height:.9; }}
.hero-end-k {{ font-family:'{MONO}',monospace; font-size:12.5px; letter-spacing:.16em;
  text-transform:uppercase; color:{MIST}; margin-top:12px; max-width:24ch; }}
.hero-scroll {{ font-family:'{MONO}',monospace; font-size:12px; letter-spacing:.24em;
  color:{STEEL}; margin-top:70px; }}
@media (max-width:720px){{ .hero-figure{{flex-direction:column; align-items:flex-start;}}
  .hero-figure svg{{width:100%; height:120px;}} }}
</style>
""")

def spark_svg(points, w=760, h=180, shocks=None):
    """Hand-drawn growth line for the hero, with optional shock notches."""
    if not points:
        return ""
    xs = [p[0] for p in points]; ys = [p[1] for p in points]
    xmin, xmax = min(xs), max(xs); ymin, ymax = 0, max(ys)
    def X(x): return (x - xmin) / (xmax - xmin) * (w - 8) + 4
    def Y(y): return h - 6 - (y - ymin) / (ymax - ymin) * (h - 16)
    d = "M " + " L ".join(f"{X(x):.1f} {Y(y):.1f}" for x, y in points)
    area = d + f" L {X(xs[-1]):.1f} {h} L {X(xs[0]):.1f} {h} Z"
    notches = ""
    if shocks:
        for sx in shocks:
            near = min(points, key=lambda p: abs(p[0] - sx))
            notches += (f'<circle cx="{X(near[0]):.1f}" cy="{Y(near[1]):.1f}" '
                        f'r="3.5" fill="{AMBER}"/>')
    return f"""
<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
  <defs><linearGradient id="hg" x1="0" x2="0" y1="0" y2="1">
    <stop offset="0" stop-color="{GREEN}" stop-opacity="0.28"/>
    <stop offset="1" stop-color="{GREEN}" stop-opacity="0"/>
  </linearGradient></defs>
  <path d="{area}" fill="url(#hg)"/>
  <path d="{d}" fill="none" stroke="{GREEN}" stroke-width="2.5"
        stroke-linejoin="round" stroke-linecap="round"/>
  <circle cx="{X(xs[-1]):.1f}" cy="{Y(ys[-1]):.1f}" r="5" fill="{GREEN}"/>
  {notches}
</svg>
"""
