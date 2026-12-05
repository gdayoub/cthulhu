"""Public section-to-sign assignments, independent of the illustrative map geometry."""

from .storage import read, DATA

SECTIONS = read(DATA / "sections.json")
# Transcribed from the A–Z guide's evacuation graphic, not the admission chart.
# Blue marks two signs with the same destination. There is no per-seat split in that color.
KEY = {
    "orange": (["Gate A"], ["Holuba Hall"]),
    "yellow": (["Gate B"], ["Bryce Jordan Center"]),
    "green": (["Gate C"], ["IM Building", "E. Johnson Commons"]),
    "blue": (["Gate D", "Gate E"], ["Ag Arena"]),
    "purple": (["Gate F"], ["Multi-Sport"]),
    "gray": ([], []),
    "pink": ([], []),
}
LINKS = {
    "guide": "https://gopsusports.com/beaver-stadium-a-z-guide",
    "map": "https://storage.googleapis.com/gopsusports-prod/2026/08/26/EouADQqcLZzkZf5uqBljXtaGax4zztWPRzwCdKEo.jpg",
    "seats": "https://gopsusports.com/documents/23de34af-44ef-4f8f-8a93-276c59544e6c.pdf",
    "archive": "https://www.psu.edu/news/athletics/story/officials-monitoring-weather-safety-football-fans",
    "commons": "https://liveon.psu.edu/university-park/housing/east-halls",
    "osm": "https://www.openstreetmap.org/copyright",
}


def route(section, states=None, outside=False):
    """Filter the chart graph only in a drill. An empty drill never grants access."""
    if section not in SECTIONS:
        raise ValueError("Section does not uniquely identify a zone in the chart")
    color = SECTIONS[section]["color"]
    gates, buildings = KEY[color]
    kind = {"gray": "concourse", "pink": "stay"}.get(color, "exit")
    result = dict(
        color=color,
        kind=kind,
        listed=gates,
        buildings=buildings,
        gates=[],
        destinations=[],
        reason="",
        available=False,
    )
    if kind != "exit":
        return result
    known = lambda p: states is None or states.get(p) == "open"
    usable = [p for p in gates if known(p)]
    targets = [p for p in buildings if known(p)]
    if not outside and not usable:
        result["reason"] = "No listed gate is confirmed open in this drill."
    elif not targets:
        result["reason"] = "No listed destination is confirmed available in this drill."
    else:
        result.update(available=True, gates=[] if outside else usable, destinations=targets)
    return result


def by_color(states=None):
    output = {}
    for name, row in SECTIONS.items():
        if row["color"] not in output:
            output[row["color"]] = dict(
                inside=route(name, states), outside=route(name, states, True)
            )
    return output


def preview(section, states, outside=False, left_at=None, preferred=None):
    """Pick a display example from the eligible set. It is never a new assignment."""
    plan = route(section, states, outside)
    gate = None
    if outside and left_at in plan["listed"]:
        gate = left_at
    elif plan["gates"]:
        gate = preferred if preferred in plan["gates"] else plan["gates"][0]
    return dict(
        section=section,
        outside=outside,
        gate=gate,
        destinations=plan["destinations"] if gate else [],
    )
