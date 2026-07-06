# 529 Plans: The Modern Record, 2001–2025

**A public data story for The 529 Network, built from its own published quarterly
statistics.**

Not another dashboard — a scroll-driven publication that establishes The 529
Network as the authoritative narrator of this industry's history.

> **On the title.** The plans are older than this record. State prepaid-tuition
> programs date to 1986 and Section 529 to 1996; by 2000 some thirty states had a
> plan. The story opens in 2001 because that is when the law made withdrawals
> tax-free and the continuous quarterly data begins. This is twenty-four years of
> the *record*, not the age of the plans.

---

## What's inside

| # | Section | The point it makes |
|---|---------|--------------------|
| — | Where the record begins | The plans predate 2001; the data does not |
| 01 | The arc | $13.6B to $600B+, 44x in 24 years, crises marked |
| — | Reading the record | The same line read as eight named eras (Foundation to Normalization) |
| 02 | The prepaid sunset | Prepaid fell from 18% to 4% of assets — outgrown, not collapsed |
| — | Fifty-one trajectories | Every state's 24-year line, as a wall of small multiples |
| 03 | What a number hides | Participation vs. average balance: reach vs. wealth |
| 04 | Through the storms | 2008 — savings fell ~21%, prepaid ~10%: structure, not skill |
| — | Births and closures | Plan count 97 to 112 to 108; the 2021 prepaid closures |
| 05 | The shape | The industry deconcentrated (top-5 share 56% to 50%) |
| 06 | State archetypes | K-Means groups the 50 states into four archetypes, each with a neutral trait fingerprint |
| 07 | Where the line points | Three-path forecast to 2030 (conservative, expected, optimistic) with an 80% interval |
| 08 | How we know this | Provenance, comparability, the 2022 gap, the models — the seams, shown |

Every figure is computed live from the data file. Nothing is hand-typed.

---

## Run it

    pip install -r requirements.txt
    python3 build_site.py     # regenerates index.html (the animated publication)
    streamlit run app.py      # the in-stack version, same content

Open **index.html** in any browser to see the publication — the hero line draws
itself, statistics count up, sections reveal on scroll, and all 50 state
trajectories render as a wall. No server needed.

## Deploy

- Publication: index.html is self-contained. Host it as a static page or embed it.
- Streamlit app: push to GitHub, point share.streamlit.io at app.py.

---

## Updating the data — it refreshes itself

**One file drives everything: 529_data.csv** (a long table:
Year, Period, Date, State, PlanName, Accounts, AUM, Note). Plan structure, channel,
average balance, and every statistic are derived at load time. There is **no build
step** — replace that file and the publication and app reflect it.

### The easy way: the data console

    streamlit run data_console.py

1. Paste the new quarter's plan lines from the published statistics.
2. Set the year, quarter, and date.
3. Review the parsed table — fix any cell inline, assign a state to anything
   flagged UNKNOWN. Either number order is handled ($ = assets).
4. Check the reconciliation panel: row count, total, and change vs. the prior
   quarter. It warns on unmapped states, missing assets, or an unusual swing.
5. Download the updated 529_data.csv and commit it (or drop it in the synced
   Drive folder). Done — the story rebuilds from it.

Run the console privately or locally; it is a maintainer tool, kept out of the
public publication by design.

### Production option

Point analysis.DATA at a file synced from Google Drive (you already use a Drive
service account). Then updating the Drive file updates the portal on next load,
with no commit step at all.

---

## Architecture — one source, two front ends, no drift

    529_data.csv                      <- the single source of truth (long table)
       |
       |- statemap.py  (plan -> state)  derived at load,
       |- classify.py  (type/channel)   no build step
       |
       v
    analysis.py  (statistics + charts)     ml.py (clustering + forecast)
       |                                     |
       |----------->  app.py          (Streamlit — deploys in-stack)
       |----------->  build_site.py   (animated index.html — the publication)
       |----------->  data_console.py (maintainer: paste -> validate -> export)

analysis.py, ml.py, and theme.py are shared, so a statistic, a color, or a chart
is defined exactly once and the publication can never drift from the app.

## Files

- app.py — Streamlit publication (in-stack)
- build_site.py — generates the animated index.html
- data_console.py — maintainer tool to add a quarter
- analysis.py — statistics and every chart
- ml.py — K-Means archetypes and the trend forecast
- theme.py — visual identity (palette, fonts, CSS, hero)
- classify.py, statemap.py, parser.py — data logic shared with the console
- 529_data.csv — the data
- requirements.txt, .streamlit/config.toml

---

## A note for review

A draft for review, not a published artifact. Before it goes public under The 529
Network's name it needs sign-off on editorial voice, a brand pass (logo, exact
typefaces, footer), and a final read of the provenance and the 2030 projection —
the one element with real optics, since it carries the organization's name onto a
number about the future. The forecast can be cut in one line if that is the call.

## Design system (in theme.py)

- Palette: brand greens (#3A8916 / #2B650B), steel #708686, mist #C6DDBB, on warm
  paper #FBFAF6 with deep-forest ink #14251A. One accent — sunset amber #C4741B —
  carries a single idea: the fading of prepaid plans and the market shocks.
- Type: Fraunces (display), IBM Plex Sans (body), IBM Plex Mono (data).
- Signature: the hero number rendered as the terminus of its own 24-year line.

## Data provenance

Quarterly program statistics published at 529network.org, 2001–2025. Grand totals
reconcile to the source's own published national figures (2009 Q4 and 2016 Q4 to
the dollar; 2001 and 2025 within a few dollars of the source's rounding). The 2009
methodology change and the 2009 Q2 collection gap match the Federal Reserve's own
published account of this same data.
