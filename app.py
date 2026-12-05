"""Run the Beaver Stadium football drill."""
import streamlit as st

from cthulhu.egress import LINKS, SECTIONS
from cthulhu.football import PAIRS
from cthulhu.football_view import current, receive
from cthulhu.storage import HOME
from cthulhu.trip_map import LANDMARKS, campus_paths
from cthulhu.walk_graph import network

st.set_page_config(page_title="CTHULHU · Beaver Stadium", layout="wide")
st.html(
    "<style>header[data-testid=stHeader],#MainMenu{display:none!important}"
    ".stMainBlockContainer{max-width:none!important;padding:0!important}</style>"
)
ui = HOME / "ui"
component = st.components.v2.component(
    "football_map",
    html='<div id="ops"></div>',
    css="\n".join((ui / name).read_text(encoding="utf8") for name in
                  ("game.css", "stadium.css", "football.css")),
    js="\n".join((ui / name).read_text(encoding="utf8") for name in ("football.js", "stadium.js")),
)


def render(snapshot):
    component(
        key="stadium_map",
        on_event_change=receive,
        data=dict(
            football=snapshot,
            revision=st.session_state.get("drill_revision", 0),
            sections=SECTIONS,
            gates=list(PAIRS),
            halls=list(dict.fromkeys(PAIRS.values())),
            links=LINKS,
            landmarks=LANDMARKS,
            paths=campus_paths(),
            layers=network()[0]["layers"],
        ),
    )


render(current(pending_view=render))
