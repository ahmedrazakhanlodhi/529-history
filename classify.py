"""
classify.py — derive plan structure (Prepaid vs Savings) and channel from a
plan name. Applied at load time so the app never needs a separate build step:
update the data file and the classification follows automatically.
"""
import re

PREPAID_PATTERNS = [
    r"prepaid", r"pre-paid", r"\bpact\b", r"\bmpact\b", r"guaranteed",
    r"guaranteed education tuition", r"\bget\b", r"tuition promise",
    r"guaranteed tuition", r"college illinois", r"michigan education trust",
    r"\bmet\b", r"u\.plan", r"private college 529", r"affordable prepaid",
    r"prepaid529", r"stanley g\. tate",
]
PREPAID_EXCEPTIONS = ["stable value plus", "smart choice"]

ADVISOR_MARKERS = [
    "advisor", "advisory", "franklin templeton", "fidelity advisor",
    "john hancock", "goldman sachs", "mfs", "blackrock", "ivy funds", "invested",
    "scholar's edge", "scholars edge", "putnam", "morgan stanley", "hartford",
    "state farm", "columbia", "oppenheimer", "voya", "ishares", "td ameritrade",
    "schwab 529", "bloomwell", "future path",
]
DIRECT_MARKERS = ["direct", "select", "saver", "dreamahead"]


def classify_type(name: str) -> str:
    low = str(name).lower()
    for exc in PREPAID_EXCEPTIONS:
        if exc in low:
            return "Savings"
    for pat in PREPAID_PATTERNS:
        if re.search(pat, low):
            return "Prepaid"
    return "Savings"


def classify_channel(name: str, plan_type: str, year: int) -> str:
    if year <= 2008:
        return "Prepaid" if plan_type == "Prepaid" else "State-level (pre-2009)"
    if plan_type == "Prepaid":
        return "Prepaid"
    low = str(name).lower()
    for m in ADVISOR_MARKERS:
        if m in low:
            return "Advisor-sold"
    for m in DIRECT_MARKERS:
        if m in low:
            return "Direct-sold"
    return "Direct-sold"
