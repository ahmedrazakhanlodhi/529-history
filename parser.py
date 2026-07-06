"""
parser.py — turn a pasted block of a quarter's plan lines into clean rows.

Accepts the format published in the quarterly program statistics, one plan per
line, e.g.:
    Alabama CollegeCounts 529 Fund - Direct   61,507   $1,500,742,603
    Nevada - The Vanguard 529 Plan            $42,760,389,116   656,461
Either order of the two numbers is handled: the dollar figure (with or without a
$) is assets, the other is accounts. A trailing "NOTE: ..." is captured.
"""
import re
from statemap import infer_state, clean_num

NUM = r"\$?\d[\d,]*(?:\.\d+)?"


def parse_line(line):
    text = line.strip()
    if not text:
        return None
    note = ""
    if "NOTE:" in text.upper():
        idx = text.upper().index("NOTE:")
        note = text[idx + 5:].strip()
        text = text[:idx].strip()

    # pull the dollar figure (assets) if present
    aum = None
    dollar = re.search(r"\$\s?\d[\d,]*(?:\.\d+)?", text)
    if dollar:
        aum = clean_num(dollar.group(0))
        text = (text[:dollar.start()] + " " + text[dollar.end():]).strip()

    # remaining trailing standalone numbers
    nums = list(re.finditer(r"(?<![\w$])\d[\d,]*(?:\.\d+)?(?![\w])", text))
    accounts = None
    if aum is None:
        # no $ found: assume the last two numbers are (accounts, assets),
        # assets = the larger of the two
        if len(nums) >= 2:
            a = clean_num(nums[-2].group(0)); b = clean_num(nums[-1].group(0))
            accounts, aum = (a, b) if (b or 0) >= (a or 0) else (b, a)
            text = text[:nums[-2].start()].strip()
        elif len(nums) == 1:
            # a single number with no dollar sign is ambiguous; in this data a
            # dollar sign always marks assets, so a lone plain number is treated
            # as accounts and the missing assets are flagged for review.
            accounts = clean_num(nums[-1].group(0)); text = text[:nums[-1].start()].strip()
    else:
        # assets already taken; the last remaining number is accounts
        if nums:
            accounts = clean_num(nums[-1].group(0))
            text = text[:nums[-1].start()].strip()

    name = text.strip(" .\t")
    if not name:
        return None
    return {"PlanName": name, "State": infer_state(name),
            "Accounts": accounts, "AUM": aum, "Note": note}


def parse_block(raw, year, period, date):
    rows = []
    for line in raw.splitlines():
        r = parse_line(line)
        if r is None:
            continue
        r.update({"Year": int(year), "Period": period, "Date": date})
        rows.append(r)
    return rows


def validate(rows, prev_total=None):
    """Return a dict of checks for the maintainer to eyeball before merging."""
    n = len(rows)
    unmapped = [r["PlanName"] for r in rows if r["State"] == "UNKNOWN"]
    missing_aum = [r["PlanName"] for r in rows if not r["AUM"]]
    total = sum(r["AUM"] or 0 for r in rows)
    out = {"rows": n, "total_aum": total,
           "unmapped": unmapped, "missing_aum": missing_aum,
           "states": len({r["State"] for r in rows if r["State"] != "UNKNOWN"})}
    if prev_total:
        out["change_pct"] = (total / prev_total - 1) * 100
    return out
