"""A classroom drill on the section chart. Capacities are invented group slots per round.

One group per mapped area. Allocate preferred pairs first; then displace whole groups
in stable section order. A shared reception site has one ledger across all its gates.
No real crowd, dispatch feed, indoor aisle network or evacuation order is modeled.
"""

from collections import Counter
from math import hypot

from .egress import KEY, SECTIONS

PAIRS = {
    "Gate A": "Holuba Hall",
    "Gate B": "Bryce Jordan Center",
    "Gate C": "IM Building",
    "Gate D": "Ag Arena",
    "Gate E": "Ag Arena",
    "Gate F": "Multi-Sport",
}
PLACES = tuple(dict.fromkeys([*PAIRS, *PAIRS.values()]))
# Visual anchors on the digitized chart. Positions decide only a fictional home
# gate where the chart gives no single outside gate (including pink and gray).
PINS = dict(
    zip(
        PAIRS,
        (
            (2046, 789),
            (1902, 1573),
            (1131, 1573),
            (887, 1203),
            (1104, 795),
            (1528, 657),
        ),
    )
)
# Ordered pairs approved by the fictional exercise controller. This order is
# scenario input, never a claim about a usable cross-stadium passage.
ALTERNATES = {
    "A": "FEBCD",
    "B": "ECFDA",
    "C": "DBEFA",
    "D": "ECFBA",
    "E": "DCFBA",
    "F": "AEBCD",
}


def home(section):
    row = SECTIONS[section]
    possible = KEY[row["color"]][0] or tuple(PAIRS)
    return min(
        possible, key=lambda g: hypot(row["x"] - PINS[g][0], row["y"] - PINS[g][1])
    )


def options(section):
    primary = home(section)
    return [primary, *["Gate " + c for c in ALTERNATES[primary[-1]]]]


def initial_board():
    homes = Counter(home(s) for s in SECTIONS)
    sites = Counter()
    for g, count in homes.items():
        sites[PAIRS[g]] += count
    # Space for a gate closure. Smaller follow-up capacity reports can exhaust
    # even an open gate. Both gates to Ag Arena draw on the same site budget.
    return {
        p: {
            "state": "open",
            "limit": (homes[p] if p in PAIRS else sites[p]) + 30,
            "source": "Opening drill roster",
            "quote": "",
            "at": -1,
        }
        for p in PLACES
    }


def apply_report(board, changes, source, at, authority="Exercise staff"):
    """Merge by effective exercise minute. Same-time conflict requires confirmation."""
    result = {p: dict(v) for p, v in board.items()}
    record = []
    for item in changes:
        p, state, slots = item["place"], item["state"], item.get("limit")
        prior = result[p]
        if authority != "Exercise staff":
            why = "Unverified source. Kept as evidence only."
        elif at < prior["at"]:
            why = "Older than the accepted message for this location."
        else:
            limit = prior["limit"] if slots is None else slots
            if (
                slots is None
                and state == "open"
                and "regular drill capacity" in item["quote"].casefold()
            ):
                limit = initial_board()[p]["limit"]
            value = {
                "state": state,
                "limit": limit,
                "source": source,
                "quote": item["quote"],
                "at": at,
            }
            if at == prior["at"] and (
                state != prior["state"] or (state == "open" and limit != prior["limit"])
            ):
                value.update(state="unknown", limit=prior["limit"])
                why = "Conflicting reports at the same time. Awaiting confirmation."
            else:
                why = "Accepted."
            result[p] = value
        record.append(dict(**item, decision=why))
    return result, record


def allocate(board):
    """Assign whole groups without overbooking their gate or receiving site."""
    used = Counter({p: 0 for p in PLACES})
    rows = {
        s: {"gate": None, "destination": None, "home": home(s), "attempts": []}
        for s in SECTIONS
    }

    def try_pair(s, gate):
        row = rows[s]
        site = PAIRS[gate]
        issues = []
        for p in (gate, site):
            val = board[p]
            if val["state"] != "open":
                issues.append({"place": p, "reason": val["state"]})
            elif used[p] >= val["limit"]:
                issues.append({"place": p, "reason": "no slots left"})
        row["attempts"].append({"gate": gate, "destination": site, "issues": issues})
        if issues:
            return False
        row.update(gate=gate, destination=site)
        used[gate] += 1
        used[site] += 1
        return True

    for s in sorted(rows):
        try_pair(s, rows[s]["home"])
    for s in sorted(rows):
        if rows[s]["gate"] is None:
            for g in options(s)[1:]:
                if try_pair(s, g):
                    break
    return {
        "sections": rows,
        "used": dict(used),
        "assigned": sum(bool(r["gate"]) for r in rows.values()),
    }


BULLETINS = (
    {
        "name": "South gate supervisor",
        "body": "Gate B is closed for this round. Pause all groups at this gate.",
    },
    {
        "name": "Gate E supervisor",
        "body": "Gate E is full. We cannot accept another section group this round.",
    },
    {
        "name": "Reception desk",
        "body": "{site} is at capacity. There is no space for arriving groups this round.",
    },
    {
        "name": "South gate supervisor",
        "body": "Gate B is open again at its regular drill capacity.",
    },
)


def bulletin(step, section, plan):
    item = dict(BULLETINS[step])
    if step == 2:
        site = plan["sections"][section]["destination"]
        if not site:
            raise ValueError(
                "Select a section with an assigned destination to send the intake update."
            )
        item["body"] = item["body"].format(site=site)
        item["name"] = site + " reception desk"
    return item


def clock_text(minute):
    return f"{(14 + minute // 60) % 24:02d}:{minute % 60:02d}"
