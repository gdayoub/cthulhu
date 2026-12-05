"""A Streamlit rerun must only happen after the completed model decision is durable."""

from unittest.mock import MagicMock

import pytest

from cthulhu import football_view as view
from cthulhu.storage import read


class State(dict):
    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError as error:
            raise AttributeError(key) from error

    __setattr__ = dict.__setitem__


class Refresh(Exception):
    pass


def test_commit_before_refresh_on_live_message(tmp_path, monkeypatch):
    completed = read(view.ARCHIVE / "examples" / "1.json")
    state = State(
        football_drill=view.fresh(),
        football_event={"action": "fbNext", "section": "WB"},
    )
    st = MagicMock()
    st.session_state = state
    st.rerun.side_effect = Refresh()
    monkeypatch.setattr(view, "st", st)
    monkeypatch.setattr(view, "ARCHIVE", tmp_path)
    monkeypatch.setattr(view, "STATE", tmp_path)
    monkeypatch.setattr(view, "ensure_ready", lambda: None)
    monkeypatch.setattr(view, "local_client", lambda: None)
    monkeypatch.setattr(view, "run_update", lambda *a, **k: completed)
    outputs = []
    with pytest.raises(Refresh):
        view.current(pending_view=outputs.append)
    assert outputs[0]["pending"]["body"] == completed["source"]["body"]
    assert state.football_drill["board"] == completed["board_after"]
    saved = read(next((tmp_path / "practice").glob("*.json")))
    assert saved["rows"][-1]["id"] == completed["id"]
    assert view.current()["plan"]["sections"]["WB"]["gate"] == "Gate E"
