"""
data_console.py — the maintainer's portal for adding a new quarter.

Run privately (or locally):  streamlit run data_console.py

Workflow:
  1. Paste the quarter's plan lines from the published statistics.
  2. Set the year, quarter, and reporting date.
  3. Review the parsed table — fix any cell inline, assign a state to anything
     flagged UNKNOWN.
  4. Check the reconciliation panel (row count, total, change vs the prior quarter).
  5. Download the updated 529_data.csv and commit it (or drop it in the synced
     Drive folder). The publication and dashboard pick it up on next load — no code.
"""
import streamlit as st
import pandas as pd
import parser as P
import theme as T
from statemap import STATES

st.set_page_config(page_title="529 Data Console", page_icon="●", layout="wide")
st.markdown(T.css(), unsafe_allow_html=True)
st.markdown(T.masthead_html(), unsafe_allow_html=True)
st.markdown('<div class="wrap" style="padding-top:40px">'
            '<div class="eyebrow"><span class="num">●</span>'
            '<span class="dot"></span><span>Maintainer tool</span></div>'
            '<h2>Add a quarter to the 529 record</h2>'
            '<p class="lede">Paste the new quarter, review, and download the updated '
            'data file. Nothing changes until you commit that file.</p></div>',
            unsafe_allow_html=True)

DATA = "529_data.csv"
existing = pd.read_csv(DATA)
existing["AUM"] = pd.to_numeric(existing["AUM"], errors="coerce")
existing["t"] = existing.Year.astype(float) + (existing.Period.str[1].astype(int) - 1) / 4.0
last_q = existing.sort_values("t").iloc[-1]
last_label = f"{last_q.Year} {last_q.Period}"
prev_total = existing[(existing.Year == last_q.Year) &
                      (existing.Period == last_q.Period)].AUM.sum()

st.markdown(f'<div class="wrap">', unsafe_allow_html=True)
st.info(f"Current record ends at **{last_label}** "
        f"({T.usd_short(prev_total)} across {existing.Quarter.nunique() if 'Quarter' in existing else existing.groupby(['Year','Period']).ngroups} quarters). "
        "Add the next one below.")

c1, c2, c3 = st.columns(3)
with c1:
    year = st.number_input("Year", 2001, 2100, int(last_q.Year) + (1 if last_q.Period == "Q4" else 0))
with c2:
    period = st.selectbox("Quarter", ["Q1", "Q2", "Q3", "Q4"])
with c3:
    date = st.text_input("Reporting date", f"{year}-12-31")

raw = st.text_area("Paste the quarter's plan lines", height=240,
                   placeholder="Alabama CollegeCounts 529 Fund - Direct   61,507   $1,500,742,603\n"
                               "Nevada - The Vanguard 529 Plan   $42,760,389,116   656,461\n...")

if "parsed" not in st.session_state:
    st.session_state.parsed = None

if st.button("Parse", type="primary") and raw.strip():
    rows = P.parse_block(raw, year, period, date)
    st.session_state.parsed = pd.DataFrame(rows,
        columns=["Year", "Period", "Date", "State", "PlanName", "Accounts", "AUM", "Note"])

if st.session_state.parsed is not None and len(st.session_state.parsed):
    st.markdown("#### Review and fix")
    st.caption("Edit any cell. Assign a state to anything showing UNKNOWN. "
               "Numbers can be corrected inline.")
    edited = st.data_editor(
        st.session_state.parsed, use_container_width=True, num_rows="dynamic",
        column_config={
            "State": st.column_config.SelectboxColumn(
                options=STATES + ["District of Columbia", "PRIVATE", "UNKNOWN"]),
            "AUM": st.column_config.NumberColumn(format="%d"),
            "Accounts": st.column_config.NumberColumn(format="%d"),
        }, key="editor")

    v = P.validate(edited.to_dict("records"), prev_total=prev_total)
    a, b, c, d = st.columns(4)
    a.metric("Plans", v["rows"])
    b.metric("States", v["states"])
    c.metric("Total assets", T.usd_short(v["total_aum"]))
    d.metric(f"vs {last_label}", f"{v.get('change_pct', 0):+.1f}%")

    problems = []
    if v["unmapped"]:
        problems.append(f"**{len(v['unmapped'])} unmapped** — assign a state: "
                        + ", ".join(v["unmapped"][:6]))
    if v["missing_aum"]:
        problems.append(f"**{len(v['missing_aum'])} without assets** — verify: "
                        + ", ".join(v["missing_aum"][:6]))
    if abs(v.get("change_pct", 0)) > 25:
        problems.append("Total moved more than 25% from the prior quarter — double-check the paste.")
    if problems:
        for p in problems:
            st.warning(p)
    else:
        st.success("Looks clean. No unmapped states, assets present, total in a sane range.")

    dup = (existing.Year.astype(str) + existing.Period).eq(f"{year}{period}").any()
    if dup:
        st.error(f"{year} {period} already exists in the record. "
                 "Merging will add duplicate rows — remove the old quarter first if replacing.")

    merged = pd.concat([existing[["Year", "Period", "Date", "State", "PlanName",
                                  "Accounts", "AUM", "Note"]],
                        edited], ignore_index=True)
    st.download_button("Download updated 529_data.csv",
                       merged.to_csv(index=False).encode(),
                       file_name="529_data.csv", mime="text/csv", type="primary")
    st.caption("Commit this file to the repository (or drop it in the synced Drive "
               "folder). The publication and dashboard rebuild from it automatically.")
st.markdown("</div>", unsafe_allow_html=True)
