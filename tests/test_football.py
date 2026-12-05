"""Behavior tests for the fictional drill, isolated from published chart guidance."""

import json
from unittest.mock import Mock

import pytest

from cthulhu import football as f
from cthulhu import football_agents as a
from cthulhu.egress import route
from cthulhu.football_view import minute, restore
from cthulhu.storage import read


def update(b, p, status, limit=None, at=5, auth="Exercise staff"):
    return f.apply_report(
        b,
        [{"place": p, "state": status, "limit": limit, "quote": "test report"}],
        "test",
        at,
        auth,
    )


def balanced(b, plan):
    for p in f.PLACES:
        used = plan["used"][p]
        assert used <= (b[p]["limit"] if b[p]["state"] == "open" else 0)
        actual = sum(
            p in (r["gate"], r["destination"]) for r in plan["sections"].values()
        )
        assert used == actual
    assert sum(plan["used"][g] for g in f.PAIRS) == plan["assigned"]


def test_all_chart_areas_have_opening_pairs_but_chart_unchanged():
    b = f.initial_board()
    plan = f.allocate(b)
    assert len(b) == 11 and all(v["state"] == "open" for v in b.values())
    assert plan["assigned"] == len(f.SECTIONS) == 103
    assert all(len(set(f.options(s))) == 6 for s in f.SECTIONS)
    assert plan["sections"]["WB"]["gate"] == "Gate B"
    assert route("Press box")["kind"] == "stay" and not route("Press box")["gates"]
    balanced(b, plan)


def test_live_walkthrough_key_and_protection_of_unaffected_groups():
    b = f.initial_board()
    baseline = f.allocate(b)["sections"]
    b, _ = update(b, "Gate B", "closed")
    plan = f.allocate(b)
    assert all(
        plan["sections"][s]["gate"] == r["gate"]
        for s, r in baseline.items()
        if r["gate"] != "Gate B"
    )
    wb = plan["sections"]["WB"]
    assert (wb["gate"], wb["destination"]) == ("Gate E", "Ag Arena")
    balanced(b, plan)
    b, _ = update(b, "Gate E", "full")
    plan = f.allocate(b)
    assert plan["sections"]["WB"]["gate"] == "Gate C"
    balanced(b, plan)
    b, _ = update(b, "IM Building", "full")
    plan = f.allocate(b)
    assert plan["sections"]["WB"]["gate"] == "Gate F"
    assert b["Gate C"]["state"] == "open" and plan["used"]["Gate C"] == 0
    balanced(b, plan)


def test_shared_intake_exhaustion_and_total_limit():
    b = f.initial_board()
    b, _ = update(b, "Ag Arena", "open", limit=2)
    plan = f.allocate(b)
    assert (
        plan["used"]["Gate D"] + plan["used"]["Gate E"] == 2 == plan["used"]["Ag Arena"]
    )
    balanced(b, plan)
    b, _ = update(b, "Gate B", "open", limit=0)
    plan = f.allocate(b)
    assert plan["used"]["Gate B"] == 0
    assert any(
        i["reason"] == "no slots left"
        for i in plan["sections"]["WB"]["attempts"][0]["issues"]
    )
    balanced(b, plan)


def test_all_unusable_holds_without_inventing_routes():
    for by in (f.PAIRS, set(f.PAIRS.values())):
        b = f.initial_board()
        for p in by:
            b, _ = update(b, p, "full")
        plan = f.allocate(b)
        assert plan["assigned"] == 0
        assert all(
            len(r["attempts"]) == 6 and not r["gate"] and not r["destination"]
            for r in plan["sections"].values()
        )
        balanced(b, plan)


def test_source_time_conflict_and_reopening_preserves_numeric_limit():
    b, _ = update(f.initial_board(), "Gate B", "open", 2, at=10)
    old, d = update(b, "Gate B", "closed", at=2)
    assert old == b and "Older" in d[0]["decision"]
    fan, d = update(b, "Gate B", "closed", at=15, auth="Spectator")
    assert fan == b and "Unverified" in d[0]["decision"]
    clash, d = update(b, "Gate B", "full", at=10)
    assert clash["Gate B"]["state"] == "unknown"
    assert f.allocate(clash)["sections"]["WB"]["gate"] != "Gate B"
    fresh, _ = update(clash, "Gate B", "open", at=20)
    assert fresh["Gate B"]["state"] == "open" and fresh["Gate B"]["limit"] == 2
    assert minute("14:05") == 5
    with pytest.raises(ValueError):
        minute("13:59")


def test_quote_checked_and_second_agent_can_correct_the_first(tmp_path):
    body = "Gate B is closed for this round."

    def output(st):
        return {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "note": "Read the report.",
                                "changes": [
                                    {
                                        "place": "Gate B",
                                        "state": st,
                                        "limit": None,
                                        "quote": body,
                                    }
                                ],
                            }
                        )
                    }
                }
            ]
        }

    client = Mock(settings={"model": "test-model"}, endpoint="local-test")
    client.chat.side_effect = [output("full"), output("closed")]
    row = a.run_update(
        {"name": "Desk", "body": body, "authority": "Exercise staff", "at": 5},
        f.initial_board(),
        client=client,
        archive=tmp_path,
    )
    assert row["plan"]["sections"]["WB"]["gate"] == "Gate E"
    assert row["board_after"]["Gate B"]["state"] == "closed"
    assert (
        json.loads(row["calls"][1]["request"]["messages"][-1]["content"])[
            "raven_proposal"
        ]["changes"][0]["state"]
        == "full"
    )
    assert read(tmp_path / "history" / (row["id"] + ".json"))["complete"]
    with pytest.raises(ValueError):
        a.validate(
            {
                "note": "x",
                "changes": [
                    {
                        "place": "Gate B",
                        "state": "closed",
                        "limit": None,
                        "quote": "invented",
                    }
                ],
            },
            body,
        )


def test_error_logged_and_board_is_unchanged(tmp_path):
    client = Mock(settings={"model": "test-model"}, endpoint="local-test")
    client.chat.side_effect = ConnectionError("unreachable in test")
    b = f.initial_board()
    with pytest.raises(ConnectionError):
        a.run_update(
            {
                "body": "Gate B is full.",
                "name": "Gate crew",
                "at": 4,
                "authority": "Exercise staff",
            },
            b,
            archive=tmp_path,
            client=client,
        )
    row = read(next((tmp_path / "history").glob("*.json")))
    assert not row["complete"] and "ConnectionError" in row["calls"][0]["error"]
    assert b == f.initial_board()


def test_numerical_limit_needs_evidence_and_accepts_spelled_out_groups():
    q = "Gate B can take twenty-two section groups this round."
    x = {"place": "Gate B", "state": "open", "limit": 22, "quote": q}
    assert a.validate({"note": "Count", "changes": [x]}, q)["changes"][0]["limit"] == 22
    with pytest.raises(ValueError, match="reported number"):
        a.validate({"note": "Count", "changes": [dict(x, limit=23)]}, q)


def test_curated_replay_is_continuous_and_contains_actual_quotes():
    rows = [read(a.ARCHIVE / "examples" / f"{i}.json") for i in range(1, 5)]
    saved = restore(rows, 4, "WB")
    assert saved["mode"] == "replay" and saved["board"] == rows[-1]["board_after"]
    for r in rows:
        assert r["method"] == "team" and len(r["calls"]) >= 2
        for c in r["decisions"]:
            assert c["quote"] in r["source"]["body"]
    with pytest.raises(ValueError):
        restore(rows[1:], 4, "WB")
