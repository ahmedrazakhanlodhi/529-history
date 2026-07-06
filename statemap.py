"""
statemap.py — resolve a plan name to its state, and clean numeric tokens.

Shared by the loader and the data console so new data entered through the portal
is mapped exactly the way the historical record was built.
"""
STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia",
    "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota",
    "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
    "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont",
    "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming",
]

# Plan names whose state is not a clean prefix match.
SPECIAL_MAP = {
    "ISAVE 529": "Iowa", "KY SAVES 529": "Kentucky",
    "TNSTARS COLLEGE SAVINGS 529 PROGRAM": "Tennessee",
    "DE529 EDUCATION SAVINGS PLAN": "Delaware",
    "AZ529, ARIZONA'S EDUCATION SAVINGS PLAN": "Arizona",
    "HI529 - HAWAII'S COLLEGE SAVINGS PROGRAM": "Hawaii",
    "HI529 \u2013 HAWAII'S COLLEGE SAVINGS PROGRAM": "Hawaii",
    "START SAVING PROGRAM": "Louisiana", "START K12 SAVINGS PROGRAM": "Louisiana",
    "DC COLLEGE SAVINGS PLAN": "District of Columbia",
    "NORTH DAKOTA: COLLEGE SAVE": "North Dakota",
    "MONTANA FAMILY EDUCATION SAVINGS PROGRAM - BANK PLAN": "Montana",
    "MONTANA FAMILY EDUCATION SAVINGS PROGRAM \u2013 BANK PLAN": "Montana",
    "ACHIEVE MONTANA": "Montana",
    "NJ BEST 529 COLLEGE SAVINGS PLANS": "New Jersey",
    "THE U.FUND COLLEGE INVESTING PLAN": "Massachusetts", "U.PLAN": "Massachusetts",
    "SCHOLAR'S EDGE": "New Mexico", "THE EDUCATION PLAN": "New Mexico",
    "MY529": "Utah", "GUARANTEED EDUCATION TUITION (GET)": "Washington",
    "NEXTGEN COLLEGE INVESTING PLAN - SELECT": "Maine",
    "NEXTGEN COLLEGE INVESTING PLAN - DIRECT": "Maine",
    "ACI - SCHWAB 529 COLLEGE SAVINGS PLAN": "Kansas",
    "LEARNING QUEST EDUCATION SAVINGS PROGRAM": "Kansas",
    "SCHWAB LEARNING QUEST 529 PLAN": "Kansas", "LEARNING QUEST ADVISOR": "Kansas",
    "BRIGHT START": "Illinois", "TN BEST PREPAID PLAN": "Tennessee",
    "VA INVEST": "Virginia", "PA GUARANTEED SAVINGS PLAN": "Pennsylvania",
}
PRIVATE_PLAN_NAMES = {"PRIVATE COLLEGE 529 PLAN"}

USPS = {
 'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR','California':'CA',
 'Colorado':'CO','Connecticut':'CT','Delaware':'DE','District of Columbia':'DC',
 'Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID','Illinois':'IL',
 'Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA',
 'Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN',
 'Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV',
 'New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY',
 'North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR',
 'Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD',
 'Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA',
 'Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY',
}


def infer_state(plan_name):
    pn = plan_name.strip().upper()
    if pn in PRIVATE_PLAN_NAMES:
        return "PRIVATE"
    if pn in SPECIAL_MAP:
        return SPECIAL_MAP[pn]
    for s in STATES:
        if pn.startswith(s.upper()):
            return s
    for s in STATES:
        if s.upper() in pn:
            return s
    return "UNKNOWN"


def clean_num(s):
    if s is None:
        return None
    s = str(s).replace(",", "").replace("$", "").strip()
    if s in ("", "...", "\u2026", "-", "n/a", "N/A"):
        return None
    try:
        return int(round(float(s)))
    except ValueError:
        return None
